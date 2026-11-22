"""Genera figurasBitacoraOE2.ipynb: figuras nuevas que respaldan los hallazgos de la bitacora del OE2."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Figuras de la bitacora del OE2

Genera las figuras **nuevas** que respaldan los hallazgos escritos en `Bitacora_OE2.docx`. Todas
son **sin armonizar** (la comparacion de armonizaciones es de la Actividad 6) y usan el mismo estilo.

| Figura | Actividad | Respalda |
|---|---|---|
| F1 | 2 | Una radiografia de Zenodo con sus copias: giradas, en otro formato y con clases distintas |
| F2 | 3 | Senal frente a lo que se adivina sin mirar la lesion, por dataset, con IC95 |
| F3 | 3 | Zenodo: ejemplos al azar de cada clase (la clase sigue a la orientacion de la placa) |
| F4 | 3 | Mendeley rodilla: placas bilaterales y de una sola rodilla |
| F5 | 4 | Huella de origen: t-SNE de los tres datasets de cada region |
| F6 | 5 | Similitud de las copias frente al modelo nulo, con el umbral |

Las figuras que ya existen en otros notebooks (sintesis, auditoria de mandibula 2 y protocolo de
deduplicacion) no se repiten aqui. No necesita GPU: lee de Drive los manifiestos, las sondas y los
embeddings, y solo descarga Zenodo y Mendeley rodilla para los mosaicos (F1, F3 y F4). Cada figura se
guarda tambien como PNG en `tesis_clustering_cache/figuras_bitacora/`.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, zipfile, subprocess, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image

SEED = 42
DPI = 150
MODELO_TSNE = "DenseNet121-XRay"     # mismo modelo en las tres regiones
MAX_TSNE_POR_DATASET = 1500          # submuestra para el t-SNE (Kaggle y DENTEX son grandes)
REGIONES = {
    "rodilla": ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl"],
    "cadera": ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"],
    "mandibula": ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"],
}
NOMBRE = {"zenodo_rodilla": "Zenodo", "mendeley_rodilla": "Mendeley fxjm8fb6mw", "kaggle_rodilla_kl": "Kaggle KL",
          "fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley zm6bxzhmfz", "pelvixnet_cadera": "PelviXNet",
          "mendeley_mandibula_seg": "Mendeley hxt48yk462", "mendeley_panoramica": "Mendeley 73n3kz2k4k",
          "dentex_mandibula": "DENTEX"}
SIN_PREFIJO = {"zenodo_rodilla"}
SPLITS_EXCLUIDOS = {"kaggle_rodilla_kl": ["auto_test"]}
DESCARGAS = {
    "zenodo_rodilla": {"url": "https://zenodo.org/records/20053147/files/Knee_Osteoporosis_Dataset.zip?download=1",
                       "zip": "knee_dataset.zip", "dir": "knee_dataset"},
    "mendeley_rodilla": {"url": "https://data.mendeley.com/public-files/datasets/fxjm8fb6mw/files/"
                                "b7a95139-dfef-4db3-b3b9-e0a36315f334/file_downloaded",
                         "zip": "ds_mendeley_rodilla.zip", "dir": "ds_mendeley_rodilla"},
}
ZIPS_MANUALES = "/content/drive/MyDrive/tesis_datasets"
CACHE_ONLY = False      # True: omite las figuras que necesitan imagenes (F1, F3, F4)

USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
warnings.filterwarnings("ignore")
plt.rcParams.update({"figure.dpi": DPI, "savefig.dpi": DPI, "font.size": 9, "axes.titlesize": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
print("Cache:", CACHE_DIR)
''')

code(r'''
# ---------- Datos y utilidades ----------
FIG_DIR = os.path.join(CACHE_DIR, "figuras_bitacora")
os.makedirs(FIG_DIR, exist_ok=True)
MAN = pd.read_csv(os.path.join(CACHE_DIR, "manifiesto_dedup.csv"), dtype=str)
print("Manifiesto:", len(MAN), "filas")


def guardar(fig, nombre):
    fig.savefig(os.path.join(FIG_DIR, nombre + ".png"), bbox_inches="tight", facecolor="white")
    plt.show()


IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")


def descargar(cfg):
    if os.path.isdir(cfg["dir"]) and any(os.scandir(cfg["dir"])):
        return
    manual = os.path.join(ZIPS_MANUALES, cfg["zip"])
    if not os.path.exists(cfg["zip"]) and os.path.exists(manual):
        subprocess.run(["cp", manual, cfg["zip"]], check=True)
    if not os.path.exists(cfg["zip"]) or os.path.getsize(cfg["zip"]) < 10000:
        print("  descargando", cfg["zip"], "...")
        subprocess.run(["wget", "-q", "-c", "-O", cfg["zip"], cfg["url"]], check=True)
    with zipfile.ZipFile(cfg["zip"]) as z:
        z.extractall(cfg["dir"])


_COLAS = {}


def ruta(ds, p):
    """Ruta real de una imagen del manifiesto (la misma, o buscada por sus ultimos componentes)."""
    if os.path.exists(p):
        return p
    if ds not in _COLAS:
        descargar(DESCARGAS[ds])
        m = {}
        for r, _, fs in os.walk(DESCARGAS[ds]["dir"]):
            for f in fs:
                if f.lower().endswith(IMG_EXT):
                    partes = os.path.normpath(os.path.join(r, f)).split(os.sep)
                    for n in (3, 2):
                        m.setdefault("/".join(partes[-n:]).lower(), os.path.join(r, f))
        _COLAS[ds] = m
    partes = os.path.normpath(p.replace("\\", "/")).split(os.sep)
    return _COLAS[ds].get("/".join(partes[-3:]).lower()) or _COLAS[ds].get("/".join(partes[-2:]).lower())


def mostrar(ax, ds, p, titulo):
    ax.imshow(Image.open(ruta(ds, p)).convert("L"), cmap="gray")
    ax.set_title(titulo, fontsize=7.5)
    ax.axis("off")
''')

md(r"""
## Actividad 2

