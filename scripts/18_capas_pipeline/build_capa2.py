"""Genera notebooks/oe2_fase3_modelado/capa2Region.ipynb (pipeline, capa 2: region de las validas, corpus v3).
Misma estructura que modeloUnificado (scripts/04_oe2_actividades_10_a_13/build_unif.py). Uso: python build_capa2.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Pipeline, capa 2: region de la radiografia valida (corpus v3)

**Objetivo especifico 2 · Fase 3 — Actividad 13, tercera iteracion (formacion del pipeline), paso 3.**

La capa 2 recibe las placas que la capa 1 acepta como validas y decide la region: `rodilla`, `cadera`, `mandibula` u
`otra`. Si la region es `otra`, la placa no sigue a la capa 3. Se entrena solo con las validas y su region real (no
depende de la capa 1) y usa la misma entrada que la capa 1 (`ruta_capas12`: G0 + I0, en un cuadrado de 512).

Protocolo de la Actividad 12 (tasa por arquitectura) con `EPOCAS` fijas: la region es una tarea facil. Cada epoca recorre
el entrenamiento completo con pesos por region y fuente; aumento de la Actividad 8 segun la region (otra: la de cadera).

1. **Validacion cruzada** (5 pliegues por grupo, estratificados por region y fuente; semillas 2026 a 2030). La prueba
   no se usa.
2. **Modelo final** por arquitectura (semillas 42, 43 y 44): probabilidades de validacion, prueba y prueba externa para
   el OE3 y pesos para el pipeline.

Se puede interrumpir y volver a lanzar: continua donde quedo. Variables de entorno opcionales: `CAPA_PARTES`,
`CAPA_MODELOS`, `CAPA_PRUEBA=1`, `TESIS_TRABAJO`, `TESIS_DRIVE`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket, json
TAREA = "capa2"
K_PLIEGUES = 5
SEMILLAS_CV = [2026, 2027, 2028, 2029, 2030]
SEMILLAS_FINAL = [42, 43, 44]
EPOCAS = 5                                           # la region es facil: pocas epocas sobre todo el entrenamiento
PARTES = [p for p in os.environ.get("CAPA_PARTES", "cv,final").split(",") if p]
MODELOS_A_CORRER = [m for m in os.environ.get("CAPA_MODELOS", "").split(",") if m] or None
PRUEBA_RAPIDA = os.environ.get("CAPA_PRUEBA") == "1"


def buscar_raiz():
    cands = [os.environ["TESIS_DRIVE"]] if os.environ.get("TESIS_DRIVE") else []
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "codigo", "entrenamiento.py")):
            return c
    raise FileNotFoundError("No se encontro Google Drive con tesis_modelos/codigo/entrenamiento.py (o define TESIS_DRIVE)")


RAIZ = buscar_raiz()
TRABAJO = os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v3")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
SUF = "_prueba" if PRUEBA_RAPIDA else ""
SALIDA = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa2" + SUF)
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v3_pipeline")
PESOS_LOCAL = os.path.join(TRABAJO, "pipeline_pesos", "capa2" + SUF)
PC = socket.gethostname()
V = json.load(open(os.path.join(CORPUS, "version_v3.json"), encoding="utf-8"))
assert not V.get("provisional", True), "El corpus v3 es provisional: no correr (avisar al investigador)"
for d in (os.path.join(SALIDA, "cv"), os.path.join(SALIDA, "final"), CORPUS_LOCAL, PESOS_LOCAL):
    os.makedirs(d, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | partes %s | modelos %s | prueba %s" % (PC, RAIZ, TRABAJO, PARTES,
                                                                            MODELOS_A_CORRER or "todos", PRUEBA_RAPIDA))
''')

code(r'''
import time, warnings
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
assert "capa2" in ent.TAREAS, "entrenamiento.py de Drive desactualizado (falta la tarea capa2)"
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = [m for m in PROTO["modelos"] if MODELOS_A_CORRER is None or m in MODELOS_A_CORRER]
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio capa 2 | %s | %s | ROCm %s | partes %s | modelos %s" % (PC, torch.cuda.get_device_name(0), ROCM, PARTES, MODELOS))
''')

code(r'''
# ---------- Datos (corpus v3 verificado) ----------
PARTICIONES = ("entrenamiento", "validacion", "prueba", "prueba_externa")
DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "capa2_base_512.npz"), [TAREA], PARTICIONES)
CLASES = ent.TAREAS[TAREA]["clases"]
for p in PARTICIONES:
    d = DATOS["DATOS"][(TAREA, p)]
    print("%-15s %5d | %s" % (p, len(d["idx"]), pd.crosstab(d["region"], np.array(CLASES)[d["y"]]).to_dict()))
PLIEGUES = ent.pliegues(DATOS, TAREA, K_PLIEGUES, semilla=42)
for k, d in enumerate(PLIEGUES):
    t = d["DATOS"][(TAREA, "entrenamiento")]
    print("pliegue %d: entrenamiento %d, validacion %d" % (k, len(t["idx"]), len(d["DATOS"][(TAREA, "validacion")]["idx"])))
''')

md("## 1. Validacion cruzada")

code(r'''
def cfg_base(arq, nombre, semilla, d):
    p = PROTO["modelos"][arq]
    c = {"nombre": nombre, "arq": arq, "tarea": TAREA, "lr": p["lr"], "semilla": semilla, "aumento": "politica", "pc": PC,
         "epocas": 1 if PRUEBA_RAPIDA else EPOCAS, "por_epoca": 32 if PRUEBA_RAPIDA else None}
    return c


if "cv" in PARTES:
    for k, d in enumerate(PLIEGUES):
        for arq in MODELOS:
            ent.correr(cfg_base(arq, "cv__%s__p%d" % (arq, k), SEMILLAS_CV[k], d), d, os.path.join(SALIDA, "cv"), log)
    log("Validacion cruzada completa")
''')

md("## 2. Modelo final (para el pipeline y la evaluacion del OE3)")

code(r'''
if "final" in PARTES:
    for arq in MODELOS:
        for s in SEMILLAS_FINAL:
            ent.correr(cfg_base(arq, "final__%s__s%d" % (arq, s), s, DATOS), DATOS, os.path.join(SALIDA, "final"), log,
                       guardar_pesos=PESOS_LOCAL, particiones_pred=("validacion", "prueba", "prueba_externa"))
    log("Modelos finales completos")
''')

md(r"""
## Resumen rapido (validacion cruzada)

