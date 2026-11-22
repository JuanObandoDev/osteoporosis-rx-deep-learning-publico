"""Genera notebooks/oe2_fase3_modelado/capa3Ajuste.ipynb: validacion cruzada de ajustes de la capa 3 en cadera y mandibula.
Uso: python build_ajuste.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Ajuste de la capa 3 en cadera y mandibula (experimento)

**Objetivo especifico 2 · Fase 3 — Actividad 13, tercera iteracion (formacion del pipeline).**

La comparacion con los especialistas muestra que las capas 1 y 2 casi no restan desempeno y que el limite esta en la capa 3
de cadera y mandibula. Este experimento prueba una lista cerrada de ajustes frente a la corrida de `pipeline/capa3`.

| Variante | Region | Lado | Suavizado de etiquetas | Mixup (alfa) | Weight decay |
|---|---|---|---|---|---|
| `reg` | cadera y mandibula | 512 | 0,1 | 0,2 | 0,01 |
| `res` | cadera | 768 | 0 | 0 | 0,0001 |
| `res_reg` | cadera | 768 | 0,1 | 0,2 | 0,01 |

La resolucion solo se prueba en cadera: PelviXNet esta armonizada a 1024 px, mientras Cluj esta a 615 px y subirla exigiria
una nueva armonizacion. Se usan las seis arquitecturas del estudio, con la tasa y las epocas de la Actividad 12,
los mismos pliegues y las mismas semillas de la corrida de referencia, para comparar de forma pareada.

Es solo validacion cruzada: no entrena modelos finales y no usa la prueba. Se reportan todas las variantes, sirvan o no.

Se puede interrumpir y volver a lanzar: continua donde quedo. Variables de entorno opcionales: `CAPA_MODELOS`,
`CAPA_VARIANTES` (por ejemplo `cadera__reg`), `CAPA_PRUEBA=1`, `TESIS_TRABAJO`, `TESIS_DRIVE`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket, json
K_PLIEGUES = 5
SEMILLAS_CV = [2026, 2027, 2028, 2029, 2030]
ARQUITECTURAS = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
REG = {"suavizado": 0.1, "mixup": 0.2, "wd": 0.01}
VARIANTES = {"cadera__reg": ("cadera", 512, REG), "cadera__res": ("cadera", 768, {}), "cadera__res_reg": ("cadera", 768, REG),
             "mandibula__reg": ("mandibula", 512, REG)}
MODELOS_A_CORRER = [m for m in os.environ.get("CAPA_MODELOS", "").split(",") if m] or ARQUITECTURAS
VARIANTES_A_CORRER = [v for v in os.environ.get("CAPA_VARIANTES", "").split(",") if v] or list(VARIANTES)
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
SALIDA = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa3_ajuste" + SUF)
ANTERIOR = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa3")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v3_pipeline")
PC = socket.gethostname()
V = json.load(open(os.path.join(CORPUS, "version_v3.json"), encoding="utf-8"))
assert not V.get("provisional", True), "El corpus v3 es provisional: no correr (avisar al investigador)"
os.makedirs(SALIDA, exist_ok=True)
os.makedirs(CORPUS_LOCAL, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | modelos %s | variantes %s | prueba %s" % (PC, RAIZ, TRABAJO, MODELOS_A_CORRER, VARIANTES_A_CORRER, PRUEBA_RAPIDA))
''')

code(r'''
import glob, time, warnings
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
assert "lado" in ent.preparar_datos.__code__.co_varnames, "entrenamiento.py de Drive desactualizado (falta lado)"
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio ajuste capa 3 | %s | %s | ROCm %s | modelos %s" % (PC, torch.cuda.get_device_name(0), ROCM, MODELOS_A_CORRER))
''')

md("## Validacion cruzada")

code(r'''
def pliegues_de(region, lado):
    """Datos y pliegues de una region; comprueba que los pliegues sean los de la corrida de referencia."""
    tarea = "capa3_" + region
    d = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "capa3_ajuste_%s_%d.npz" % (region, lado)), [tarea],
                           ("entrenamiento", "validacion"), lado=lado)
    P = ent.pliegues(d, tarea, K_PLIEGUES, semilla=42)
    for k, pl in enumerate(P):
        ref = np.load(os.path.join(ANTERIOR, region, "cv", "pred__cv__%s__%s__p%d.npz" % (region, ARQUITECTURAS[0], k)), allow_pickle=True)
        assert list(ref["claves"]) == list(pl["DATOS"][(tarea, "validacion")]["claves"]), "pliegues distintos a la referencia"
    return P


for var in VARIANTES_A_CORRER:
    region, lado, ajustes = VARIANTES[var]
    PLIEGUES = pliegues_de(region, lado)
    os.makedirs(os.path.join(SALIDA, var, "cv"), exist_ok=True)
    for k, d in enumerate(PLIEGUES):
        for arq in MODELOS_A_CORRER:
            p = PROTO["modelos"][arq]
            cfg = {"nombre": "cv__%s__%s__p%d" % (var, arq, k), "arq": arq, "tarea": "capa3_" + region, "lr": p["lr"],
                   "semilla": SEMILLAS_CV[k], "aumento": "politica", "pc": PC, "lado": lado, "batch_pred": 16 if lado > 512 else 32,
                   "epocas": 1 if PRUEBA_RAPIDA else p["epocas"], "por_epoca": 32 if PRUEBA_RAPIDA else None, **ajustes}
            ent.correr(cfg, d, os.path.join(SALIDA, var, "cv"), log)
    del PLIEGUES
    torch.cuda.empty_cache()
log("Validacion cruzada completa")
''')

md(r"""
## Resumen

