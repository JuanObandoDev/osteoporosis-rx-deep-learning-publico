"""Genera documentacionCorpus.ipynb (OE2 - Fase 2 - Actividad 9)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


CARGAR_PY = r'''"""Carga y verificacion del corpus de la tesis (OE2, Actividad 9).

Uso en la Fase 3:
    from cargar_corpus import cargar_corpus, particiones
    df, info = cargar_corpus("/content/drive/MyDrive/tesis_corpus/v1", tarea="osteoporosis_rodilla")
    p = particiones(df)                 # {"entrenamiento": ..., "validacion": ..., "prueba": ..., ...}
    politica = info["politica_aumento"]["regiones"]["rodilla"]

cargar_corpus verifica las sumas SHA-256 de los archivos de la version y que ningun grupo de particion
este en dos particiones; con verificar_imagenes=True tambien verifica cada imagen dentro de los zips.
"""
import glob
import hashlib
import json
import os
import zipfile

import pandas as pd

PARTICIONES = ["entrenamiento", "validacion", "prueba", "prueba_externa"]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_archivo(ruta, bloque=1 << 20):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(bloque), b""):
            h.update(trozo)
    return h.hexdigest()


def leer_version(carpeta):
    vs = sorted(glob.glob(os.path.join(carpeta, "version_*.json")))
    if len(vs) != 1:
        raise FileNotFoundError("Se esperaba un version_*.json en %s (hay %d)" % (carpeta, len(vs)))
    with open(vs[0], encoding="utf-8") as f:
        return json.load(f)


def verificar(carpeta, verificar_imagenes=False):
    """Compara la carpeta con checksums_<version>.csv. Devuelve la lista de problemas (vacia si todo coincide)."""
    v = leer_version(carpeta)["version"]
    ck = pd.read_csv(os.path.join(carpeta, "checksums_%s.csv" % v))
    problemas = []
    for r in ck[ck["tipo"] == "archivo"].itertuples():
        p = os.path.join(carpeta, r.archivo)
        if not os.path.exists(p):
            problemas.append("falta " + r.archivo)
        elif sha256_archivo(p) != r.sha256:
            problemas.append("cambio " + r.archivo)
    if verificar_imagenes:
        img = ck[ck["tipo"] == "imagen"]
        for zp, sub in img.groupby(img["archivo"].str.split("::").str[0]):
            esperado = dict(zip(sub["archivo"].str.split("::").str[1], sub["sha256"]))
            with zipfile.ZipFile(os.path.join(carpeta, zp)) as z:
                presentes = set(z.namelist())
                for nombre, h in esperado.items():
                    if nombre not in presentes:
                        problemas.append("falta %s::%s" % (zp, nombre))
                    elif sha256_bytes(z.read(nombre)) != h:
                        problemas.append("cambio %s::%s" % (zp, nombre))
                for nombre in presentes - set(esperado):
                    problemas.append("sobra %s::%s" % (zp, nombre))
    return problemas


def cargar_corpus(carpeta, tarea=None, verificar_archivos=True, verificar_imagenes=False):
    """Devuelve (df, info). df: el corpus (filtrado por tarea si se indica). info: version, parametros de
    armonizacion y politica de aumento. Lanza un error si la verificacion falla o si hay fuga."""
    version = leer_version(carpeta)
    if verificar_archivos or verificar_imagenes:
        problemas = verificar(carpeta, verificar_imagenes)
        if problemas:
            raise ValueError("El corpus no coincide con la version %s: %s" % (version["version"], problemas[:10]))
    df = pd.read_csv(os.path.join(carpeta, "corpus_%s.csv" % version["version"]), dtype=str)
    df["peso_muestreo"] = pd.to_numeric(df["peso_muestreo"])
    fuga = df.groupby("grupo_particion")["particion"].nunique()
    if (fuga > 1).any():
        raise ValueError("Hay %d grupos de particion en mas de una particion" % int((fuga > 1).sum()))
    if tarea is not None:
        df = df[df["tarea"] == tarea].reset_index(drop=True)
    with open(os.path.join(carpeta, "parametros_armonizacion.json"), encoding="utf-8") as f:
        armonizacion = json.load(f)
    with open(os.path.join(carpeta, "politica_aumento.json"), encoding="utf-8") as f:
        aumento = json.load(f)
    return df, {"version": version, "parametros_armonizacion": armonizacion, "politica_aumento": aumento}


def particiones(df):
    return {p: df[df["particion"] == p].reset_index(drop=True) for p in PARTICIONES if (df["particion"] == p).any()}
'''

md(r"""
# Documentacion y versionado del corpus

