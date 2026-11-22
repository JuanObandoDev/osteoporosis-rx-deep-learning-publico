# -*- coding: utf-8 -*-
"""Separa datasetRodillasN.ipynb en:
   - auditoriaDatasetRodillaN.ipynb  -> Actividad 2 (auditoria tecnica)
   - datasetRodillasN.ipynb          -> Actividad 3 (analisis exploratorio)
"""
import copy
import json
import os
import re

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(nb, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
        f.write("\n")


def src(cell):
    return "".join(cell["source"])


def lines(text):
    return text.splitlines(keepends=True)


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": lines(text.strip("\n"))}


def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": lines(text.strip("\n"))}


def with_source(cell, text, keep_outputs=True):
    c = copy.deepcopy(cell)
    c["source"] = lines(text)
    if c["cell_type"] == "code" and not keep_outputs:
        c["outputs"] = []
        c["execution_count"] = None
    return c


def replace_once(text, old, new):
    assert text.count(old) == 1, "Esperaba 1 ocurrencia de:\n%r\nencontradas: %d" % (old, text.count(old))
    return text.replace(old, new)


def unwrap_cache_only(text):
    """Convierte 'if CACHE_ONLY: ... else: <cuerpo>' en '<cuerpo>' desindentado.
    El if/else debe estar al final de la celda y en columna 0."""
    ls = text.split("\n")
    i_if = next(i for i, l in enumerate(ls) if l.rstrip() == "if CACHE_ONLY:")
    i_else = next(i for i in range(i_if + 1, len(ls)) if ls[i].rstrip() == "else:")
    body = ls[i_else + 1:]
    out = []
    for l in body:
        if l.strip() == "":
            out.append("")
        else:
            assert l.startswith("    "), "Linea del else sin sangria: %r" % l
            out.append(l[4:])
    prefix = ls[:i_if]
    return "\n".join(prefix + out)


def remove_block(text, start_marker, end_marker):
    """Quita desde la linea que contiene start_marker hasta la que contiene end_marker (inclusive)."""
    ls = text.split("\n")
    i0 = next(i for i, l in enumerate(ls) if start_marker in l)
    i1 = next(i for i in range(i0, len(ls)) if end_marker in ls[i])
    del ls[i0:i1 + 1]
    return "\n".join(ls)


def slice_between(text, start, end):
    i0 = text.index(start)
    i1 = text.index(end, i0)
    return text[i0:i1].rstrip() + "\n"


SOLO_AUDIT_RE = re.compile(
    r"# --- FASE 1: solo auditoria \(lo que hay que correr AHORA\) ---\n"
    r"(?:#.*\n)*SOLO_AUDITORIA = (?:True|False)\n\n")
SOLO_AUDIT_PRINT = ('print("SOLO_AUDITORIA =", SOLO_AUDITORIA,\n'
                    '      "-> se detiene despues de la auditoria" if SOLO_AUDITORIA else "-> corrida completa")\n')

# ======================================================================
# Datos propios de cada notebook
# ======================================================================
FUENTES = {
    1: "Zenodo 20053147 (Multi-Class Knee Osteoporosis)",
    2: "Mendeley fxjm8fb6mw (Knee X-ray Osteoporosis Database)",
    3: "Kaggle (Knee Osteoarthritis Dataset with Severity Grading)",
}
# indice de la primera celda de analisis y celdas a descartar
PLAN = {
    1: {"first_analysis": 13, "drop": {12}},
    2: {"first_analysis": 13, "drop": {12}},
    3: {"first_analysis": 12, "drop": {19}},
}

NOTA_KL = """
> **Sobre las etiquetas de este dataset.** Este dataset etiqueta **grado Kellgren-Lawrence
> (osteoartritis, 5 niveles 0-4)**, no osteoporosis, y sus imagenes vienen ya recortadas a
> 224x224. Entra al corpus como tercera fuente de radiografia de rodilla.
"""


def audit_intro(n):
    extra = NOTA_KL if n == 3 else ""
    return f"""
# Auditoria tecnica del dataset de rodilla {n} de 3

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 2 — Auditoria tecnica.**

Fuente: **{FUENTES[n]}**.
{extra}
Este notebook revisa el estado real del dataset **antes** de armonizarlo o analizarlo. No
modifica ni descarta imagenes: solo detecta y reporta.

- **Duplicados**: copias exactas y copias rotadas o espejadas (hash canonico).
- **Duplicados que cruzan clases**: la misma radiografia con dos etiquetas distintas.
- **Duplicados que cruzan particiones**: fuga de datos entre train, test y val.
- **Formato y resolucion**: tamanos de imagen presentes.
- **Intensidad**: brillo y contraste por clase.

## Como correrlo

No necesita GPU. En Colab: **Entorno de ejecucion → Ejecutar todo** (2 a 3 minutos).

## Que produce

1. El **REPORTE DE AUDITORIA DE DATOS** impreso en este notebook.
2. El **indice auditado** (una fila por imagen con sus metadatos, hashes y estadisticas),
   que se guarda en Drive. Lo usa el notebook de analisis exploratorio
   `datasetRodillas{n}.ipynb` (Actividad 3), que debe correrse **despues** de este.
"""


AUDIT_CFG_HEAD = """
# ============================================================
# CONFIGURACION CENTRAL
# ============================================================
SEED = 42
"""

AUDIT_CFG_TAIL = """
# --- Rutas ---
# DATA_DIR e INDEX_CSV_NAME deben coincidir con los del notebook de analisis
# (datasetRodillas{n}.ipynb), que lee el indice que genera este notebook.
CACHE_DIR = "embeddings_cache"   # carpeta local, solo si no se usa Drive
{rutas}
# --- Google Drive: el indice auditado queda disponible para el notebook de analisis ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
"""


def audit_config(n, orig_cfg):
    if n == 1:
        rutas = ('DATA_DIR = "knee_dataset"\n'
                 'INDEX_CSV_NAME = "indice_auditado.csv"   # se guarda dentro de CACHE_DIR\n')
        return (AUDIT_CFG_HEAD + AUDIT_CFG_TAIL.format(n=n, rutas=rutas)).strip("\n") + "\n"
    # Para 2 y 3 se conserva el bloque de seleccion de dataset tal como estaba.
    bloque = slice_between(orig_cfg, "# ============================================================\n# QUE DATASET ANALIZAR",
                           "# --- FASE 1: solo auditoria")
    extra = ""
    if n == 3:
        extra = 'ES_DICOM = DS.get("formato") == "dicom"\n'
        bloque = bloque.replace('ES_DICOM = DS.get("formato") == "dicom"\n', "")
        # quita la seccion de estadisticas post-armonizacion (es de la Actividad 3)
        bloque = remove_block(bloque, "# Estadisticas post-armonizacion", "HARMON_STATS_SIDE = ")
    rutas = ('DATA_DIR = DS["dir"]\n'
             'INDEX_CSV_NAME = "indice_auditado__%s.csv" % DATASET   # se guarda dentro de CACHE_DIR\n'
             'COMPARATIVA_CSV_NAME = "auditoria_comparativa.csv"     # acumula una fila por dataset\n')
    prints = ('\nprint("DATASET =", DATASET, "->", DS["nombre"])\n'
              'print("Clases  =", CLASSES)\n')
    return (AUDIT_CFG_HEAD + "\n" + bloque.rstrip() + "\n" + extra
            + AUDIT_CFG_TAIL.format(n=n, rutas=rutas) + prints).strip("\n") + "\n"


def audit_install(n):
    pip = '    !pip install -q pydicom openpyxl\n' if n == 3 else ""
    deps = "numpy pandas pillow tqdm" + (" pydicom openpyxl" if n == 3 else "")
    return f"""
import sys, os

IN_COLAB = "google.colab" in sys.modules

if IN_COLAB:
{pip}    if USE_DRIVE_CACHE:
        from google.colab import drive
        drive.mount("/content/drive")
        CACHE_DIR = DRIVE_CACHE_PATH
        print("Indice auditado en Drive:", CACHE_DIR)
else:
    print("Entorno local. Dependencias necesarias: {deps}")
"""


def audit_imports(n):
    base = "import os, re, random, zipfile, shutil, subprocess, warnings" if n == 3 else \
           "import os, random, zipfile, shutil, subprocess, warnings"
    dicom = """
# pydicom: solo hace falta para datasets en DICOM.
try:
    import pydicom
    PYDICOM_OK = True
except ImportError:
    PYDICOM_OK = False
""" if n == 3 else ""
    comp = 'COMPARATIVA_CSV = os.path.join(CACHE_DIR, COMPARATIVA_CSV_NAME)\n' if n in (2, 3) else ""
    chk = """
if ES_DICOM and not PYDICOM_OK:
    raise ImportError("Este dataset viene en DICOM y pydicom no esta instalado. "
                      "Ejecuta la celda de instalacion.")
""" if n == 3 else ""
    return f"""
{base}
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
{dicom}
warnings.filterwarnings("ignore", category=UserWarning)
random.seed(SEED)
np.random.seed(SEED)

os.makedirs(CACHE_DIR, exist_ok=True)
INDEX_CSV = os.path.join(CACHE_DIR, INDEX_CSV_NAME)
{comp}{chk}
print("El indice auditado se guardara en:", INDEX_CSV)
"""


AUDIT_DOWNLOAD_MD = """
## Descarga e indexado del dataset

Se indexan todas las imagenes y **se registra de que particion (train, test, val) venia cada
una**. Asi la auditoria puede detectar duplicados que cruzan particiones, que es la senal de
fuga de datos.
"""

AUDIT_EXPORT_MD = """
## Exportacion del indice auditado

Se guarda el indice **completo, sin deduplicar**: una fila por imagen con su particion, clase,
tamano, estadisticas de intensidad y hashes. La auditoria no elimina nada; decidir que hacer
con los duplicados le corresponde a las etapas siguientes.
"""


def audit_export(n):
    return f"""
# ---------- Exportacion del indice auditado ----------
# Lo lee datasetRodillas{n}.ipynb (Actividad 3). Se exporta completo: la deduplicacion
# la aplica ese notebook antes de agrupar.
df_index.to_csv(INDEX_CSV, index=False)
print("Indice auditado exportado a:", INDEX_CSV)
print("Imagenes: %d" % len(df_index))
print("Columnas:", ", ".join(df_index.columns))
print("\\nImagenes por clase:")
print(df_index["clase"].value_counts().to_string())
"""


# ----------------------------------------------------------------------
# Notebook de analisis (Actividad 3)
# ----------------------------------------------------------------------
def analysis_intro(n, orig_intro):
    tabla = slice_between(orig_intro, "Este notebook reemplaza a", "---\n")
    extra = NOTA_KL + """> En este notebook cumple ademas la funcion de **control positivo del pipeline**: el
> ResNet34-OAI fue entrenado sobre esta misma cohorte para predecir grado KL, asi que si el
> pipeline no detecta estructura *aca*, el problema es del pipeline y no de los datos.
""" if n == 3 else ""
    cambio = """
### Para analizar otro dataset

Cambiar `DATASET = "..."` en la celda de configuracion, igual que en el notebook de
auditoria. Antes hay que haber corrido la auditoria de ese mismo dataset.
""" if n in (2, 3) else ""
    return f"""
# Analisis exploratorio del dataset de rodilla {n} de 3 — clustering

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 3 — Analisis
exploratorio de la senal diagnostica y de los factores de confusion.**

Fuente: **{FUENTES[n]}**.
{extra}
**Requisito:** correr antes `auditoriaDatasetRodilla{n}.ipynb` (Actividad 2). Ese notebook
genera el **indice auditado** que este lee desde Drive.

**Objetivo:** determinar si existe subestructura mas alla de las etiquetas del dataset, y si
esa subestructura es real o un artefacto de adquisicion.

{tabla}
---

## Como correrlo

Activar la GPU y ejecutar todo:

> Entorno de ejecucion → Cambiar tipo de entorno de ejecucion → **T4 GPU** → Guardar
> Entorno de ejecucion → **Ejecutar todo**

La corrida completa tarda 1 a 2 horas. Para una version mas rapida (~15 min), poner
`USE_OAI_KNEE = False`: se saltea el modelo de rodilla de 3.3 GB. En la corrida de prueba ese
modelo dio embeddings **peores** que el DenseNet, y ademas estaria interpolando imagenes de
224x224 a 1024x1024.

Con `CACHE_ONLY = True` corre el analisis sin GPU, sin imagenes y sin pesos, usando solo el
indice auditado y los embeddings guardados en el cache.
{cambio}"""


def analysis_config(n, orig_cfg):
    t = SOLO_AUDIT_RE.sub("", orig_cfg, count=1)
    assert "SOLO_AUDITORIA = " not in t, "No se pudo quitar el bloque SOLO_AUDITORIA"
    t = replace_once(t, SOLO_AUDIT_PRINT, "")
    if n == 1:
        t = replace_once(t, 'INDEX_CSV_NAME = "indice_auditado.csv"   # metadatos por imagen; se guarda dentro de CACHE_DIR',
                         'INDEX_CSV_NAME = "indice_auditado.csv"   # lo genera auditoriaDatasetRodilla1.ipynb')
        t = replace_once(t, "# En la fase de solo auditoria no se monta Drive: no hace falta y evita el permiso.\n", "")
    else:
        t = replace_once(t, 'INDEX_CSV_NAME = "indice_auditado__%s.csv" % DATASET   # se guarda dentro de CACHE_DIR',
                         'INDEX_CSV_NAME = "indice_auditado__%s.csv" % DATASET   # lo genera auditoriaDatasetRodilla'
                         + str(n) + '.ipynb')
        t = replace_once(t, 'COMPARATIVA_CSV_NAME = "auditoria_comparativa.csv"     # acumula una fila por dataset\n',
                         ('ANALISIS_CSV_NAME = "indice_analisis__%s.csv" % DATASET   # indice deduplicado + stats post-armonizacion\n'
                          if n == 3 else ""))
        t = replace_once(t, "# --- Google Drive (recomendado: el cache y la tabla comparativa sobreviven) ---\n"
                            "# Importante para el barrido: la comparativa de los 9 datasets se va acumulando ahi.\n",
                         "# --- Google Drive (recomendado: el cache y el indice auditado sobreviven) ---\n")
    t = replace_once(t, "DEDUP_BEFORE_CLUSTERING = True   # eliminar duplicados/aumentaciones detectadas en la Fase 0",
                     "DEDUP_BEFORE_CLUSTERING = True   # eliminar los duplicados/aumentaciones detectados en la auditoria")
    t = replace_once(t, "# --- Auditoria de datos ---\n", "# --- Deduplicacion ---\n")
    return t


def analysis_install(n, orig):
    t = orig
    if n == 1:
        t = replace_once(t, "if USE_DRIVE_CACHE and IN_COLAB and not SOLO_AUDITORIA:", "if USE_DRIVE_CACHE and IN_COLAB:")
        t = replace_once(t, 'elif SOLO_AUDITORIA:\n    print("Fase de solo auditoria: no se monta Drive (no hace falta todavia).")', "")
        t = t.rstrip("\n") + "\n"
    else:
        t = replace_once(t, "    # Se monta tambien en la fase de auditoria: ahi se guarda la tabla comparativa\n"
                            "    # que acumula un renglon por dataset a medida que se van corriendo.\n",
                         "    # Ahi estan el indice auditado y el cache de embeddings.\n")
        t = replace_once(t, 'print("Cache y comparativa en Drive:", CACHE_DIR)', 'print("Cache e indice auditado en Drive:", CACHE_DIR)')
    return t


def analysis_imports(n, orig):
    t = orig
    if n == 1:
        t = replace_once(t, "# El indice vive junto al cache para que viajen siempre juntos.",
                         "# El indice auditado vive junto al cache para que viajen siempre juntos.")
    else:
        t = replace_once(t, "# El indice y la comparativa viven junto al cache para que viajen siempre juntos.\n",
                         "# El indice auditado vive junto al cache para que viajen siempre juntos.\n")
        t = replace_once(t, "COMPARATIVA_CSV = os.path.join(CACHE_DIR, COMPARATIVA_CSV_NAME)\n",
                         "ANALISIS_CSV = os.path.join(CACHE_DIR, ANALISIS_CSV_NAME)\n" if n == 3 else "")
    return t


ANALYSIS_DATA_MD = """
## Datos: indice auditado e imagenes

Se lee el **indice auditado** que genero el notebook de auditoria (Actividad 2) y se
eliminan los duplicados con el mismo criterio que alli se reporto (hash canonico, se conserva
la primera aparicion). Si no se usa `CACHE_ONLY`, se descargan tambien las imagenes, que hacen
falta para extraer los embeddings.

Las estadisticas por imagen que vienen en el indice (tamano, brillo, contraste, particion) son
las que usa el chequeo de confusores de la Fase 3.
"""


def analysis_helpers(orig_cell9):
    funcs = orig_cell9[:orig_cell9.index("def _bits_to_int")].rstrip() + "\n"
    return "# ---------- Carga de imagenes (mismas funciones que en la auditoria) ----------\n" + funcs


def analysis_data(n, orig_cell7):
    if n == 1:
        descarga = """
ZIP_URL = "https://zenodo.org/records/20053147/files/Knee_Osteoporosis_Dataset.zip?download=1"
ZIP_PATH = "knee_dataset.zip"
BASE_FOLDER = os.path.join(DATA_DIR, "Knee_Osteoporosis_Dataset", "Knee Osteoporosis Classification")
CLASSES = ["Normal", "Osteopenia", "Osteoporosis"]

def descargar_dataset():
    if os.path.exists(BASE_FOLDER):
        print("Dataset ya presente.")
        return
    if not os.path.exists(ZIP_PATH):
        print("Descargando dataset...")
        subprocess.run(["wget", "-q", "-c", "-O", ZIP_PATH, ZIP_URL], check=True)
    with zipfile.ZipFile(ZIP_PATH) as z:
        z.extractall(DATA_DIR)
    print("Dataset extraido.")
""".strip("\n") + "\n"
        llamada = "descargar_dataset()"
    elif n == 2:
        descarga = ('ZIP_URL, ZIP_PATH = DS["url"], DS["zip"]\n\n'
                    + slice_between(orig_cell7, "def descargar_y_extraer", "def _imagenes_en"))
        llamada = "descargar_y_extraer(ZIP_URL, ZIP_PATH, DATA_DIR)"
    else:
        descarga = ('IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".dcm", ".dicom")\n\n'
                    + slice_between(orig_cell7, "def descargar_dataset", "# Carpetas y archivos que los zips arrastran"))
        llamada = "descargar_dataset()"

    pacientes = """
if "paciente_id" in df_index.columns:
    n_pac = df_index["paciente_id"].nunique()
    print("\\nPacientes distintos: %d  (%.2f imagenes por paciente)"
          % (n_pac, len(df_index) / max(n_pac, 1)))
    if len(df_index) > n_pac:
        print("  Hay varias vistas por paciente: el clustering y el bootstrap deberian")
        print("  agrupar POR PACIENTE, o dos vistas de la misma persona se cuentan")
        print("  como evidencia independiente.")
""" if n == 3 else ""

    return f"""
# ============================================================
# DATOS: indice auditado + imagenes
# ============================================================
{descarga}
# ---------- Indice auditado (Actividad 2) ----------
if not os.path.exists(INDEX_CSV):
    raise FileNotFoundError(
        "No se encontro el indice auditado '%s'.\\n"
        "Primero hay que ejecutar auditoriaDatasetRodilla{n}.ipynb (Actividad 2), que lo genera."
        % INDEX_CSV)
# Clase, particion y hashes se leen como texto: los hashes son enteros de 64 bits que,
# leidos como numero, pueden perder precision y crear duplicados falsos.
df_index = pd.read_csv(INDEX_CSV, dtype={{"clase": str, "split": str,
                                          "hash_exacto": str, "hash_canonico": str}})
print("Indice auditado cargado desde %s: %d imagenes" % (INDEX_CSV, len(df_index)))

# ---------- Imagenes (hacen falta para extraer embeddings) ----------
if not CACHE_ONLY:
    {llamada}
    faltan = [p for p in df_index["path"] if not os.path.exists(p)]
    if faltan:
        raise FileNotFoundError(
            "%d rutas del indice no existen (p. ej. '%s'). DATA_DIR debe ser el mismo que en "
            "el notebook de auditoria." % (len(faltan), faltan[0]))

# ---------- Deduplicacion ----------
n_antes = len(df_index)
if DEDUP_BEFORE_CLUSTERING:
    df_index = df_index.drop_duplicates(subset="hash_canonico", keep="first").reset_index(drop=True)
    print("Deduplicacion: %d -> %d imagenes (%d eliminadas)"
          % (n_antes, len(df_index), n_antes - len(df_index)))
else:
    print("Deduplicacion desactivada. Se conservan %d imagenes" % n_antes)

# Submuestreo SOLO para la corrida rapida, con semilla fija
if MAX_IMAGES_PER_CLASS is not None:
    partes = [g.sample(min(len(g), MAX_IMAGES_PER_CLASS), random_state=SEED)
              for _, g in df_index.groupby("clase")]
    df_index = pd.concat(partes).reset_index(drop=True)
    print("[QUICK_TEST] Submuestreado a", len(df_index), "imagenes")

print("\\nDistribucion final por clase:")
print(df_index["clase"].value_counts())
{pacientes}
PATHS = df_index["path"].tolist()
Y_TRUE = df_index["clase"].values
if len(df_index) < 50:
    print("\\nADVERTENCIA: quedan muy pocas imagenes para clusterizar de forma confiable.")
"""


def build(n):
    path = os.path.join(ROOT, "datasetRodillas%d.ipynb" % n)
    nb = load(path)
    C = nb["cells"]
    plan = PLAN[n]

    # ------------------ Auditoria (Actividad 2) ------------------
    cfg_src = src(C[2])
    audit_cells = [
        md(audit_intro(n)),
        copy.deepcopy(C[1]),
        code(audit_config(n, cfg_src)),
        md("## Instalacion e imports\n\nSolo lo necesario para la auditoria: no usa GPU, modelos ni embeddings."),
        code(audit_install(n)),
        code(audit_imports(n)),
        md(AUDIT_DOWNLOAD_MD),
    ]
    c7 = unwrap_cache_only(src(C[7]))
    c7 = remove_block(c7, "# Submuestreo SOLO para la corrida rapida", '[QUICK_TEST] Submuestreado a')
    audit_cells.append(with_source(C[7], c7))

    c8 = src(C[8])
    c8 = replace_once(c8, "## FASE 0 — Auditoria de los datos", "## Auditoria de los datos")
    c8 = replace_once(c8, "que la Fase 3 usara\npara distinguir subtipos reales de artefactos de adquisicion.",
                      "que el analisis\nexploratorio (`datasetRodillas%d.ipynb`) usa para distinguir estructura real de "
                      "artefactos de adquisicion." % n)
    audit_cells.append(with_source(C[8], c8))
    audit_cells.append(with_source(C[9], unwrap_cache_only(src(C[9]))))
    audit_cells.append(with_source(C[10], unwrap_cache_only(src(C[10]))))
    audit_cells.append(md(AUDIT_EXPORT_MD))
    audit_cells.append(code(audit_export(n)))

    audit_nb = copy.deepcopy(nb)
    audit_nb["cells"] = audit_cells
    colab = audit_nb.get("metadata", {}).get("colab")
    if isinstance(colab, dict):
        colab["name"] = "auditoriaDatasetRodilla%d.ipynb" % n

    # ------------------ Analisis (Actividad 3) ------------------
    analysis_cells = [
        md(analysis_intro(n, src(C[0]))),
        copy.deepcopy(C[1]),
        with_source(C[2], analysis_config(n, cfg_src), keep_outputs=False),
        copy.deepcopy(C[3]),
        with_source(C[4], analysis_install(n, src(C[4]))),
        with_source(C[5], analysis_imports(n, src(C[5]))),
        md(ANALYSIS_DATA_MD),
        code(analysis_helpers(src(C[9]))),
        code(analysis_data(n, src(C[7]))),
    ]
    for i in range(plan["first_analysis"], len(C)):
        if i in plan["drop"]:
            continue
        cell = C[i]
        if n == 3 and i == 18:
            t = replace_once(src(cell), "df_index.to_csv(INDEX_CSV, index=False)   # se reescribe el indice ya enriquecido",
                             "df_index.to_csv(ANALISIS_CSV, index=False)   # indice del analisis enriquecido (no pisa el auditado)")
            cell = with_source(cell, t)
        analysis_cells.append(copy.deepcopy(cell))

    analysis_nb = copy.deepcopy(nb)
    analysis_nb["cells"] = analysis_cells

    save(audit_nb, os.path.join(ROOT, "auditoriaDatasetRodilla%d.ipynb" % n))
    save(analysis_nb, path)
    print("Notebook %d: auditoria %d celdas | analisis %d celdas (original %d)"
          % (n, len(audit_cells), len(analysis_cells), len(C)))


if __name__ == "__main__":
    for n in (1, 2, 3):
        build(n)