Todas las tablas usan predicciones fuera de pliegue. `umbral 0,5` es la decision con el umbral fijo. `Youden` elige el umbral
con cuatro pliegues y lo mide en el quinto. La fila `referencia` es la corrida de `pipeline/capa3`. En cadera, PelviXNet se
muestra aparte porque es la fuente mas parecida a los estudios de especialistas. La perdida de entrenamiento no se compara
entre variantes: el suavizado y mixup la cambian. Por eso se muestra la perdida de validacion.
""")

code(r'''
CORP = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), dtype=str)
CORP = CORP[CORP["hallazgo_capa3"].notna()].copy()
CORP["clave"] = CORP["dataset"] + "::" + CORP["path"]
CORP = CORP.drop_duplicates("clave").set_index("clave")


def cargar(carpeta, modelos):
    filas, val = [], {}
    for f in sorted(glob.glob(os.path.join(carpeta, "res__*.json"))):
        x = json.load(open(f, encoding="utf-8"))
        if x["cfg"]["arq"] not in modelos:
            continue
        z = np.load(os.path.join(os.path.dirname(f), "pred__" + os.path.basename(f)[5:-5] + ".npz"), allow_pickle=True)
        filas.append(pd.DataFrame({"modelo": x["cfg"]["arq"], "pliegue": x["cfg"]["nombre"][-1], "clave": z["claves"], "p": z["proba"][:, 1]}))
        val.setdefault(x["cfg"]["arq"], []).append(x["historia"][-1]["val_perdida"])
    if not filas:
        return None, {}
    P = pd.concat(filas, ignore_index=True)
    P["y"] = P["clave"].map(CORP["hallazgo_capa3"]).astype(float).astype(int)
    P["fuente"] = P["clave"].map(CORP["dataset"])
    return P, {m: float(np.mean(v)) for m, v in val.items()}


def youden(y, p):
    u = np.unique(p)
    if len(u) > 2000:
        u = np.quantile(p, np.linspace(0, 1, 2001))
    j = [(p[y == 1] >= t).mean() + (p[y == 0] < t).mean() for t in u]
    return float(u[int(np.argmax(j))])


def medir(E, val=None):
    y, p = E["y"].values, E["p"].values
    c5 = (p >= 0.5).astype(int)
    cx, umb = np.zeros(len(E), int), []
    for k in sorted(E["pliegue"].unique()):
        te = (E["pliegue"] == k).values
        t = youden(y[~te], p[~te])
        umb.append(t)
        cx[te] = p[te] >= t
    s = lambda c: c[y == 1].mean()
    e = lambda c: (1 - c[y == 0]).mean()
    return {"n": len(y), "normales": int((y == 0).sum()), "auc": roc_auc_score(y, p), "sens_05": s(c5), "esp_05": e(c5), "bal_05": (s(c5) + e(c5)) / 2,
            "mcc_05": matthews_corrcoef(y, c5), "sens_youden": s(cx), "esp_youden": e(cx), "bal_youden": (s(cx) + e(cx)) / 2,
            "mcc_youden": matthews_corrcoef(y, cx), "umbral_min": min(umb), "umbral_max": max(umb), "val_perdida": val}


TABLA = []
for region in ("cadera", "mandibula"):
    fuentes = [("todas", None)] + ([("pelvixnet", "pelvixnet_cadera"), ("fracatlas", "fracatlas_cadera")] if region == "cadera" else [])
    carpetas = [("referencia", os.path.join(ANTERIOR, region, "cv"))] + [(v.split("__")[1], os.path.join(SALIDA, v, "cv")) for v in VARIANTES if VARIANTES[v][0] == region]
    for nombre, carpeta in carpetas:
        P, val = cargar(carpeta, MODELOS_A_CORRER)
        if P is None:
            continue
        ENS = P.groupby("clave", as_index=False).agg(y=("y", "first"), p=("p", "mean"), pliegue=("pliegue", "first"), fuente=("fuente", "first"))
        grupos = [(m, g, val.get(m)) for m, g in P.groupby("modelo", sort=False)] + [("ensamble", ENS, None)]
        for m, g, vp in grupos:
            for fnom, fcol in fuentes:
                sub = g if fcol is None else g[g["fuente"] == fcol]
                if sub["y"].nunique() == 2 and sub["pliegue"].nunique() > 1:
                    TABLA.append({"region": region, "fuente": fnom, "variante": nombre, "modelo": m, **medir(sub, vp)})
TABLA = pd.DataFrame(TABLA)
TABLA.to_csv(os.path.join(SALIDA, "resumen_ajuste.csv"), index=False)
pd.set_option("display.width", 240); pd.set_option("display.max_rows", 200); pd.set_option("display.max_columns", 30)
for (r, f), g in TABLA.groupby(["region", "fuente"], sort=False):
    print("\n=== %s | %s ===" % (r, f))
    print(g.drop(columns=["region", "fuente"]).round(3).to_string(index=False))
''')

md(r"""
### Frente a los especialistas (lectura preliminar)

