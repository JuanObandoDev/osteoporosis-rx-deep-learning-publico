"""Genera analisisExploratorioDatasetCadera1-3.ipynb a partir del notebook de rodilla 2 (plantilla
generica ya validada), adaptando datos, cargadores, modelos y sondas a cadera."""
import json, sys, copy, uuid
sys.stdout.reconfigure(encoding="utf-8")

T2 = json.load(open("analisisExploratorioDatasetRodilla2.ipynb", encoding="utf-8"))
T3 = json.load(open("analisisExploratorioDatasetRodilla3.ipynb", encoding="utf-8"))
A2 = json.load(open("auditoriaDatasetCadera2.ipynb", encoding="utf-8"))


def src(c):
    return "".join(c["source"])


def to_lines(text):
    L = text.split("\n")
    return [l + "\n" for l in L[:-1]] + [L[-1]]


def find(cells, pred, label):
    k = [n for n, c in enumerate(cells) if pred(src(c))]
    assert len(k) == 1, (label, len(k))
    return k[0]


def setc(cells, k, text):
    cells[k]["source"] = to_lines(text)


def rep(cells, old, new, label, count=1):
    k = find(cells, lambda s: old in s, label)
    s = src(cells[k])
    assert s.count(old) >= 1
    setc(cells, k, s.replace(old, new, count))


INFO = {
    1: dict(
        dataset="fracatlas_cadera",
        fuente="**FracAtlas, figshare 22363012 (CC BY 4.0) — subconjunto de cadera (`hip == 1`)**",
        etiqueta="fractura (`fracturada` / `no_fracturada`). No hay etiqueta de osteoporosis.",
        mide="""- **Senal**: la etiqueta de fractura.
- **Control positivo**: que la imagen delate el **material metalico** (`hardware`), la presencia de
  **otra region** en la placa (`mixed`) y la **vista** (frontal u otra). El propio dataset trae esas
  marcas y son rasgos muy visibles: si una sonda no los detecta, el problema es del pipeline.
- **Contenido**: si la fractura se puede adivinar solo con esas marcas (sin mirar la imagen).
- La particion (train/valid/test) existe solo para las placas fracturadas, asi que **no** se usa
  como huella: mediria la etiqueta."""),
    2: dict(
        dataset="mendeley_cadera",
        fuente="**X-ray images of the hip joints, Mendeley Data zm6bxzhmfz (CC BY 4.0)**",
        etiqueta="ninguna (`sin_etiqueta`): es un dataset de segmentacion.",
        mide="""- Sin etiqueta no hay sonda de senal. Lo que se mide es la **huella de adquisicion**: si la
  imagen delata su tamano original, y si los clusters siguen al brillo, al tamano o al formato.
- Es la linea base de cadera para la armonizacion: muestra cuanta variacion tecnica hay dentro de
  una misma fuente."""),
    3: dict(
        dataset="pelvixnet_cadera",
        fuente="**Pelvic X-ray images for PelviXNet, figshare 17185814 (CC BY 4.0)**",
        etiqueta="trauma (`fractura_cadera` / `fractura_pelvis` / `normal`). No hay etiqueta de osteoporosis.",
        mide="""- **Senal**: fractura de cadera, fractura de pelvis o normal. Son solo 150 placas (50 por clase):
  los intervalos de confianza seran amplios.
- **Huella**: si la imagen delata su tamano original (43 tamanos distintos).
- Cada placa AP de pelvis muestra ambas caderas: la unidad de analisis es la placa."""),
}

