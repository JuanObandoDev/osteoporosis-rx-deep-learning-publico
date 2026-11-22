"""Genera evaluacionArmonizacion.ipynb (OE2 - Fase 2 - Actividad 6)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Seleccion y evaluacion de metodos de armonizacion

**Objetivo especifico 2 · Fase 2 (Preparacion de los datos) · Actividad 6 — Seleccion y evaluacion
de metodos de armonizacion.**

Para cada region (se corre una vez por region, cambiando `REGION`) busca la cadena de preprocesado
**geometria + intensidad** que mas reduce la huella de origen entre sus tres datasets **sin perder la
senal diagnostica ni los controles positivos**.

| Geometria | Que hace |
|---|---|
| G0 directo | Redimensiona a cuadrado deformando (lo usado hasta ahora) |
| G1 proporcion | Rellena a cuadrado sin deformar |
| G2 contenido | Recorta al contenido (quita bordes y rellenos de giro) y rellena a cuadrado |
| G3 ROI | Rodilla: endereza con el eje oseo, se queda con una rodilla si la placa es bilateral y recorta alrededor de la articulacion. Mandibula: recorta la zona central de la panoramica. Cadera: igual que G2 |
| G4 ROI adaptativa | Solo rodilla: como G3, pero no vuelve a recortar las imagenes que ya son un recorte de la articulacion (ancho del hueso / alto de la imagen >= `UMBRAL_RECORTE`). Se decide mirando la imagen, sin el dataset ni la etiqueta |

| Intensidad | Que hace |
|---|---|
| I0 identidad | Reescala lineal por imagen |
| I1 z-score | Media y desvio **de cada fuente**, a una escala fija |
| I2 ecualizacion | Ecualizacion de histograma (sobre el contenido) |
| I3 CLAHE | Ecualizacion adaptativa limitada |
| I4 Nyul-Udupa | Landmarks de percentiles llevados a una escala estandar **comun a la region** |

**Correccion respecto de la Actividad 3:** alli cada dataset ajusto sus propios landmarks de Nyul, de
modo que cada fuente iba a una escala distinta y la huella subia. Aqui la escala es una sola por region.
Las estadisticas de I1 e I4 se calculan solo sobre el contenido (sin fondo ni relleno) y sin etiquetas.

**Diseno en dos etapas:** (1) las cuatro geometrias con I0; (2) las cuatro intensidades restantes
sobre la mejor geometria y sobre G0 (para comparar con la Actividad 3).

**Criterios** (sondas lineales, validacion cruzada agrupada por `grupo_particion`, IC95): huella de
origen entre datasets (principal, menor es mejor); atajo sin imagen recalculado sobre la imagen ya
preprocesada; senal de cada dataset con etiqueta y controles positivos (no deben bajar); distancia
entre las distribuciones de intensidad de las fuentes; revision visual.

**Regla de seleccion (fijada antes de correr):** se elige la combinacion con menor huella media
(promedio de los dos modelos) entre las que no bajan ninguna senal ni control mas de 0,02 respecto de
G0 + I0, salvo que el IC95 de la nueva aun alcance el valor de G0 + I0. Si dos combinaciones quedan a
menos de 0,005, gana la mas simple.

**Datos:** solo las imagenes conservadas en el manifiesto de la Actividad 5. Kaggle: muestra de 1 500
pacientes. DENTEX: todas las panoramicas con diagnosticos y una muestra del resto. Necesita GPU.
""")

