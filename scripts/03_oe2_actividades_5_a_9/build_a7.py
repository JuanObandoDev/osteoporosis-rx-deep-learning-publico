"""Genera corpusArmonizado.ipynb (OE2 - Fase 2 - Actividad 7). Reutiliza las funciones de evaluacionArmonizacion.ipynb."""
import json, sys, uuid

ORIGEN = json.load(open("evaluacionArmonizacion.ipynb", encoding="utf-8"))


def celda_origen(inicio):
    hits = ["".join(c["source"]) for c in ORIGEN["cells"] if "".join(c["source"]).startswith(inicio)]
    assert len(hits) == 1, inicio
    return hits[0]


DESCARGA = celda_origen("# ---------- Descarga")
LECTURA = celda_origen("# ---------- Lectura")
LECTURA = LECTURA[:LECTURA.index("def ruta_base(")].rstrip() + "\n"
GEOMETRIA = celda_origen("# ---------- Geometria")
INTENS = celda_origen("# ---------- Intensidad")
INTENS = INTENS[:INTENS.index("def ajustar_intensidad(")] + INTENS[INTENS.index("def intensidad("):]

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Corpus armonizado, sin fuga entre particiones y balanceado

**Objetivo especifico 2 · Fase 2 (Preparacion de los datos) · Actividad 7 — Corpus armonizado, sin
fuga entre particiones y balanceado.**

Construye el corpus que usara la Fase 3 a partir de las imagenes **conservadas** en la Actividad 5 y
de la armonizacion elegida en la Actividad 6 para cada region:

| Region | Cadena (Actividad 6) |
|---|---|
| Rodilla | G0 + I0 (sin armonizar) |
| Cadera | G0 + I0 (sin armonizar) |
| Mandibula | G3 + I1 (region de interes y z-score por fuente) |

| Paso | Que hace |
|---|---|
| P1 | Tarea y etiqueta de cada imagen |
| P2 | Particiones 70 / 15 / 15 por grupo de particion (sin fuga), estratificadas por etiqueta y fuente. Kaggle conserva sus particiones originales; las imagenes sin etiqueta van solo a entrenamiento y validacion |
| P3 | Mendeley fxjm8fb6mw completo como **prueba externa** de osteoporosis |
| P4 | Pesos de muestreo por clase x fuente, solo en entrenamiento (no se elimina ninguna imagen) |
| P5 | Estadisticas de armonizacion (z-score de mandibula) ajustadas **solo con entrenamiento** |
| P6 | Imagenes armonizadas en PNG de 8 bits, lado mayor 1 024 px; un zip por region en Drive |
| P7 | Verificaciones, tablas, figura de distribucion y mosaico |

**Salidas en Drive** (`tesis_corpus/v1/`): `corpus_v1.csv`, `parametros_armonizacion.json`,
`corpus_resumen.csv`, `corpus_<region>.zip` y figuras. No necesita GPU.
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
# Cadena elegida en la Actividad 6 (se verifica contra armonizacion_seleccion.csv)
CADENA = {"rodilla": ("G0", "I0"), "cadera": ("G0", "I0"), "mandibula": ("G3", "I1")}

# --- Tareas ---
TAREA_DE = {"zenodo_rodilla": "osteoporosis_rodilla", "mendeley_rodilla": "osteoporosis_rodilla",
            "kaggle_rodilla_kl": "kl_rodilla", "fracatlas_cadera": "fractura_fracatlas",
            "pelvixnet_cadera": "fractura_pelvixnet", "dentex_mandibula": "diagnostico_dental"}
# --- Particiones ---
PROPORCION = {"entrenamiento": 0.70, "validacion": 0.15, "prueba": 0.15}
PROPORCION_SIN_ETIQUETA = {"entrenamiento": 0.85, "validacion": 0.15}
PRUEBA_EXTERNA = ["mendeley_rodilla"]           # dataset completo como prueba externa
PARTICIONES_ORIGINALES = {"kaggle_rodilla_kl": {"train": "entrenamiento", "val": "validacion", "test": "prueba"}}

