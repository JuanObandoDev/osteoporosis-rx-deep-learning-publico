"""API del pipeline de tres capas para la interfaz.

Recibe una radiografia, la pasa por src/pipeline y devuelve el resultado. No guarda la imagen: se procesa en memoria y se
descarta. Es un prototipo sin validar: el desempeno se evalua en el objetivo especifico 3.

Arranque (desde la raiz del repositorio; la interfaz compilada se sirve en la misma direccion):
    npm --prefix app/frontend run build
    .venv_gpu\\Scripts\\python.exe -m uvicorn app.backend.main:app --port 8000
"""
import asyncio
import copy
import hashlib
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
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

# Windows no siempre registra .webp: sin esto la portada se serviría como application/octet-stream
mimetypes.add_type("image/webp", ".webp")

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from app.backend.lectura import EN_LA_NUBE, api as api_lectura, es_local, ip_cliente  # noqa: E402
from pipeline.pipeline import Pipeline  # noqa: E402
from pipeline.mapa_calor import mapa_lime, mapas_cam  # noqa: E402
import entrenamiento as ent  # noqa: E402

EXTENSIONES = (".jpg", ".jpeg", ".png", ".dcm", ".dicom")
TAMANO_MAXIMO = 50 * 1024 * 1024
INTERFAZ = os.path.join(RAIZ, "app", "frontend", "dist")    # interfaz compilada (npm run build)
LIMITE, VENTANA = 20, 60.0          # como maximo 20 analisis por persona por minuto
SOLICITUDES = defaultdict(deque)
LIME_POR_PERSONA = int(os.environ.get("LIME_POR_PERSONA", 2))      # cupos diarios; solo se aplican en linea
LIME_TOTAL = int(os.environ.get("LIME_TOTAL", 5))
USO_LIME = {"dia": None, "total": 0, "personas": defaultdict(int)}
# LIME ya calculado de las radiografias de ejemplo (scripts/33_publicacion/lime_ejemplos.py)
_EJEMPLOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lime_ejemplos.json")
LIME_EJEMPLOS = json.load(open(_EJEMPLOS, encoding="utf-8")) if os.path.exists(_EJEMPLOS) else {}
ESTADO = {"pipeline": None, "pipeline_lime": None, "error": None}
CANDADO = threading.Lock()          # una sola GPU: las solicitudes pasan de a una
CANDADO_LIME = CANDADO              # sin GPU, LIME tarda minutos y usa el suyo para no frenar los analisis


@asynccontextmanager
async def ciclo(_app):
    global CANDADO_LIME
    try:
        p = ESTADO["pipeline"] = ESTADO["pipeline_lime"] = Pipeline()
        if ent.DEVICE.type == "cpu":        # copia propia de los modelos: Grad-CAM les pone ganchos mientras calcula
            q = ESTADO["pipeline_lime"] = copy.copy(p)
            q.config, CANDADO_LIME = copy.deepcopy(p.config), threading.Lock()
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
    """Limite de solicitudes por persona."""
    ip = ip_cliente(peticion)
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


class _Cancelado(Exception):
    pass


def _cupo_lime(ip):
    """En linea, LIME ocupa el procesador varios minutos: cupo diario por persona y en total. Devuelve el mensaje si se agoto."""
    hoy = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 5 * 3600))      # dia de Colombia
    if USO_LIME["dia"] != hoy:
        USO_LIME.update(dia=hoy, total=0, personas=defaultdict(int))
    if USO_LIME["personas"][ip] >= LIME_POR_PERSONA:
        return "Ya usaste los %d mapas de LIME de hoy. Grad-CAM y Grad-CAM++ siguen disponibles." % LIME_POR_PERSONA
    if USO_LIME["total"] >= LIME_TOTAL:
        return "Se agotaron los mapas de LIME de hoy. Grad-CAM y Grad-CAM++ siguen disponibles."
    USO_LIME["total"] += 1
    USO_LIME["personas"][ip] += 1
    return None


def _calcular_lime(datos, nombre, ip, avisar, cancelado):
    """Corre en su propio hilo y avisa el avance; termina siempre con {"calor"} o {"error"}."""
    propio = CANDADO_LIME is not CANDADO        # sin GPU: no se hace fila de varios minutos
    if not CANDADO_LIME.acquire(blocking=not propio):
        return avisar({"error": "Se está calculando el LIME de otra radiografía. Inténtalo de nuevo en unos minutos."})
    try:
        r = ESTADO["pipeline_lime"].analizar(datos, nombre)
        if r.get("estado") != "resultado":
            return avisar({"error": "Esta imagen no tiene un resultado para explicar."})
        listo = LIME_EJEMPLOS.get(hashlib.sha256(datos).hexdigest())
        if listo and listo["clase"][0] == r["region"]:
            return avisar({"calor": listo["calores"]["hallazgo" if r["hallazgo"] else "normal"]})
        lleno = _cupo_lime(ip) if EN_LA_NUBE else None
        if lleno:
            return avisar({"error": lleno})

        def avance(x):
            if cancelado.is_set():
                raise _Cancelado
            avisar({"avance": round(x, 3)})

        avisar({"calor": mapa_lime(ESTADO["pipeline_lime"], datos, nombre, r, avance)})
    except _Cancelado:
        pass
    except Exception:
        avisar({"error": "No se pudo calcular el mapa de LIME. Inténtalo de nuevo."})
    finally:
        CANDADO_LIME.release()


@app.post("/api/lime")
def lime(peticion: Request, archivo: UploadFile = File(...)):
    """LIME tarda de segundos (GPU) a minutos (sin GPU). La interfaz lo pide aparte, con la misma radiografia, porque la API no
    guarda imagenes. Responde una linea JSON por novedad: {"avance"}, y al final {"calor"} o {"error"}. Si la persona se va, se detiene."""
    datos, nombre = _recibir(peticion, archivo)
    ip = ip_cliente(peticion)

    async def novedades():
        bucle, cola, cancelado = asyncio.get_running_loop(), asyncio.Queue(), threading.Event()

        def avisar(x):
            if not cancelado.is_set():
                bucle.call_soon_threadsafe(cola.put_nowait, x)

        threading.Thread(target=_calcular_lime, args=(datos, nombre, ip, avisar, cancelado), daemon=True).start()
        try:
            while True:
                x = await cola.get()
                yield json.dumps(x) + "\n"
                if "avance" not in x:
                    return
        finally:
            cancelado.set()

    return StreamingResponse(novedades(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})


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