**Objetivo especifico 2 · Fase 2 (Preparacion de los datos) · Actividad 9 — Documentacion y
versionado del corpus.**

Deja el corpus v1 documentado y verificable. Escribe en `tesis_corpus/v1/`:

| Archivo | Contenido |
|---|---|
| `cargar_corpus.py` | Carga el corpus para la Fase 3 verificando sumas SHA-256 y que no haya fuga |
| `checksums_v1.csv` | SHA-256 de cada archivo de la version y de cada imagen dentro de los zips |
| `version_v1.json` | Version, fecha, semilla, notebooks y commits que la generaron, parametros clave, conteos y huellas de las entradas |
| `LEEME_corpus_v1.md` | Ficha del corpus (esquema *Datasheets for Datasets*): motivacion, composicion, origen y licencias, preparacion, usos, limitaciones y mantenimiento |
| `CHANGELOG.md` | Registro de versiones |

**Regla de versionado:** la carpeta v1 no se modifica. Cualquier cambio en los datos, las particiones,
la armonizacion o el aumento crea `tesis_corpus/v2/` con su propia ficha, sumas y entrada en el
registro. No necesita GPU.
""")

md(r"""
## Configuracion
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
VERSION = "v1"
SEED = 42
FECHA = "2026-10-09"
CORPUS_DRIVE = "/content/drive/MyDrive/tesis_corpus/" + VERSION
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
USE_DRIVE_CACHE = True

# Notebooks que generaron el corpus y el commit del repositorio en que quedaron
NOTEBOOKS = {
    "protocoloDeduplicacion.ipynb (Actividad 5)": "d972ad2bcb96f80bfef15a1fc180616709859b77",
    "evaluacionArmonizacion.ipynb (Actividad 6)": "e687b5899aa3302b0994c47b61ccbcef4ba583df",
    "corpusArmonizado.ipynb (Actividad 7)": "9dbd87c114178cc0670f76857553a8c1b33fdf23",
    "aumentoDatos.ipynb (Actividad 8)": "c06d13b6828dfa7d41cea4bf3d2d6bd46d58373f",
    "documentacionCorpus.ipynb (Actividad 9)": "este notebook",
}
# Origen de cada dataset (licencias consultadas en las API de cada repositorio el 2026-10-09)
ORIGEN = [
    ("Rodilla", "Multi-Class Knee Osteoporosis X-ray Dataset", "Zenodo 20053147", "10.5281/zenodo.20053147", "CC BY 4.0", "Sangula (2026)"),
    ("Rodilla", "Knee X-ray Osteoporosis Database", "Mendeley Data fxjm8fb6mw v2", "10.17632/fxjm8fb6mw.2", "CC BY 4.0", "Majeed Wani y Arora (2021)"),
    ("Rodilla", "Knee Osteoarthritis Dataset with Severity Grading", "Kaggle (shashwatwork)", "origen: 10.17632/56rmx5bjcr.1 (Chen, 2018; datos del estudio OAI)", "CC BY 4.0", "Tiwari; Chen (2018)"),
    ("Cadera", "FracAtlas (subconjunto de cadera)", "figshare 22363012", "10.6084/m9.figshare.22363012", "CC BY 4.0", "Abedeen et al. (2023)"),
    ("Cadera", "X-ray images of the hip joints", "Mendeley Data zm6bxzhmfz v1", "10.17632/zm6bxzhmfz.1", "CC BY 4.0", "Gut (2021)"),
    ("Cadera", "Pelvic X-ray images for PelviXNet model", "figshare 17185814", "10.34747/f06m-m978", "CC BY 4.0", "Cheng, Wang y Liao (2022)"),
    ("Mandibula", "Panoramic Dental X-rays With Segmented Mandibles", "Mendeley Data hxt48yk462 v2", "10.17632/hxt48yk462.2", "CC BY-NC 3.0 (solo uso no comercial)", "Abdi y Kasaei (2020)"),
    ("Mandibula", "Panoramic Dental Xray Dataset", "Mendeley Data 73n3kz2k4k v3", "10.17632/73n3kz2k4k.3", "CC BY 4.0", "Brahmi, Jdey y Drira (2025)"),
    ("Mandibula", "DENTEX (Dental Enumeration and Diagnosis on Panoramic X-rays)", "Zenodo 7812323", "10.5281/zenodo.7812323", "CC BY 4.0", "Sezgin Er (2023)"),
]
DATASET_ID = ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl", "fracatlas_cadera", "mendeley_cadera",
              "pelvixnet_cadera", "mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"]