# --- Imagenes ---
LADO_BASE = 1024            # lado mayor de la imagen (sin deformar), igual que en la Actividad 6
UMBRAL_RECORTE = 0.40       # solo lo usa la geometria G4 de rodilla (no elegida); se deja por consistencia
NYUL_PERCENTILES = [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99]
HILOS = 4

# --- Rutas ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
CORPUS_DRIVE = "/content/drive/MyDrive/tesis_corpus/" + VERSION_CORPUS
SALIDA_LOCAL = "tesis_corpus_" + VERSION_CORPUS
ZIPS_MANUALES = "/content/drive/MyDrive/tesis_datasets"

DESCARGAS = {
    "zenodo_rodilla": {"url": "https://zenodo.org/records/20053147/files/Knee_Osteoporosis_Dataset.zip?download=1",
                       "zip": "knee_dataset.zip", "dir": "knee_dataset"},
    "mendeley_rodilla": {"url": "https://data.mendeley.com/public-files/datasets/fxjm8fb6mw/files/"
                                "b7a95139-dfef-4db3-b3b9-e0a36315f334/file_downloaded",
                         "zip": "ds_mendeley_rodilla.zip", "dir": "ds_mendeley_rodilla"},
    "kaggle_rodilla_kl": {"kaggle": "shashwatwork/knee-osteoarthritis-dataset-with-severity",
                          "dir": "ds_kaggle_rodilla_kl"},
    "fracatlas_cadera": {"url": "https://ndownloader.figshare.com/files/65518038", "zip": "ds_fracatlas.zip",
                         "dir": "ds_fracatlas"},
    "mendeley_cadera": {"url": "https://data.mendeley.com/public-api/zip/zm6bxzhmfz/download/1",
                        "zip": "ds_mendeley_cadera.zip", "dir": "ds_mendeley_cadera"},
    "pelvixnet_cadera": {"url": "https://ndownloader.figshare.com/files/32862986", "zip": "ds_pelvixnet.zip",
                         "dir": "ds_pelvixnet"},
    "mendeley_mandibula_seg": {"url": "https://data.mendeley.com/public-api/zip/hxt48yk462/download/2",
                               "zip": "ds_mendeley_mandibula_seg.zip", "dir": "ds_mendeley_mandibula_seg"},
    "mendeley_panoramica": {"url": "https://data.mendeley.com/public-api/zip/73n3kz2k4k/download/3",
                            "zip": "ds_mendeley_panoramica.zip", "dir": "ds_mendeley_panoramica", "rar": True},
    "dentex_mandibula": {"zips": [("training_data", "https://zenodo.org/api/records/7812323/files/training_data.zip/content",
                                   "ds_dentex_train.zip"),
                                  ("validation_data", "https://zenodo.org/api/records/7812323/files/validation_data.zip/content",
                                   "ds_dentex_val.zip")],
                         "dir": "ds_dentex"},
}
REGION = None               # la usa la geometria; se fija region por region
''')

md(r"""
## Instalacion e imports
""")

code(r'''
import sys, os
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    !pip install -q scikit-image nibabel pydicom kagglehub
    if USE_DRIVE_CACHE:
        from google.colab import drive
        drive.mount("/content/drive")
        CACHE_DIR = DRIVE_CACHE_PATH
print("Cache:", CACHE_DIR)
''')

code(r'''
import re, zipfile, shutil, subprocess, time, hashlib, json, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
from skimage import exposure
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
rng = np.random.default_rng(SEED)
for d in (CORPUS_DRIVE, SALIDA_LOCAL):
    os.makedirs(d, exist_ok=True)
''')

md(r"""
## P1. Tareas y etiquetas
""")

code(r'''
# ---------- P1) Tareas y etiquetas ----------
MAN = pd.read_csv(os.path.join(CACHE_DIR, "manifiesto_dedup.csv"), dtype=str)
C = MAN[MAN["decision"] == "conservar"].copy().reset_index(drop=True)
C["clave"] = C["dataset"] + "::" + C["path"]
C["tarea"] = C["dataset"].map(TAREA_DE).fillna("sin_etiqueta")
C["etiqueta"] = C["etiqueta_final"]
dent = C["dataset"] == "dentex_mandibula"
C.loc[dent & (C["etiqueta_final"] == "desconocido"), "tarea"] = "sin_etiqueta"
C.loc[C["tarea"] == "sin_etiqueta", "etiqueta"] = ""

