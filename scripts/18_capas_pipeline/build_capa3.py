"""Genera notebooks/oe2_fase3_modelado/capa3Hallazgo.ipynb (pipeline, capa 3: hallazgo por region, corpus v3).
Misma estructura que modeloUnificado (scripts/04_oe2_actividades_10_a_13/build_unif.py). Uso: python build_capa3.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Pipeline, capa 3: hallazgo por region (corpus v3)

**Objetivo especifico 2 · Fase 3 — Actividad 13, tercera iteracion (formacion del pipeline), paso 3.**

La capa 3 recibe las placas validas de rodilla, cadera o mandibula y decide si hay un hallazgo asociado a osteoporosis
(`hallazgo_capa3`: 0 normal, 1 hallazgo). Cada region tiene su propio modelo binario: las seis arquitecturas se entrenan
por separado en cada region y despues se elige la mejor para cada una. Se entrena con las etiquetas reales (no depende
de las capas 1 y 2) y usa la imagen armonizada de la Actividad 8 de cada region (`ruta_armonizada`).

| Region | Hallazgo | Fuentes |
|---|---|---|
| Rodilla | osteopenia u osteoporosis | Zenodo, Mendeley (prueba externa) |
| Cadera | fractura | FracAtlas (adultas), PelviXNet |
| Mandibula | lesion | Cluj-Napoca |

Protocolo de la Actividad 12 (tasa y epocas por arquitectura); cada epoca recorre el entrenamiento de la region con
pesos por clase y fuente, y el aumento es el de la Actividad 8 para la region.

1. **Validacion cruzada** por region (5 pliegues por grupo, estratificados por clase y fuente; semillas 2026 a 2030).
   La prueba no se usa.
2. **Modelo final** por region y arquitectura (semillas 42, 43 y 44): probabilidades de validacion, prueba y prueba
   externa para el OE3 y pesos para el pipeline.

Se puede interrumpir y volver a lanzar: continua donde quedo. Variables de entorno opcionales: `CAPA_PARTES`,
`CAPA_MODELOS`, `CAPA_REGIONES` (por ejemplo `rodilla,cadera`), `CAPA_PRUEBA=1`, `TESIS_TRABAJO`, `TESIS_DRIVE`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket, json
REGIONES = [r for r in os.environ.get("CAPA_REGIONES", "rodilla,cadera,mandibula").split(",") if r]
TAREAS_R = {r: "capa3_" + r for r in REGIONES}
K_PLIEGUES = 5
SEMILLAS_CV = [2026, 2027, 2028, 2029, 2030]
SEMILLAS_FINAL = [42, 43, 44]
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
SALIDA = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa3" + SUF)
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v3_pipeline")
PESOS_LOCAL = os.path.join(TRABAJO, "pipeline_pesos", "capa3" + SUF)
PC = socket.gethostname()
V = json.load(open(os.path.join(CORPUS, "version_v3.json"), encoding="utf-8"))
assert not V.get("provisional", True), "El corpus v3 es provisional: no correr (avisar al investigador)"
for d in [os.path.join(SALIDA, r, p) for r in REGIONES for p in ("cv", "final")] + [CORPUS_LOCAL, PESOS_LOCAL]:
    os.makedirs(d, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | regiones %s | partes %s | modelos %s | prueba %s" % (
    PC, RAIZ, TRABAJO, REGIONES, PARTES, MODELOS_A_CORRER or "todos", PRUEBA_RAPIDA))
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
assert all(t in ent.TAREAS for t in TAREAS_R.values()), "entrenamiento.py de Drive desactualizado (faltan las tareas capa3_*)"
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = [m for m in PROTO["modelos"] if MODELOS_A_CORRER is None or m in MODELOS_A_CORRER]
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio capa 3 | %s | %s | ROCm %s | regiones %s | partes %s | modelos %s" % (
    PC, torch.cuda.get_device_name(0), ROCM, REGIONES, PARTES, MODELOS))
''')

code(r'''
# ---------- Datos (corpus v3 verificado): las regiones en una sola carga
PARTICIONES = ("entrenamiento", "validacion", "prueba", "prueba_externa")
DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "capa3_base_512.npz"), list(TAREAS_R.values()),
                           PARTICIONES)
PLIEGUES = {}
for r, t in TAREAS_R.items():
    for p in PARTICIONES:
        d = DATOS["DATOS"][(t, p)]
        if len(d["idx"]):
            print("%-10s %-15s %4d | normal %4d | hallazgo %4d | %s" % (r, p, len(d["idx"]), int((d["y"] == 0).sum()),
                  int(d["y"].sum()), dict(pd.Series(d["fuente"]).value_counts())))
    PLIEGUES[r] = ent.pliegues(DATOS, t, K_PLIEGUES, semilla=42)
''')

md("## 1. Validacion cruzada (por region)")

code(r'''
def cfg_base(arq, region, nombre, semilla):
    p = PROTO["modelos"][arq]
    return {"nombre": nombre, "arq": arq, "tarea": TAREAS_R[region], "lr": p["lr"], "semilla": semilla,
            "aumento": "politica", "pc": PC, "epocas": 1 if PRUEBA_RAPIDA else p["epocas"],
            "por_epoca": 32 if PRUEBA_RAPIDA else None}


if "cv" in PARTES:
    for r in REGIONES:
        for k, d in enumerate(PLIEGUES[r]):
            for arq in MODELOS:
                ent.correr(cfg_base(arq, r, "cv__%s__%s__p%d" % (r, arq, k), SEMILLAS_CV[k]), d,
                           os.path.join(SALIDA, r, "cv"), log)
        log("Validacion cruzada completa: %s" % r)
''')

md("## 2. Modelo final por region (para el pipeline y la evaluacion del OE3)")

code(r'''
if "final" in PARTES:
    for r in REGIONES:
        for arq in MODELOS:
            for s in SEMILLAS_FINAL:
                ent.correr(cfg_base(arq, r, "final__%s__%s__s%d" % (r, arq, s), s), DATOS, os.path.join(SALIDA, r, "final"),
                           log, guardar_pesos=os.path.join(PESOS_LOCAL, r),
                           particiones_pred=("validacion", "prueba", "prueba_externa"))
        log("Modelos finales completos: %s" % r)
''')

md(r"""
## Resumen (validacion cruzada) para elegir el modelo de cada region