md(r"""
## Configuracion
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
REGION = "rodilla"          # "rodilla", "cadera" o "mandibula": se corre una vez por region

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

# --- Muestras (costo) ---
PACIENTES_KAGGLE = 1500     # pacientes de Kaggle (todas sus rodillas)
MAX_DENTEX = 1200           # todas las panoramicas con diagnosticos + muestra del resto hasta este total

# --- Metodos ---
GEOMETRIAS = ["G0", "G1", "G2", "G3"] + (["G4"] if REGION == "rodilla" else [])
INTENSIDADES = ["I0", "I1", "I2", "I3", "I4"]
NOMBRE_METODO = {"G0": "directo", "G1": "proporcion", "G2": "contenido", "G3": "ROI", "G4": "ROI adaptativa",
                 "I0": "identidad", "I1": "z-score por fuente", "I2": "ecualizacion", "I3": "CLAHE",
                 "I4": "Nyul comun"}
VERSION = "v1"              # cambia si cambia el preprocesado: invalida los caches anteriores
# G4 (rodilla): ancho del hueso / alto de la imagen desde el cual la imagen ya es un recorte de la articulacion.
# Medido en las imagenes reales: las placas completas de Mendeley llegan como maximo a 0,38.
UMBRAL_RECORTE = 0.40
VERSION_GEOMETRIA = {"G4": "b"}   # G4b: no separa como bilateral un recorte (invalida solo el cache de G4)
LADO_BASE = 1024            # lado mayor de la imagen de trabajo (se reduce una vez y se guarda en disco)
N_AJUSTE = 100              # imagenes por dataset para ajustar z-score y Nyul (sin etiquetas)
NYUL_PERCENTILES = [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99]

# --- Regla de seleccion ---
MARGEN_NO_INFERIOR = 0.02
EMPATE = 0.005

# --- Modelos (los mismos de las actividades 3 y 4) ---
XRV_LADO, OAI_LADO = 224, 512
BATCH = 16
HILOS = 4                   # hilos para leer y preprocesar imagenes
MODELOS_SIMULADOS = False   # True SOLO para probar el notebook sin GPU (embeddings falsos)

# --- Sondas ---
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200

# --- Rutas ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
ZIPS_MANUALES = "/content/drive/MyDrive/tesis_datasets"
BASE_DIR = "a6_base"        # imagenes de trabajo (local, se regeneran si faltan)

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
assert REGION in REGIONES, REGION
DSS = REGIONES[REGION]
print("REGION =", REGION, "->", [NOMBRE[d] for d in DSS])
''')

md(r"""
## Instalacion e imports
""")

code(r'''
import sys, os
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    !pip install -q torchxrayvision scikit-image nibabel pydicom kagglehub
    if USE_DRIVE_CACHE:
        from google.colab import drive
        drive.mount("/content/drive")
        CACHE_DIR = DRIVE_CACHE_PATH
print("Cache:", CACHE_DIR)
''')

code(r'''
import re, zipfile, shutil, subprocess, time, hashlib, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
from skimage import exposure
from scipy.stats import wasserstein_distance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
np.random.seed(SEED)
FIG_DIR = os.path.join(CACHE_DIR, "figuras_armonizacion")
for d in (CACHE_DIR, FIG_DIR, BASE_DIR):
    os.makedirs(d, exist_ok=True)
if not MODELOS_SIMULADOS:
    import torch
    import torch.nn.functional as F
    from torchvision import models as tv_models
    torch.manual_seed(SEED)
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Device:", DEVICE, "|", torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "sin GPU")
''')

md(r"""
## Datos: manifiesto de la Actividad 5 y muestras

Solo entran las imagenes **conservadas**. Las etiquetas y los controles positivos de cada dataset:

- Zenodo, Mendeley rodilla y PelviXNet: su clase (senal).
- Kaggle: grado KL (senal y, a la vez, control positivo: el ResNet34-OAI fue entrenado para el).
- FracAtlas: fractura (senal); material metalico y otra region en la placa (controles, del indice auditado).
- DENTEX: caries (senal) y diente impactado (control), solo en las panoramicas con diagnosticos.
""")

code(r'''
# ---------- Manifiesto y muestras ----------
MAN = pd.read_csv(os.path.join(CACHE_DIR, "manifiesto_dedup.csv"), dtype=str)
D = MAN[(MAN["region"] == REGION) & (MAN["decision"] == "conservar")].copy()
rng = np.random.default_rng(SEED)

if "kaggle_rodilla_kl" in DSS:
    k = D[D["dataset"] == "kaggle_rodilla_kl"]
    pac = k["id_paciente"].unique()
    elegidos = set(rng.choice(pac, min(PACIENTES_KAGGLE, len(pac)), replace=False))
    D = D[(D["dataset"] != "kaggle_rodilla_kl") | D["id_paciente"].isin(elegidos)]
if "dentex_mandibula" in DSS:
    x = D[D["dataset"] == "dentex_mandibula"]
    con = x[x["etiqueta_final"] != "desconocido"]
    sin = x[x["etiqueta_final"] == "desconocido"]
    sin = sin.sample(max(0, min(len(sin), MAX_DENTEX - len(con))), random_state=SEED)
    D = pd.concat([D[D["dataset"] != "dentex_mandibula"], con, sin])
D = D.reset_index(drop=True)
D["clave"] = D["dataset"] + "::" + D["path"]

# --- objetivos: (nombre, dataset, tipo, columna) ---
OBJETIVOS = []
for ds in ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl", "fracatlas_cadera", "pelvixnet_cadera"]:
    if ds in DSS:
        col = "y__" + ds
        D[col] = np.where(D["dataset"] == ds, D["etiqueta_final"], None)
        OBJETIVOS.append(("%s: etiqueta" % NOMBRE[ds], ds, "control" if ds == "kaggle_rodilla_kl" else "senal", col))
if "fracatlas_cadera" in DSS:
    idx = pd.read_csv(os.path.join(CACHE_DIR, "indice_auditado__fracatlas_cadera.csv"), dtype=str)
    for c, nombre in [("hardware", "material metalico"), ("mixed", "otra region")]:
        m = dict(zip(idx["path"], idx[c]))
        col = "y__fracatlas_" + c
        D[col] = np.where(D["dataset"] == "fracatlas_cadera", D["path"].map(m), None)
        OBJETIVOS.append(("FracAtlas: %s" % nombre, "fracatlas_cadera", "control", col))
if "dentex_mandibula" in DSS:
    es = (D["dataset"] == "dentex_mandibula") & (D["etiqueta_final"] != "desconocido")
    for diag, tipo in [("Caries", "senal"), ("Impacted", "control")]:
        col = "y__dentex_" + diag.lower()
        D[col] = np.where(es, D["etiqueta_final"].fillna("").str.split(";").apply(lambda s: str(diag in s)), None)
        OBJETIVOS.append(("DENTEX: %s" % diag, "dentex_mandibula", tipo, col))

print("Imagenes por dataset:", D["dataset"].map(NOMBRE).value_counts().to_dict())
print("Grupos de particion:", D["grupo_particion"].nunique())
for nombre, ds, tipo, col in OBJETIVOS:
    print("  %-30s %-7s %s" % (nombre, tipo, D[col].dropna().value_counts().to_dict()))
''')

md(r"""
## Imagenes: descarga y lectura

Las rutas del manifiesto son las de las auditorias, asi que cada dataset se descarga en la misma
carpeta y con el mismo procedimiento. Si alguna ruta no aparece, se busca por sus ultimos componentes.
Cada imagen se lee una sola vez, se reduce a `LADO_BASE` de lado mayor (sin deformar) y se guarda como
imagen de trabajo; todas las combinaciones parten de ella.
""")

code(r'''
# ---------- Descarga (mismo procedimiento que las auditorias) ----------
IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".dcm", ".dicom", ".nii", ".nii.gz")


def _es_zip(p):
    return os.path.exists(p) and zipfile.is_zipfile(p)


def bajar(url, destino, intentos=3):
    """Zip completo en `destino`: copia manual de Drive, o wget / curl con reintentos."""
    if _es_zip(destino):
        return
    manual = os.path.join(ZIPS_MANUALES, os.path.basename(destino))
    if os.path.exists(manual):
        print("  copia manual de Drive:", manual)
        shutil.copy(manual, destino)
        if _es_zip(destino):
            return
    for k in range(intentos):
        print("  descargando %s (intento %d) ..." % (destino, k + 1))
        subprocess.run(["wget", "-q", "-c", "--timeout=120", "-O", destino, url], capture_output=True)
        if _es_zip(destino):
            return
        subprocess.run(["curl", "-L", "-s", "-A", "Mozilla/5.0", "-o", destino, url], capture_output=True)
        if _es_zip(destino):
            return
        time.sleep(10 * (k + 1))
    raise RuntimeError("No se pudo descargar %s. Bajarlo a mano y dejarlo en %s" % (destino, manual))


def extraer_rar(rar, destino):
    for h in ("unrar", "7z", "bsdtar"):
        if shutil.which(h):
            break
    else:
        subprocess.run(["apt-get", "-qq", "install", "-y", "unrar"], capture_output=True)
        h = "unrar"
    os.makedirs(destino, exist_ok=True)
    cmd = {"unrar": ["unrar", "x", "-o+", "-inul", rar, destino + os.sep], "7z": ["7z", "x", "-y", "-o" + destino, rar],
           "bsdtar": ["bsdtar", "-xf", rar, "-C", destino]}[h]
    subprocess.run(cmd, check=True, capture_output=True)


def conseguir(ds):
    cfg = DESCARGAS[ds]
    if os.path.isdir(cfg["dir"]) and any(os.scandir(cfg["dir"])):
        return
    print("Preparando", NOMBRE[ds])
    if "kaggle" in cfg:
        import kagglehub
        ruta = kagglehub.dataset_download(cfg["kaggle"])
        os.makedirs(cfg["dir"], exist_ok=True)
        for n in os.listdir(ruta):
            src, dst = os.path.join(ruta, n), os.path.join(cfg["dir"], n)
            if not os.path.exists(dst):
                (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
        return
    pares = [(c, u, z) for c, u, z in cfg["zips"]] if "zips" in cfg else [(None, cfg["url"], cfg["zip"])]
    for _, url, zp in pares:
        bajar(url, zp)
        with zipfile.ZipFile(zp) as z:
            z.extractall(cfg["dir"])
    for root, _, files in os.walk(cfg["dir"]):          # zips internos y partes .rar
        for f in sorted(files):
            p = os.path.join(root, f)
            if f.lower().endswith(".zip") and not os.path.isdir(os.path.splitext(p)[0]):
                with zipfile.ZipFile(p) as z:
                    z.extractall(os.path.splitext(p)[0])
            if cfg.get("rar") and f.lower().endswith(".rar"):
                extraer_rar(p, os.path.join(root, "__rar__" + os.path.splitext(f)[0]))


def resolver(ds, paths):
    """Ruta real de cada imagen del manifiesto."""
    if all(os.path.exists(p) for p in paths):
        return list(paths)
    conseguir(ds)
    if all(os.path.exists(p) for p in paths):
        return list(paths)
    cola = {}
    for r, _, fs in os.walk(DESCARGAS[ds]["dir"]):
        for f in fs:
            if f.lower().endswith(IMG_EXT):
                partes = os.path.normpath(os.path.join(r, f)).split(os.sep)
                for n in (3, 2):
                    cola.setdefault("/".join(partes[-n:]).lower(), os.path.join(r, f))
    out = []
    for p in paths:
        if os.path.exists(p):
            out.append(p)
            continue
        partes = os.path.normpath(p.replace("\\", "/")).split(os.sep)
        out.append(cola.get("/".join(partes[-3:]).lower()) or cola.get("/".join(partes[-2:]).lower()))
    return out
''')

code(r'''
# ---------- Lectura (mismas funciones que las auditorias: DICOM, NIfTI y 16 bits) ----------
def load_gray(path):
    low = path.lower()
    if low.endswith((".nii", ".nii.gz")):
        import nibabel as nib
        a = np.asanyarray(nib.load(path).dataobj)
        if a.dtype.names:
            a = np.stack([a[n] for n in a.dtype.names], axis=-1)
        a = np.squeeze(a)
        if a.ndim == 3 and a.shape[-1] in (3, 4):
            a = a[..., :3].astype(np.float32).mean(axis=2)
        elif a.ndim == 3:
            a = a[..., 0]
        return a.astype(np.float32)
    if low.endswith((".dcm", ".dicom")):
        import pydicom
        dcm = pydicom.dcmread(path, force=True)
        a = dcm.pixel_array.astype(np.float32) * float(getattr(dcm, "RescaleSlope", 1) or 1) \
            + float(getattr(dcm, "RescaleIntercept", 0) or 0)
        if str(getattr(dcm, "PhotometricInterpretation", "")).strip() == "MONOCHROME1":
            a = a.max() - a
        return a[0] if a.ndim > 2 else a
    im = Image.open(path)
    if im.mode in ("RGB", "RGBA", "P", "LA", "CMYK", "YCbCr"):
        return np.asarray(im.convert("L"), dtype=np.float32)
    return np.asarray(im).astype(np.float32)


def reducir(a, lado):
    """Reduce (nunca amplia) para que el lado mayor sea `lado`, sin deformar."""
    h, w = a.shape
    f = lado / max(h, w)
    if f >= 1:
        return a.astype(np.float32)
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(
        (max(1, round(w * f)), max(1, round(h * f))), Image.BILINEAR), dtype=np.float32)


def ruta_base(clave):
    return os.path.join(BASE_DIR, hashlib.md5(clave.encode()).hexdigest() + ".npy")


def preparar_base():
    rutas = {}
    for ds in DSS:
        sub = D[D["dataset"] == ds]
        rutas.update(dict(zip(sub["clave"], resolver(ds, list(sub["path"])))))
    faltan = [c for c, r in rutas.items() if r is None]
    if faltan:
        raise FileNotFoundError("%d imagenes no aparecen (p. ej. %s)" % (len(faltan), faltan[0]))
    pend = [c for c in D["clave"] if not os.path.exists(ruta_base(c))]

    def una(c):
        np.save(ruta_base(c), reducir(load_gray(rutas[c]), LADO_BASE))
    with ThreadPoolExecutor(HILOS) as ex:
        list(tqdm(ex.map(una, pend), total=len(pend), desc="Imagenes de trabajo"))
    print("Imagenes de trabajo listas:", len(D), "(nuevas: %d)" % len(pend))


preparar_base()
''')

md(r"""
## Geometria
""")

code(r'''
# ---------- Geometria ----------
def norm01(a):
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / (hi - lo + 1e-8), 0, 1)


def mascara_contenido(a):
    """Pixeles que no son fondo ni relleno (casi negros o casi blancos)."""
    an = norm01(a)
    return (an > 0.03) & (an < 0.99)


def recorte_contenido(a, margen=0.01):
    m = mascara_contenido(a)
    filas = np.where(m.mean(axis=1) > 0.05)[0]
    cols = np.where(m.mean(axis=0) > 0.05)[0]
    h, w = a.shape
    if len(filas) < 2 or len(cols) < 2:
        return a, True
    y0, y1, x0, x1 = filas[0], filas[-1] + 1, cols[0], cols[-1] + 1
    if (y1 - y0) * (x1 - x0) < 0.2 * h * w:          # recorte sospechoso: se deja la imagen entera
        return a, True
    dy, dx = int(margen * h), int(margen * w)
    return a[max(0, y0 - dy):min(h, y1 + dy), max(0, x0 - dx):min(w, x1 + dx)], False


def _suave(v, k):
    k = max(1, int(k))
    return np.convolve(v, np.ones(k) / k, mode="same")


def angulo_eje(a):
    """Angulo (grados, con signo) del eje principal de lo mas brillante respecto de la vertical, y si la
    forma es alargada (cociente de autovalores > 2,5). Si no es alargada, el eje no es confiable."""
    an = norm01(a)
    m = mascara_contenido(a)
    if m.sum() < 50:
        return 0.0, False
    yy, xx = np.nonzero(m & (an >= np.quantile(an[m], 0.8)))
    if len(xx) < 50:
        return 0.0, False
    vals, vecs = np.linalg.eigh(np.cov(np.stack([xx - xx.mean(), yy - yy.mean()])))
    vx, vy = vecs[:, -1]
    if vy < 0:
        vx, vy = -vx, -vy
    return float(np.degrees(np.arctan2(vx, vy))), bool(vals[-1] > 2.5 * max(vals[0], 1e-8))


def girar(a, ang):
    """Gira la imagen para llevar a la vertical un eje que forma `ang` grados con ella."""
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").rotate(-ang, resample=Image.BILINEAR,
                                                                             expand=True, fillcolor=0.0))


def _hueso(a):
    an = norm01(a)
    m = mascara_contenido(a)
    return m & (an >= np.quantile(an[m], 0.75)) if m.sum() > 50 else m


def separar_bilateral(a):
    """Si hay un valle claro en el centro del perfil de columnas, se queda con la rodilla con mas hueso."""
    hueso = _hueso(a)
    h, w = a.shape
    p = _suave(hueso.mean(axis=0), 0.05 * w)
    c0, c1 = int(0.3 * w), int(0.7 * w)
    if c1 <= c0 + 2:
        return a, False
    xv = c0 + int(np.argmin(p[c0:c1]))
    izq, der = (p[:xv].max() if xv > 0 else 0), p[xv:].max()
    if min(izq, der) > 0 and p[xv] < 0.35 * min(izq, der):
        return (a[:, :xv] if hueso[:, :xv].sum() >= hueso[:, xv:].sum() else a[:, xv:]), True
    return a, False


def razon_recorte(a):
    """Ancho del hueso / alto de la imagen: alto en un recorte de la articulacion, bajo en una placa completa."""
    yy, xx = np.nonzero(_hueso(a))
    if len(xx) < 50:
        return 0.0
    return float((np.quantile(xx, 0.95) - np.quantile(xx, 0.05)) / a.shape[0])


def roi_rodilla(a, adaptativa=False):
    """1) separa las placas bilaterales; 2) endereza si el hueso es alargado; 3) recorta alrededor de la
    interlinea articular. Es una regla simple, sin modelo: los casos dudosos quedan marcados.
    Con adaptativa=True no recorta las imagenes que ya son un recorte de la articulacion."""
    info = {"bilateral": False, "sin_articulacion": False, "ya_recorte": False}
    a, _ = recorte_contenido(a)
    a0 = a
    a, info["bilateral"] = separar_bilateral(a)
    a, _ = recorte_contenido(a)
    if adaptativa and info["bilateral"] and razon_recorte(a) >= UMBRAL_RECORTE:
        # Una placa bilateral de verdad deja una pierna larga y angosta en cada mitad. Si la mitad sigue
        # siendo "ancha", el valle era la escotadura de un recorte de la articulacion: no se separa.
        info.update(bilateral=False, ya_recorte=True)
        return a0, info
    ang, alargado = angulo_eje(a)
    if alargado and abs(ang) > 3:
        a, _ = recorte_contenido(girar(a, ang))
        if not info["bilateral"]:                       # una placa bilateral girada se ve recien al enderezar
            a, info["bilateral"] = separar_bilateral(a)
            a, _ = recorte_contenido(a)
    hueso = _hueso(a)
    h, w = a.shape
    yy, xx = np.nonzero(hueso)
    if len(xx) < 50:
        info["sin_articulacion"] = True
        return a, info
    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
    if adaptativa and ancho / h >= UMBRAL_RECORTE:
        info["ya_recorte"] = True
        return a, info
    cx = int(np.median(xx))
    # interlinea articular: la fila con menos hueso en la columna osea, entre el 15 % y el 85 % de la altura
    x0c, x1c = max(0, int(cx - ancho / 2)), min(w, int(cx + ancho / 2) + 1)
    r = _suave(hueso[:, x0c:x1c].mean(axis=1), 0.03 * h)
    f0, f1 = int(0.15 * h), int(0.85 * h)
    banda = r[f0:f1]
    if len(banda) and banda.min() < 0.6 * np.median(banda):
        cy = f0 + int(np.argmin(banda))
    else:
        cy, info["sin_articulacion"] = h // 2, True
    lado = int(np.clip(2.0 * ancho, 0.6 * min(h, w), min(h, w)))
    y0 = int(np.clip(cy - lado // 2, 0, h - lado))
    x0 = int(np.clip(cx - lado // 2, 0, w - lado))
    return a[y0:y0 + lado, x0:x0 + lado], info


def roi_mandibula(a):
    a, _ = recorte_contenido(a)
    h, w = a.shape
    return a[int(0.15 * h):int(0.95 * h), int(0.2 * w):int(0.8 * w)], {}


def geometria(a, G):
    """Devuelve (recorte, rellenar_a_cuadrado, info)."""
    if G == "G0":
        return a, False, {}
    if G == "G1":
        return a, True, {}
    if G == "G2" or (G == "G3" and REGION == "cadera"):
        c, fb = recorte_contenido(a)
        return c, True, {"sin_recorte": fb}
    if G in ("G3", "G4") and REGION == "rodilla":
        c, info = roi_rodilla(a, adaptativa=(G == "G4"))
        return c, True, info
    if G == "G3" and REGION == "mandibula":
        c, info = roi_mandibula(a)
        return c, True, info
    raise ValueError(G)


def a_cuadrado(u8):
    h, w = u8.shape
    s = max(h, w)
    out = np.zeros((s, s), dtype=np.uint8)
    out[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = u8
    return out
''')

md(r"""
## Intensidad