**F1.** Una radiografia de Mendeley y sus copias en Zenodo, elegida entre las que el protocolo de
deduplicacion (Actividad 5) encontro con clases distintas. Se ve la aumentacion (giros, espejos,
recortes) y que la misma placa lleva etiquetas diferentes.
""")

code(r'''
# ---------- F1) Una radiografia y sus copias con clases distintas ----------
if CACHE_ONLY:
    print("CACHE_ONLY: F1 omitida.")
else:
    rod = MAN[MAN["dataset"].isin(["zenodo_rodilla", "mendeley_rodilla"])]
    g = rod.groupby("grupo_global").agg(n=("path", "size"), clases=("etiqueta_original", "nunique"),
                                        con_mendeley=("dataset", lambda s: (s == "mendeley_rodilla").any()))
    cand = g[(g["clases"] >= 2) & g["con_mendeley"] & (g["n"] >= 6)].sort_values(["clases", "n"], ascending=False)
    gid = cand.index[0]
    sub = rod[rod["grupo_global"] == gid].copy()
    sub["_o"] = (sub["dataset"] != "mendeley_rodilla").astype(int)
    # el original primero; luego una copia de cada clase y el resto al azar
    orig = sub.sort_values("_o").head(1)
    resto = sub.drop(orig.index)
    una_por_clase = resto.groupby("etiqueta_original").head(1)
    extra = resto.drop(una_por_clase.index).sample(min(7 - len(una_por_clase), len(resto) - len(una_por_clase)),
                                                    random_state=SEED)
    sel = pd.concat([orig, una_por_clase, extra]).head(8)
    fig, axs = plt.subplots(2, 4, figsize=(9, 5.6), layout="constrained")
    for ax in axs.ravel():
        ax.axis("off")
    for ax, r in zip(axs.ravel(), sel.itertuples()):
        mostrar(ax, r.dataset, r.path, "%s\n%s" % (NOMBRE[r.dataset].split(" ")[0], r.etiqueta_original))
    fig.suptitle("Una misma radiografia y sus copias (%d archivos en el grupo; etiquetas: %s)"
                 % (len(sub), ", ".join(sorted(sub["etiqueta_original"].unique()))), fontsize=10)
    guardar(fig, "F1_copias_zenodo_mendeley")
''')

md(r"""
## Actividad 3