Por region y arquitectura, media y desviacion de los 5 pliegues (umbral 0,5): exactitud balanceada, sensibilidad,
especificidad, MCC, F1, AUC-ROC y AUC-PR. El mejor modelo de cada region lo elige el equipo de investigacion con estas
metricas; la prueba no se usa aqui.
""")

code(r'''
METR = ["exactitud_balanceada", "sensibilidad", "especificidad", "mcc", "f1", "auc_roc", "auc_pr"]
filas = []
for r in REGIONES:
    carpeta = os.path.join(SALIDA, r, "cv")
    for f in sorted(os.listdir(carpeta)):
        if f.startswith("res__") and f.endswith(".json"):
            x = json.load(open(os.path.join(carpeta, f), encoding="utf-8"))
            filas.append({"region": r, "modelo": x["cfg"]["arq"], "pliegue": x["cfg"]["nombre"].rsplit("__p", 1)[1],
                          **{m: x["final"][m] for m in METR},
                          "min_entrenamiento": x.get("tiempos", {}).get("min_entrenamiento")})
R = pd.DataFrame(filas)
if len(R):
    for r, g in R.groupby("region", sort=False):
        print("\n=== %s ===" % r)
        print(g.groupby("modelo")[METR + ["min_entrenamiento"]].agg(["mean", "std"]).round(3).to_string())
    regs = [r for r in REGIONES if r in set(R.region)]
    fig, ax = plt.subplots(len(regs), 4, figsize=(18, 4.2 * len(regs)), squeeze=False)
    for i, r in enumerate(regs):
        g = R[R.region == r]
        mods = [m for m in PROTO["modelos"] if m in set(g.modelo)]
        for a, col in zip(ax[i], ("exactitud_balanceada", "sensibilidad", "especificidad", "mcc")):
            a.boxplot([g[g.modelo == m][col] for m in mods], showmeans=True)
            a.set_xticks(range(1, len(mods) + 1)); a.set_xticklabels(mods, rotation=25, ha="right", fontsize=8)
            a.set_title("%s: %s" % (r, col.replace("_", " "))); a.grid(axis="y", alpha=0.3)
    fig.suptitle("Capa 3 (hallazgo por region): validacion cruzada, 5 pliegues")
    plt.tight_layout(); plt.show()
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