DATASETS_CFG = r'''DATASETS = {
    "fracatlas_cadera": {
        "nombre": "FracAtlas - subconjunto de cadera (figshare 22363012)",
        "region": "cadera",
        "url": "https://ndownloader.figshare.com/files/65518038",
        "zip": "ds_fracatlas.zip",
        "dir": "ds_fracatlas",
        "listo_si_existe": "ds_fracatlas/FracAtlas",
        "clases": ["no_fracturada", "fracturada"],
        "ordinal": False,
        # marcas del propio dataset que sirven de control positivo (columnas del indice auditado)
        "controles": {"material_metalico": "hardware", "otra_region": "mixed"},
    },
    "mendeley_cadera": {
        "nombre": "X-ray images of the hip joints (Mendeley zm6bxzhmfz)",
        "region": "cadera",
        # Mendeley bloquea a veces las descargas automaticas: si falla, bajar el zip desde el
        # navegador y subirlo a Drive en ZIPS_EN_DRIVE con el nombre de "zip".
        "url": "https://data.mendeley.com/public-api/zip/zm6bxzhmfz/download/1",
        "zip": "ds_mendeley_cadera.zip",
        "dir": "ds_mendeley_cadera",
        "clases": ["sin_etiqueta"],
        "ordinal": False,
    },
    "pelvixnet_cadera": {
        "nombre": "Pelvic X-ray images for PelviXNet (figshare 17185814)",
        "region": "cadera",
        "url": "https://ndownloader.figshare.com/files/32862986",
        "zip": "ds_pelvixnet.zip",
        "dir": "ds_pelvixnet",
        "clases": ["normal", "fractura_cadera", "fractura_pelvis"],
        "ordinal": False,
    },
}'''

CONFIG = r'''# ============================================================
# CONFIGURACION CENTRAL
# ============================================================
SEED = 42

# ============================================================
# QUE DATASET ANALIZAR
# ============================================================
DATASET = "%(dataset)s"

%(datasets)s

if DATASET not in DATASETS:
    raise KeyError("DATASET='%%s' no esta definido. Opciones: %%s" %% (DATASET, list(DATASETS)))
DS = DATASETS[DATASET]
CLASSES = DS["clases"]
NIFTI_TRANSPONER = False   # igual que en la auditoria: el NIfTI de Mendeley ya viene en orientacion anatomica

# --- Tamano de la corrida ---
QUICK_TEST = False
MAX_IMAGES_PER_CLASS = 100 if QUICK_TEST else None

# --- Armonizacion ---
# Metodos a evaluar. El self-test de mas abajo verifica que sean realmente distintos.
HARMONIZATIONS = ["identity", "zscore_global", "histeq", "clahe", "nyul"]
HARMONIZATIONS_OAI = HARMONIZATIONS   # el OAI se evalua con todas (los datasets de cadera son chicos)

# --- Modelos (los mismos dos que en rodilla, para que las regiones sean comparables) ---
# No hay un modelo publico entrenado en radiografias de cadera con pesos descargables. Se usa:
#   - ResNet34-OAI: entrenado en radiografias de RODILLA (estudio OAI). Es un modelo
#     musculoesqueletico de otra region: mide cuanto transfiere un modelo oseo entre regiones.
#     Se usa con su preprocesado nativo a 512 px, la mejor variante en rodilla.
#   - DenseNet121-XRay: entrenado en radiografias de torax (NIH). Generalista de rayos X.
USE_OAI_KNEE = True      # descarga 3.3 GB la primera vez
OAI_LADO = 512
USE_XRV_DENSENET = True
XRV_INPUT_SIZE = 224
BATCH_SIZE = 8

# --- Deduplicacion ---
# Se conserva una imagen por grupo de duplicados confirmados en la auditoria (o por hash, si el
# indice no trae esos grupos).
DEDUP_BEFORE_CLUSTERING = True

# --- Clustering ---
K_MIN, K_MAX = 2, 15
PCA_VARIANCE = 0.95
N_BOOTSTRAP = 30            # iteraciones del test de estabilidad
BOOTSTRAP_FRACTION = 0.8
STABILITY_THRESHOLD = 0.80  # ARI medio minimo para considerar una particion estable
MAX_DOMINANT_FRAC = 0.90    # si el cluster mas grande supera esto, la particion es degenerada
MIN_CLUSTER_FRAC = 0.02     # si el cluster mas chico baja de esto, es degenerada
N_NULL_REPEATS = 10         # repeticiones del modelo nulo

# --- Sondas ---
SPLITS_EXCLUIDOS_SONDAS = []   # particiones que no entran a las sondas

# --- Modo de ejecucion ---
# CACHE_ONLY=False : descarga el dataset y los modelos y extrae embeddings (Colab con GPU).
# CACHE_ONLY=True  : solo lee los .npz del cache y el indice auditado (sin GPU ni imagenes).
CACHE_ONLY = False

# --- Rutas ---
CACHE_DIR = "embeddings_cache"
DATA_DIR = DS["dir"]
INDEX_CSV_NAME = "indice_auditado__%%s.csv" %% DATASET   # lo genera auditoriaDatasetCadera%(i)d.ipynb
ZIPS_EN_DRIVE = "/content/drive/MyDrive/tesis_datasets"   # opcion manual si la descarga falla

# --- Google Drive (el cache y el indice auditado sobreviven) ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"

print("DATASET        =", DATASET, "->", DS["nombre"])
print("Clases         =", CLASSES)
print("QUICK_TEST     =", QUICK_TEST, "| imagenes por clase:", MAX_IMAGES_PER_CLASS or "todas")
print("CACHE_ONLY     =", CACHE_ONLY)'''