**F2.** Para cada dataset con etiqueta: la mejor sonda de la etiqueta (senal) y la mejor sonda que la
adivina sin mirar la lesion (atajo, procedencia o contenido), sin armonizar, con su IC95 y el nivel del
azar. Si las dos se solapan, la senal no se puede separar de los factores de confusion.
""")

code(r'''
# ---------- F2) Senal frente a "sin mirar la lesion" ----------
filas = []
ORDEN_F2 = ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl", "fracatlas_cadera", "pelvixnet_cadera",
            "dentex_mandibula"]
for ds in ORDEN_F2:
    p = os.path.join(CACHE_DIR, "sondas__%s.csv" % ds)
    if not os.path.exists(p):
        continue
    s = pd.read_csv(p)
    s = s[s["Armonizacion"].isin(["identity", "-"])]
    for tipo, sondas in [("Senal (con la imagen)", ["senal"]),
                         ("Sin mirar la lesion", ["atajo", "procedencia", "contenido"])]:
        t = s[s["Sonda"].isin(sondas)]
        if len(t):
            r = t.sort_values("Exactitud_balanceada", ascending=False).iloc[0]
            filas.append({"dataset": ds, "tipo": tipo, "valor": r["Exactitud_balanceada"], "inf": r["IC95_inf"],
                          "sup": r["IC95_sup"], "azar": r["Azar"], "objetivo": r["Objetivo"]})
F2 = pd.DataFrame(filas)
dss = [d for d in ORDEN_F2 if d in set(F2["dataset"])]
fig, ax = plt.subplots(figsize=(7.5, 0.55 * len(dss) + 1.2))
colores = {"Senal (con la imagen)": "#1f5aa6", "Sin mirar la lesion": "#d1495b"}
for i, ds in enumerate(dss):
    for k, (tipo, c) in enumerate(colores.items()):
        r = F2[(F2["dataset"] == ds) & (F2["tipo"] == tipo)]
        if not len(r):
            continue
        r = r.iloc[0]
        y = i + (k - 0.5) * 0.28
        lo = r["valor"] - r["inf"] if pd.notna(r["inf"]) else 0
        hi = r["sup"] - r["valor"] if pd.notna(r["sup"]) else 0
        ax.errorbar(r["valor"], y, xerr=[[lo], [hi]], fmt="o", color=c, ms=5, capsize=2)
    az = F2[F2["dataset"] == ds]["azar"].iloc[0]
    ax.plot([az, az], [i - 0.4, i + 0.4], color="gray", ls=":", lw=1.2)
etiq = []
for ds in dss:
    obj = F2[(F2["dataset"] == ds) & (F2["tipo"].str.startswith("Senal"))]["objetivo"]
    extra = "" if not len(obj) or obj.iloc[0] in ("clase", "nan") else " (%s)" % obj.iloc[0]
    etiq.append(NOMBRE[ds] + extra)
ax.set_yticks(range(len(dss)))
ax.set_yticklabels(etiq)
ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.set_xlabel("Exactitud balanceada (IC95)")
ax.set_title("Senal frente a lo que se adivina sin mirar la lesion (sin armonizar)")
from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color=c, marker="o", ls="-", label=t) for t, c in colores.items()]
          + [Line2D([], [], color="gray", ls=":", label="Azar")], loc="lower right", fontsize=8, frameon=False)
fig.tight_layout()
guardar(fig, "F2_senal_vs_atajo")
print(F2.round(3).to_string(index=False))
''')

md(r"""
**F3.** Zenodo: radiografias al azar de cada clase (representantes del protocolo, sin las copias).
La osteopenia es casi siempre una placa frontal de las dos rodillas, girada por la aumentacion; la
normal y la osteoporosis son placas de una sola rodilla, en buena parte laterales u oblicuas.
""")

code(r'''
# ---------- F3) Zenodo: ejemplos de cada clase ----------
if CACHE_ONLY:
    print("CACHE_ONLY: F3 omitida.")
else:
    z = MAN[(MAN["dataset"] == "zenodo_rodilla") & (MAN["decision"] == "conservar")]
    clases = ["normal", "osteopenia", "osteoporosis"]
    N, FILAS = 8, 2                       # FILAS filas de N radiografias por clase
    fig, axs = plt.subplots(len(clases) * FILAS, N, figsize=(10, 7.8))
    for i, c in enumerate(clases):
        sel = z[z["etiqueta_final"] == c].sample(N * FILAS, random_state=SEED)
        for k, r in enumerate(sel.itertuples()):
            mostrar(axs[i * FILAS + k // N, k % N], r.dataset, r.path, "")
        axs[i * FILAS, 0].text(-0.08, 0.0, c, transform=axs[i * FILAS, 0].transAxes, rotation=90, va="center",
                               ha="right", fontsize=9)
    fig.suptitle("Zenodo: radiografias al azar de cada clase", fontsize=10)
    fig.tight_layout()
    guardar(fig, "F3_zenodo_por_clase")
''')

md(r"""
**F4.** Mendeley fxjm8fb6mw: ejemplos de los tres tamanos originales mas comunes. Las placas vienen en
formatos distintos (horizontales y verticales, de las dos rodillas o de una sola), y la imagen delata
casi perfectamente su tamano original.
""")

code(r'''
# ---------- F4) Mendeley rodilla: tamanos originales ----------
if CACHE_ONLY:
    print("CACHE_ONLY: F4 omitida.")
else:
    m = MAN[(MAN["dataset"] == "mendeley_rodilla") & (MAN["decision"] != "excluir_duplicado")].copy()
    m["tamano"] = ["%d×%d" % Image.open(ruta(r.dataset, r.path)).size[::-1] for r in m.itertuples()]
    comunes = m["tamano"].value_counts().head(3)
    N = 4
    fig, axs = plt.subplots(len(comunes), N, figsize=(9, 2.7 * len(comunes)), layout="constrained")
    for i, (t, n) in enumerate(comunes.items()):
        sel = m[m["tamano"] == t].sample(min(N, n), random_state=SEED)
        for j in range(N):
            axs[i, j].axis("off")
        for j, r in enumerate(sel.itertuples()):
            mostrar(axs[i, j], r.dataset, r.path, r.etiqueta_original)
        axs[i, 0].text(-0.08, 0.5, "%s (%d placas)" % (t, n), transform=axs[i, 0].transAxes, rotation=90,
                       va="center", ha="right", fontsize=8.5)
    fig.suptitle("Mendeley fxjm8fb6mw: los tres tamanos originales mas comunes (alto × ancho en pixeles)", fontsize=10)
    guardar(fig, "F4_mendeley_tamanos")
''')

md(r"""
## Actividad 4

