"""Comprueba el ingreso y la lectura con una base temporal, sin cargar los modelos. No toca la base real."""
import os, shutil, sys, tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, RAIZ)
REAL = os.environ.get("LECTURA_DIR", "C:/tesis_datos/lectura"); T = tempfile.mkdtemp(); os.environ["LECTURA_DIR"] = T
shutil.copy(REAL + "/lista.csv", T); shutil.copytree(REAL + "/imagenes", T + "/imagenes")
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.backend import lectura as L  # noqa: E402

app = FastAPI(); app.include_router(L.api)
with L.conectar() as c:
    for u, k, p, s in (("admin", "admin", 1, 1), ("ana", "clave-ana", 0, 0), ("beto", "clave-beto", 0, 0)):
        c.execute("INSERT INTO usuarios(usuario,clave,prueba,solo_local,creado) VALUES(?,?,?,?,?)", (u, L.cifrar(k), p, s, L.ahora()))
    assert "clave-ana" not in str([tuple(x) for x in c.execute("SELECT * FROM usuarios")])
P, TUNEL = "/api/lectura", {"cf-connecting-ip": "203.0.113.9", "cf-ray": "x"}
loc = lambda: TestClient(app, base_url="http://localhost:8000")
tun = lambda: TestClient(app, base_url="https://algo.trycloudflare.com", headers=TUNEL)
entra = lambda t, u, k: t.post(P + "/entrar", json={"usuario": u, "clave": k})

n = loc()
for r in ("/estado", "/tanda/rodilla/1", "/imagen/" + L.lista()[0]["codigo"]): assert n.get(P + r).status_code == 401
assert entra(loc(), "admin", "admin").status_code == 200
assert entra(tun(), "admin", "admin").status_code == 401                       # admin no entra por el tunel
a = loc(); entra(a, "admin", "admin"); tk = a.cookies.get("lectura")
assert tun().get(P + "/estado", headers={"cookie": "lectura=" + tk}).status_code == 401   # ni con una sesion abierta aqui
t = tun(); r = entra(t, "Ana", "clave-ana"); g = r.headers["set-cookie"].lower()
assert r.status_code == 200 and all(x in g for x in ("httponly", "secure", "samesite=strict"))
e = t.get(P + "/estado").json(); assert [x["region"] for x in e["regiones"]] == ["rodilla", "cadera"] and all(len(x["tandas"]) == 6 for x in e["regiones"])
q = t.get(P + "/tanda/rodilla/1").json(); K = [x["codigo"] for x in q["radiografias"]]; assert len(K) == 5
assert set(q["radiografias"][0]) == {"codigo", "respuesta"}                    # nada de fuente, etiqueta ni modelo
i = t.get(P + "/imagen/" + K[0]); assert i.status_code == 200 and i.headers["cache-control"] == "private, no-store" and i.content[:4] == b"\x89PNG"
otra = next(x["codigo"] for x in L.lista() if x["region"] == "rodilla" and x["tanda"] == 2)
assert t.get(P + "/tanda/rodilla/2").status_code == 409 and t.get(P + "/imagen/" + otra).status_code == 409
assert t.get(P + "/imagen/..%2Fclave").status_code == 404
Z = {"x": .5, "y": .5, "r": .1}; resp = lambda k, **x: t.post(P + "/respuesta", json={"codigo": k, "hallazgo": True, "confianza": 4, "zonas": [Z], **x}).status_code
assert resp(K[0], zonas=[]) == 422 and resp(K[0], confianza=6) == 422 and resp(K[0], zonas=[{**Z, "x": 1.2}]) == 422 and resp(K[0], zonas=[Z] * 6) == 422
assert resp("R000") == 404 and resp(otra) == 409
assert resp(K[0]) == 200 and t.post(P + "/cerrar", json={"region": "rodilla", "tanda": 1}).status_code == 409   # faltan 4
for k in K[1:]: assert resp(k, hallazgo=False, zonas=[]) == 200
assert resp(K[0], confianza=2) == 200 and t.get(P + "/tanda/rodilla/1").json()["radiografias"][0]["respuesta"]["confianza"] == 2
assert t.post(P + "/cerrar", json={"region": "rodilla", "tanda": 1}).status_code == 200 and len(os.listdir(T + "/respaldos")) == 1
assert resp(K[0]) == 409 and t.get(P + "/tanda/rodilla/2").status_code == 200
assert t.post(P + "/area", json={"region": "rodilla", "fuera": True}).status_code == 409
assert t.post(P + "/area", json={"region": "cadera", "fuera": True}).status_code == 200 and t.get(P + "/tanda/cadera/1").status_code == 409
assert t.post(P + "/area", json={"region": "cadera", "fuera": False}).status_code == 200 and t.get(P + "/tanda/cadera/1").status_code == 200
b = tun(); entra(b, "beto", "clave-beto"); q2 = b.get(P + "/tanda/rodilla/1").json()["radiografias"]
assert {x["codigo"] for x in q2} == set(K) and all(x["respuesta"] is None for x in q2)       # misma lista, sin ver las respuestas de otro
t.post(P + "/salir"); assert t.get(P + "/estado").status_code == 401
L.FALLIDOS.clear(); x = tun(); assert [entra(x, "ana", "mala").status_code for _ in range(11)] == [401] * 10 + [429]
shutil.rmtree(T, ignore_errors=True); print("API de lectura: todas las comprobaciones pasan")
