"""Lectura a ciegas de los especialistas: ingreso, radiografias y respuestas (Enmienda 2 del plan del OE3 y 8 del OE4).

Todo queda en LECTURA_DIR, fuera del repositorio: lectura.db (usuarios, sesiones y respuestas), lista.csv (codigo, region y tanda) e
imagenes/. El servidor nunca abre clave.csv, donde estan las etiquetas, y ninguna respuesta de esta API dice la fuente, la etiqueta ni lo
que respondio el modelo.
"""
import csv
import hashlib
import json
import os
import random
import re
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DIR = os.environ.get("LECTURA_DIR", "C:/tesis_datos/lectura")
BD = os.path.join(DIR, "lectura.db")
COOKIE, DURACION = "lectura", 7 * 86400
INTENTOS, VENTANA_INTENTOS = 10, 300.0     # ingresos fallidos por persona cada 5 minutos
FALLIDOS = defaultdict(deque)
ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY, usuario TEXT UNIQUE NOT NULL, clave TEXT NOT NULL,
  prueba INTEGER NOT NULL DEFAULT 0, solo_local INTEGER NOT NULL DEFAULT 0, activo INTEGER NOT NULL DEFAULT 1, creado TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sesiones(token TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios(id), expira REAL NOT NULL);
CREATE TABLE IF NOT EXISTS respuestas(usuario_id INTEGER NOT NULL REFERENCES usuarios(id), codigo TEXT NOT NULL, hallazgo INTEGER NOT NULL,
  confianza INTEGER NOT NULL, calidad_limita INTEGER NOT NULL, zonas TEXT NOT NULL, comentario TEXT NOT NULL, segundos REAL NOT NULL,
  guardado TEXT NOT NULL, PRIMARY KEY(usuario_id, codigo));
CREATE TABLE IF NOT EXISTS tandas(usuario_id INTEGER NOT NULL REFERENCES usuarios(id), region TEXT NOT NULL, tanda INTEGER NOT NULL,
  cerrada TEXT NOT NULL, PRIMARY KEY(usuario_id, region, tanda));
CREATE TABLE IF NOT EXISTS fuera_de_area(usuario_id INTEGER NOT NULL REFERENCES usuarios(id), region TEXT NOT NULL,
  PRIMARY KEY(usuario_id, region));