**F5.** Embeddings de los tres datasets de cada region, sin armonizar, proyectados con t-SNE y
coloreados por dataset. Encima de cada panel, la exactitud de la sonda que adivina el dataset de origen
con el mismo modelo.
""")

code(r'''
# ---------- F5) Huella de origen: t-SNE por region ----------
from sklearn.manifold import TSNE


def leer_emb(ds):
    nombre = ("%s__identity__full__dedup.npz" % MODELO_TSNE if ds in SIN_PREFIJO
              else "%s__%s__identity__full__dedup.npz" % (ds, MODELO_TSNE))
    p = os.path.join(CACHE_DIR, nombre)
    if not os.path.exists(p):
        return None
    d = np.load(p, allow_pickle=True)
    X, paths = d["X"].astype(np.float32), np.array([str(x) for x in d["paths"]])
    excl = MAN[(MAN["dataset"] == ds) & MAN["split_original"].isin(SPLITS_EXCLUIDOS.get(ds, []))]["path"]
    keep = ~np.isin(paths, excl.values)
    return X[keep] / (np.linalg.norm(X[keep], axis=1, keepdims=True) + 1e-12)


def sonda_origen(region):
    p = os.path.join(CACHE_DIR, "sondas__%s_conjunto.csv" % region)
    if not os.path.exists(p):
        return None
    s = pd.read_csv(p)
    s = s[(s["Sonda"] == "huella") & (s["Modelo"] == MODELO_TSNE) & (s["Armonizacion"] == "identity")]
    return float(s["Exactitud_balanceada"].iloc[0]) if len(s) else None


rng = np.random.default_rng(SEED)
fig, axs = plt.subplots(1, 3, figsize=(12, 4.2))
paleta = ["#1f5aa6", "#d1495b", "#edae49"]
for ax, (reg, dss) in zip(axs, REGIONES.items()):
    Xs, ys = [], []
    for ds in dss:
        X = leer_emb(ds)
        if X is None:
            continue
        if len(X) > MAX_TSNE_POR_DATASET:
            X = X[rng.choice(len(X), MAX_TSNE_POR_DATASET, replace=False)]
        Xs.append(X)
        ys += [ds] * len(X)
    if not Xs:
        ax.set_title("%s: sin embeddings" % reg)
        continue
    X, ys = np.vstack(Xs), np.array(ys)
    Y = TSNE(n_components=2, perplexity=30, init="pca", random_state=SEED).fit_transform(X)
    for k, ds in enumerate(dss):
        m = ys == ds
        ax.scatter(Y[m, 0], Y[m, 1], s=4, alpha=0.6, color=paleta[k], label="%s (%d)" % (NOMBRE[ds], int(m.sum())))
    so = sonda_origen(reg)
    ax.set_title("%s%s" % (reg.capitalize(), "" if so is None else
                           (" — sonda de origen %.3f (azar 0,333)" % so).replace(".", ",")))
    ax.set_xticks([])
    ax.set_yticks([])
    ax.legend(fontsize=7, markerscale=3, frameon=False, loc="best")
fig.suptitle("Huella de origen: embeddings %s sin armonizar, coloreados por dataset" % MODELO_TSNE, fontsize=10)
fig.tight_layout()
guardar(fig, "F5_tsne_origen_por_region")
''')

md(r"""
## Actividad 5