# verificacion contra la Actividad 6
p = os.path.join(CACHE_DIR, "armonizacion_seleccion.csv")
if os.path.exists(p):
    sel = pd.read_csv(p).set_index("region")
    for reg, (G, I) in CADENA.items():
        if reg in sel.index and (sel.loc[reg, "geometria"], sel.loc[reg, "intensidad"]) != (G, I):
            raise ValueError("La cadena de %s no coincide con armonizacion_seleccion.csv" % reg)
    print("Cadenas verificadas contra armonizacion_seleccion.csv")
print("Imagenes conservadas:", len(C))
print(C.groupby(["tarea", "dataset"]).size().rename(index=NOMBRE, level=1).to_string())
''')

md(r"""
## P2–P3. Particiones sin fuga

1. Mendeley rodilla va completo a **prueba externa**; Kaggle conserva sus particiones originales.
2. El resto de las imagenes con etiqueta se reparte 70 / 15 / 15 **por grupo de particion**, dentro de
   cada tarea y estratificando por etiqueta y fuente.
3. Las imagenes sin etiqueta heredan la particion de su grupo si ya tiene una (por ejemplo, una
   panoramica de DENTEX sin diagnostico que es casi-duplicado de una con diagnostico que quedo en prueba:
   si fuera a entrenamiento habria fuga); si no, van 85 / 15 a entrenamiento y validacion.

Cualquier grupo que toque una particion fija la arrastra completo, para que nunca quede repartido.
""")

code(r'''
# ---------- P2-P3) Particiones ----------
C["particion"] = None
PART_GRUPO = {}


def fijar(grupo, part):
    if grupo in PART_GRUPO and PART_GRUPO[grupo] != part:
        raise ValueError("Grupo %s con dos particiones fijas" % grupo)
    PART_GRUPO[grupo] = part


for ds in PRUEBA_EXTERNA:
    for g in C.loc[C["dataset"] == ds, "grupo_particion"]:
        fijar(g, "prueba_externa")
for ds, mapa in PARTICIONES_ORIGINALES.items():
    sub = C[C["dataset"] == ds]
    for g, s in zip(sub["grupo_particion"], sub["split_original"]):
        fijar(g, mapa[s])


def repartir(df, proporcion):
    """Reparte los grupos de `df` sin particion, estratificando por la columna 'estrato' (por grupo)."""
    libres = df[~df["grupo_particion"].isin(PART_GRUPO)]
    grupos = libres.groupby("grupo_particion")["estrato"].first()
    for estrato, gs in grupos.groupby(grupos):
        ids = list(gs.index)
        rng.shuffle(ids)
        n = len(ids)
        cortes, acum = {}, 0
        for part, f in list(proporcion.items())[1:]:
            k = int(round(f * n)) if n >= 3 else 0
            cortes[part] = ids[acum:acum + k]
            acum += k
        for g in ids[acum:]:
            PART_GRUPO[g] = list(proporcion)[0]
        for part, gs_ in cortes.items():
            for g in gs_:
                PART_GRUPO[g] = part


C["estrato"] = C["tarea"] + "|" + C["dataset"] + "|" + C["etiqueta"].fillna("")
dx = C["tarea"] == "diagnostico_dental"          # multietiqueta: se estratifica por caries e impactado
C.loc[dx, "estrato"] = ("diagnostico_dental|caries=" + C.loc[dx, "etiqueta"].str.contains("Caries").astype(str)
                        + "|impactado=" + C.loc[dx, "etiqueta"].str.contains("Impacted").astype(str))
for t in sorted(set(C["tarea"]) - {"sin_etiqueta"}):
    repartir(C[C["tarea"] == t], PROPORCION)
