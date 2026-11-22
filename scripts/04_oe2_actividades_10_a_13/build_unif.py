"""Genera modeloUnificado.ipynb (OE2 - Fase 3: modelo unificado rodilla-cadera-mandibula, corpus v2)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Modelo unificado: rodilla, cadera y mandibula juntas (corpus v2)

**Objetivo especifico 2 · Fase 3 — Actividad 13, segunda iteracion.**

Cada una de las seis arquitecturas seleccionadas se entrena como **una sola red** con las imagenes armonizadas de
las tres regiones y cinco clases (columna `clase_unificada` del corpus v2):

| Region | Clases | Datasets |
|---|---|---|
| Rodilla | normal, osteopenia, osteoporosis | Zenodo (Mendeley: prueba externa) |
| Cadera | normal, fractura | FracAtlas y PelviXNet |
| Mandibula | normal, lesion | Cluj-Napoca (otras clinicas: prueba externa) |

Protocolo de la Actividad 12 (tasa y epocas por arquitectura); aumento segun la region de cada imagen; muestreo
balanceado por clase y, dentro de cada clase, por fuente. En cada epoca se registran la perdida de
entrenamiento, la de validacion y la brecha entre ambas, y los tiempos de entrenamiento y de prediccion.

1. **Validacion cruzada** (5 pliegues sobre entrenamiento + validacion, por grupo de particion, estratificados por
   clase y fuente; semillas 2026 a 2030). La prueba no se usa.
2. **Modelo final** por arquitectura (semillas 42, 43 y 44), entrenado con el entrenamiento y monitoreado con la
   validacion; se guardan las probabilidades de validacion, prueba y prueba externa para la Actividad 14 (las
   metricas de prueba no se miran aqui).

Se puede interrumpir y volver a lanzar: continua donde quedo. Variables de entorno opcionales: `UNI_PARTES`
(`cv`, `final` o ambas), `UNI_MODELOS`, `TESIS_TRABAJO`, `TESIS_DRIVE`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
TAREA = "unificado"
K_PLIEGUES = 5
SEMILLAS_CV = [2026, 2027, 2028, 2029, 2030]
SEMILLAS_FINAL = [42, 43, 44]
PARTES = [p for p in os.environ.get("UNI_PARTES", "cv,final").split(",") if p]
MODELOS_A_CORRER = [m for m in os.environ.get("UNI_MODELOS", "").split(",") if m] or None
PRUEBA_RAPIDA = os.environ.get("UNI_PRUEBA") == "1"       # 1 epoca y pocas imagenes por epoca (verificar la tuberia)


def buscar_raiz():
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    if os.environ.get("TESIS_DRIVE"):
        cands.insert(0, os.environ["TESIS_DRIVE"])
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "codigo", "entrenamiento.py")):
            return c
    raise FileNotFoundError("No se encontro Google Drive con tesis_modelos/codigo/entrenamiento.py (o define TESIS_DRIVE)")


RAIZ = buscar_raiz()
TRABAJO = "/content" if IN_COLAB else os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v2")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "unificado" + ("_prueba" if PRUEBA_RAPIDA else ""))
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v2")
PESOS_LOCAL = os.path.join(TRABAJO, "unificado_pesos" + ("_prueba" if PRUEBA_RAPIDA else ""))
PC = socket.gethostname()
for d in (os.path.join(SALIDA, "cv"), os.path.join(SALIDA, "final"), CORPUS_LOCAL, PESOS_LOCAL):
    os.makedirs(d, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | partes %s | modelos %s" % (PC, RAIZ, TRABAJO, PARTES, MODELOS_A_CORRER or "todos"))
''')

code(r'''
import json, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
sys.path.insert(0, CODIGO)
import entrenamiento as ent

warnings.filterwarnings("ignore")
ROCM = getattr(torch.version, "hip", None) is not None
torch.backends.cudnn.benchmark = not ROCM          # con ROCm en Windows la busqueda de algoritmos puede colgar la GPU
ent.PESOS_DIR = PESOS_DIR
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = [m for m in PROTO["modelos"] if MODELOS_A_CORRER is None or m in MODELOS_A_CORRER]
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio modelo unificado | %s | %s | ROCm %s | partes %s | modelos %s" % (PC, torch.cuda.get_device_name(0), ROCM, PARTES, MODELOS))
''')

code(r'''
# ---------- Datos (corpus v2 verificado) ----------
PARTICIONES = ("entrenamiento", "validacion", "prueba", "prueba_externa")
DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "unificado_base_512.npz"), [TAREA], PARTICIONES)
CLASES = ent.TAREAS[TAREA]["clases"]
for p in PARTICIONES:
    d = DATOS["DATOS"][(TAREA, p)]
    print("%-15s %5d | %s" % (p, len(d["idx"]), pd.crosstab(d["region"], np.array(CLASES)[d["y"]]).to_dict()))
PLIEGUES = ent.pliegues(DATOS, TAREA, K_PLIEGUES, semilla=42)
for k, d in enumerate(PLIEGUES):
    print("pliegue %d: entrenamiento %d, validacion %d" % (k, len(d["DATOS"][(TAREA, "entrenamiento")]["idx"]),
                                                           len(d["DATOS"][(TAREA, "validacion")]["idx"])))
''')

md(r"""
## 1. Validacion cruzada
""")

code(r'''
def cfg_base(arq, nombre, semilla):
    p = PROTO["modelos"][arq]
    c = {"nombre": nombre, "arq": arq, "tarea": TAREA, "lr": p["lr"], "semilla": semilla, "aumento": "politica", "pc": PC,
         "epocas": 1 if PRUEBA_RAPIDA else p["epocas"]}
    if PRUEBA_RAPIDA:
        c["por_epoca"] = 32
    return c


if "cv" in PARTES:
    for k, d in enumerate(PLIEGUES):
        for arq in MODELOS:
            ent.correr(cfg_base(arq, "cv__%s__p%d" % (arq, k), SEMILLAS_CV[k]), d, os.path.join(SALIDA, "cv"), log)
    log("Validacion cruzada completa")
''')

md(r"""
## 2. Modelo final (para la Actividad 14)
""")

code(r'''
if "final" in PARTES:
    for arq in MODELOS:
        for s in SEMILLAS_FINAL:
            ent.correr(cfg_base(arq, "final__%s__s%d" % (arq, s), s), DATOS, os.path.join(SALIDA, "final"), log,
                       guardar_pesos=PESOS_LOCAL, particiones_pred=("validacion", "prueba", "prueba_externa"))
    log("Modelos finales completos")
''')

md(r"""
## Resumen rapido (validacion cruzada)

