"""API del pipeline de tres capas para la interfaz.

Recibe una radiografia, la pasa por src/pipeline y devuelve el resultado. No guarda la imagen: se procesa en memoria y se
descarta. Es un prototipo sin validar: el desempeno se evalua en el objetivo especifico 3.

Arranque (desde la raiz del repositorio; la interfaz compilada se sirve en la misma direccion):
    npm --prefix app/frontend run build
    .venv_gpu\\Scripts\\python.exe -m uvicorn app.backend.main:app --port 8000
"""
import mimetypes
import os
import sys
import threading
import time
from contextlib import asynccontextmanager

from collections import defaultdict, deque

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

# Windows no siempre registra .webp: sin esto la portada se serviría como application/octet-stream
mimetypes.add_type("image/webp", ".webp")

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline  # noqa: E402
from pipeline.mapa_calor import gradcam  # noqa: E402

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


@app.post("/api/analizar")
def analizar(peticion: Request, archivo: UploadFile = File(...)):
    _limitar(peticion)
    if ESTADO["pipeline"] is None:
        raise HTTPException(503, "El servicio de análisis no está disponible en este momento.")
    nombre = (archivo.filename or "").lower()
    if not nombre.endswith(EXTENSIONES):
        raise HTTPException(400, "Ese formato no se puede leer. Sube un archivo JPG, JPEG, PNG o DICOM.")
    datos = archivo.file.read(TAMANO_MAXIMO + 1)
    if len(datos) > TAMANO_MAXIMO:
        raise HTTPException(413, "El archivo pesa más de 50 MB. Sube uno más liviano.")
    t0 = time.time()
    try:
        with CANDADO:
            r = ESTADO["pipeline"].analizar(datos, nombre)
            r["ms"] = round(1000 * (time.time() - t0))     # tiempo del pipeline, sin el mapa de calor
            try:
                # Mapa preliminar (no cambia el resultado); si falla, el resultado se entrega igual
                if r.get("region") != "mandibula":
                    r["mapa"] = gradcam(ESTADO["pipeline"], datos, nombre, r)
            except Exception:
                r["mapa"] = None
    except Exception:
        raise HTTPException(422, "No pudimos leer la imagen. Revisa que el archivo no esté dañado.")
    finally:
        del datos
    return r


@app.get("/{ruta:path}", include_in_schema=False)
def interfaz(ruta: str):
    """Entrega la interfaz compilada; las rutas de la aplicacion (p. ej. /especialistas) devuelven index.html."""
    if ruta.startswith("api/"):
        raise HTTPException(404, "Ruta no encontrada.")
    archivo = os.path.realpath(os.path.join(INTERFAZ, ruta))
    if ruta and archivo.startswith(os.path.realpath(INTERFAZ) + os.sep) and os.path.isfile(archivo):
        return FileResponse(archivo)
    indice = os.path.join(INTERFAZ, "index.html")
    if not os.path.exists(indice):
        raise HTTPException(404, "La interfaz no está compilada. Ejecuta npm run build en app/frontend.")
    return FileResponse(indice)