HEADER = r'''# Analisis exploratorio del dataset de cadera %(i)d de 3 — senal diagnostica y confusores

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 3 — Analisis
exploratorio de la senal diagnostica y de los factores de confusion.**

Fuente: %(fuente)s

**Etiquetas:** %(etiqueta)s

**Requisito:** correr antes `auditoriaDatasetCadera%(i)d.ipynb` (Actividad 2). Ese notebook genera el
**indice auditado** que este lee desde Drive (con los grupos de duplicados confirmados).

Es el mismo analisis que el de rodilla (`analisisExploratorioDatasetRodilla1-3.ipynb`):

- **Preguntas A y B**: si hay grupos estables en los embeddings y si coinciden con la etiqueta.
- **Fase 3**: si esos grupos se explican por variables de adquisicion (brillo, tamano, particion).
- **Pregunta C**: sondas lineales de senal, atajo, procedencia y huella.

Que mide en este dataset:

%(mide)s

## Como correrlo

1. Primera vez: activar la GPU (Entorno de ejecucion → Cambiar tipo → **T4 GPU**), dejar
   `CACHE_ONLY = False` y ejecutar todo. Descarga el dataset y extrae los embeddings.
2. Despues: con `CACHE_ONLY = True` el analisis corre sin GPU, leyendo los embeddings del cache.'''

LOADERS_SRC = [src(c) for c in A2["cells"] if "def load_nifti" in src(c)][0]
LOADERS = LOADERS_SRC[LOADERS_SRC.index("def load_dicom"):LOADERS_SRC.index("def load_mask")]
LOADERS = LOADERS.replace("def to_uint8", "def _sin_uso")   # to_uint8 se define abajo
LOADERS_CELL = '''# ---------- Carga de imagenes (mismas funciones que en la auditoria de cadera) ----------
try:
    import pydicom
except ImportError:
    pydicom = None
try:
    import nibabel as nib
    NIBABEL_OK = True
except ImportError:
    NIBABEL_OK = False


''' + LOADERS.rstrip() + '''


def to_uint8(arr):
    """Reescala linealmente cualquier array a [0,255] uint8."""
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-8:
        return np.zeros(arr.shape, dtype=np.uint8)
    return ((arr - lo) / (hi - lo) * 255.0).astype(np.uint8)'''

