"""Genera notebooks/oe2_fase3_modelado/capa3MandibulaAmpliada.ipynb: validacion cruzada de la capa 3 de mandibula con la
extension de negativos. Uso: python build_experimento.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Capa 3 de mandibula con negativos ampliados (experimento)

**Objetivo especifico 2 · Fase 3 — Actividad 13, tercera iteracion (formacion del pipeline).**

Repite la validacion cruzada de la capa 3 de mandibula sumando al corpus v3 la extension de negativos de Cluj-Napoca
(`tesis_corpus/v3_ext_mandibula`). Es solo validacion cruzada: no entrena modelos finales y no usa la prueba.

**Definicion de `normal`:** sin periodontitis apical ni reabsorcion osea. La placa puede presentar caries, dientes
impactados, fragmentos radiculares o restauraciones, porque el modelo no evalua esas condiciones.

Mismo protocolo de `capa3Hallazgo`: Actividad 12 (tasa y epocas por arquitectura), 5 pliegues por grupo, semillas 2026 a
2030, pesos por clase y fuente, y aumento de la Actividad 8 para mandibula.

Las normales agregadas pueden ser mas faciles o mas dificiles que las originales. Por eso el resumen separa las normales
originales de las agregadas y compara con la corrida anterior de `pipeline/capa3/mandibula`.

Se puede interrumpir y volver a lanzar: continua donde quedo. Variables de entorno opcionales: `CAPA_MODELOS`,
`CAPA_PRUEBA=1`, `TESIS_TRABAJO`, `TESIS_DRIVE`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket, json
REGION = "mandibula"
TAREA = "capa3_mandibula"
K_PLIEGUES = 5
SEMILLAS_CV = [2026, 2027, 2028, 2029, 2030]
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
EXTENSION = os.path.join(RAIZ, "tesis_corpus", "v3_ext_mandibula")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
SUF = "_prueba" if PRUEBA_RAPIDA else ""
SALIDA = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa3_mandibula_ampliada" + SUF)
ANTERIOR = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa3", REGION, "cv")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v3_pipeline")
PC = socket.gethostname()
V = json.load(open(os.path.join(CORPUS, "version_v3.json"), encoding="utf-8"))
assert not V.get("provisional", True), "El corpus v3 es provisional: no correr (avisar al investigador)"
os.makedirs(os.path.join(SALIDA, "cv"), exist_ok=True)
os.makedirs(CORPUS_LOCAL, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | modelos %s | prueba %s" % (PC, RAIZ, TRABAJO, MODELOS_A_CORRER or "todos", PRUEBA_RAPIDA))
''')

code(r'''
import glob, re, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
from sklearn.metrics import roc_auc_score, matthews_corrcoef
sys.path.insert(0, CODIGO)
import entrenamiento as ent

warnings.filterwarnings("ignore")
ROCM = getattr(torch.version, "hip", None) is not None
torch.backends.cudnn.benchmark = not ROCM          # con ROCm en Windows la busqueda de algoritmos puede colgar la GPU
ent.PESOS_DIR = PESOS_DIR
assert "extension" in ent.preparar_datos.__code__.co_varnames, "entrenamiento.py de Drive desactualizado (falta extension)"
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = [m for m in PROTO["modelos"] if MODELOS_A_CORRER is None or m in MODELOS_A_CORRER]
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio mandibula ampliada | %s | %s | ROCm %s | modelos %s" % (PC, torch.cuda.get_device_name(0), ROCM, MODELOS))
''')

code(r'''
# ---------- Datos: corpus v3 verificado + extension (solo entrenamiento y validacion) ----------
DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "capa3_mandibula_ampliada_512.npz"), [TAREA],
                           ("entrenamiento", "validacion"), extension=EXTENSION)
EXT = pd.read_csv(os.path.join(EXTENSION, "corpus_ext.csv"), dtype=str)
AGREGADAS = set(EXT["dataset"] + "::" + EXT["path"])
for p in ("entrenamiento", "validacion"):
    d = DATOS["DATOS"][(TAREA, p)]
    print("%-14s %4d | normal %4d (agregadas %3d) | lesion %4d" % (p, len(d["idx"]), int((d["y"] == 0).sum()),
          sum(c in AGREGADAS for c in d["claves"]), int(d["y"].sum())))
PLIEGUES = ent.pliegues(DATOS, TAREA, K_PLIEGUES, semilla=42)
for k, d in enumerate(PLIEGUES):
    v = d["DATOS"][(TAREA, "validacion")]
    print("pliegue %d: validacion %d (normales %d)" % (k, len(v["idx"]), int((v["y"] == 0).sum())))
''')

md("## Validacion cruzada")

code(r'''
def cfg_base(arq, nombre, semilla):
    p = PROTO["modelos"][arq]
    return {"nombre": nombre, "arq": arq, "tarea": TAREA, "lr": p["lr"], "semilla": semilla, "aumento": "politica", "pc": PC,
            "epocas": 1 if PRUEBA_RAPIDA else p["epocas"], "por_epoca": 32 if PRUEBA_RAPIDA else None}


for k, d in enumerate(PLIEGUES):
    for arq in MODELOS:
        ent.correr(cfg_base(arq, "cv__mandibula__%s__p%d" % (arq, k), SEMILLAS_CV[k]), d, os.path.join(SALIDA, "cv"), log)
log("Validacion cruzada completa")
''')

md(r"""
## Resumen

