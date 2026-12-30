"""API del pipeline de tres capas para la interfaz.

Recibe una radiografia, la pasa por src/pipeline y devuelve el resultado. No guarda la imagen: se procesa en memoria y se
descarta. Es un prototipo sin validar: el desempeno se evalua en el objetivo especifico 3.

Arranque (desde la raiz del repositorio; la interfaz compilada se sirve en la misma direccion):
    npm --prefix app/frontend run build
    .venv_gpu\\Scripts\\python.exe -m uvicorn app.backend.main:app --port 8000
"""
import json
import mimetypes
import os
import sys
import threading
import time
from contextlib import asynccontextmanager

from collections import defaultdict, deque

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

# Windows no siempre registra .webp: sin esto la portada se serviría como application/octet-stream
mimetypes.add_type("image/webp", ".webp")

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from app.backend.lectura import api as api_lectura, es_local  # noqa: E402
from pipeline.pipeline import Pipeline  # noqa: E402
from pipeline.mapa_calor import mapa_lime, mapas_cam  # noqa: E402

EXTENSIONES = (".jpg", ".jpeg", ".png", ".dcm", ".dicom")
TAMANO_MAXIMO = 50 * 1024 * 1024
INTERFAZ = os.path.join(RAIZ, "app", "frontend", "dist")    # interfaz compilada (npm run build)
LIMITE, VENTANA = 20, 60.0          # como maximo 20 analisis por persona por minuto
SOLICITUDES = defaultdict(deque)
ESTADO = {"pipeline": None, "error": None}
CANDADO = threading.Lock()          # una sola GPU: las solicitudes pasan de a una


@asynccontextmanager
async def ciclo(_app):
    try:
        ESTADO["pipeline"] = Pipeline()
    except Exception as e:          # p. ej. Drive sin montar: la API arranca e informa el problema en /api/salud
        ESTADO["error"] = repr(e)
    yield


app = FastAPI(title="Pipeline de radiografias", lifespan=ciclo)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(api_lectura)


@app.get("/api/salud")
def salud():
    p = ESTADO["pipeline"]
    return {"listo": p is not None, "error": ESTADO["error"],
            "modelos": {k: {"arquitectura": v["arq"], "semilla": v["semilla"], "umbral": v["umbral"]}
                        for k, v in (p.config.items() if p else [])}}


def _limitar(peticion):
    """Limite de solicitudes por persona (detras del tunel de Cloudflare, la IP real viene en CF-Connecting-IP)."""
    ip = peticion.headers.get("cf-connecting-ip") or (peticion.client.host if peticion.client else "?")
    ahora, cola = time.time(), SOLICITUDES[ip]
    while cola and ahora - cola[0] > VENTANA:
        cola.popleft()
    if len(cola) >= LIMITE:
        raise HTTPException(429, "Hiciste muchos análisis seguidos. Espera un minuto e inténtalo de nuevo.")
    cola.append(ahora)


def _recibir(peticion, archivo):
    """(bytes, nombre) del archivo, con los limites de solicitudes, formato y tamano."""
    _limitar(peticion)
    if ESTADO["pipeline"] is None:
        raise HTTPException(503, "El servicio de análisis no está disponible en este momento.")
    nombre = (archivo.filename or "").lower()
    if not nombre.endswith(EXTENSIONES):
        raise HTTPException(400, "Ese formato no se puede leer. Sube un archivo JPG, JPEG, PNG o DICOM.")
    datos = archivo.file.read(TAMANO_MAXIMO + 1)
    if len(datos) > TAMANO_MAXIMO:
        raise HTTPException(413, "El archivo pesa más de 50 MB. Sube uno más liviano.")
    return datos, nombre


@app.post("/api/analizar")
def analizar(peticion: Request, archivo: UploadFile = File(...)):
    datos, nombre = _recibir(peticion, archivo)
    t0 = time.time()
    try:
        with CANDADO:
            r = ESTADO["pipeline"].analizar(datos, nombre)
            r["ms"] = round(1000 * (time.time() - t0))     # tiempo del pipeline, sin el mapa de calor
            try:
                # Grad-CAM y Grad-CAM++ (no cambian el resultado); si fallan, el resultado se entrega igual
                r["mapa"] = mapas_cam(ESTADO["pipeline"], datos, nombre, r)
            except Exception:
                r["mapa"] = None
    except Exception:
        raise HTTPException(422, "No pudimos leer la imagen. Revisa que el archivo no esté dañado.")
    finally:
        del datos
    return r


@app.post("/api/lime")
def lime(peticion: Request, archivo: UploadFile = File(...)):
    """LIME tarda varios segundos: la interfaz lo pide aparte, con la misma radiografia, porque la API no guarda imagenes."""
    datos, nombre = _recibir(peticion, archivo)
    try:
        with CANDADO:
            r = ESTADO["pipeline"].analizar(datos, nombre)
            if r.get("estado") != "resultado":
                raise HTTPException(400, "Esta imagen no tiene un resultado para explicar.")
            return {"calor": mapa_lime(ESTADO["pipeline"], datos, nombre, r)}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(500, "No se pudo calcular el mapa de LIME. Inténtalo de nuevo.")
    finally:
        del datos


@app.get("/{ruta:path}", include_in_schema=False)
def interfaz(ruta: str, peticion: Request):
    """Entrega la interfaz compilada; las rutas de la aplicacion (p. ej. /especialistas) devuelven index.html."""
    if ruta.startswith("api/"):
        raise HTTPException(404, "Ruta no encontrada.")
    archivo = os.path.realpath(os.path.join(INTERFAZ, ruta))
    if ruta and archivo.startswith(os.path.realpath(INTERFAZ) + os.sep) and os.path.isfile(archivo):
        # Fuera de este PC no se entregan los ejemplos de mandibula: su dataset no permite dar acceso a terceros
        partes = os.path.relpath(archivo, os.path.realpath(INTERFAZ)).lower().split(os.sep)
        if partes[0] == "ejemplos" and not es_local(peticion):
            if "mandibula" in partes[-1]:
                raise HTTPException(404, "Ejemplo no disponible.")
            if partes[-1] == "banco.json":
                with open(archivo, encoding="utf-8") as f:
                    return JSONResponse({k: v for k, v in json.load(f).items() if not k.startswith("mandibula")})
        return FileResponse(archivo)
    indice = os.path.join(INTERFAZ, "index.html")
    if not os.path.exists(indice):
        raise HTTPException(404, "La interfaz no está compilada. Ejecuta npm run build en app/frontend.")
    return FileResponse(indice)