DESCARGA_OLD_START = "ZIP_URL, ZIP_PATH = DS[\"url\"], DS[\"zip\"]"
DESCARGA_NEW = r'''def _bajar(url, destino):
    """wget y, si falla, curl con encabezado de navegador (Mendeley bloquea algunos clientes)."""
    r = subprocess.run(["wget", "-q", "-c", "-O", destino, url], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(destino) or os.path.getsize(destino) < 10000:
        r = subprocess.run(["curl", "-L", "-s", "-A", "Mozilla/5.0", "-o", destino, url],
                           capture_output=True, text=True)
    return os.path.exists(destino) and os.path.getsize(destino) > 10000


def conseguir_imagenes():
    """Deja el dataset extraido en DATA_DIR con la misma estructura que uso la auditoria."""
    listo = DS.get("listo_si_existe", DATA_DIR)
    if os.path.isdir(listo) and any(os.scandir(listo)):
        print("Dataset ya extraido en", DATA_DIR)
        return
    en_drive = os.path.join(ZIPS_EN_DRIVE, DS["zip"])
    if os.path.exists(DS["zip"]) and os.path.getsize(DS["zip"]) > 10000:
        origen = DS["zip"]
    elif os.path.exists(en_drive):
        origen = en_drive
    else:
        print("Descargando", DS["zip"], "...")
        if not _bajar(DS["url"], DS["zip"]):
            raise RuntimeError("No se pudo descargar el dataset. Bajarlo desde el navegador y subirlo "
                               "a Drive como '%s'." % en_drive)
        origen = DS["zip"]
    with open(origen, "rb") as f:
        if f.read(2) != b"PK":
            raise RuntimeError("'%s' no es un zip (el servidor devolvio otra cosa)." % origen)
    os.makedirs(DATA_DIR, exist_ok=True)
    with zipfile.ZipFile(origen) as z:
        z.extractall(DATA_DIR)
    # zips que traen otros zips adentro (se extraen igual que en la auditoria)
    for root, _, files in os.walk(DATA_DIR):
        for f in files:
            if f.lower().endswith(".zip"):
                p = os.path.join(root, f)
                with zipfile.ZipFile(p) as z:
                    z.extractall(os.path.splitext(p)[0])
    print("Dataset extraido en", DATA_DIR)'''

OAI_REG = r'''MODELS = {}

if CACHE_ONLY:
    print("[CACHE_ONLY] Carga de modelos omitida: los embeddings ya estan en el cache.")
else:
    if USE_OAI_KNEE:
        try:
            m, wp = load_oai_model()
            # Solo el preprocesado nativo (percentiles 5-99, contraste global, recorte 896/1024,
            # sin ImageNet), que fue el mejor en rodilla.
            MODELS["ResNet34-OAI-Knee-nativo%d" % OAI_LADO] = {"model": m, "kind": "oai_nativo", "size": OAI_LADO}
            print("ResNet34-OAI-Knee cargado desde:", wp)
        except Exception as e:
            print("No se pudo cargar el modelo OAI:", e)

    if USE_XRV_DENSENET:
        try:
            import torchxrayvision as xrv
            m = xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(DEVICE)
            MODELS["DenseNet121-XRay"] = {"model": m, "kind": "xrv", "size": XRV_INPUT_SIZE}
            print("DenseNet121-XRay cargado.")
        except Exception as e:
            print("No se pudo cargar el DenseNet de torchxrayvision:", e)

    if not MODELS:
        raise RuntimeError("Ningun modelo se pudo cargar. No se puede continuar.")
    print("\nModelos disponibles:", list(MODELS.keys()))'''

MODELS_MD = r'''## FASE 1b — Modelos extractores de embeddings

Son los mismos dos modelos del analisis de rodilla, para que las regiones sean comparables. No
existe un modelo publico entrenado en radiografias de cadera con pesos descargables.

- **ResNet34-OAI-Knee** (repositorio `denizlab/oai-xray-tkr-klg`): entrenado en radiografias de
  **rodilla** del estudio OAI. Es un modelo **musculoesqueletico de otra region**: sirve para medir
  cuanto transfiere a la cadera un modelo entrenado en hueso. Se usa con su preprocesado nativo
  (percentiles 5-99, normalizacion de contraste global, recorte central 896/1024, sin ImageNet) a
  512 px, la variante que mejor funciono en rodilla.
- **DenseNet121-XRay** (torchxrayvision): entrenado en radiografias de **torax** (NIH). Generalista
  de rayos X.'''

DATOS_MD = r'''## Datos: indice auditado e imagenes

Se lee el **indice auditado** que genero el notebook de auditoria (Actividad 2) y se conserva una
imagen por grupo de **duplicados confirmados** por correlacion de pixeles. Si no se usa
`CACHE_ONLY`, se descargan tambien las imagenes, que hacen falta para extraer los embeddings.

Las estadisticas por imagen que vienen en el indice (tamano, brillo, contraste, particion,
esquinas de relleno, angulo del eje) son las que usan el chequeo de confusores y las sondas.'''