Media y desviacion de los 5 pliegues (umbral 0,5), y comparacion con la corrida anterior. La columna `auc_originales`
enfrenta las lesiones solo con las normales originales: es la comparacion mas directa con la corrida anterior. La columna
`auc_agregadas` las enfrenta con las normales agregadas.
""")

code(r'''
def resultados(carpeta):
    filas, preds = [], []
    for f in sorted(glob.glob(os.path.join(carpeta, "res__*.json"))):
        x = json.load(open(f, encoding="utf-8"))
        arq = x["cfg"]["arq"]
        filas.append({"modelo": arq, **{m: x["final"][m] for m in ("exactitud_balanceada", "sensibilidad", "especificidad",
                                                                   "mcc", "f1", "auc_roc", "auc_pr")},
                      "min_entrenamiento": x["tiempos"]["min_entrenamiento"], "brecha": x["historia"][-1]["brecha"]})
        z = np.load(f.replace("res__", "pred__").replace(".json", ".npz"), allow_pickle=True)
        preds.append(pd.DataFrame({"modelo": arq, "clave": z["claves"], "p": z["proba"][:, 1]}))
    return pd.DataFrame(filas), pd.concat(preds, ignore_index=True)


METR = ["exactitud_balanceada", "sensibilidad", "especificidad", "mcc", "f1", "auc_roc", "auc_pr"]
R, P = resultados(os.path.join(SALIDA, "cv"))
print("=== Con negativos ampliados ===")
print(R.groupby("modelo")[METR + ["min_entrenamiento", "brecha"]].agg(["mean", "std"]).round(3).to_string())
R0, _ = resultados(ANTERIOR)
print("\n=== Corrida anterior (solo normales originales) ===")
print(R0.groupby("modelo")[METR].agg(["mean", "std"]).round(3).to_string())

y = {}
for d in PLIEGUES:
    v = d["DATOS"][(TAREA, "validacion")]
    y.update(dict(zip(v["claves"], v["y"])))
P["y"] = P["clave"].map(y)
P["agregada"] = P["clave"].isin(AGREGADAS)
filas = []
for arq, g in P.groupby("modelo", sort=False):
    L, O, A = g[g.y == 1], g[(g.y == 0) & ~g.agregada], g[(g.y == 0) & g.agregada]
    auc = lambda N: roc_auc_score(np.r_[np.ones(len(L)), np.zeros(len(N))], np.r_[L.p, N.p])
    filas.append({"modelo": arq, "auc_originales": auc(O), "auc_agregadas": auc(A), "especificidad_originales": (O.p < 0.5).mean(),
                  "especificidad_agregadas": (A.p < 0.5).mean(), "sensibilidad": (L.p >= 0.5).mean(), "n_originales": len(O),
                  "n_agregadas": len(A), "n_lesion": len(L)})
print("\n=== Por tipo de normal (predicciones fuera de pliegue) ===")
print(pd.DataFrame(filas).round(3).to_string(index=False))

mods = [m for m in PROTO["modelos"] if m in set(R.modelo)]
fig, ax = plt.subplots(1, 4, figsize=(18, 4.5))
for a, col in zip(ax, ("exactitud_balanceada", "sensibilidad", "especificidad", "mcc")):
    a.boxplot([R[R.modelo == m][col] for m in mods], showmeans=True)
    a.set_xticks(range(1, len(mods) + 1)); a.set_xticklabels(mods, rotation=25, ha="right", fontsize=8)
    a.set_title(col.replace("_", " ")); a.grid(axis="y", alpha=0.3)
fig.suptitle("Capa 3 de mandibula con negativos ampliados: validacion cruzada, 5 pliegues")
plt.tight_layout(); plt.show()
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