sin = C[C["tarea"] == "sin_etiqueta"].copy()
sin["estrato"] = "sin_etiqueta|" + sin["dataset"]
repartir(sin, PROPORCION_SIN_ETIQUETA)
C["particion"] = C["grupo_particion"].map(PART_GRUPO)
assert C["particion"].notna().all()
print(pd.crosstab([C["tarea"], C["dataset"].map(NOMBRE)], C["particion"]).reindex(
    columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0).to_string())
n_her = int(((C["tarea"] == "sin_etiqueta") & (C["particion"] == "prueba")).sum())
print()
print("Imagenes sin etiqueta en prueba por pertenecer al grupo de una imagen etiquetada de prueba:", n_her)
''')

md(r"""
## P4. Pesos de muestreo (solo entrenamiento)

En cada tarea, cada clase pesa lo mismo y, dentro de cada clase, cada fuente tambien:
`peso = n_entrenamiento / (n_clases x n_fuentes_de_la_clase x n_de_la_celda)`. Validacion y prueba
conservan su distribucion natural (sin peso). En el diagnostico dental (multietiqueta) y en las
imagenes sin etiqueta el peso es 1; el desbalance de cada diagnostico se compensa en la Fase 3 con un
peso por etiqueta.
""")

code(r'''
# ---------- P4) Pesos ----------
C["peso_muestreo"] = np.nan
tr = C["particion"] == "entrenamiento"
for t in sorted(set(C["tarea"])):
    m = tr & (C["tarea"] == t)
    if t in ("sin_etiqueta", "diagnostico_dental"):
        C.loc[m, "peso_muestreo"] = 1.0
        continue
    sub = C[m]
    celdas = sub.groupby(["etiqueta", "dataset"]).size()
    k = sub["etiqueta"].nunique()
    fuentes = sub.groupby("etiqueta")["dataset"].nunique()
    C.loc[m, "peso_muestreo"] = [len(sub) / (k * fuentes[e] * celdas[(e, ds)])
                                 for e, ds in zip(sub["etiqueta"], sub["dataset"])]
r = C[tr & ~C["tarea"].isin(["sin_etiqueta", "diagnostico_dental"])]
print("Peso total por clase en entrenamiento (debe ser igual dentro de cada tarea):")
print(r.groupby(["tarea", "etiqueta"])["peso_muestreo"].sum().round(1).to_string())
''')

md(r"""
## Lectura, geometria e intensidad (mismas funciones que la Actividad 6)
""")

code(DESCARGA)
code(LECTURA)
code(GEOMETRIA)
code(INTENS)

md(r"""
## P5. Estadisticas de armonizacion solo con entrenamiento

El z-score por fuente (mandibula) usa la media y el desvio de cada dataset calculados sobre el
contenido de sus imagenes de **entrenamiento**, despues de aplicar la geometria. Se guardan para aplicar
lo mismo a validacion, prueba e imagenes nuevas.
""")

code(r'''
# ---------- P5) Rutas reales y parametros ----------
RUTA = {}
for reg, dss in REGIONES.items():
    for ds in dss:
        sub = C[C["dataset"] == ds]
        if len(sub):
            RUTA.update(dict(zip(sub["clave"], resolver(ds, list(sub["path"])))))
faltan = [c for c in C["clave"] if RUTA.get(c) is None]
if faltan:
    raise FileNotFoundError("%d imagenes no aparecen (p. ej. %s)" % (len(faltan), faltan[0]))


def imagen_base(c):
    return reducir(load_gray(RUTA[c]), LADO_BASE)


PARAMS = {"version": VERSION_CORPUS, "lado_base": LADO_BASE, "regiones": {}}
for reg, (G, I) in CADENA.items():
    REGION = reg
    info = {"geometria": G, "intensidad": I, "rellenar_a_cuadrado": G != "G0"}
    if I == "I1":
        stats = {}
        for ds in REGIONES[reg]:
            claves = C[(C["dataset"] == ds) & (C["particion"] == "entrenamiento")]["clave"]
            s, s2, n = 0.0, 0.0, 0
            for c in tqdm(list(claves), desc="z-score %s" % NOMBRE[ds], leave=False):
                a, _, _ = geometria(imagen_base(c), G)
                v = a[mascara_contenido(a)].astype(np.float64)
                s, s2, n = s + v.sum(), s2 + (v ** 2).sum(), n + v.size
            mu = s / max(n, 1)
            stats[ds] = (float(mu), float(np.sqrt(max(s2 / max(n, 1) - mu ** 2, 0)) + 1e-8))
            print("  %-13s media %.2f desvio %.2f (con %d imagenes de entrenamiento)" % (NOMBRE[ds], *stats[ds], len(claves)))
        info["zscore_por_fuente"] = stats
    PARAMS["regiones"][reg] = info