SONDA_CTRL_PRE = r'''# Una huella que coincide con la etiqueta mediria la etiqueta, no la adquisicion (p. ej. en FracAtlas
# solo las placas fracturadas tienen particion): esas se omiten.
if len(set(np.asarray(Y_TRUE).astype(str))) > 1:
    for objetivo in list(HUELLAS):
        ct = pd.crosstab(HUELLAS[objetivo], np.asarray(Y_TRUE).astype(str))
        if (ct.max(axis=1) / ct.sum(axis=1)).min() >= 0.95:
            print("Huella '%s' omitida: cada categoria corresponde casi solo a una clase." % objetivo)
            del HUELLAS[objetivo]

# --- Marcas del propio dataset que sirven de CONTROL POSITIVO (metal, otra region, vista) ---
CONTROLES = {n: df_index[c].astype(str).values for n, c in DS.get("controles", {}).items()
             if c in df_index.columns}
if DS.get("controles") and "vista" in df_index.columns:
    CONTROLES["vista_frontal"] = np.where(df_index["vista"].astype(str) == "frontal", "frontal", "otra").astype(str)
if CONTROLES:
    print("Controles positivos:", list(CONTROLES))
    # --- Sonda de CONTENIDO: la etiqueta desde esas marcas, sin mirar la imagen ---
    Xcont = pd.get_dummies(pd.DataFrame(CONTROLES).astype(str)).values.astype(float)
    r = evaluar_sonda(Xcont[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        filas_sonda.append({"Sonda": "contenido", "Objetivo": "clase",
                            "Modelo": "marcas del dataset", "Armonizacion": "-", **r})

for (model_name, method), X in tqdm(sorted(EMBEDDINGS.items()), desc="Sondas"):'''

SONDA_CTRL_IN_OLD = '''            filas_sonda.append({"Sonda": "huella", "Objetivo": objetivo, "Modelo": model_name,
                                "Armonizacion": method, **r})
'''
SONDA_CTRL_IN_NEW = SONDA_CTRL_IN_OLD + '''    # --- 5) CONTROLES positivos: la imagen tiene que delatarlos ---
    for objetivo, yc in CONTROLES.items():
        r = evaluar_sonda(Xl[~FUERA], yc[~FUERA], GRUPOS[~FUERA])
        if r:
            filas_sonda.append({"Sonda": "control", "Objetivo": objetivo, "Modelo": model_name,
                                "Armonizacion": method, **r})
'''

VER_CTRL_OLD = '''    print("=" * 72)

    plot = '''
VER_CTRL_NEW = '''    for _, h in base[base["Sonda"] == "control"].iterrows():
        print("Control positivo (%s, %s): exactitud balanceada %.3f %s | azar %.3f%s"
              % (h["Objetivo"], h["Modelo"], h["Exactitud_balanceada"], _ic(h), h["Azar"],
                 "  <- detectado" if _supera_azar(h) else "  <- NO detectado: revisar el pipeline"))
    print("=" * 72)

    plot = '''

MD_TABLA_OLD = "| **Huella** | embeddings | particion de origen y tamano original | la imagen delata como fue adquirida o armada? |"
MD_TABLA_NEW = (MD_TABLA_OLD + "\n| **Control** | embeddings | marcas muy visibles del propio dataset (metal, otra region, vista) "
                "| el pipeline detecta lo que si o si se ve? |\n| **Contenido** | solo esas marcas | la etiqueta "
                "| la etiqueta se puede adivinar por lo que muestra la placa y no por la lesion? |")

CONCL = [src(c) for c in T3["cells"] if src(c).startswith('print("=" * 70)\nprint("RESUMEN DEL ANALISIS")')][0]