Las estadisticas de I1 (media y desvio de cada fuente) e I4 (escala estandar comun) se ajustan con
`N_AJUSTE` imagenes por dataset, despues de aplicar la geometria y solo sobre el contenido. La escala
de Nyul es el promedio de los landmarks de las tres fuentes con el mismo peso cada una.
""")

code(r'''
# ---------- Intensidad ----------
def to_uint8(a):
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-8:
        return np.zeros(a.shape, dtype=np.uint8)
    return ((a - lo) / (hi - lo) * 255.0).astype(np.uint8)


def _creciente(v, eps=1e-6):
    v = np.asarray(v, dtype=np.float64).copy()
    for i in range(1, len(v)):
        if v[i] <= v[i - 1]:
            v[i] = v[i - 1] + eps
    return v


def ajustar_intensidad(G):
    """Media/desvio por fuente (I1) y escala estandar comun de Nyul (I4), sin etiquetas."""
    stats, marcas = {}, {}
    for ds in DSS:
        sub = D[D["dataset"] == ds].sample(min(N_AJUSTE, int((D["dataset"] == ds).sum())), random_state=SEED)
        s, s2, n, lm = 0.0, 0.0, 0, []
        for c in sub["clave"]:
            a, _, _ = geometria(np.load(ruta_base(c)), G)
            v = a[mascara_contenido(a)].astype(np.float64)
            if v.size < 10:
                continue
            s, s2, n = s + v.sum(), s2 + (v ** 2).sum(), n + v.size
            p = np.percentile(v, NYUL_PERCENTILES)
            if p[-1] - p[0] > 1e-8:
                lm.append((p - p[0]) / (p[-1] - p[0]) * 255.0)
        mu = s / max(n, 1)
        stats[ds] = (mu, float(np.sqrt(max(s2 / max(n, 1) - mu ** 2, 0)) + 1e-8))
        marcas[ds] = np.mean(lm, axis=0) if lm else np.linspace(0, 255, len(NYUL_PERCENTILES))
    return {"zscore": stats, "nyul": np.mean([marcas[d] for d in DSS], axis=0)}


def intensidad(a, m, I, aj, ds):
    if I == "I0":
        return to_uint8(a)
    if I == "I1":
        mu, sd = aj["zscore"][ds]
        z = np.clip((a - mu) / sd, -3, 3)
        return ((z + 3) / 6 * 255).astype(np.uint8)
    if I == "I2":
        return (exposure.equalize_hist(a, mask=m if m.sum() > 10 else None) * 255).astype(np.uint8)
    if I == "I3":
        a01 = (a - a.min()) / (a.max() - a.min() + 1e-8)
        return (exposure.equalize_adapthist(a01, clip_limit=0.01) * 255).astype(np.uint8)
    if I == "I4":
        v = a[m] if m.sum() > 10 else a.ravel()
        src = _creciente(np.percentile(v, NYUL_PERCENTILES))
        return np.clip(np.interp(a, src, _creciente(aj["nyul"])), 0, 255).astype(np.uint8)
    raise ValueError(I)
''')

md(r"""
## Modelos y extraccion