''')

code(r'''
import sys, os
if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
import json, zipfile, hashlib, glob
import numpy as np
import pandas as pd
from tqdm.auto import tqdm
print("Corpus:", CORPUS_DRIVE)
''')

md(r"""
## Carga y verificacion para la Fase 3 (`cargar_corpus.py`)
""")

code("CARGAR_PY = r'''" + CARGAR_PY + "'''\n" + r'''_ns = {}
exec(CARGAR_PY, _ns)                       # las mismas funciones que quedan en cargar_corpus.py
verificar, cargar_corpus, particiones = _ns["verificar"], _ns["cargar_corpus"], _ns["particiones"]
sha256_archivo, sha256_bytes = _ns["sha256_archivo"], _ns["sha256_bytes"]
with open(os.path.join(CORPUS_DRIVE, "cargar_corpus.py"), "w", encoding="utf-8") as f:
    f.write(CARGAR_PY)
print("cargar_corpus.py guardado")
''')

md(r"""
## Sumas de verificacion

SHA-256 de cada archivo de datos de la version (zips, CSV, JSON, codigo y figuras) y de cada imagen
dentro de los zips. La documentacion (`LEEME`, `CHANGELOG`, `version_v1.json`) no entra: `version_v1.json`
lleva a su vez la suma de `checksums_v1.csv`.
""")

code(r'''
# ---------- Sumas ----------
NO_ENTRA = {"checksums_%s.csv" % VERSION, "version_%s.json" % VERSION, "LEEME_corpus_%s.md" % VERSION, "CHANGELOG.md"}
filas = []
for p in sorted(glob.glob(os.path.join(CORPUS_DRIVE, "*"))):
    nombre = os.path.basename(p)
    if os.path.isfile(p) and nombre not in NO_ENTRA:
        filas.append({"archivo": nombre, "tipo": "archivo", "bytes": os.path.getsize(p), "sha256": sha256_archivo(p)})
for zp in sorted(glob.glob(os.path.join(CORPUS_DRIVE, "corpus_*.zip"))):
    with zipfile.ZipFile(zp) as z:
        for n in tqdm(sorted(z.namelist()), desc=os.path.basename(zp), leave=False):
            if not n.endswith("/"):
                b = z.read(n)
                filas.append({"archivo": "%s::%s" % (os.path.basename(zp), n), "tipo": "imagen", "bytes": len(b),
                              "sha256": sha256_bytes(b)})
CK = pd.DataFrame(filas)
CK_CSV = os.path.join(CORPUS_DRIVE, "checksums_%s.csv" % VERSION)
CK.to_csv(CK_CSV, index=False)
print(CK.groupby("tipo").agg(n=("archivo", "size"), megabytes=("bytes", lambda s: round(s.sum() / 1e6, 1))).to_string())
print(CK[CK["tipo"] == "archivo"][["archivo", "bytes"]].to_string(index=False))
''')

md(r"""
## Ficha de version
""")

code(r'''
# ---------- version_v1.json ----------
C = pd.read_csv(os.path.join(CORPUS_DRIVE, "corpus_%s.csv" % VERSION), dtype=str)
with open(os.path.join(CORPUS_DRIVE, "parametros_armonizacion.json"), encoding="utf-8") as f:
    ARM = json.load(f)