for i in (1, 2, 3):
    nb = copy.deepcopy(T2)
    cells = nb["cells"]
    info = dict(INFO[i], i=i)
    setc(cells, 0, HEADER % info)
    setc(cells, find(cells, lambda s: s.startswith("# ============================================================\n# CONFIGURACION CENTRAL"), "config"),
         CONFIG % dict(dataset=info["dataset"], datasets=DATASETS_CFG, i=i))
    rep(cells, "!pip install -q torchxrayvision scikit-image umap-learn",
        "!pip install -q torchxrayvision scikit-image umap-learn nibabel pydicom", "pip")
    rep(cells, "import os, random, zipfile", "import os, re, random, zipfile", "imports")
    setc(cells, find(cells, lambda s: s.startswith("## Datos: indice auditado e imagenes"), "md datos"), DATOS_MD)
    setc(cells, find(cells, lambda s: s.startswith("# ---------- Carga de imagenes"), "loaders"), LOADERS_CELL)
    k = find(cells, lambda s: DESCARGA_OLD_START in s, "descarga")
    s = src(cells[k])
    a, b = s.index(DESCARGA_OLD_START), s.index("# ---------- Indice auditado (Actividad 2) ----------")
    s = s[:a] + DESCARGA_NEW + "\n\n" + s[b:]
    s = s.replace("auditoriaDatasetRodilla2.ipynb", "auditoriaDatasetCadera%d.ipynb" % i)
    s = s.replace("    descargar_y_extraer(ZIP_URL, ZIP_PATH, DATA_DIR)\n", "    conseguir_imagenes()\n")
    s = s.replace('''    df_index = df_index.drop_duplicates(subset="hash_canonico", keep="first").reset_index(drop=True)''',
                  '''    COL_DEDUP = "grupo_dup_confirmado" if "grupo_dup_confirmado" in df_index.columns else "hash_canonico"
    df_index = df_index.drop_duplicates(subset=COL_DEDUP, keep="first").reset_index(drop=True)
    print("Deduplicacion por:", COL_DEDUP)''')
    assert "conseguir_imagenes()\n" in s and "COL_DEDUP" in s
    setc(cells, k, s)
    setc(cells, find(cells, lambda s: s.startswith("## FASE 1b"), "md modelos"), MODELS_MD)
    k = find(cells, lambda s: s.startswith("class MultiOutputKneeModel"), "modelos")
    base_oai = src(cells[k])          # clase y carga del OAI de la plantilla de rodilla, registro nuevo
    setc(cells, k, base_oai[:base_oai.index("MODELS = {}")] + OAI_REG)
    rep(cells, 'ORDEN_CLASES = {str(c): i for i, c in enumerate(CLASSES)}   # las etiquetas son ordinales',
        'ORDEN_CLASES = ({str(c): i for i, c in enumerate(CLASSES)} if DS.get("ordinal", True) else {})   # kappa solo con etiquetas ordinales', "orden")
    rep(cells, 'for (model_name, method), X in tqdm(sorted(EMBEDDINGS.items()), desc="Sondas"):', SONDA_CTRL_PRE, "controles pre")
    rep(cells, SONDA_CTRL_IN_OLD, SONDA_CTRL_IN_NEW, "controles in")
    rep(cells, VER_CTRL_OLD, VER_CTRL_NEW, "veredicto controles")
    rep(cells, '("procedencia", "solo formato, nombre de archivo y rotacion")]',
        '("procedencia", "solo formato, nombre de archivo y rotacion"),\n                        ("contenido", "solo las marcas del dataset: metal, otra region, vista")]', "veredicto contenido")
    rep(cells, 'plot = df_sondas[df_sondas["Sonda"].isin(["senal", "huella"])].copy()',
        'plot = df_sondas[df_sondas["Sonda"].isin(["senal", "huella", "control"])].copy()', "plot")
    rep(cells, MD_TABLA_OLD, MD_TABLA_NEW, "md tabla")
    for c in cells:
        t = src(c)
        if "las 3 etiquetas" in t:
            setc(cells, cells.index(c), t.replace("las 3 etiquetas", "las etiquetas del dataset"))
    setc(cells, find(cells, lambda s: s.startswith('print("=" * 70)\nprint("RESUMEN DEL ANALISIS")'), "concl"), CONCL)
    for c in cells:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["id"] = uuid.uuid4().hex[:12]
        c.setdefault("metadata", {}).pop("id", None)
    nb["metadata"].pop("widgets", None)
    out = "analisisExploratorioDatasetCadera%d.ipynb" % i
    open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    restos = [n for n, c in enumerate(cells) if any(w in src(c) for w in ("OAI_INPUT_SIZE", "USE_OAI_KNEE", "load_oai_model", "Rodilla2"))]
    print(out, "generado:", len(cells), "celdas | referencias de rodilla que quedan en celdas:", restos)
