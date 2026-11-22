"""Genera aumentoDatos.ipynb (OE2 - Fase 2 - Actividad 8). Reutiliza la celda de modelos de evaluacionArmonizacion.ipynb."""
import json, sys, uuid

ORIGEN = json.load(open("evaluacionArmonizacion.ipynb", encoding="utf-8"))


def celda_origen(inicio):
    hits = ["".join(c["source"]) for c in ORIGEN["cells"] if "".join(c["source"]).startswith(inicio)]
    assert len(hits) == 1, inicio
    return hits[0]


MODELOS_CELDA = celda_origen("# ---------- Modelos")
CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


AUMENTO_PY = r'''"""Aumento de datos controlado del corpus de la tesis (OE2, Actividad 8).

La misma politica para todas las clases y fuentes de una region; solo para entrenamiento y al vuelo.
Uso en la Fase 3:
    from aumento import aumentar, cargar_politica
    pol = cargar_politica("politica_aumento.json", "rodilla")
    img_aumentada = aumentar(img_uint8, pol, rng)       # rng = numpy.random.default_rng(...)
"""
import json
import math
import numpy as np
from PIL import Image


def cargar_politica(ruta_json, region):
    with open(ruta_json, encoding="utf-8") as f:
        return json.load(f)["regiones"][region]["parametros"]


def aumentar(img, pol, rng):
    """img: uint8 2D (imagen armonizada del corpus). pol: dict con giro (grados), escala, desplazamiento
    (fracciones), espejo (probabilidad), brillo, contraste (fracciones) y gamma ([min, max]). Devuelve uint8."""
    if pol is None:
        return img
    im = Image.fromarray(img)
    if rng.random() < pol["espejo"]:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    w, h = im.size
    ang = math.radians(rng.uniform(-pol["giro"], pol["giro"]))
    esc = rng.uniform(1 - pol["escala"], 1 + pol["escala"])
    tx = rng.uniform(-pol["desplazamiento"], pol["desplazamiento"]) * w
    ty = rng.uniform(-pol["desplazamiento"], pol["desplazamiento"]) * h
    # transformacion inversa (de la imagen de salida a la de entrada) alrededor del centro
    cx, cy = w / 2, h / 2
    c, s = math.cos(ang) / esc, math.sin(ang) / esc
    a, b = c, s
    d, e = -s, c
    xo = cx - a * (cx + tx) - b * (cy + ty)
    yo = cy - d * (cx + tx) - e * (cy + ty)
    im = im.transform((w, h), Image.AFFINE, (a, b, xo, d, e, yo), resample=Image.BILINEAR, fillcolor=0)
    x = np.asarray(im, dtype=np.float32) / 255.0
    x = x + rng.uniform(-pol["brillo"], pol["brillo"])
    m = float(x.mean())
    x = (x - m) * rng.uniform(1 - pol["contraste"], 1 + pol["contraste"]) + m
    x = np.clip(x, 0, 1) ** rng.uniform(pol["gamma"][0], pol["gamma"][1])
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)
'''

md(r"""
# Aumento de datos controlado

**Objetivo especifico 2 · Fase 2 (Preparacion de los datos) · Actividad 8 — Aumento de datos
controlado.**

Define y evalua el aumento de datos que la Fase 3 aplicara **solo a las imagenes de entrenamiento y al
vuelo** (no se guardan copias). "Controlado" significa:

1. **La misma politica para todas las clases y fuentes de una region**, para que ninguna transformacion
   quede asociada a la etiqueta o al dataset (en Zenodo la aumentacion era distinta por clase y delataba
   la etiqueta).
2. **Variaciones anatomicamente plausibles**: giros pequenos, escala y desplazamiento leves, espejo
   izquierda-derecha, brillo, contraste y gamma suaves; sin espejo vertical ni deformaciones elasticas.
3. **Sobre la imagen ya armonizada**, con intensidades suaves para no deshacer la Actividad 6.

| Transformacion | Suave | Moderada |
|---|---|---|
| Giro (mandibula) | +-5 (+-3) grados | +-10 (+-5) grados |
| Escala / desplazamiento | +-5 % / +-5 % | +-10 % / +-10 % |
| Espejo horizontal | 50 % | 50 % |
| Brillo / contraste | +-5 % | +-10 % |
| Gamma | 0,95-1,05 | 0,9-1,1 |

**Evaluacion** (muestra de entrenamiento de hasta 1 500 imagenes por region; los mismos dos modelos y
sondas de las actividades anteriores): (a) **robustez**: una sonda entrenada con imagenes originales se
evalua con las aumentadas; (b) los **controles positivos**; (c) la **huella de origen** con imagenes
aumentadas; (d) revision visual.

**Regla de seleccion (fijada antes de correr):** una politica cumple si no baja ninguna senal ni
control mas de 0,02 respecto de sin aumento (salvo que su IC95 aun alcance ese valor) y no sube la
huella mas de 0,02 (salvo que su IC95 aun la alcance). Se avanza de la mas suave a la mas fuerte y se
elige la ultima que cumple sin saltar ninguna; si la suave no cumple, sin aumento.

**Salidas** en `tesis_corpus/v1/`: `politica_aumento.json`, `aumento.py` (la funcion que importara la
Fase 3), `aumento_resultados.csv` y figuras. Necesita GPU.
""")