**F6.** Similitud (correlacion fina, 128 px) de cada radiografia de Zenodo o Mendeley con sus mejores
candidatos, frente al modelo nulo (radiografias distintas de Mendeley). El umbral de copia es el
percentil 99 del nulo.
""")

code(r'''
# ---------- F6) Copias frente al modelo nulo ----------
E = pd.read_csv(os.path.join(CACHE_DIR, "dedup_rodilla_enlaces.csv"))
NULO = pd.read_csv(os.path.join(CACHE_DIR, "dedup_rodilla_nulo.csv"))["r_nulo"].values
UMBRAL = float(np.floor(np.quantile(NULO, 0.99) * 1000) / 1000)
bins = np.linspace(0.80, 1.0, 81)
fig, ax = plt.subplots(figsize=(7.5, 3.6))
ax.hist(np.clip(E["r_fino"], 0.80, 1.0), bins=bins, density=True, alpha=0.65, color="#1f5aa6",
        label="Candidatos de Zenodo y Mendeley (%d pares)" % len(E))
ax.hist(np.clip(NULO, 0.80, 1.0), bins=bins, density=True, alpha=0.65, color="#d1495b",
        label="Modelo nulo: radiografias distintas (%d)" % len(NULO))
ax.axvline(UMBRAL, color="black", ls="--", lw=1)
ax.text(UMBRAL - 0.002, ax.get_ylim()[1] * 0.92, ("umbral %.3f\n(p99 del nulo)" % UMBRAL).replace(".", ","), ha="right", fontsize=8)
ax.set_xlabel("Correlacion despues de girar y ampliar (valores bajo 0,80 se agrupan en 0,80)")
ax.set_ylabel("Densidad")
ax.set_title("Copias con giro arbitrario y zoom frente al modelo nulo")
ax.legend(fontsize=8, frameon=False, loc="upper left")
fig.tight_layout()
guardar(fig, "F6_similitud_vs_nulo")
print("Pares sobre el umbral: %d de %d | nulo sobre el umbral: %d de %d"
      % (int((E["r_fino"] >= UMBRAL).sum()), len(E), int((NULO >= UMBRAL).sum()), len(NULO)))
print("Figuras guardadas en", FIG_DIR)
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
                                       "language_info": {"name": "python"}, "colab": {"provenance": []}},
          "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
