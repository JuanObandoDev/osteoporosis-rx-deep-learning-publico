"""Tiempo del analisis (capas 0 a 3 con Grad-CAM y Grad-CAM++) y de LIME sin GPU, limitado a N hilos del procesador (1 vCPU = 1 hilo).

Uso: medir_tiempos.py HILOS [completo REGION]   LIME se estima con 40 muestras; "completo" corre las 1 000 muestras de una region.
"""
import os, sys, time
N = int(sys.argv[1]); os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import psutil
psutil.Process().cpu_affinity(list(range(N)))
import numpy as np, torch
torch.set_num_threads(N)
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.environ.get("PAQUETE_DIR", "C:/tesis_datos/paquete_nube"), "src"))
from pipeline.pipeline import Pipeline
from pipeline import mapa_calor as mc
import entrenamiento as ent
P = Pipeline(); E = os.path.join(RAIZ, "app", "frontend", "public", "ejemplos"); R = ("rodilla", "cadera", "mandibula")
datos = {r: open(os.path.join(E, r + "_hallazgo.png"), "rb").read() for r in R}
if len(sys.argv) > 2:
    r = sys.argv[3]; t = time.time(); x = P.analizar(datos[r], "x.png"); mc.mapa_lime(P, datos[r], "x.png", x)
    print(N, "hilos | LIME completo", r, round(time.time() - t), "s"); sys.exit()
for r in R:
    ts = []
    for k in range(4):
        t = time.time(); x = P.analizar(datos[r], "x.png"); mc.mapas_cam(P, datos[r], "x.png", x); ts.append(time.time() - t)
    assert x["region"] == r
    mc.MUESTRAS = 40; cuadro, caja = mc.entrada_capa3(datos[r], "x.png", r); ls = []
    for k in range(2):
        t = time.time(); mc.pesos_lime(P.config[r]["modelo"], P.config[r]["arq"], cuadro, caja); ls.append(time.time() - t)
    print(N, "hilos |", r, "| analisis", round(float(np.median(ts[1:])), 1), "s | LIME estimado", round(min(ls) * 1000 / 40), "s", flush=True)