Los mismos dos modelos y la misma entrada que en las actividades 3 y 4: DenseNet121-XRay a 224 px
(escala [-1024, 1024]) y ResNet34-OAI con su preprocesado nativo a 512 px. Cada combinacion se guarda
en `a6<version>__<region>__<G>__<I>.npz` y no se recalcula si ya existe.
""")

code(r'''
# ---------- Modelos ----------
def preprocesado_oai_nativo(u8, lado):
    a = u8.astype(np.float64)
    lo, hi = np.percentile(a, [5, 99])
    a = np.clip(a, lo, hi)
    a = a - a.mean()
    a = a / max(np.sqrt(10.0 + (a ** 2).mean()), 1e-8)
    a = np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    c = int(round(lado * 896 / 1024))
    o = (lado - c) // 2
    return np.repeat(a[None, o:o + c, o:o + c], 3, axis=0)


def entrada_xrv(u8):
    a = np.asarray(Image.fromarray(u8, mode="L").resize((XRV_LADO, XRV_LADO), Image.BILINEAR), dtype=np.float32)
    return (a / 255.0 * 2048.0 - 1024.0)[None]


def cargar_oai():
    wdir, zp = "knee_oai_weights", "2020_03_DLTLMT_ModelWeights.zip"
    url = "https://zenodo.org/records/11479344/files/2020_03_DLTLMT_ModelWeights.zip?download=1"
    wp = None
    for root, _, fs in os.walk(wdir) if os.path.exists(wdir) else []:
        for f in fs:
            if f.endswith("best_weights.pth"):
                wp = os.path.join(root, f)
    if wp is None:
        if not os.path.exists(zp) or os.path.getsize(zp) < 3_000_000_000:
            subprocess.run(["wget", "-c", "-q", "-O", zp, url], check=True)
        with zipfile.ZipFile(zp) as z:
            cand = sorted(x for x in z.namelist() if x.endswith("best_weights.pth"))
            z.extract(cand[0], wdir)
            wp = os.path.join(wdir, cand[0])

    class MultiOutputKneeModel(torch.nn.Module):
        def __init__(self, core, nf):
            super().__init__()
            self.resnet_model = core
            self.y1o = torch.nn.Linear(nf, 2)
            self.y2o = torch.nn.Linear(nf, 5)

        def forward(self, x):
            m = self.resnet_model
            x = m.maxpool(m.relu(m.bn1(m.conv1(x))))
            x = m.layer4(m.layer3(m.layer2(m.layer1(x))))
            return torch.flatten(F.adaptive_avg_pool2d(x, (1, 1)), 1)

    base = tv_models.resnet34(weights=None)
    nf = base.fc.in_features
    base.fc = torch.nn.Sequential()
    model = MultiOutputKneeModel(base, nf)
    try:
        st = torch.load(wp, map_location="cpu")
    except Exception:
        st = torch.load(wp, map_location="cpu", weights_only=False)
    model.load_state_dict(st)
    return model.eval().to(DEVICE)


if MODELOS_SIMULADOS:
    _P = {}

    def embeber(nombre, lote):
        """Solo para probar sin GPU: proyeccion aleatoria fija de la entrada reducida."""
        x = np.stack([np.asarray(Image.fromarray(t[0].astype(np.float32), mode="F").resize((16, 16))).ravel()
                      for t in lote])
        if nombre not in _P:
            _P[nombre] = np.random.default_rng(len(nombre)).normal(size=(x.shape[1], 32))
        return np.maximum(x @ _P[nombre], 0)
    MODELOS = {"DenseNet121-XRay": "xrv", "ResNet34-OAI-Knee-nativo512": "oai"}
else:
    import torchxrayvision as xrv
    _M = {"DenseNet121-XRay": xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(DEVICE),
          "ResNet34-OAI-Knee-nativo512": cargar_oai()}
    MODELOS = {"DenseNet121-XRay": "xrv", "ResNet34-OAI-Knee-nativo512": "oai"}

    @torch.no_grad()
    def embeber(nombre, lote):
        x = torch.from_numpy(np.stack(lote)).float().to(DEVICE)
        m = _M[nombre]
        if MODELOS[nombre] == "oai":
            f = m(x)
        else:
            f = torch.flatten(F.adaptive_avg_pool2d(F.relu(m.features(x)), (1, 1)), 1)
        return f.cpu().numpy()
print("Modelos:", list(MODELOS), "(simulados)" if MODELOS_SIMULADOS else "")
''')

code(r'''
# ---------- Procesar una combinacion ----------
BINS = np.linspace(0, 256, 65)
COLS_ATAJO = ["media", "desvio", "p01", "p99", "fraccion_relleno", "proporcion"]


def procesar(c, ds, G, I, aj):
    a, rellenar, info = geometria(np.load(ruta_base(c)), G)
    m = mascara_contenido(a)
    u8 = intensidad(a, m, I, aj, ds)
    h, w = u8.shape
    hist = np.histogram(u8[m] if m.sum() > 10 else u8, bins=BINS)[0].astype(np.float32)
    img = a_cuadrado(u8) if rellenar else u8
    s = img.shape[0] if rellenar else 1
    f = [float(u8.mean()), float(u8.std()), float(np.percentile(u8, 1)), float(np.percentile(u8, 99)),
         1 - h * w / (s * s) if rellenar else 0.0, h / w]
    return img, f, hist / max(hist.sum(), 1), info


def ruta_combo(G, I):
    return os.path.join(CACHE_DIR, "a6%s__%s__%s%s__%s.npz" % (VERSION, REGION, G, VERSION_GEOMETRIA.get(G, ""), I))


def correr(G, I):
    p = ruta_combo(G, I)
    if os.path.exists(p):
        d = np.load(p, allow_pickle=True)
        if list(d["claves"]) == list(D["clave"]):
            return {k: d[k] for k in d.files}
        print("cache con otras imagenes, se recalcula:", p)
    aj = ajustar_intensidad(G) if I in ("I1", "I4") else None
    filas = list(zip(D["clave"], D["dataset"]))
    X = {n: [] for n in MODELOS}
    feats, hists, bil, sinart, yarec = [], [], [], [], []
    with ThreadPoolExecutor(HILOS) as ex:
        for k0 in tqdm(range(0, len(filas), BATCH * 4), desc="%s + %s" % (G, I), leave=False):
            res = list(ex.map(lambda t: procesar(t[0], t[1], G, I, aj), filas[k0:k0 + BATCH * 4]))
            for k1 in range(0, len(res), BATCH):
                lote = res[k1:k1 + BATCH]
                for n, tipo in MODELOS.items():
                    ent = [entrada_xrv(r[0]) if tipo == "xrv" else preprocesado_oai_nativo(r[0], OAI_LADO) for r in lote]
                    X[n].append(embeber(n, ent))
            for img, f, h, info in res:
                feats.append(f)
                hists.append(h)
                bil.append(info.get("bilateral", False))
                sinart.append(info.get("sin_articulacion", False) or info.get("sin_recorte", False))
                yarec.append(info.get("ya_recorte", False))
    out = {"claves": np.array(D["clave"]), "feats": np.array(feats), "hists": np.array(hists),
           "bilateral": np.array(bil), "sin_roi": np.array(sinart), "ya_recorte": np.array(yarec)}
    for n in MODELOS:
        out["X__" + n] = np.concatenate(X[n])
    np.savez_compressed(p, **out)
    return out
''')

md(r"""
## Evaluacion
""")

code(r'''
# ---------- Sondas y metricas ----------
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


def sonda(X, y, grupos):
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    clases, n_g = np.unique(y), [len(set(grupos[y == c])) for c in np.unique(y)]
    if len(clases) < 2 or min(n_g) < N_FOLDS:
        return None
    pred = np.empty(len(y), dtype=object)
    for tr, te in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "azar": 1 / len(clases), "exactitud": float(balanced_accuracy_score(y, pred)),
            "ic_inf": lo, "ic_sup": hi}


def distancia_intensidad(hists):
    """Distancia de Wasserstein media entre las distribuciones de intensidad de las fuentes (0-255)."""
    centros = (BINS[:-1] + BINS[1:]) / 2
    prom = {ds: hists[(D["dataset"] == ds).values].mean(axis=0) for ds in DSS}
    pares = [(a, b) for i, a in enumerate(DSS) for b in DSS[i + 1:]]
    return float(np.mean([wasserstein_distance(centros, centros, prom[a] + 1e-12, prom[b] + 1e-12) for a, b in pares]))


def evaluar(G, I, r):
    filas = []
    base = {"region": REGION, "geometria": G, "intensidad": I}
    y_ds, g = D["dataset"].values, D["grupo_particion"].values
    for n in MODELOS:
        X = r["X__" + n]
        X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
        s = sonda(X, y_ds, g)
        if s:
            filas.append({**base, "modelo": n, "sonda": "huella", "objetivo": "dataset de origen", **s})
        for nombre, ds, tipo, col in OBJETIVOS:
            ok = D[col].notna().values
            s = sonda(X[ok], D.loc[ok, col].values, g[ok])
            if s:
                filas.append({**base, "modelo": n, "sonda": tipo, "objetivo": nombre, **s})
    s = sonda(r["feats"], y_ds, g)
    if s:
        filas.append({**base, "modelo": "sin imagen (%s)" % ", ".join(COLS_ATAJO), "sonda": "atajo",
                      "objetivo": "dataset de origen", **s})
    filas.append({**base, "modelo": "-", "sonda": "distancia de intensidad", "objetivo": "media entre fuentes",
                  "exactitud": distancia_intensidad(r["hists"])})
    return filas


RES = []           # todas las filas
COMBOS = []        # en orden de simplicidad


def evaluar_combos(combos):
    for G, I in combos:
        if (G, I) in COMBOS:
            continue
        r = correr(G, I)
        RES.extend(evaluar(G, I, r))
        COMBOS.append((G, I))
        extra = ""
        if G in ("G3", "G4"):
            extra = " | bilaterales: %d, sin ROI clara: %d" % (int(r["bilateral"].sum()), int(r["sin_roi"].sum()))
        if G == "G4" and "ya_recorte" in r:
            yr = pd.Series(r["ya_recorte"]).groupby(D["dataset"].map(NOMBRE).values).mean()
            extra += " | ya eran un recorte (no se recortan): " + ", ".join("%s %.0f %%" % (k, 100 * v) for k, v in yr.items())
        print("listo %s + %s%s" % (G, I, extra))


def tabla():
    T = pd.DataFrame(RES)
    return T
''')

code(r'''
# ---------- Regla de seleccion ----------
def resumen(T, combos):
    """Huella media y admisibilidad de cada combinacion frente a G0 + I0."""
    hu = T[T["sonda"] == "huella"].pivot_table(index=["geometria", "intensidad"], columns="modelo", values="exactitud")
    obj = T[T["sonda"].isin(["senal", "control"])].set_index(["geometria", "intensidad", "modelo", "objetivo"])
    base = obj.xs(("G0", "I0"), level=["geometria", "intensidad"])
    filas = []
    for G, I in combos:
        caidas = []
        if (G, I) != ("G0", "I0"):
            o = obj.xs((G, I), level=["geometria", "intensidad"])
            for k, b in base.iterrows():
                if k in o.index:
                    v = o.loc[k]
                    if v["exactitud"] < b["exactitud"] - MARGEN_NO_INFERIOR and v["ic_sup"] < b["exactitud"]:
                        caidas.append("%s / %s (%.3f -> %.3f)" % (k[1], k[0].split("-")[0], b["exactitud"], v["exactitud"]))
        at = T[(T["sonda"] == "atajo") & (T["geometria"] == G) & (T["intensidad"] == I)]["exactitud"]
        di = T[(T["sonda"] == "distancia de intensidad") & (T["geometria"] == G) & (T["intensidad"] == I)]["exactitud"]
        filas.append({"geometria": G, "intensidad": I,
                      "huella_media": float(hu.loc[(G, I)].mean()) if (G, I) in hu.index else np.nan,
                      **{"huella " + m.split("-")[0]: hu.loc[(G, I), m] for m in hu.columns if (G, I) in hu.index},
                      "atajo_sin_imagen": float(at.iloc[0]) if len(at) else np.nan,
                      "distancia_intensidad": float(di.iloc[0]) if len(di) else np.nan,
                      "admisible": not caidas, "caidas": "; ".join(caidas)})
    return pd.DataFrame(filas)


def elegir(R):
    """Menor huella media entre las admisibles; empate (< EMPATE) -> la mas simple (orden de R)."""
    adm = R[R["admisible"]].reset_index(drop=True)
    mejor = adm["huella_media"].min()
    return adm[adm["huella_media"] <= mejor + EMPATE].iloc[0]
''')

md(r"""
## Etapa 1 — Geometria (con intensidad I0)
""")

code(r'''
# ---------- Etapa 1 ----------
evaluar_combos([(G, "I0") for G in GEOMETRIAS])
R1 = resumen(tabla(), [(G, "I0") for G in GEOMETRIAS])
with pd.option_context("display.width", 250, "display.max_colwidth", 80):
    print(R1.round(3).to_string(index=False))
E1 = elegir(R1)
G_MEJOR = E1["geometria"]
print("\nGeometria elegida en la etapa 1: %s (%s), huella media %.3f"
      % (G_MEJOR, NOMBRE_METODO[G_MEJOR], E1["huella_media"]))
''')

code(r'''
# ---------- Mosaico de la etapa 1 (lo que entra al DenseNet) ----------
def mosaico(combos, titulo, archivo, n_por_ds=2):
    ej = pd.concat([D[D["dataset"] == ds].sample(min(n_por_ds, int((D["dataset"] == ds).sum())), random_state=SEED)
                    for ds in DSS])
    aj = {}
    fig, axs = plt.subplots(len(ej), len(combos), figsize=(2.1 * len(combos), 2.1 * len(ej)))
    axs = np.atleast_2d(axs)
    for j, (G, I) in enumerate(combos):
        if I in ("I1", "I4") and (G, I) not in aj:
            aj[(G, I)] = ajustar_intensidad(G)
        for i, r in enumerate(ej.itertuples()):
            img = procesar(r.clave, r.dataset, G, I, aj.get((G, I)))[0]
            axs[i, j].imshow(Image.fromarray(img).resize((XRV_LADO, XRV_LADO)), cmap="gray", vmin=0, vmax=255)
            axs[i, j].set_xticks([])
            axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title("%s %s\n%s %s" % (G, NOMBRE_METODO[G], I, NOMBRE_METODO[I]), fontsize=8)
            if j == 0:
                axs[i, j].set_ylabel(NOMBRE[r.dataset], fontsize=8)
    fig.suptitle(titulo, fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, archivo), dpi=150, bbox_inches="tight", facecolor="white")
    plt.show()


mosaico([(G, "I0") for G in GEOMETRIAS], "%s: geometrias (entrada al modelo, intensidad I0)" % REGION.capitalize(),
        "A6_%s_etapa1_geometria.png" % REGION)
''')

md(r"""
## Etapa 2 — Intensidad (sobre la mejor geometria y sobre G0)
""")

code(r'''
# ---------- Etapa 2 ----------
COMBOS_2 = [(G_MEJOR, I) for I in INTENSIDADES[1:]] + [("G0", I) for I in INTENSIDADES[1:]]
evaluar_combos(COMBOS_2)
ORDEN = [(G, I) for G in GEOMETRIAS for I in INTENSIDADES]       # de la mas simple a la mas compleja
TODOS = [c for c in ORDEN if c in COMBOS]
R = resumen(tabla(), TODOS)
with pd.option_context("display.width", 250, "display.max_colwidth", 90):
    print(R.round(3).to_string(index=False))
ELEGIDA = elegir(R)
print("\nCombinacion elegida para %s: %s (%s) + %s (%s)" % (REGION, ELEGIDA["geometria"], NOMBRE_METODO[ELEGIDA["geometria"]],
                                                           ELEGIDA["intensidad"], NOMBRE_METODO[ELEGIDA["intensidad"]]))
b = R[(R["geometria"] == "G0") & (R["intensidad"] == "I0")].iloc[0]
print("Huella media: %.3f (G0 + I0) -> %.3f | atajo sin imagen: %.3f -> %.3f | distancia de intensidad: %.1f -> %.1f"
      % (b["huella_media"], ELEGIDA["huella_media"], b["atajo_sin_imagen"], ELEGIDA["atajo_sin_imagen"],
         b["distancia_intensidad"], ELEGIDA["distancia_intensidad"]))
''')

code(r'''
mosaico([(G_MEJOR, I) for I in INTENSIDADES], "%s: intensidades sobre %s (%s)" % (REGION.capitalize(), G_MEJOR,
                                                                                NOMBRE_METODO[G_MEJOR]),
        "A6_%s_etapa2_intensidad.png" % REGION)
''')

code(r'''
# ---------- Huella por combinacion ----------
T = tabla()
h = T[T["sonda"] == "huella"]
fig, ax = plt.subplots(figsize=(8, 0.42 * len(TODOS) + 1.2))
colores = {"DenseNet121-XRay": "#1f5aa6", "ResNet34-OAI-Knee-nativo512": "#d1495b"}
for i, (G, I) in enumerate(TODOS):
    for k, (m, c) in enumerate(colores.items()):
        r = h[(h["geometria"] == G) & (h["intensidad"] == I) & (h["modelo"] == m)]
        if len(r):
            r = r.iloc[0]
            ax.errorbar(r["exactitud"], i + (k - 0.5) * 0.25, xerr=[[r["exactitud"] - r["ic_inf"]], [r["ic_sup"] - r["exactitud"]]],
                        fmt="o", color=c, ms=4, capsize=2, label=m if i == 0 else None)
    fila = R[(R["geometria"] == G) & (R["intensidad"] == I)].iloc[0]
    if not fila["admisible"]:
        ax.text(1.01, i, "baja la senal", fontsize=7, va="center", color="gray", transform=ax.get_yaxis_transform())
etq = ["%s %s + %s %s" % (G, NOMBRE_METODO[G], I, NOMBRE_METODO[I]) for G, I in TODOS]
sel = TODOS.index((ELEGIDA["geometria"], ELEGIDA["intensidad"]))
ax.set_yticks(range(len(TODOS)))
ax.set_yticklabels(etq, fontsize=8)
ax.get_yticklabels()[sel].set_fontweight("bold")
ax.axvline(1 / len(DSS), color="gray", ls=":", lw=1)
ax.invert_yaxis()
ax.set_xlabel("Exactitud de la sonda de origen (IC95); menor = menos huella; linea punteada = azar")
ax.set_title("%s: huella de origen por combinacion (en negrita, la elegida)" % REGION.capitalize())
ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12 - 0.3 / len(TODOS)), ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "A6_%s_huella_por_combinacion.png" % REGION), dpi=150, bbox_inches="tight",
            facecolor="white")
plt.show()
''')

code(r'''
# ---------- Exportacion ----------
T.to_csv(os.path.join(CACHE_DIR, "armonizacion__%s.csv" % REGION), index=False)
R.to_csv(os.path.join(CACHE_DIR, "armonizacion_resumen__%s.csv" % REGION), index=False)
p = os.path.join(CACHE_DIR, "armonizacion_seleccion.csv")
sel = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()
fila = {"region": REGION, "geometria": ELEGIDA["geometria"], "intensidad": ELEGIDA["intensidad"],
        "huella_media_base": b["huella_media"], "huella_media_elegida": ELEGIDA["huella_media"],
        "atajo_base": b["atajo_sin_imagen"], "atajo_elegida": ELEGIDA["atajo_sin_imagen"],
        "distancia_base": b["distancia_intensidad"], "distancia_elegida": ELEGIDA["distancia_intensidad"],
        "imagenes": len(D)}
sel = pd.concat([sel[sel["region"] != REGION] if len(sel) else sel, pd.DataFrame([fila])], ignore_index=True)
sel.to_csv(p, index=False)
print(sel.round(3).to_string(index=False))
print("\nGuardado en", CACHE_DIR, ": armonizacion__%s.csv, armonizacion_resumen__%s.csv y armonizacion_seleccion.csv"
      % (REGION, REGION))
print("Figuras en", FIG_DIR)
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