Valor de referencia menos el margen de 0,05 de la hipotesis, con cadera frente a C18 y mandibula frente a C21 y C22. Mide el
punto estimado de validacion cruzada; no sustituye la prueba de la hipotesis ni usa el conjunto de prueba.
""")

code(r'''
REFS = [("cadera", "pelvixnet", "C18 expertos", 0.993, 0.877), ("cadera", "pelvixnet", "C18 primer contacto", 0.956, 0.822),
        ("mandibula", "todas", "C21 perdida osea", 0.92, 0.63), ("mandibula", "todas", "C22 lesion periapical", 0.51, None)]
filas = []
for region, fuente, nombre, s0, e0 in REFS:
    for _, t in TABLA[(TABLA.region == region) & (TABLA.fuente == fuente)].iterrows():
        for um in ("05", "youden"):
            filas.append({"referencia": nombre, "variante": t.variante, "modelo": t.modelo, "umbral": um, "sens": t["sens_" + um],
                          "cumple_sens": t["sens_" + um] >= s0 - 0.05, "esp": t["esp_" + um], "cumple_esp": None if e0 is None else t["esp_" + um] >= e0 - 0.05})
print(pd.DataFrame(filas).round(3).to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(14, 4.5))
for a, (r, f) in zip(ax, (("cadera", "pelvixnet"), ("mandibula", "todas"))):
    g = TABLA[(TABLA.region == r) & (TABLA.fuente == f) & (TABLA.modelo != "ensamble")]
    for m, gm in g.groupby("modelo", sort=False):
        a.plot(gm["variante"], gm["auc"], marker="o", label=m)
    a.set_title("%s (%s): AUC-ROC por variante" % (r, f)); a.grid(axis="y", alpha=0.3); a.legend(fontsize=8)
plt.tight_layout(); plt.show()
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