md(r"""
## Configuracion
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
VERSION_CORPUS = "v1"
SEED = 42
REGIONES = {
    "rodilla": ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl"],
    "cadera": ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"],
    "mandibula": ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"],
}
NOMBRE = {"zenodo_rodilla": "Zenodo", "mendeley_rodilla": "Mendeley-rod", "kaggle_rodilla_kl": "Kaggle",
          "fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley-cad", "pelvixnet_cadera": "PelviXNet",
          "mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan",
          "dentex_mandibula": "DENTEX"}
POLITICAS = {
    "suave": {"giro": 5, "escala": 0.05, "desplazamiento": 0.05, "espejo": 0.5, "brillo": 0.05,
              "contraste": 0.05, "gamma": [0.95, 1.05]},
    "moderada": {"giro": 10, "escala": 0.10, "desplazamiento": 0.10, "espejo": 0.5, "brillo": 0.10,
                 "contraste": 0.10, "gamma": [0.90, 1.10]},
}
GIRO_MANDIBULA = {"suave": 3, "moderada": 5}      # la panoramica es muy ancha: un giro mayor corta los extremos
CONDICIONES = ["sin", "suave", "moderada"]          # de la mas debil a la mas fuerte
MAX_MUESTRA = 1500                                  # imagenes de entrenamiento por region
MARGEN = 0.02

# --- Modelos (los mismos de las actividades 3 a 6) ---
XRV_LADO, OAI_LADO = 224, 512
BATCH = 16
MODELOS_SIMULADOS = False   # True SOLO para probar el notebook sin GPU (embeddings falsos)
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200

# --- Rutas ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
CORPUS_DRIVE = "/content/drive/MyDrive/tesis_corpus/" + VERSION_CORPUS
CORPUS_LOCAL = "tesis_corpus_" + VERSION_CORPUS
''')

md(r"""
## Instalacion e imports
""")

code(r'''
import sys, os
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    !pip install -q torchxrayvision
    if USE_DRIVE_CACHE:
        from google.colab import drive
        drive.mount("/content/drive")
        CACHE_DIR = DRIVE_CACHE_PATH
print("Cache:", CACHE_DIR, "| corpus:", CORPUS_DRIVE)
''')

code(r'''
import zipfile, subprocess, json, warnings
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
os.makedirs(CORPUS_LOCAL, exist_ok=True)
if not MODELOS_SIMULADOS:
    import torch
    import torch.nn.functional as F
    from torchvision import models as tv_models
    torch.manual_seed(SEED)
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Device:", DEVICE)
''')

md(r"""
## La funcion de aumento

Se define aqui y se guarda tal cual como `aumento.py` en el corpus: la Fase 3 importa exactamente lo que
se evaluo.
""")

code("AUMENTO_PY = r'''" + AUMENTO_PY + "'''\n" + r'''_ns = {}
exec(AUMENTO_PY, _ns)                       # mismas funciones que quedan en aumento.py
aumentar, cargar_politica = _ns["aumentar"], _ns["cargar_politica"]
with open(os.path.join(CORPUS_DRIVE, "aumento.py"), "w", encoding="utf-8") as f:
    f.write(AUMENTO_PY)


def politica(region, nivel):
    if nivel == "sin":
        return None
    p = dict(POLITICAS[nivel])
    if region == "mandibula":
        p["giro"] = GIRO_MANDIBULA[nivel]
    return p


# prueba rapida: misma semilla -> mismo resultado; sin politica -> imagen intacta
_x = (np.arange(64 * 48) % 255).astype(np.uint8).reshape(64, 48)
assert np.array_equal(aumentar(_x, politica("rodilla", "moderada"), np.random.default_rng(1)),
                      aumentar(_x, politica("rodilla", "moderada"), np.random.default_rng(1)))
assert np.array_equal(aumentar(_x, None, np.random.default_rng(1)), _x)
print("aumento.py guardado en", CORPUS_DRIVE)
''')

md(r"""
## Corpus y muestras de evaluacion
""")

code(r'''
# ---------- Corpus ----------
CORPUS = pd.read_csv(os.path.join(CORPUS_DRIVE, "corpus_%s.csv" % VERSION_CORPUS), dtype=str)
CORPUS["clave"] = CORPUS["dataset"] + "::" + CORPUS["path"]
for reg in REGIONES:
    zp = os.path.join(CORPUS_DRIVE, "corpus_%s.zip" % reg)
    if not os.path.isdir(os.path.join(CORPUS_LOCAL, reg)):
        with zipfile.ZipFile(zp) as z:
            z.extractall(CORPUS_LOCAL)
    print("Corpus %s listo" % reg)

idx_fa = pd.read_csv(os.path.join(CACHE_DIR, "indice_auditado__fracatlas_cadera.csv"), dtype=str)
CTRL_FA = {c: dict(zip(idx_fa["path"], idx_fa[c])) for c in ("hardware", "mixed")}


def muestra(reg):
    """Entrenamiento de la region, hasta MAX_MUESTRA: cupo parejo por dataset y, dentro de cada uno, primero
    las imagenes con etiqueta."""
    tr = CORPUS[(CORPUS["region"] == reg) & (CORPUS["particion"] == "entrenamiento")].copy()
    dss = [d for d in REGIONES[reg] if (tr["dataset"] == d).any()]
    cupo, partes, resto = MAX_MUESTRA // len(dss), [], 0
    for ds in sorted(dss, key=lambda d: (tr["dataset"] == d).sum()):
        sub = tr[tr["dataset"] == ds].sample(frac=1, random_state=SEED)
        sub = pd.concat([sub[sub["tarea"] != "sin_etiqueta"], sub[sub["tarea"] == "sin_etiqueta"]])
        k = min(len(sub), cupo + resto)
        resto = cupo + resto - k
        partes.append(sub.head(k))
    S = pd.concat(partes).reset_index(drop=True)
    # objetivos: (nombre, tipo, valores)
    obj = []
    for t, tipo in [("osteoporosis_rodilla", "senal"), ("kl_rodilla", "control"), ("fractura_fracatlas", "senal"),
                    ("fractura_pelvixnet", "senal")]:
        m = S["tarea"] == t
        if m.any():
            obj.append((t, tipo, np.where(m, S["etiqueta"], None)))
    if (S["dataset"] == "fracatlas_cadera").any():
        for c, nombre in [("hardware", "FracAtlas: material metalico"), ("mixed", "FracAtlas: otra region")]:
            obj.append((nombre, "control", np.where(S["dataset"] == "fracatlas_cadera", S["path"].map(CTRL_FA[c]), None)))
    m = S["tarea"] == "diagnostico_dental"
    if m.any():
        for diag, tipo in [("Caries", "senal"), ("Impacted", "control")]:
            obj.append(("DENTEX: %s" % diag, tipo, np.where(m, S["etiqueta"].fillna("").str.split(";").apply(lambda v, d=diag: str(d in v)), None)))
    return S, obj


MUESTRAS = {reg: muestra(reg) for reg in REGIONES}
for reg, (S, obj) in MUESTRAS.items():
    print("%-10s %d imagenes: %s | objetivos: %s" % (reg, len(S), S["dataset"].map(NOMBRE).value_counts().to_dict(),
                                                    [o[0] for o in obj]))
''')

md(r"""
## Modelos (misma entrada que las actividades 3 a 6)
""")

code(MODELOS_CELDA)

md(r"""
## Embeddings de cada condicion

Cada imagen recibe siempre la misma variacion (semilla fija por imagen), para que la comparacion entre
corridas sea reproducible.
""")

code(r'''
# ---------- Embeddings ----------
def embeddings(reg, nivel):
    p = os.path.join(CACHE_DIR, "a8__%s__%s.npz" % (reg, nivel))
    S, _ = MUESTRAS[reg]
    if os.path.exists(p):
        d = np.load(p, allow_pickle=True)
        if list(d["claves"]) == list(S["clave"]):
            return {k: d[k] for k in d.files}
    pol = politica(reg, nivel)
    X = {n: [] for n in MODELOS}
    for k0 in tqdm(range(0, len(S), BATCH), desc="%s / %s" % (reg, nivel), leave=False):
        lote = []
        for i in range(k0, min(k0 + BATCH, len(S))):
            img = np.asarray(Image.open(os.path.join(CORPUS_LOCAL, S["ruta_armonizada"].iloc[i])).convert("L"))
            lote.append(aumentar(img, pol, np.random.default_rng(SEED + i)))
        for n, tipo in MODELOS.items():
            X[n].append(embeber(n, [entrada_xrv(u) if tipo == "xrv" else preprocesado_oai_nativo(u, OAI_LADO) for u in lote]))
    out = {"claves": np.array(S["clave"])}
    for n in MODELOS:
        out["X__" + n] = np.concatenate(X[n])
    np.savez_compressed(p, **out)
    return out


EMB = {(reg, nivel): embeddings(reg, nivel) for reg in REGIONES for nivel in CONDICIONES}
print("Embeddings listos:", len(EMB))
''')

md(r"""
## Evaluacion
""")

code(r'''
# ---------- Sondas ----------
def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    orden = np.argsort(inv, kind="stable")
    miembros = np.split(orden, np.cumsum(np.bincount(inv))[:-1])
    r = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in r.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return (float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))) if vals else (np.nan, np.nan)


def sonda(X_entrena, X_evalua, y, grupos):
    """Validacion cruzada agrupada: se entrena con X_entrena y se evalua con X_evalua (mismas filas)."""
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    clases = np.unique(y)
    if len(clases) < 2 or min(len(set(grupos[y == c])) for c in clases) < N_FOLDS:
        return None
    pred = np.empty(len(y), dtype=object)
    for tr, te in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X_entrena, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X_entrena[tr], y[tr])
        pred[te] = m.predict(X_evalua[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "azar": 1 / len(clases), "exactitud": float(balanced_accuracy_score(y, pred)),
            "ic_inf": lo, "ic_sup": hi}


FILAS = []
for reg in REGIONES:
    S, obj = MUESTRAS[reg]
    g = S["grupo_particion"].values
    for nivel in CONDICIONES:
        for n in MODELOS:
            Xo, Xa = l2(EMB[(reg, "sin")]["X__" + n]), l2(EMB[(reg, nivel)]["X__" + n])
            base = {"region": reg, "nivel": nivel, "modelo": n}
            if S["dataset"].nunique() > 1:
                s = sonda(Xa, Xa, S["dataset"].values, g)
                if s:
                    FILAS.append({**base, "sonda": "huella", "objetivo": "dataset de origen", **s})
            for nombre, tipo, y in obj:
                ok = pd.notna(y)
                s = sonda(Xo[ok], Xa[ok], y[ok], g[ok])        # entrenada con originales, evaluada con aumentadas
                if s:
                    FILAS.append({**base, "sonda": tipo, "objetivo": nombre, **s})
T = pd.DataFrame(FILAS)
T.to_csv(os.path.join(CORPUS_DRIVE, "aumento_resultados.csv"), index=False)
with pd.option_context("display.width", 220, "display.max_rows", 300):
    print(T.pivot_table(index=["region", "sonda", "objetivo", "modelo"], columns="nivel", values="exactitud")
          .reindex(columns=CONDICIONES).round(3).to_string())
''')

code(r'''
# ---------- Regla de seleccion ----------
def admisible(reg, nivel):
    t = T[T["region"] == reg].set_index(["sonda", "objetivo", "modelo", "nivel"])
    caidas = []
    for (sonda_, objetivo, modelo, niv), b in t.iterrows():
        if niv != "sin" or (sonda_, objetivo, modelo, nivel) not in t.index:
            continue
        v = t.loc[(sonda_, objetivo, modelo, nivel)]
        if sonda_ == "huella":
            if v["exactitud"] > b["exactitud"] + MARGEN and v["ic_inf"] > b["exactitud"]:
                caidas.append("huella / %s sube (%.3f -> %.3f)" % (modelo.split("-")[0], b["exactitud"], v["exactitud"]))
        elif v["exactitud"] < b["exactitud"] - MARGEN and v["ic_sup"] < b["exactitud"]:
            caidas.append("%s / %s (%.3f -> %.3f)" % (objetivo, modelo.split("-")[0], b["exactitud"], v["exactitud"]))
    return caidas


POLITICA = {"version": VERSION_CORPUS, "regiones": {}}
RESUMEN = []
for reg in REGIONES:
    elegido, sigue = "sin", True
    for nivel in CONDICIONES[1:]:                    # de la mas suave a la mas fuerte, sin saltar ninguna
        c = admisible(reg, nivel)
        RESUMEN.append({"region": reg, "nivel": nivel, "admisible": not c, "caidas": "; ".join(c)})
        if sigue and not c:
            elegido = nivel
        else:
            sigue = False
    POLITICA["regiones"][reg] = {"nivel": elegido, "parametros": politica(reg, elegido)}
    print("%-10s -> %s" % (reg, elegido))
R = pd.DataFrame(RESUMEN)
with pd.option_context("display.width", 220, "display.max_colwidth", 120):
    print(R.to_string(index=False))
with open(os.path.join(CORPUS_DRIVE, "politica_aumento.json"), "w", encoding="utf-8") as f:
    json.dump(POLITICA, f, indent=2, ensure_ascii=False)
print(json.dumps(POLITICA, indent=1))
''')

code(r'''
# ---------- Figuras ----------
for reg in REGIONES:
    S, _ = MUESTRAS[reg]
    ej = [S[S["dataset"] == ds].iloc[0] for ds in REGIONES[reg] if (S["dataset"] == ds).any()]
    fig, axs = plt.subplots(len(ej), 9, figsize=(13, 1.7 * len(ej)))
    axs = np.atleast_2d(axs)
    for i, r in enumerate(ej):
        img = np.asarray(Image.open(os.path.join(CORPUS_LOCAL, r["ruta_armonizada"])).convert("L"))
        vistas = [("original", img)] + [("%s %d" % (niv, k + 1), aumentar(img, politica(reg, niv), np.random.default_rng(100 + k)))
                                        for niv in ("suave", "moderada") for k in range(4)]
        for j, (t, v) in enumerate(vistas):
            axs[i, j].imshow(v, cmap="gray", vmin=0, vmax=255)
            axs[i, j].set_xticks([])
            axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title(t, fontsize=8)
        axs[i, 0].set_ylabel(NOMBRE[r["dataset"]], fontsize=8)
    fig.suptitle("%s: imagen original y variaciones (suave y moderada)" % reg.capitalize(), fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(CORPUS_DRIVE, "aumento_%s_mosaico.png" % reg), dpi=130, bbox_inches="tight", facecolor="white")
    plt.show()

fig, axs = plt.subplots(1, len(REGIONES), figsize=(5 * len(REGIONES), 4.2))
for ax, reg in zip(axs, REGIONES):
    t = T[T["region"] == reg].copy()
    t["fila"] = t["sonda"] + ": " + t["objetivo"] + " (" + t["modelo"].str.split("-").str[0] + ")"
    filas = list(dict.fromkeys(t["fila"]))
    for k, (niv, c) in enumerate(zip(CONDICIONES, ["#555555", "#1f5aa6", "#d1495b"])):
        u = t[t["nivel"] == niv].set_index("fila").reindex(filas)
        y = np.arange(len(filas)) + (k - 1) * 0.25
        ax.errorbar(u["exactitud"], y, xerr=[u["exactitud"] - u["ic_inf"], u["ic_sup"] - u["exactitud"]], fmt="o",
                    ms=3, capsize=1.5, color=c, label=niv)
    ax.set_yticks(range(len(filas)))
    ax.set_yticklabels(filas, fontsize=7)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.02)
    ax.set_title("%s (elegida: %s)" % (reg.capitalize(), POLITICA["regiones"][reg]["nivel"]), fontsize=9)
    ax.set_xlabel("Exactitud balanceada (IC95)", fontsize=8)
axs[0].legend(fontsize=8, frameon=False, loc="lower left")
fig.suptitle("Sondas sin aumento y con aumento (entrenadas con originales; huella con imagenes aumentadas)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(CORPUS_DRIVE, "aumento_sondas.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
print("Guardado en", CORPUS_DRIVE, ": politica_aumento.json, aumento.py, aumento_resultados.csv y figuras")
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