Exactitud balanceada, AUC (macro) y matriz de confusion acumulada de los 5 pliegues por arquitectura. El analisis
completo se hace despues, sin GPU.
""")

code(r'''
from sklearn.metrics import confusion_matrix
filas, conf = [], {}
for f in sorted(os.listdir(os.path.join(SALIDA, "cv"))):
    if f.startswith("res__") and f.endswith(".json"):
        r = json.load(open(os.path.join(SALIDA, "cv", f), encoding="utf-8"))
        arq, k = r["cfg"]["arq"], int(r["cfg"]["nombre"].rsplit("__p", 1)[1])
        filas.append({"modelo": arq, "pliegue": k, "exactitud_balanceada": r["final"]["exactitud"], "auc": r["final"]["auc"],
                      "min_entrenamiento": r.get("tiempos", {}).get("min_entrenamiento"),
                      "ms_por_imagen": r.get("tiempos", {}).get("ms_por_imagen_prediccion")})
        pr = np.load(os.path.join(SALIDA, "cv", "pred__%s.npz" % r["cfg"]["nombre"]), allow_pickle=True)["proba"]
        y = PLIEGUES[k]["DATOS"][(TAREA, "validacion")]["y"]
        conf[arq] = conf.get(arq, 0) + confusion_matrix(y, pr.argmax(1), labels=range(len(CLASES)))
R = pd.DataFrame(filas)
if len(R):
    print(R.groupby("modelo")[["exactitud_balanceada", "auc", "min_entrenamiento", "ms_por_imagen"]].agg(["mean", "std"]).round(3).to_string())
    for arq, m in conf.items():
        print("\n" + arq); print(pd.DataFrame(m, index=CLASES, columns=CLASES).to_string())
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
