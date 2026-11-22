"""Crea analisisExploratorioCaderaConjunto.ipynb: sonda de origen entre los 3 datasets de cadera."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD0 = r'''# Analisis exploratorio conjunto de cadera — huella de origen entre datasets

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 3 — Analisis
exploratorio de la senal diagnostica y de los factores de confusion.**

Los tres notebooks de cadera miden la huella de adquisicion **dentro** de cada dataset. Este mide la
huella **entre** datasets: si una sonda lineal puede adivinar **de cual de las tres fuentes viene
cada imagen** (FracAtlas, Mendeley zm6bxzhmfz o PelviXNet). Esa es la firma de origen que la
armonizacion de la Fase 2 tiene que reducir: si despues de armonizar la fuente se sigue
adivinando, un modelo entrenado con las tres podria aprender la fuente en vez de la anatomia.

Hay que leerlo con cuidado: las tres fuentes no solo cambian de equipo, tambien de **encuadre**
(FracAtlas incluye placas con otras regiones, PelviXNet son placas AP de pelvis completas y
Mendeley son recortes de la articulacion). Por eso la sonda de origen mezcla equipo y campo de
vision; la sonda de **atajo** (solo tamano, forma, brillo y contraste, sin la imagen) ayuda a
separar cuanto de la fuente se adivina sin mirar la anatomia.

**Requisito:** haber corrido `analisisExploratorioDatasetCadera1-3.ipynb` (dejan los embeddings en
Drive). No necesita GPU ni imagenes: lee los embeddings del cache y los indices auditados.

**Salida:** `sondas__cadera_conjunto.csv`, que lee tambien `registroSeleccionModelos.ipynb`.'''

CFG = r'''# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm.auto import tqdm
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score, confusion_matrix

SEED = 42
DATASETS = ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"]
NOMBRE_CORTO = {"fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley", "pelvixnet_cadera": "PelviXNet"}
TAG, DEDUP = "full", "dedup"          # los mismos con los que se guardaron los embeddings
N_FOLDS = 5
C_SONDA = 0.1
N_BOOT_IC = 200
SALIDA_ID = "cadera_conjunto"

USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
print("Cache:", CACHE_DIR)'''

LOAD = r'''# ---------- Embeddings e indices de los tres datasets ----------
EMB = {}        # (modelo, armonizacion) -> {dataset: (X, paths)}
for ds in DATASETS:
    for fp in sorted(glob.glob(os.path.join(CACHE_DIR, "%s__*__%s__%s.npz" % (ds, TAG, DEDUP)))):
        partes = os.path.basename(fp)[:-4].split("__")
        d = np.load(fp, allow_pickle=True)
        EMB.setdefault((partes[1], partes[2]), {})[ds] = (d["X"], [str(p) for p in d["paths"]])

COMBOS = sorted(k for k, v in EMB.items() if all(ds in v for ds in DATASETS))
print("Combinaciones modelo x armonizacion disponibles en los TRES datasets:")
for k in COMBOS:
    print("   %-30s %-14s %s" % (k[0], k[1], {NOMBRE_CORTO[ds]: EMB[k][ds][0].shape for ds in DATASETS}))
if not COMBOS:
    raise FileNotFoundError("No hay embeddings comunes a los tres datasets en %s." % CACHE_DIR)

META = []
for ds in DATASETS:
    idx = pd.read_csv(os.path.join(CACHE_DIR, "indice_auditado__%s.csv" % ds),
                      dtype={"hash_canonico": str, "hash_exacto": str})
    idx["dataset"] = ds
    META.append(idx)
META = (pd.concat(META, ignore_index=True)
        .drop_duplicates(["dataset", "path"])        # una fila por imagen aunque el indice repita la ruta
        .set_index(["dataset", "path"]))             # clave: (dataset, ruta)
print("\nImagenes por dataset en los embeddings (tras deduplicar):",
      {NOMBRE_CORTO[ds]: len(EMB[COMBOS[0]][ds][1]) for ds in DATASETS})'''

FUNCS = r'''# ---------- Sonda lineal (la misma de los notebooks por dataset) ----------
def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    orden = np.argsort(inv, kind="stable")
    miembros = np.split(orden, np.cumsum(np.bincount(inv))[:-1])
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in rng.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def sonda(X, y, grupos, seed=SEED):
    """Regresion logistica con validacion cruzada agrupada; predicciones fuera de fold."""
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    clases = np.unique(y)
    pred = np.empty(len(y), dtype=object)
    cv = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    for tr, te in cv.split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "n_clases": len(clases), "Azar": 1.0 / len(clases),
            "Exactitud_balanceada": float(balanced_accuracy_score(y, pred)),
            "IC95_inf": lo, "IC95_sup": hi}, pred


def juntar(combo):
    """Embeddings de los tres datasets apilados, con su dataset y su grupo de duplicados."""
    Xs, ys, gs, ps = [], [], [], []
    for ds in DATASETS:
        X, paths = EMB[combo][ds]
        Xs.append(l2(X))
        ys += [ds] * len(paths)
        claves = [(ds, p) for p in paths]
        gr = (META.loc[claves, "grupo_dup_confirmado"].values if "grupo_dup_confirmado" in META.columns
              else np.arange(len(paths)))
        gs += ["%s|%s" % (ds, g) for g in gr]
        ps += claves
    return np.vstack(Xs), np.array(ys), np.array(gs), ps'''

ORIGEN = r'''# ---------- Sonda de ORIGEN: de cual dataset viene cada imagen ----------
filas, MATRICES = [], {}
for combo in tqdm(COMBOS, desc="Sonda de origen"):
    X, y, g, _ = juntar(combo)
    r, pred = sonda(X, y, g)
    filas.append({"Sonda": "huella", "Objetivo": "dataset_origen", "Modelo": combo[0], "Armonizacion": combo[1], **r})
    MATRICES[combo] = pd.DataFrame(confusion_matrix(y, pred, labels=DATASETS, normalize="true"),
                                   index=[NOMBRE_CORTO[d] for d in DATASETS], columns=[NOMBRE_CORTO[d] for d in DATASETS])

# ---------- Sonda de ATAJO: el origen solo con tamano, forma, brillo y contraste (sin la imagen) ----------
X0, y0, g0, p0 = juntar(COMBOS[0])
COLS_ADQ = [c for c in ["alto", "ancho", "aspecto", "brillo_medio", "contraste_std", "p01", "p99"] if c in META.columns]
r, _ = sonda(META.loc[p0, COLS_ADQ].values.astype(float), y0, g0)
filas.append({"Sonda": "atajo", "Objetivo": "dataset_origen", "Modelo": "estadisticas de adquisicion", "Armonizacion": "-", **r})
COLS_INT = [c for c in ["brillo_medio", "contraste_std", "p01", "p99"] if c in META.columns]
r, _ = sonda(META.loc[p0, COLS_INT].values.astype(float), y0, g0)
filas.append({"Sonda": "atajo", "Objetivo": "dataset_origen (solo intensidad)", "Modelo": "brillo, contraste y percentiles",
              "Armonizacion": "-", **r})

df_sondas = pd.DataFrame(filas)
df_sondas.insert(0, "dataset", SALIDA_ID)
df_sondas.insert(1, "grupos_cv", "grupo_dup_confirmado")
df_sondas.to_csv(os.path.join(CACHE_DIR, "sondas__%s.csv" % SALIDA_ID), index=False)
with pd.option_context("display.width", 250):
    print(df_sondas[["Sonda", "Objetivo", "Modelo", "Armonizacion", "n", "Azar", "Exactitud_balanceada",
                     "IC95_inf", "IC95_sup"]].round(3).to_string(index=False))
print("\nGuardado en:", os.path.join(CACHE_DIR, "sondas__%s.csv" % SALIDA_ID))'''

LECTURA = r'''# ---------- Lectura ----------
h = df_sondas[df_sondas["Sonda"] == "huella"]
base = h[h["Armonizacion"] == "identity"]
print("=" * 72)
print("HUELLA DE ORIGEN ENTRE LOS TRES DATASETS DE CADERA (azar = %.3f)" % h["Azar"].iloc[0])
print("=" * 72)
for _, r in base.iterrows():
    print("%-30s sin armonizar: %.3f [%.3f, %.3f]" % (r["Modelo"], r["Exactitud_balanceada"], r["IC95_inf"], r["IC95_sup"]))
    otras = h[(h["Modelo"] == r["Modelo"]) & (h["Armonizacion"] != "identity")]
    for _, o in otras.sort_values("Exactitud_balanceada").iterrows():
        print("    %-14s %.3f (%+.3f)" % (o["Armonizacion"], o["Exactitud_balanceada"], o["Exactitud_balanceada"] - r["Exactitud_balanceada"]))
for _, a in df_sondas[df_sondas["Sonda"] == "atajo"].iterrows():
    print("Atajo (%s): %.3f [%.3f, %.3f]" % (a["Modelo"], a["Exactitud_balanceada"], a["IC95_inf"], a["IC95_sup"]))
print("=" * 72)
print("Una sonda cerca de 1.0 dice que la fuente se adivina casi siempre. Si el atajo de solo")
print("intensidad tambien es alto, una armonizacion de intensidad tiene margen; si el alto es el")
print("atajo con tamano y forma, la huella es sobre todo geometrica (encuadre, proporcion).")

mejor = base.sort_values("Exactitud_balanceada", ascending=False).iloc[0]
combo = (mejor["Modelo"], "identity")
plt.figure(figsize=(5, 4))
sns.heatmap(MATRICES[combo], annot=True, fmt=".2f", cmap="Blues", vmin=0, vmax=1)
plt.title("Origen real (filas) vs predicho\n%s, sin armonizar" % combo[0], fontsize=10)
plt.tight_layout(); plt.show()

plt.figure(figsize=(8, 4))
sns.barplot(data=h, x="Armonizacion", y="Exactitud_balanceada", hue="Modelo")
plt.axhline(h["Azar"].iloc[0], color="gray", ls=":", label="azar")
plt.ylim(0, 1.05); plt.legend(fontsize=8)
plt.title("Sonda de origen por metodo de armonizacion (mas bajo = menos huella)")
plt.tight_layout(); plt.show()'''

VISUAL = r'''# ---------- Espacio de embeddings coloreado por dataset ----------
from sklearn.manifold import TSNE
X, y, _, _ = juntar(combo)
P = TSNE(n_components=2, random_state=SEED, perplexity=30, init="pca").fit_transform(X)
plt.figure(figsize=(7, 6))
sns.scatterplot(x=P[:, 0], y=P[:, 1], hue=[NOMBRE_CORTO[v] for v in y], s=20, alpha=0.8, palette="Set2")
plt.title("t-SNE de los tres datasets de cadera (%s, sin armonizar)" % combo[0])
plt.tight_layout(); plt.show()'''


def cell(kind, text):
    L = text.split("\n")
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": [l + "\n" for l in L[:-1]] + [L[-1]]}
    if kind == "code":
        c["execution_count"], c["outputs"] = None, []
    return c

nb = {"cells": [cell("markdown", MD0), cell("code", CFG), cell("code", LOAD), cell("code", FUNCS),
                cell("markdown", "## Sonda de origen y sonda de atajo"), cell("code", ORIGEN),
                cell("markdown", "## Lectura"), cell("code", LECTURA),
                cell("markdown", "## Visualizacion"), cell("code", VISUAL)],
      "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
open("analisisExploratorioCaderaConjunto.ipynb", "w", encoding="utf-8", newline="\n").write(
    json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print("analisisExploratorioCaderaConjunto.ipynb creado")