with open(os.path.join(CORPUS_DRIVE, "politica_aumento.json"), encoding="utf-8") as f:
    AUM = json.load(f)
n_img = int((CK["tipo"] == "imagen").sum())
assert n_img == len(C), "El numero de imagenes en los zips (%d) no coincide con el CSV (%d)" % (n_img, len(C))

entradas = {}
for nombre in ("manifiesto_dedup.csv", "armonizacion_seleccion.csv", "dedup_rodilla_enlaces.csv", "dedup_rodilla_nulo.csv"):
    p = os.path.join(CACHE_DIR, nombre)
    if os.path.exists(p):
        entradas[nombre] = sha256_archivo(p)

VER = {
    "version": VERSION, "fecha": FECHA, "semilla": SEED,
    "notebooks": NOTEBOOKS,
    "parametros": {
        "deduplicacion": {"duplicado_confirmado": "correlacion >= 0,97 en 64 px y confirmacion a 224 px",
                          "copia_con_giro_y_zoom (rodilla)": "correlacion fina >= 0,977 (p99 del modelo nulo)",
                          "conflictos": "se excluye el grupo completo"},
        "armonizacion": {r: "%s + %s" % (v["geometria"], v["intensidad"]) for r, v in ARM["regiones"].items()},
        "particiones": {"proporcion": "70 / 15 / 15 por grupo de particion, estratificada por etiqueta y fuente",
                        "kaggle": "particiones originales", "prueba_externa": "mendeley_rodilla completo"},
        "pesos": "clase x fuente, solo en entrenamiento",
        "aumento": {r: v["nivel"] for r, v in AUM["regiones"].items()},
    },
    "conteos": {
        "imagenes": len(C),
        "por_particion": C["particion"].value_counts().to_dict(),
        "por_tarea": C["tarea"].value_counts().to_dict(),
    },
    "entradas_sha256": entradas,
    "checksums_sha256": sha256_archivo(CK_CSV),
}
with open(os.path.join(CORPUS_DRIVE, "version_%s.json" % VERSION), "w", encoding="utf-8") as f:
    json.dump(VER, f, indent=2, ensure_ascii=False)
print(json.dumps(VER, indent=2, ensure_ascii=False))
''')

md(r"""
## Ficha del corpus y registro de cambios
""")

code(r'''
# ---------- LEEME_corpus_v1.md ----------
def tabla_md(df):
    cols = [str(c) for c in df.columns]
    lineas = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    lineas += ["| " + " | ".join(str(v) for v in fila) + " |" for fila in df.itertuples(index=False)]
    return "\n".join(lineas)


def miles(n):
    return "{:,}".format(int(n)).replace(",", " ")


ORDEN_P = ["entrenamiento", "validacion", "prueba", "prueba_externa"]
comp = (C.groupby(["region", "dataset", "tarea", "particion"]).size().unstack(fill_value=0)
        .reindex(columns=ORDEN_P, fill_value=0))
comp["total"] = comp.sum(axis=1)
comp = comp.reset_index()
comp = comp.set_index("dataset").loc[[d for d in DATASET_ID if d in set(comp["dataset"])]].reset_index()
for c in ORDEN_P + ["total"]:
    comp[c] = comp[c].map(miles)
comp = comp[["region", "dataset", "tarea"] + ORDEN_P + ["total"]]
osteo = C[C["tarea"] == "osteoporosis_rodilla"].groupby(["particion", "etiqueta"]).size().unstack(fill_value=0)
osteo = osteo.reindex([p for p in ORDEN_P if p in osteo.index]).reset_index()
origen = pd.DataFrame(ORIGEN, columns=["Region", "Dataset", "Repositorio", "DOI", "Licencia", "Autoria"])
por_part = {p: miles(C["particion"].value_counts().get(p, 0)) for p in ORDEN_P}