with open(os.path.join(CORPUS_DRIVE, "parametros_armonizacion.json"), "w", encoding="utf-8") as f:
    json.dump(PARAMS, f, indent=2, ensure_ascii=False)
print(json.dumps(PARAMS, indent=1)[:1500])
''')

md(r"""
## P6. Imagenes armonizadas

Cada imagen se lee, se reduce a 1 024 px de lado mayor, se le aplica la cadena de su region y se guarda
como PNG de 8 bits. Se escribe primero en el disco de Colab (mucho mas rapido que miles de archivos en
Drive) y al final se sube un zip por region. Si la sesion se corta, al reejecutar solo se procesan las
que faltan.
""")

code(r'''
# ---------- P6) Escribir el corpus ----------
def ruta_salida(fila):
    return os.path.join(fila.region, fila.dataset, hashlib.md5(fila.clave.encode()).hexdigest()[:16] + ".png")


C["ruta_armonizada"] = [ruta_salida(f) for f in C.itertuples()]


def escribir(fila):
    destino = os.path.join(SALIDA_LOCAL, fila.ruta_armonizada)
    if os.path.exists(destino):
        return
    G, I = CADENA[fila.region]
    aj = {"zscore": PARAMS["regiones"][fila.region].get("zscore_por_fuente")}
    a, rellenar, _ = geometria(imagen_base(fila.clave), G)
    u8 = intensidad(a, mascara_contenido(a), I, aj, fila.dataset)
    img = a_cuadrado(u8) if rellenar else u8
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    Image.fromarray(img).save(destino, optimize=True)


for reg in REGIONES:
    REGION = reg
    filas = list(C[C["region"] == reg].itertuples())
    with ThreadPoolExecutor(HILOS) as ex:
        list(tqdm(ex.map(escribir, filas), total=len(filas), desc="Corpus %s" % reg))
    zp = os.path.join(SALIDA_LOCAL, "corpus_%s.zip" % reg)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        for f in filas:
            z.write(os.path.join(SALIDA_LOCAL, f.ruta_armonizada), f.ruta_armonizada)
    shutil.copy(zp, os.path.join(CORPUS_DRIVE, os.path.basename(zp)))
    print("%-10s %6d imagenes | zip %.0f MB -> %s" % (reg, len(filas), os.path.getsize(zp) / 1e6, CORPUS_DRIVE))
''')

md(r"""
## P7. Verificacion y exportacion
""")

code(r'''
# ---------- P7a) Verificaciones ----------
chk = {
    "ningun grupo de particion esta en dos particiones": bool(C.groupby("grupo_particion")["particion"].nunique().le(1).all()),
    "Mendeley rodilla completo en prueba externa": bool((C.loc[C["dataset"] == "mendeley_rodilla", "particion"] == "prueba_externa").all()),
    "Kaggle conserva sus particiones originales": bool((C.loc[C["dataset"] == "kaggle_rodilla_kl", "particion"]
                                                       == C.loc[C["dataset"] == "kaggle_rodilla_kl", "split_original"].map(
                                                           PARTICIONES_ORIGINALES["kaggle_rodilla_kl"])).all()),
    "sin etiqueta en prueba solo si su grupo tiene una imagen etiquetada en prueba": bool(
        C[(C["tarea"] == "sin_etiqueta") & C["particion"].isin(["prueba", "prueba_externa"])]["grupo_particion"].isin(
            C[(C["tarea"] != "sin_etiqueta") & C["particion"].isin(["prueba", "prueba_externa"])]["grupo_particion"]).all()),
    "pesos solo en entrenamiento": bool(C.loc[C["particion"] != "entrenamiento", "peso_muestreo"].isna().all()
                                        and C.loc[C["particion"] == "entrenamiento", "peso_muestreo"].notna().all()),
    "cada imagen tiene su archivo armonizado": all(os.path.exists(os.path.join(SALIDA_LOCAL, r)) for r in C["ruta_armonizada"]),
}
for k, v in chk.items():
    print(("OK    " if v else "FALLA ") + k)