El analisis completo (matrices de confusion, desglose por region, curvas de perdida y brecha, tiempos y
diagramas de cajas) se hace en `resultadosUnificado`, sin GPU.
""")

code(r'''
filas = []
for f in sorted(os.listdir(os.path.join(SALIDA, "cv"))):
    if f.startswith("res__") and f.endswith(".json"):
        r = json.load(open(os.path.join(SALIDA, "cv", f), encoding="utf-8"))
        filas.append({"modelo": r["cfg"]["arq"], "pliegue": r["cfg"]["nombre"].rsplit("__p", 1)[1],
                      "exactitud_balanceada": r["final"]["exactitud"], "auc": r["final"]["auc"],
                      "min_entrenamiento": r.get("tiempos", {}).get("min_entrenamiento"),
                      "ms_por_imagen": r.get("tiempos", {}).get("ms_por_imagen_prediccion")})
R = pd.DataFrame(filas)
if len(R):
    print(R.groupby("modelo")[["exactitud_balanceada", "auc", "min_entrenamiento", "ms_por_imagen"]].agg(["mean", "std"]).round(3).to_string())
    fig, ax = plt.subplots(figsize=(9, 4.5))
    mods = [m for m in PROTO["modelos"] if m in set(R.modelo)]
    ax.boxplot([R[R.modelo == m]["exactitud_balanceada"] for m in mods], showmeans=True)
    ax.set_xticks(range(1, len(mods) + 1))
    ax.set_xticklabels(mods)
    ax.set_ylabel("Exactitud balanceada (5 pliegues)")
    ax.set_title("Modelo unificado: validacion cruzada")
    ax.grid(axis="y", alpha=0.3)
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.show()
''')


def build(path):
    cells = []
    for t, s in CELLS:
        cid = uuid.uuid4().hex[:12]
        c = {"cell_type": t, "id": cid, "metadata": {"id": cid}, "source": s.splitlines(keepends=True)}
        if t == "code":
            c["execution_count"] = None
            c["outputs"] = []
        cells.append(c)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}, "colab": {"provenance": []},
                                       "accelerator": "GPU"},
          "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