LEEME = f"""# Corpus {VERSION} — radiografias de rodilla, cadera y mandibula

Corpus de la tesis *Comparacion de modelos de Deep Learning y metodos clinicos para la deteccion temprana
de osteoporosis en radiografias mediante armonizacion de datos e IA explicable (XAI)* (Ingenieria de
Sistemas, Universidad CESMAG). Construido en el objetivo especifico 2, Fase 2 (actividades 5 a 9).
Version {VERSION}, {FECHA}.

## 1. Motivacion
Reunir, sin duplicados ni fuga entre particiones, las radiografias publicas de tres regiones (rodilla,
cadera y mandibula) para entrenar y comparar modelos de aprendizaje profundo en la Fase 3. Solo la
rodilla trae etiqueta de osteoporosis; cadera y mandibula aportan tareas relacionadas (fractura,
diagnostico dental) y material sin etiqueta para preentrenamiento.

## 2. Composicion
{miles(len(C))} imagenes: entrenamiento {por_part['entrenamiento']}, validacion {por_part['validacion']},
prueba {por_part['prueba']} y prueba externa {por_part['prueba_externa']}.

{tabla_md(comp)}

Osteoporosis de rodilla por particion y clase:

{tabla_md(osteo)}

**Archivos.** `corpus_{VERSION}.csv` (una fila por imagen), `corpus_<region>.zip` (imagenes PNG de 8 bits,
lado mayor 1 024 px), `parametros_armonizacion.json`, `politica_aumento.json`, `aumento.py`,
`cargar_corpus.py`, `checksums_{VERSION}.csv`, `version_{VERSION}.json` y figuras.

**Columnas de `corpus_{VERSION}.csv`:** `dataset`, `region`; `path` (ruta original en el dataset
descargado); `ruta_armonizada` (ruta dentro del zip de la region); `tarea` (osteoporosis_rodilla,
kl_rodilla, fractura_fracatlas, fractura_pelvixnet, diagnostico_dental o sin_etiqueta); `etiqueta` (en
diagnostico_dental, los diagnosticos separados por punto y coma); `grupo_particion` (unidad que nunca se
separa: radiografia, sus copias y casi-duplicados y, en Kaggle, el paciente); `particion`;
`peso_muestreo` (solo en entrenamiento); `split_original`, `lote` (partes de 73n3kz2k4k) y `subconjunto`
(DENTEX).

## 3. Origen y licencias
{tabla_md(origen)}

Mendeley hxt48yk462 tiene licencia CC BY-NC 3.0: el corpus se usa solo con fines de investigacion no
comercial. Quien use el corpus debe citar los datasets de origen.

## 4. Preparacion
1. **Deduplicacion y conflictos (Actividad 5).** Duplicados por correlacion de pixeles (>= 0,97); en
   rodilla, ademas, copias con giro arbitrario y zoom (umbral 0,977, percentil 99 de un modelo nulo).
   Se conserva un representante por radiografia y se excluye completo todo grupo con etiquetas
   distintas. Kaggle: unidad por rodilla y paciente; se excluye auto_test.
2. **Armonizacion (Actividad 6).** Rodilla y cadera sin armonizar (G0 + I0); mandibula, region de interes
   dental y z-score por fuente (G3 + I1), ajustado solo con entrenamiento.
3. **Particiones y balanceo (Actividad 7).** 70 / 15 / 15 por grupo de particion, estratificada por
   etiqueta y fuente; Kaggle con sus particiones originales; Mendeley fxjm8fb6mw completo como prueba
   externa de osteoporosis; pesos por clase x fuente en entrenamiento.
4. **Aumento (Actividad 8).** Al vuelo y solo en entrenamiento, con `aumento.py`: rodilla
   {AUM['regiones']['rodilla']['nivel']}, cadera {AUM['regiones']['cadera']['nivel']} y mandibula
   {AUM['regiones']['mandibula']['nivel']}.

## 5. Usos
**Previstos:** entrenar y comparar modelos en la Fase 3; evaluar su generalizacion con la prueba externa;
estudiar la huella de origen y su control.

**No previstos:** afirmar que un modelo detecta osteoporosis por la densidad osea (la etiqueta se mezcla
con el tipo de placa y la fuente); uso clinico; uso comercial (por la licencia de hxt48yk462).

## 6. Limitaciones
- La etiqueta de osteoporosis viene en la practica de una sola fuente: Zenodo 20053147 contiene todas
  las radiografias de Mendeley fxjm8fb6mw (con otras clases en 62 de ellas).
- La fuente de cada imagen se adivina con 0,95 o mas aun con la mejor armonizacion: un modelo puede
  reconocer de que dataset viene cada imagen.
- En cadera la huella de origen viene de la parte del cuerpo que abarca la placa y no se pudo reducir.
- En Zenodo la clase va con el tipo de placa (bilateral girada frente a una sola rodilla).
- Rodilla queda sin aumento; se revisara en la Actividad 12 con modelos ajustados.
- Pruebas chicas en FracAtlas (8 fracturas) y PelviXNet (8 por clase); en DENTEX solo 55 de 678
  panoramicas con diagnosticos no tienen caries.
- Ningun dataset trae datos clinicos (edad, sexo, T-score); salvo Kaggle, no hay identificador de
  paciente.

## 7. Mantenimiento y versionado
- La carpeta `{VERSION}` no se modifica. Cualquier cambio en datos, particiones, armonizacion o aumento
  crea una version nueva (`v2`, ...) con su ficha, sus sumas y una entrada en `CHANGELOG.md`.
- `cargar_corpus.py` verifica las sumas SHA-256 y la ausencia de fuga antes de usar el corpus.
- Los notebooks que lo generaron y sus commits estan en `version_{VERSION}.json`.
"""
CHANGELOG = f"""# Registro de cambios del corpus

## {VERSION} — {FECHA}
- Primera version: {miles(len(C))} imagenes de 9 datasets publicos (rodilla, cadera y mandibula),
  deduplicadas (Actividad 5), armonizadas por region (Actividad 6), particionadas sin fuga y con pesos
  (Actividad 7) y con politica de aumento por region (Actividad 8).
"""
for nombre, texto in (("LEEME_corpus_%s.md" % VERSION, LEEME), ("CHANGELOG.md", CHANGELOG)):
    with open(os.path.join(CORPUS_DRIVE, nombre), "w", encoding="utf-8") as f:
        f.write(texto)