if not all(chk.values()):
    raise AssertionError("Alguna verificacion fallo; revisar antes de usar el corpus.")
''')

code(r'''
# ---------- P7b) Resumen, figura y mosaico ----------
ORDEN_P = ["entrenamiento", "validacion", "prueba", "prueba_externa"]
RES = (C.groupby(["region", "tarea", "dataset", "etiqueta", "particion"]).size().unstack(fill_value=0)
       .reindex(columns=ORDEN_P, fill_value=0))
RES["total"] = RES.sum(axis=1)
with pd.option_context("display.width", 200, "display.max_rows", 200):
    print(RES.rename(index=NOMBRE, level=2).to_string())

tareas = [t for t in sorted(set(C["tarea"])) if t != "diagnostico_dental"] + ["diagnostico_dental"]
fig, axs = plt.subplots(1, len(tareas), figsize=(3.2 * len(tareas), 3.6))
for ax, t in zip(np.atleast_1d(axs), tareas):
    sub = C[C["tarea"] == t]
    if t == "diagnostico_dental":
        sub = sub.assign(etiqueta=np.where(sub["etiqueta"].str.contains("Caries"), "con caries", "sin caries"))
    if t == "sin_etiqueta":
        sub = sub.assign(etiqueta=sub["dataset"].map(NOMBRE))
    tab = pd.crosstab(sub["particion"], sub["etiqueta"]).reindex([p for p in ORDEN_P if p in set(sub["particion"])])
    tab.plot(kind="bar", stacked=True, ax=ax, width=0.7, legend=True)
    ax.set_title(t.replace("_", " "), fontsize=9)
    ax.set_xlabel("")
    ax.tick_params(axis="x", labelrotation=30, labelsize=7)
    ax.legend(fontsize=6, frameon=False)
fig.suptitle("Corpus %s: imagenes por particion y etiqueta" % VERSION_CORPUS, fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(CORPUS_DRIVE, "corpus_distribucion.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()

ej = pd.concat([C[C["dataset"] == ds].sample(min(4, int((C["dataset"] == ds).sum())), random_state=SEED)
                for dss in REGIONES.values() for ds in dss])
fig, axs = plt.subplots(len(ej) // 4, 4, figsize=(8, 2 * len(ej) // 4))
for ax, r in zip(axs.ravel(), ej.itertuples()):
    ax.imshow(Image.open(os.path.join(SALIDA_LOCAL, r.ruta_armonizada)), cmap="gray", vmin=0, vmax=255)
    ax.set_title("%s · %s" % (NOMBRE[r.dataset], r.particion), fontsize=7)
    ax.axis("off")
fig.suptitle("Corpus %s: muestra de imagenes armonizadas" % VERSION_CORPUS, fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(CORPUS_DRIVE, "corpus_muestra.png"), dpi=120, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- P7c) Exportacion ----------
COLS = ["dataset", "region", "path", "ruta_armonizada", "tarea", "etiqueta", "grupo_particion", "particion",
        "peso_muestreo", "split_original", "lote", "subconjunto"]
C[COLS].to_csv(os.path.join(CORPUS_DRIVE, "corpus_%s.csv" % VERSION_CORPUS), index=False)
RES.to_csv(os.path.join(CORPUS_DRIVE, "corpus_resumen.csv"))
print("Corpus %s: %d imagenes | %s" % (VERSION_CORPUS, len(C), C["particion"].value_counts().to_dict()))
print("Guardado en", CORPUS_DRIVE, ": corpus_%s.csv, corpus_resumen.csv, parametros_armonizacion.json," % VERSION_CORPUS)
print("corpus_<region>.zip (rutas de ruta_armonizada dentro del zip), corpus_distribucion.png y corpus_muestra.png")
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