"""
ahora = lambda: time.strftime("%Y-%m-%dT%H:%M:%S")


@contextmanager
def conectar():
    os.makedirs(DIR, exist_ok=True)
    c = sqlite3.connect(BD, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")
        c.executescript(ESQUEMA)
        with c:
            yield c
    finally:
        c.close()


def cifrar(clave, sal=None):
    sal = sal or secrets.token_bytes(16)
    return sal.hex() + "$" + hashlib.scrypt(clave.encode(), salt=sal, n=2**14, r=8, p=1).hex()


def coincide(clave, guardada):
    return secrets.compare_digest(cifrar(clave, bytes.fromhex(guardada.split("$")[0])), guardada)


NADIE = cifrar(secrets.token_hex(8))      # para tardar lo mismo cuando el usuario no existe


EN_LA_NUBE = "K_SERVICE" in os.environ     # Cloud Run siempre define esta variable


def ip_cliente(peticion):
    """IP real de la persona: Cloud Run la agrega al final de X-Forwarded-For; el tunel de Cloudflare, en CF-Connecting-IP."""
    if EN_LA_NUBE:
        return (peticion.headers.get("x-forwarded-for") or "?").split(",")[-1].strip()
    return peticion.headers.get("cf-connecting-ip") or (peticion.client.host if peticion.client else "?")


def es_local(peticion):
    """Verdadero solo si se abre en este PC; por el tunel de Cloudflare el host y las cabeceras son otros."""
    if EN_LA_NUBE:
        return False
    host = (peticion.headers.get("host") or "").rsplit(":", 1)[0]
    return host in ("localhost", "127.0.0.1") and "cf-connecting-ip" not in peticion.headers and "cf-ray" not in peticion.headers


def lista():
    with open(os.path.join(DIR, "lista.csv"), encoding="utf8") as f:
        return [{"codigo": x["codigo"], "region": x["region"], "tanda": int(x["tanda"])} for x in csv.DictReader(f)]


def orden(usuario_id, region, tanda):
    """Codigos de una tanda, en un orden propio de cada lector y siempre igual para el."""
    c = sorted(x["codigo"] for x in lista() if x["region"] == region and x["tanda"] == tanda)
    random.Random(f"2026-{usuario_id}-{region}-{tanda}").shuffle(c)
    return c


def quien(c, peticion):
    token = peticion.cookies.get(COOKIE) or ""
    u = c.execute("SELECT u.* FROM sesiones s JOIN usuarios u ON u.id=s.usuario_id WHERE s.token=? AND s.expira>? AND u.activo=1",
                  (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
    if u is None or (u["solo_local"] and not es_local(peticion)):
        raise HTTPException(401, "Tu sesión terminó. Ingresa de nuevo.")
    return u


def cerradas(c, uid, region):
    return {x["tanda"] for x in c.execute("SELECT tanda FROM tandas WHERE usuario_id=? AND region=?", (uid, region))}


def disponible(c, uid, region, tanda):
    """La tanda existe, la region es del area del lector y ya cerro las anteriores."""
    if tanda not in {x["tanda"] for x in lista() if x["region"] == region}:
        raise HTTPException(404, "Esa tanda no existe.")
    if c.execute("SELECT 1 FROM fuera_de_area WHERE usuario_id=? AND region=?", (uid, region)).fetchone():
        raise HTTPException(409, "Marcaste que esta región no es de tu área.")
    if set(range(1, tanda)) - cerradas(c, uid, region):
        raise HTTPException(409, "Primero termina la tanda anterior.")


class Ingreso(BaseModel):
    usuario: str = Field(max_length=60)
    clave: str = Field(max_length=200)


class Zona(BaseModel):
    """Circulo: centro como fraccion del ancho y del alto; radio como fraccion del lado mayor."""
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    r: float = Field(ge=0.01, le=0.5)


class Respuesta(BaseModel):
    codigo: str = Field(max_length=10)
    hallazgo: bool
    confianza: int = Field(ge=1, le=5)
    calidad_limita: bool = False
    zonas: list[Zona] = Field(default=[], max_length=5)
    comentario: str = Field(default="", max_length=500)
    segundos: float = Field(default=0, ge=0, le=86400)


class Tanda(BaseModel):
    region: str = Field(max_length=20)
    tanda: int


class Area(BaseModel):
    region: str = Field(max_length=20)
    fuera: bool


api = APIRouter(prefix="/api/lectura")


@api.post("/entrar")
def entrar(d: Ingreso, peticion: Request, salida: Response):
    ip = ip_cliente(peticion)
    cola, t = FALLIDOS[ip], time.time()
    while cola and t - cola[0] > VENTANA_INTENTOS:
        cola.popleft()
    if len(cola) >= INTENTOS:
        raise HTTPException(429, "Demasiados intentos. Espera cinco minutos e inténtalo de nuevo.")
    with conectar() as c:
        u = c.execute("SELECT * FROM usuarios WHERE usuario=? AND activo=1", (d.usuario.strip().lower(),)).fetchone()
        bien = coincide(d.clave, u["clave"] if u else NADIE)
        if not (u and bien) or (u["solo_local"] and not es_local(peticion)):
            cola.append(t)
            raise HTTPException(401, "El usuario o la contraseña no son correctos.")
        token = secrets.token_urlsafe(32)
        c.execute("DELETE FROM sesiones WHERE expira<?", (t,))
        c.execute("INSERT INTO sesiones VALUES(?,?,?)", (hashlib.sha256(token.encode()).hexdigest(), u["id"], t + DURACION))
    salida.set_cookie(COOKIE, token, max_age=DURACION, httponly=True, samesite="strict", secure=not es_local(peticion), path="/api/lectura")
    return {"usuario": u["usuario"]}


@api.post("/salir")
def salir(peticion: Request, salida: Response):
    with conectar() as c:
        c.execute("DELETE FROM sesiones WHERE token=?", (hashlib.sha256((peticion.cookies.get(COOKIE) or "").encode()).hexdigest(),))
    salida.delete_cookie(COOKIE, path="/api/lectura")
    return {"ok": True}


@api.get("/estado")
def estado(peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        hechas = {x["codigo"] for x in c.execute("SELECT codigo FROM respuestas WHERE usuario_id=?", (u["id"],))}
        fuera = {x["region"] for x in c.execute("SELECT region FROM fuera_de_area WHERE usuario_id=?", (u["id"],))}
        L, regiones = lista(), []
        for r in ("rodilla", "cadera"):
            ya = cerradas(c, u["id"], r)
            tandas = [{"tanda": n, "total": sum(x["region"] == r and x["tanda"] == n for x in L),
                       "hechas": sum(x["region"] == r and x["tanda"] == n and x["codigo"] in hechas for x in L), "cerrada": n in ya}
                      for n in sorted({x["tanda"] for x in L if x["region"] == r})]
            regiones.append({"region": r, "fuera": r in fuera, "tandas": tandas})
        return {"usuario": u["usuario"], "prueba": bool(u["prueba"]), "regiones": regiones}


@api.get("/tanda/{region}/{tanda}")
def ver_tanda(region: str, tanda: int, peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        disponible(c, u["id"], region, tanda)
        R = {x["codigo"]: x for x in c.execute("SELECT * FROM respuestas WHERE usuario_id=?", (u["id"],))}
        previa = lambda x: x and {"hallazgo": bool(x["hallazgo"]), "confianza": x["confianza"], "calidad_limita": bool(x["calidad_limita"]),
                                  "zonas": json.loads(x["zonas"]), "comentario": x["comentario"]}
        return {"region": region, "tanda": tanda, "cerrada": tanda in cerradas(c, u["id"], region),
                "radiografias": [{"codigo": k, "respuesta": previa(R.get(k))} for k in orden(u["id"], region, tanda)]}


@api.get("/imagen/{codigo}")
def imagen(codigo: str, peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        x = next((x for x in lista() if x["codigo"] == codigo), None)
        if x is None:
            raise HTTPException(404, "Esa radiografía no existe.")
        disponible(c, u["id"], x["region"], x["tanda"])
    return FileResponse(os.path.join(DIR, "imagenes", x["codigo"] + ".png"), headers={"Cache-Control": "private, no-store"})


@api.post("/respuesta")
def responder(d: Respuesta, peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        x = next((x for x in lista() if x["codigo"] == d.codigo), None)
        if x is None:
            raise HTTPException(404, "Esa radiografía no existe.")
        disponible(c, u["id"], x["region"], x["tanda"])
        if x["tanda"] in cerradas(c, u["id"], x["region"]):
            raise HTTPException(409, "Esta tanda ya está cerrada y no se puede cambiar.")
        if d.hallazgo and not d.zonas:
            raise HTTPException(422, "Marca al menos una zona que te llevó a decidir.")
        c.execute("""INSERT INTO respuestas VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(usuario_id, codigo) DO UPDATE SET hallazgo=excluded.hallazgo,
                     confianza=excluded.confianza, calidad_limita=excluded.calidad_limita, zonas=excluded.zonas, comentario=excluded.comentario,
                     segundos=respuestas.segundos+excluded.segundos, guardado=excluded.guardado""",
                  (u["id"], d.codigo, int(d.hallazgo), d.confianza, int(d.calidad_limita), json.dumps([z.model_dump() for z in d.zonas]),
                   d.comentario.strip(), d.segundos, ahora()))
    return {"ok": True}


@api.post("/cerrar")
def cerrar(d: Tanda, peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        disponible(c, u["id"], d.region, d.tanda)
        hechas = {x["codigo"] for x in c.execute("SELECT codigo FROM respuestas WHERE usuario_id=?", (u["id"],))}
        if set(orden(u["id"], d.region, d.tanda)) - hechas:
            raise HTTPException(409, "Todavía faltan radiografías por responder en esta tanda.")
        c.execute("INSERT OR IGNORE INTO tandas VALUES(?,?,?,?)", (u["id"], d.region, d.tanda, ahora()))
    respaldar()
    return {"ok": True}


@api.post("/area")
def area(d: Area, peticion: Request):
    with conectar() as c:
        u = quien(c, peticion)
        if d.region not in {x["region"] for x in lista()}:
            raise HTTPException(404, "Esa región no existe.")
        if d.fuera and cerradas(c, u["id"], d.region):
            raise HTTPException(409, "Ya cerraste una tanda de esta región.")
        c.execute("INSERT OR IGNORE INTO fuera_de_area VALUES(?,?)" if d.fuera else "DELETE FROM fuera_de_area WHERE usuario_id=? AND region=?",
                  (u["id"], d.region))
    return {"ok": True}


def respaldar():
    """Copia de la base al cerrar cada tanda. Se guardan las 30 mas recientes."""
    d = os.path.join(DIR, "respaldos")
    os.makedirs(d, exist_ok=True)
    a, b = sqlite3.connect(BD), sqlite3.connect(os.path.join(d, time.strftime("lectura_%Y%m%d_%H%M%S.db")))
    try:
        a.backup(b)
    finally:
        a.close(); b.close()
    for x in sorted(x for x in os.listdir(d) if re.fullmatch(r"lectura_\d{8}_\d{6}\.db", x))[:-30]:
        os.remove(os.path.join(d, x))