print(LEEME)
''')

md(r"""
## Prueba de `cargar_corpus.py`
""")

code(r'''
# ---------- Prueba ----------
prob = verificar(CORPUS_DRIVE, verificar_imagenes=True)
print("Verificacion completa (archivos e imagenes):", "OK" if not prob else prob[:10])
df, info = cargar_corpus(CORPUS_DRIVE, tarea="osteoporosis_rodilla")
print("Version:", info["version"]["version"], "| osteoporosis_rodilla:", {k: len(v) for k, v in particiones(df).items()})
print("Politica de aumento de rodilla:", info["politica_aumento"]["regiones"]["rodilla"])

# una alteracion debe detectarse: se verifica una copia con un archivo cambiado
import shutil, tempfile
tmp = tempfile.mkdtemp()
for n in ("version_%s.json" % VERSION, "checksums_%s.csv" % VERSION, "politica_aumento.json"):
    shutil.copy(os.path.join(CORPUS_DRIVE, n), tmp)
with open(os.path.join(tmp, "politica_aumento.json"), "a", encoding="utf-8") as f:
    f.write(" ")
detectado = [p for p in verificar(tmp) if "politica_aumento.json" in p]
print("Alteracion detectada:", detectado)
assert detectado == ["cambio politica_aumento.json"]
shutil.rmtree(tmp)
''')

md(r"""
## Textos para copiar al repositorio

La ficha, la version, el registro de cambios y `cargar_corpus.py` tambien se versionan con git en la
carpeta `corpus_v1/` del repositorio (las imagenes y los zips no).
""")

code(r'''
for nombre in ("version_%s.json" % VERSION, "CHANGELOG.md"):
    print("=" * 20, nombre)
    print(open(os.path.join(CORPUS_DRIVE, nombre), encoding="utf-8").read())
print("Archivos en", CORPUS_DRIVE, ":", sorted(os.listdir(CORPUS_DRIVE)))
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
