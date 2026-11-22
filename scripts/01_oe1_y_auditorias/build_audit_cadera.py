# -*- coding: utf-8 -*-
"""Genera auditoriaDatasetCadera1/2/3.ipynb (OE2 · Fase 1 · Actividad 2)."""
import copy
import json
import os

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"
TEMPLATE = os.path.join(ROOT, "auditoriaDatasetRodilla1.ipynb")


def lines(text):
    return text.strip("\n").splitlines(keepends=True)


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": lines(text)}


def code(text):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": lines(text)}


# ======================================================================
# Bloques comunes a los tres notebooks
# ======================================================================
def common_config(dataset_block, extra_cfg=""):
    return f'''
# ============================================================
# CONFIGURACION CENTRAL
# ============================================================
SEED = 42

{dataset_block.strip()}
{extra_cfg}
# --- Rutas ---
CACHE_DIR = "embeddings_cache"   # carpeta local, solo si no se usa Drive
DATA_DIR = DS["dir"]
INDEX_CSV_NAME = "indice_auditado__%s.csv" % DATASET   # se guarda dentro de CACHE_DIR
COMPARATIVA_CSV_NAME = "auditoria_comparativa.csv"     # acumula una fila por dataset (rodilla + cadera + mandibula)

# --- Google Drive: el indice auditado y la comparativa quedan disponibles ---
USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"

print("DATASET =", DATASET, "->", DS["nombre"])
'''


INSTALL = '''
import sys, os

IN_COLAB = "google.colab" in sys.modules

if IN_COLAB:
    !pip install -q pydicom nibabel
    if USE_DRIVE_CACHE:
        from google.colab import drive
        drive.mount("/content/drive")
        CACHE_DIR = DRIVE_CACHE_PATH
        print("Indice auditado en Drive:", CACHE_DIR)
else:
    print("Entorno local. Dependencias necesarias: numpy pandas pillow tqdm pydicom nibabel")
'''

IMPORTS = '''
import os, re, random, zipfile, shutil, subprocess, warnings
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm

# pydicom: solo hace falta si alguna imagen viene en DICOM.
try:
    import pydicom
    PYDICOM_OK = True
except ImportError:
    PYDICOM_OK = False

# nibabel: solo hace falta si alguna imagen viene en NIfTI (.nii / .nii.gz).
try:
    import nibabel as nib
    NIBABEL_OK = True
except ImportError:
    NIBABEL_OK = False

warnings.filterwarnings("ignore", category=UserWarning)
Image.MAX_IMAGE_PIXELS = None   # radiografias grandes: evita el aviso de "decompression bomb"
random.seed(SEED)
np.random.seed(SEED)

os.makedirs(CACHE_DIR, exist_ok=True)
INDEX_CSV = os.path.join(CACHE_DIR, INDEX_CSV_NAME)
COMPARATIVA_CSV = os.path.join(CACHE_DIR, COMPARATIVA_CSV_NAME)
print("El indice auditado se guardara en:", INDEX_CSV)
'''

DOWNLOAD_HELPERS = '''
IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".dcm", ".dicom", ".nii", ".nii.gz")
DIRS_IGNORADOS = ("__MACOSX", ".ipynb_checkpoints")


import time

# Opcion manual: si la descarga automatica falla, bajar el zip desde el navegador y
# subirlo a esta carpeta de Drive con el mismo nombre que usa el notebook.
CARPETA_ZIPS_DRIVE = "/content/drive/MyDrive/tesis_datasets"


def _empieza_como_zip(p):
    with open(p, "rb") as f:
        return f.read(2) == b"PK"


def _wget(url, destino, continuar):
    cmd = ["wget", "-nv", "--timeout=120", "--tries=2", "-O", destino, url]
    if continuar:
        cmd.insert(1, "-c")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        return "wget no esta instalado"
    return None if r.returncode == 0 else "wget codigo %d: %s" % (r.returncode, (r.stderr or r.stdout).strip()[-400:])


def _curl(url, destino):
    try:
        r = subprocess.run(["curl", "-L", "--fail", "-sS", "--retry", "2", "-o", destino, url],
                           capture_output=True, text=True)
    except FileNotFoundError:
        return "curl no esta instalado"
    return None if r.returncode == 0 else "curl codigo %d: %s" % (r.returncode, r.stderr.strip()[-400:])


def _requests(url, destino):
    try:
        import requests
        with requests.get(url, stream=True, timeout=120, headers={"User-Agent": "Mozilla/5.0"}) as resp:
            resp.raise_for_status()
            with open(destino, "wb") as f:
                for trozo in resp.iter_content(1 << 20):
                    f.write(trozo)
        return None
    except Exception as e:
        return "requests: %r" % (e,)


def descargar(url, destino, intentos=3):
    """Deja en 'destino' el zip completo del dataset.

    1. Si ya esta completo en la carpeta de trabajo, lo usa.
    2. Si hay una copia subida a mano en Drive (CARPETA_ZIPS_DRIVE), la copia.
    3. Si no, lo descarga con wget; si falla, con curl y por ultimo con requests (Mendeley
       bloquea a requests con 403, pero no a curl). Reintenta: los servidores de datos
       (Mendeley en particular) a veces fallan de forma momentanea."""
    if os.path.exists(destino) and zipfile.is_zipfile(destino):
        print("  ya descargado:", destino)
        return
    en_drive = os.path.join(CARPETA_ZIPS_DRIVE, os.path.basename(destino))
    if os.path.exists(en_drive):
        print("  copiando la copia manual de Drive:", en_drive)
        shutil.copy(en_drive, destino)
        if zipfile.is_zipfile(destino):
            return
        raise RuntimeError("La copia de Drive '%s' no es un zip completo." % en_drive)

    errores = []
    for k in range(1, intentos + 1):
        # Una descarga parcial que ya empieza como zip se continua; cualquier otra cosa se borra
        continuar = os.path.exists(destino) and _empieza_como_zip(destino)
        if os.path.exists(destino) and not continuar:
            os.remove(destino)
        print("  descargando %s (intento %d de %d) ..." % (destino, k, intentos))
        for metodo in (lambda: _wget(url, destino, continuar), lambda: _curl(url, destino),
                       lambda: _requests(url, destino)):
            err = metodo()
            if err is None and zipfile.is_zipfile(destino):
                print("  descarga completa: %.1f MB" % (os.path.getsize(destino) / 1e6))
                return
            errores.append(err or "lo descargado no es un zip completo (%.1f MB)"
                           % (os.path.getsize(destino) / 1e6 if os.path.exists(destino) else 0))
            if os.path.exists(destino) and not _empieza_como_zip(destino):
                os.remove(destino)
        if k < intentos:
            print("  fallo; reintentando en %d s..." % (15 * k))
            time.sleep(15 * k)

    raise RuntimeError(
        "No se pudo descargar '%s' despues de %d intentos. Errores:\\n  - %s\\n\\n"
        "Alternativa manual: bajar el zip desde el navegador (%s), subirlo a Drive como\\n"
        "  %s\\ny volver a ejecutar esta celda." % (destino, intentos, "\\n  - ".join(errores[-4:]), url, en_drive))


def extraer(zip_path, dest_dir):
    os.makedirs(dest_dir, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dest_dir)
    print("  extraido en", dest_dir)


def _dir_valido(nombre):
    return nombre not in DIRS_IGNORADOS and not nombre.startswith(".")


def _es_imagen(nombre):
    return nombre.lower().endswith(IMG_EXT) and not nombre.startswith(".")


def mostrar_arbol(raiz, max_dirs=40):
    print("\\nEstructura encontrada en '%s':" % raiz)
    n = 0
    for root, dirs, files in os.walk(raiz):
        dirs[:] = sorted(d for d in dirs if _dir_valido(d))
        rel = os.path.relpath(root, raiz)
        imgs = sum(1 for f in files if _es_imagen(f))
        print("   %-58s %s" % (rel[:58], ("%d imagenes" % imgs) if imgs else ""))
        n += 1
        if n >= max_dirs:
            print("   ... (cortado)")
            break
'''

AUDIT_MD = '''
## Auditoria de los datos

**Esto va primero porque puede invalidar todo lo demas.** Si el dataset contiene copias
rotadas o espejadas de la misma radiografia, cualquier analisis posterior contaria copias
como si fueran pacientes distintos.

Se calculan dos huellas por imagen:

- **hash exacto** (average hash de 8x8): detecta copias identicas o casi identicas.
- **hash canonico**: el minimo del hash sobre las 8 transformaciones dihedrales (4 rotaciones
  por 2 espejos). Dos imagenes que sean rotacion o espejo una de la otra comparten hash canonico.

Ademas se registran por imagen el **formato** (modo de color y profundidad de bits), si una
imagen en color es en realidad gris (canales iguales) y las **estadisticas de adquisicion**
(tamano, brillo, contraste, percentiles). Una imagen RGB con canales distintos suele traer
marcas o anotaciones de color quemadas sobre la radiografia.
'''

AUDIT_CODE = '''
def load_dicom(path):
    """Lee un DICOM aplicando RescaleSlope/Intercept, VOI LUT y MONOCHROME1."""
    dcm = pydicom.dcmread(path, force=True)
    arr = dcm.pixel_array.astype(np.float32)
    slope = float(getattr(dcm, "RescaleSlope", 1) or 1)
    inter = float(getattr(dcm, "RescaleIntercept", 0) or 0)
    arr = arr * slope + inter
    try:
        from pydicom.pixel_data_handlers.util import apply_voi_lut
        arr = apply_voi_lut(arr, dcm).astype(np.float32)
    except Exception:
        pass
    if str(getattr(dcm, "PhotometricInterpretation", "")).strip() == "MONOCHROME1":
        arr = arr.max() - arr
    if arr.ndim > 2:
        arr = arr[0] if arr.shape[0] < arr.shape[-1] else arr[..., 0]
    return arr


def es_nifti(path):
    return path.lower().endswith((".nii", ".nii.gz"))


def load_nifti(path):
    """Lee un NIfTI 2D y devuelve (array float32 fila x columna, dtype, canales_iguales, extra).

    El arreglo se usa TAL COMO VIENE. En el dataset de cadera de Mendeley (matriz affine
    identidad, guardado directamente desde una imagen comun) se verifico visualmente que esa
    es la orientacion anatomica correcta: femur vertical y regla legible. Si otro NIfTI viniera
    en ejes (x, y) de escaner, poner NIFTI_TRANSPONER = True en la configuracion. Transponer no
    cambia el hash canonico (es una de las 8 transformaciones dihedrales)."""
    if not NIBABEL_OK:
        raise ImportError("Hay imagenes NIfTI y nibabel no esta instalado. Ejecuta la celda de instalacion.")
    img = nib.load(path)
    a = np.asanyarray(img.dataobj)
    if a.dtype.names:                       # NIfTI RGB24: campos R, G, B
        a = np.stack([a[n] for n in a.dtype.names], axis=-1)
    zooms = [float(z) for z in img.header.get_zooms()]
    forma_original = "x".join(str(s) for s in a.shape)
    a = np.squeeze(a)
    canales_iguales, n_cortes = None, 1
    if a.ndim == 3 and a.shape[-1] in (3, 4):
        rgb = a[..., :3]
        canales_iguales = bool((rgb[..., 0] == rgb[..., 1]).all() and (rgb[..., 1] == rgb[..., 2]).all())
        a = rgb.astype(np.float32).mean(axis=2)
    elif a.ndim == 3:                       # varios cortes: se audita el primero y se registra
        n_cortes = int(a.shape[-1])
        a = a[..., 0]
    if a.ndim != 2:
        raise ValueError("NIfTI con forma inesperada: %s" % forma_original)
    extra = {
        "nifti_forma": forma_original,
        "nifti_dtype": str(img.get_data_dtype()),
        "n_cortes": n_cortes,
        "espaciado_x_mm": zooms[0] if len(zooms) > 0 else np.nan,
        "espaciado_y_mm": zooms[1] if len(zooms) > 1 else np.nan,
        "unidad_espaciado": str(img.header.get_xyzt_units()[0]),
    }
    if globals().get("NIFTI_TRANSPONER", False):
        a = a.T
    return a.astype(np.float32), str(img.get_data_dtype()), canales_iguales, extra


def load_image(path):
    """Devuelve (array float32 en gris, modo, bits, canales_iguales, extra).

    Las imagenes de 16 bits se leen SIN convertir a 8 bits: convert("L") las satura.
    Las de color de 8 bits se pasan a gris igual que en la auditoria de rodilla.
    'extra' trae metadatos propios del formato (por ejemplo, el espaciado en mm del NIfTI)."""
    if es_nifti(path):
        arr, dtype, canales_iguales, extra = load_nifti(path)
        if np.issubdtype(np.dtype(dtype), np.floating):
            # Contenedor flotante: lo que importa es el rango real de los valores
            mx = float(np.nanmax(arr))
            bits = 8 if mx <= 255.5 else (16 if mx <= 65535.5 else 32)
        else:
            bits = int(np.dtype(dtype).itemsize * 8)
        return arr, "NIfTI " + dtype, bits, canales_iguales, extra
    if path.lower().endswith((".dcm", ".dicom")):
        arr = load_dicom(path)
        return arr, "DICOM", 16, None, {}
    im = Image.open(path)
    modo = im.mode
    canales_iguales = None
    if modo in ("RGB", "RGBA", "P", "LA", "CMYK", "YCbCr"):
        rgb = np.asarray(im.convert("RGB"))
        canales_iguales = bool((rgb[..., 0] == rgb[..., 1]).all() and (rgb[..., 1] == rgb[..., 2]).all())
        arr = np.asarray(im.convert("L"), dtype=np.float32)
        bits = 8
    else:
        a = np.asarray(im)
        bits = 16 if a.dtype.itemsize >= 2 else 8
        arr = a.astype(np.float32)
    return arr, modo, bits, canales_iguales, {}


def load_gray(path):
    return load_image(path)[0]


def load_mask(path):
    """Mascara de segmentacion como array entero fila x columna (misma orientacion que la imagen)."""
    if es_nifti(path):
        return np.rint(load_nifti(path)[0]).astype(np.int64)
    return np.asarray(Image.open(path)).astype(np.int64)


def to_uint8(arr):
    """Reescala linealmente cualquier array a [0,255] uint8."""
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-8:
        return np.zeros(arr.shape, dtype=np.uint8)
    return ((arr - lo) / (hi - lo) * 255.0).astype(np.uint8)


def _bits_to_int(bits):
    out = 0
    for b in bits:
        out = (out << 1) | int(b)
    return out


def firma(arr, lado=64):
    """Miniatura normalizada (media 0, desvio 1) para confirmar duplicados por correlacion."""
    small = np.asarray(Image.fromarray(to_uint8(arr)).resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    return (small - small.mean()) / (small.std() + 1e-6)


def image_hashes(arr, size=8):
    """Devuelve (hash_exacto, hash_canonico_dihedral). Mismo metodo que en rodilla."""
    small = np.asarray(Image.fromarray(to_uint8(arr)).resize((size, size), Image.BILINEAR),
                       dtype=np.float32)
    exact = _bits_to_int((small > small.mean()).flatten())
    variants = []
    for k in range(4):
        r = np.rot90(small, k)
        variants.append(r)
        variants.append(np.fliplr(r))
    canonical = min(_bits_to_int((v > v.mean()).flatten()) for v in variants)
    return exact, canonical


audit, fallidas = [], []
FIRMAS = {}   # miniaturas para la confirmacion de duplicados
for r in tqdm(df_index.itertuples(), total=len(df_index), desc="Auditoria"):
    try:
        arr, modo, bits, canales_iguales, extra = load_image(r.path)
    except Exception as e:
        fallidas.append((r.path, repr(e)[:120]))
        continue
    h_exact, h_canon = image_hashes(arr)
    FIRMAS[r.path] = firma(arr)
    fila_audit = {
        "path": r.path,
        "alto": arr.shape[0], "ancho": arr.shape[1],
        "aspecto": arr.shape[1] / arr.shape[0],
        "modo": modo, "bits": bits, "canales_iguales": canales_iguales,
        "brillo_medio": float(arr.mean()),
        "contraste_std": float(arr.std()),
        "p01": float(np.percentile(arr, 1)), "p99": float(np.percentile(arr, 99)),
        "hash_exacto": h_exact, "hash_canonico": h_canon,
    }
    fila_audit.update(extra)
    audit.append(fila_audit)

df_audit = pd.DataFrame(audit)
df_index = df_index.merge(df_audit, on="path", how="inner")
df_audit = df_index.copy()
print("Auditoria completa: %d imagenes." % len(df_index))
if fallidas:
    print("AVISO: %d imagenes no se pudieron leer (quedan fuera del indice):" % len(fallidas))
    for p, e in fallidas[:10]:
        print("   ", p, "->", e)
'''


DUP_MD = '''
## Confirmacion de duplicados por correlacion de pixeles

El hash de 8x8 es rapido pero grueso: en imagenes muy parecidas entre si (recortes
estandarizados, panoramicas dentales) dos radiografias **distintas** pueden compartir hash.
En la auditoria de rodilla esto sobrecontaba mucho los duplicados del dataset de Kaggle.

Por eso cada grupo que comparte hash canonico se revisa comparando miniaturas de 64x64
(con las 8 rotaciones y espejos): dos imagenes son **duplicado confirmado** si su
correlacion es de al menos 0,97, el mismo umbral que se uso al integrar el corpus de rodilla.
Las de 0,92 a 0,97 se cuentan como **casi-duplicados**, sin fusionarlas. Cada imagen se
compara contra un representante por grupo, no en cadena, para evitar que imagenes
diferentes terminen unidas por intermediarias.

El reporte muestra las dos cifras: la del hash (cota superior, comparable con lo ya
reportado) y la confirmada (la que conviene citar).
'''

DUP_CODE = '''
# ---------- Confirmacion de duplicados por correlacion de pixeles ----------
UMBRAL_DUPLICADO = 0.97   # mismo umbral usado al integrar el corpus de rodilla
UMBRAL_CASI = 0.92


def variantes_planas(f):
    """Las 8 transformaciones dihedrales de una firma, aplanadas (8 x N)."""
    out = []
    for k in range(4):
        r = np.rot90(f, k)
        out.append(r.ravel())
        out.append(np.fliplr(r).ravel())
    return np.stack(out)


grupo_conf, n_casi, siguiente = {}, 0, 0
for h, g in df_index.groupby("hash_canonico", sort=False):
    rep_vecs, rep_ids = [], []
    for p in g["path"]:
        f = FIRMAS[p]
        if rep_vecs:
            corr = (np.stack(rep_vecs) @ variantes_planas(f).T).max(axis=1) / f.size
            j = int(np.argmax(corr))
            if corr[j] >= UMBRAL_DUPLICADO:
                grupo_conf[p] = rep_ids[j]
                continue
            if corr[j] >= UMBRAL_CASI:
                n_casi += 1
        grupo_conf[p] = siguiente
        rep_vecs.append(f.ravel())
        rep_ids.append(siguiente)
        siguiente += 1

df_index["grupo_dup_confirmado"] = df_index["path"].map(grupo_conf)
tamanos_grupo = df_index["grupo_dup_confirmado"].map(df_index["grupo_dup_confirmado"].value_counts())
df_index["dup_confirmado"] = (tamanos_grupo > 1).astype(int)
N_CASI_DUPLICADOS = n_casi
df_audit = df_index.copy()

n_hash = int(df_index.duplicated("hash_canonico", keep=False).sum())
print("Imagenes en grupos de hash canonico:        %d" % n_hash)
print("Imagenes en grupos de duplicados CONFIRMADOS: %d" % int(df_index["dup_confirmado"].sum()))
print("Imagenes unicas confirmadas: %d de %d" % (df_index["grupo_dup_confirmado"].nunique(), len(df_index)))
print("Casi-duplicados (correlacion %.2f-%.2f, no fusionados): %d" % (UMBRAL_CASI, UMBRAL_DUPLICADO, n_casi))
'''


def report_code(extra_report, extra_row):
    return f'''
# ---------- Reporte de la auditoria ----------
def reporte_auditoria(df_audit):
    n = len(df_audit)
    n_exact_unique = df_audit["hash_exacto"].nunique()
    n_canon_unique = df_audit["hash_canonico"].nunique()

    print("=" * 64)
    print("REPORTE DE AUDITORIA DE DATOS")
    print(DS["nombre"])
    print("=" * 64)
    print("Imagenes analizadas:            %d" % n)
    print("Hashes exactos distintos:       %d  (%d posibles copias)" % (n_exact_unique, n - n_exact_unique))
    print("Hashes canonicos distintos:     %d  (%d copias incl. rotadas/espejadas)" % (n_canon_unique, n - n_canon_unique))

    dup_exact = df_audit[df_audit.duplicated("hash_exacto", keep=False)]
    dup_canon = df_audit[df_audit.duplicated("hash_canonico", keep=False)]
    print("\\nImagenes en grupos duplicados (exacto):   %d  (%.1f%%)" % (len(dup_exact), 100 * len(dup_exact) / n))
    print("Imagenes en grupos duplicados (canonico): %d  (%.1f%%)" % (len(dup_canon), 100 * len(dup_canon) / n))

    # Duplicados que cruzan clases = problema grave (la misma radiografia con dos etiquetas)
    cross_cls = int((df_audit.groupby("hash_canonico")["clase"].nunique() > 1).sum())
    cross_spl = int((df_audit.groupby("hash_canonico")["split"].nunique() > 1).sum())
    print("Grupos de duplicados que cruzan CLASES:   %d" % cross_cls)
    print("Grupos de duplicados que cruzan SPLITS:   %d" % cross_spl)
    print("  (cifras por hash: cota superior)")

    conf = "dup_confirmado" in df_audit.columns
    if conf:
        n_dup_conf = int(df_audit["dup_confirmado"].sum())
        n_unicas_conf = int(df_audit["grupo_dup_confirmado"].nunique())
        cross_cls_c = int((df_audit.groupby("grupo_dup_confirmado")["clase"].nunique() > 1).sum())
        cross_spl_c = int((df_audit.groupby("grupo_dup_confirmado")["split"].nunique() > 1).sum())
        print("\\nDuplicados CONFIRMADOS por correlacion (>= %.2f):" % UMBRAL_DUPLICADO)
        print("  Imagenes en grupos confirmados: %d  (%.1f%%)" % (n_dup_conf, 100 * n_dup_conf / n))
        print("  Imagenes unicas confirmadas:    %d" % n_unicas_conf)
        print("  Grupos confirmados que cruzan CLASES: %d" % cross_cls_c)
        print("  Grupos confirmados que cruzan SPLITS: %d" % cross_spl_c)
        print("  Casi-duplicados no fusionados:  %d" % N_CASI_DUPLICADOS)
        grupos = df_audit[df_audit["dup_confirmado"] == 1].groupby("grupo_dup_confirmado")
        if grupos.ngroups:
            print("  Grupos confirmados (hasta 10, para revisar a mano):")
            for _, g in list(grupos)[:10]:
                print("    - " + " | ".join("%s [%s]" % (a, s) for a, s in zip(g["archivo"], g["split"])))

    print("\\nImagenes por particion y clase:")
    with pd.option_context("display.width", 200, "display.max_columns", 50):
        print(df_audit.groupby(["split", "clase"]).size().unstack(fill_value=0))

    tam = df_audit.groupby(["alto", "ancho"]).size().sort_values(ascending=False)
    print("\\nTamanos de imagen distintos: %d" % len(tam))
    print("  Mas frecuentes:", {{"%dx%d" % k: int(v) for k, v in tam.head(8).items()}})
    print("  Alto  min/mediana/max: %d / %d / %d" % (df_audit["alto"].min(), df_audit["alto"].median(), df_audit["alto"].max()))
    print("  Ancho min/mediana/max: %d / %d / %d" % (df_audit["ancho"].min(), df_audit["ancho"].median(), df_audit["ancho"].max()))

    print("\\nFormato (modo de color / bits):", df_audit.groupby(["modo", "bits"]).size().to_dict())
    if "espaciado_x_mm" in df_audit.columns:
        esp = df_audit[["espaciado_x_mm", "espaciado_y_mm"]].round(4).astype(str).agg(" x ".join, axis=1)
        print("Espaciado del pixel en mm (cabecera NIfTI), mas frecuentes:", esp.value_counts().head(8).to_dict())
        print("  Unidades declaradas:", df_audit["unidad_espaciado"].value_counts().to_dict())
        if (esp == "1.0 x 1.0").all() and set(df_audit["unidad_espaciado"]) <= {{"unknown"}}:
            print("  AVISO: 1.0 x 1.0 con unidades desconocidas es el valor POR DEFECTO de NIfTI:")
            print("         el archivo no trae el tamano fisico real del pixel.")
        if (df_audit["n_cortes"] > 1).any():
            print("  AVISO: %d archivos traen varios cortes; se audito solo el primero."
                  % int((df_audit["n_cortes"] > 1).sum()))
    color = df_audit[df_audit["canales_iguales"].notna()]
    if len(color):
        n_dif = int((color["canales_iguales"] == False).sum())
        print("Imagenes en color: %d | con canales DISTINTOS (posibles marcas de color): %d" % (len(color), n_dif))

    print("\\nEstadisticas de intensidad por clase:")
    print(df_audit.groupby("clase")[["brillo_medio", "contraste_std"]].agg(["mean", "std"]).round(2))
{extra_report}
    print("\\n" + "-" * 64)
    n_dup_ref = n_dup_conf if conf else len(dup_canon)
    base = "confirmados por correlacion" if conf else "por hash"
    if n_dup_ref > 0.10 * n:
        print("VEREDICTO (%s): el dataset contiene MUCHAS copias o aumentaciones." % base)
    elif n_dup_ref > 0:
        print("VEREDICTO (%s): hay algunos duplicados, pero son pocos." % base)
    else:
        print("VEREDICTO (%s): no se detectaron duplicados." % base)
    if (cross_cls_c if conf else cross_cls) > 0:
        print("  ALERTA: hay imagenes duplicadas etiquetadas con clases DISTINTAS.")
    if conf and len(dup_canon) > 2 * max(n_dup_conf, 1):
        print("  NOTA: el hash sobrecuenta: la mayoria de sus 'duplicados' son imagenes distintas.")
    if df_audit["bits"].nunique() > 1:
        print("  AVISO: conviven imagenes de distinta profundidad de bits (brillo no comparable).")
    print("-" * 64)

    fila = {{
        "dataset": DATASET,
        "nombre": DS["nombre"],
        "region": DS.get("region", "?"),
        "modalidad": DS.get("modalidad", "?"),
        "formato": DS.get("formato", "?"),
        "tipo_etiqueta": DS.get("tipo_etiqueta", "?"),
        "n_imagenes": n,
        "n_unicas": n_canon_unique,
        "dup_exacto_pct": round(100 * len(dup_exact) / n, 1),
        "dup_canonico_pct": round(100 * len(dup_canon) / n, 1),
        "grupos_cruzan_clases": cross_cls,
        "grupos_cruzan_splits": cross_spl,
        "n_tamanos": int(len(tam)),
        "tamano_mas_comun": "%dx%d" % tam.index[0],
        "bits": "/".join(str(b) for b in sorted(df_audit["bits"].unique())),
        "brillo_medio": round(float(df_audit["brillo_medio"].mean()), 1),
    }}
    if "espaciado_x_mm" in df_audit.columns:
        fila["espaciado_mm_mas_comun"] = esp.value_counts().index[0]
    if conf:
        fila["dup_confirmado_pct"] = round(100 * n_dup_conf / n, 1)
        fila["n_unicas_confirmadas"] = n_unicas_conf
        fila["grupos_conf_cruzan_clases"] = cross_cls_c
        fila["grupos_conf_cruzan_splits"] = cross_spl_c
{extra_row}
    return fila


fila = reporte_auditoria(df_audit)

# --- Tabla comparativa acumulada: una fila por dataset (rodilla, cadera y mandibula) ---
if os.path.exists(COMPARATIVA_CSV):
    df_comp = pd.read_csv(COMPARATIVA_CSV)
    df_comp = df_comp[df_comp["dataset"] != DATASET]   # se reemplaza si ya estaba
else:
    df_comp = pd.DataFrame()
df_comp = pd.concat([df_comp, pd.DataFrame([fila])], ignore_index=True)
df_comp.to_csv(COMPARATIVA_CSV, index=False)

print("\\n" + "=" * 64)
print("COMPARATIVA DE DATASETS AUDITADOS HASTA AHORA")
print("=" * 64)
cols_comp = [c for c in ["dataset", "region", "n_imagenes", "n_unicas", "dup_canonico_pct",
                         "dup_confirmado_pct", "grupos_cruzan_clases", "n_tamanos", "tamano_mas_comun"]
             if c in df_comp.columns]
print(df_comp[cols_comp].to_string(index=False))
print("\\nGuardada en:", COMPARATIVA_CSV)
'''


EXPORT_MD = '''
## Exportacion del indice auditado

Se guarda el indice **completo, sin deduplicar**: una fila por imagen con su particion, clase,
formato, tamano, estadisticas de intensidad y hashes. La auditoria no elimina nada; decidir
que hacer con los duplicados y con las imagenes marcadas le corresponde a las etapas
siguientes.
'''

EXPORT = '''
# ---------- Exportacion del indice auditado ----------
df_index.to_csv(INDEX_CSV, index=False)
print("Indice auditado exportado a:", INDEX_CSV)
print("Imagenes: %d" % len(df_index))
print("Columnas:", ", ".join(df_index.columns))
print("\\nImagenes por clase:")
print(df_index["clase"].value_counts().to_string())
'''


def intro(n, fuente, etiquetas, notas, produce_extra=""):
    return f'''
# Auditoria tecnica del dataset de cadera {n} de 3

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 2 — Auditoria tecnica.**

Fuente: **{fuente}**.

**Etiquetas:** {etiquetas}

{notas.strip()}

Este notebook revisa el estado real del dataset **antes** de armonizarlo o analizarlo. No
modifica ni descarta imagenes: solo detecta y reporta, con el mismo protocolo que la
auditoria de rodilla.

- **Duplicados**: copias exactas y copias rotadas o espejadas (hash canonico).
- **Duplicados que cruzan clases**: la misma radiografia con dos etiquetas distintas.
- **Duplicados que cruzan particiones**: fuga de datos entre train, test y val.
- **Formato y resolucion**: tamanos, modo de color y profundidad de bits.
- **Intensidad**: brillo y contraste por clase.

## Como correrlo

No necesita GPU. En Colab: **Entorno de ejecucion → Ejecutar todo**.

## Que produce

1. El **REPORTE DE AUDITORIA DE DATOS** impreso en este notebook.
2. El **indice auditado** (una fila por imagen), guardado en Drive.
3. Una fila en `auditoria_comparativa.csv`, la misma tabla que acumulan los datasets de rodilla.
{produce_extra}'''


# ======================================================================
# Dataset 1 — FracAtlas (subconjunto de cadera)
# ======================================================================
FRAC_DS = '''
# ============================================================
# QUE DATASET AUDITAR
# ============================================================
DATASET = "fracatlas_cadera"

DATASETS = {
    "fracatlas_cadera": {
        "nombre": "FracAtlas - subconjunto de cadera (figshare 22363012)",
        "region": "cadera", "modalidad": "radiografia", "formato": "imagen",
        "tipo_etiqueta": "fractura",
        # Enlace de descarga que publica la API de figshare para FracAtlas.zip (CC BY 4.0)
        "url": "https://ndownloader.figshare.com/files/65518038",
        "zip": "ds_fracatlas.zip",
        "dir": "ds_fracatlas",
    },
}
DS = DATASETS[DATASET]
'''

FRAC_DOWNLOAD_MD = '''
## Descarga e indexado del subconjunto de cadera

FracAtlas trae radiografias de mano, pierna, cadera y hombro. El archivo `dataset.csv` marca
con 0/1 que region aparece en cada imagen, asi que el subconjunto de cadera se toma **directo
de esa columna** (`hip == 1`), sin clasificar nada automaticamente.

Por cada imagen se registran tambien las marcas que trae el propio dataset y que importan
para la auditoria:

- `mixed`: la placa muestra la cadera **y otra region** a la vez.
- `hardware`: hay material de osteosintesis o protesis (metal).
- `vista`: frontal, lateral u oblicua.

La etiqueta es `fracturada` / `no_fracturada`. La particion (train/valid/test) de
`Utilities/Fracture Split` solo existe para las imagenes fracturadas; las demas quedan como
`sin_particion`.
'''

FRAC_DOWNLOAD = DOWNLOAD_HELPERS + '''

if os.path.isdir(os.path.join(DATA_DIR, "FracAtlas")):
    print("Dataset ya extraido en", DATA_DIR)
else:
    descargar(DS["url"], DS["zip"])
    extraer(DS["zip"], DATA_DIR)

BASE = os.path.join(DATA_DIR, "FracAtlas")
meta = pd.read_csv(os.path.join(BASE, "dataset.csv"))
print("Imagenes en FracAtlas (todas las regiones):", len(meta))

# Particion original (solo cubre las imagenes fracturadas)
split_de = {}
carpeta_split = os.path.join(BASE, "Utilities", "Fracture Split")
for nombre in ("train", "valid", "test"):
    ruta = os.path.join(carpeta_split, nombre + ".csv")
    if os.path.exists(ruta):
        for iid in pd.read_csv(ruta)["image_id"]:
            split_de[iid] = nombre

cadera = meta[meta["hip"] == 1].copy()
print("Imagenes marcadas con cadera (hip == 1):", len(cadera))


def vista_de(reg):
    vistas = [v for v in ("frontal", "lateral", "oblique") if reg[v] == 1]
    return "+".join(vistas) if vistas else "sin_dato"


rows, no_encontradas = [], []
for _, reg in cadera.iterrows():
    carpeta = "Fractured" if reg["fractured"] == 1 else "Non_fractured"
    p = os.path.join(BASE, "images", carpeta, reg["image_id"])
    if not os.path.exists(p):
        no_encontradas.append(reg["image_id"])
        continue
    rows.append({
        "path": p,
        "clase": "fracturada" if reg["fractured"] == 1 else "no_fracturada",
        "split": split_de.get(reg["image_id"], "sin_particion"),
        "archivo": reg["image_id"],
        "otras_regiones": int(reg["mixed"] == 1 or reg["hand"] == 1 or reg["leg"] == 1 or reg["shoulder"] == 1),
        "mixed": int(reg["mixed"]),
        "hardware": int(reg["hardware"]),
        "multiscan": int(reg["multiscan"]),
        "vista": vista_de(reg),
        "n_fracturas": int(reg["fracture_count"]),
    })

df_index = pd.DataFrame(rows).reset_index(drop=True)
print("\\nIndexadas: %d" % len(df_index))
if no_encontradas:
    print("AVISO: %d imagenes del CSV no estan en la carpeta esperada: %s" % (len(no_encontradas), no_encontradas[:5]))
print(df_index.groupby(["clase", "split"]).size().unstack(fill_value=0))
'''

FRAC_EXTRA_REPORT = '''
    print("\\nMarcas propias de FracAtlas (subconjunto de cadera):")
    print("  Con otra region en la misma placa (mixed): %d (%.1f%%)"
          % (df_audit["mixed"].sum(), 100 * df_audit["mixed"].mean()))
    print("  Con material metalico (hardware):          %d (%.1f%%)"
          % (df_audit["hardware"].sum(), 100 * df_audit["hardware"].mean()))
    print("  Vistas:", df_audit["vista"].value_counts().to_dict())
    solo_cadera = df_audit[(df_audit["otras_regiones"] == 0) & (df_audit["vista"] == "frontal")]
    print("  Solo cadera, vista frontal y sin otra region: %d" % len(solo_cadera))
'''

FRAC_EXTRA_ROW = '''
    fila["n_con_otras_regiones"] = int(df_audit["otras_regiones"].sum())
    fila["n_con_hardware"] = int(df_audit["hardware"].sum())
    fila["n_no_frontal"] = int((df_audit["vista"] != "frontal").sum())
'''

# ======================================================================
# Dataset 2 — Mendeley "X-ray images of the hip joints"
# ======================================================================
MEND_DS = '''
# ============================================================
# QUE DATASET AUDITAR
# ============================================================
DATASET = "mendeley_cadera"

DATASETS = {
    "mendeley_cadera": {
        "nombre": "X-ray images of the hip joints (Mendeley zm6bxzhmfz)",
        "region": "cadera", "modalidad": "radiografia", "formato": "imagen",
        "tipo_etiqueta": "sin_etiqueta",
        "zip": "ds_mendeley_cadera.zip",
        "dir": "ds_mendeley_cadera",
    },
}
DS = DATASETS[DATASET]
'''

MEND_EXTRA_CFG = '''
# --- Como obtener el dataset ---
# Opcion A: enlace de descarga del zip completo del dataset (version 1). Si deja de
#           funcionar, reemplazarlo por el enlace del boton de descarga de la pagina.
MENDELEY_URL = "https://data.mendeley.com/public-api/zip/zm6bxzhmfz/download/1"
# Opcion B: descargar el zip desde el navegador ("Download All") y subirlo a Drive en esta ruta
#           (o directamente a la carpeta de trabajo de Colab con el nombre de DS["zip"]).
ZIP_EN_DRIVE = "/content/drive/MyDrive/tesis_datasets/ds_mendeley_cadera.zip"
'''

MEND_DOWNLOAD_MD = '''
## Descarga e indexado del dataset

El zip trae dos carpetas: `images/` con las radiografias (`image_001.nii.gz`, ...) y
`labels/` con sus **mascaras de segmentacion** (`label_001.nii.gz`, ...), ambas en formato
**NIfTI**, el formato habitual de imagen medica para segmentacion.

- Se indexan todas las imagenes a cualquier profundidad (NIfTI, JPG, PNG, TIFF, BMP o DICOM).
- Las **mascaras** (carpetas o archivos con nombres como `label`, `mask`, `seg`) se cuentan
  aparte y **no** entran al indice de radiografias.
- Cada imagen se **empareja con su mascara** por el numero del nombre
  (`image_001` ↔ `label_001`), y se reporta si hay imagenes sin mascara o al reves.
- Si alguna carpeta se llama `train`, `test` o `val`, se usa como particion; si no, `unico`.
- Como no hay etiqueta diagnostica, la clase de todas las imagenes es `sin_etiqueta`.

Sobre el formato NIfTI: estos archivos se guardaron directamente desde una imagen comun
(matriz de orientacion identidad), asi que el arreglo **se usa tal como viene**: en esa forma
el femur queda vertical y la regla se lee derecha, que es la vista anatomica correcta. De la
cabecera se registra el **espaciado del pixel en milimetros**; si trae el valor por defecto
(1,0 con unidades desconocidas), el reporte avisa que no hay tamano fisico real.
'''

MEND_DOWNLOAD = DOWNLOAD_HELPERS + '''
PATRON_MASCARA = re.compile(r"(^|[_\\-\\s/])(mask|masks|label|labels|seg|segmentation|annotation|annotations|gt|ground.?truth)([_\\-\\s./]|$)", re.I)
SPLITS = {"train": "train", "training": "train", "test": "test", "testing": "test",
          "val": "val", "valid": "val", "validation": "val"}


def conseguir_zip():
    if os.path.isdir(DATA_DIR) and any(os.scandir(DATA_DIR)):
        print("Dataset ya extraido en", DATA_DIR)
        return
    if os.path.exists(DS["zip"]):
        print("Usando el zip subido a Colab:", DS["zip"])
        extraer(DS["zip"], DATA_DIR)
    elif os.path.exists(ZIP_EN_DRIVE):
        print("Usando el zip de Drive:", ZIP_EN_DRIVE)
        extraer(ZIP_EN_DRIVE, DATA_DIR)
    elif MENDELEY_URL:
        descargar(MENDELEY_URL, DS["zip"])
        extraer(DS["zip"], DATA_DIR)
    else:
        raise RuntimeError(
            "No hay de donde sacar el dataset. Usar una de las dos opciones de la celda de "
            "configuracion:\\n  A) pegar el enlace directo en MENDELEY_URL, o\\n"
            "  B) subir el zip a Drive en %s (o a Colab como '%s')." % (ZIP_EN_DRIVE, DS["zip"]))
    # Zips que traen otros zips adentro
    for root, _, files in os.walk(DATA_DIR):
        for f in files:
            if f.lower().endswith(".zip"):
                p = os.path.join(root, f)
                print("  zip interno:", os.path.relpath(p, DATA_DIR))
                extraer(p, os.path.splitext(p)[0])


def es_mascara(ruta_rel):
    return PATRON_MASCARA.search(ruta_rel.replace(os.sep, "/")) is not None


def num_id(nombre):
    """Numero final del nombre de archivo: image_001.nii.gz -> '1', label_001.nii.gz -> '1'."""
    base = re.sub(r"\\.(nii\\.gz|nii|png|jpe?g|tiff?|bmp|dcm|dicom)$", "", nombre, flags=re.I)
    nums = re.findall(r"\\d+", base)
    return (nums[-1].lstrip("0") or "0") if nums else None


conseguir_zip()
mostrar_arbol(DATA_DIR)

rows, mascaras = [], []
for root, dirs, files in os.walk(DATA_DIR):
    dirs[:] = sorted(d for d in dirs if _dir_valido(d))
    for f in sorted(files):
        if not _es_imagen(f):
            continue
        p = os.path.join(root, f)
        rel = os.path.relpath(p, DATA_DIR)
        if es_mascara(rel):
            mascaras.append(p)
            continue
        partes = [x.lower() for x in rel.split(os.sep)[:-1]]
        split = next((SPLITS[x] for x in partes if x in SPLITS), "unico")
        rows.append({"path": p, "clase": "sin_etiqueta", "split": split, "archivo": f,
                     "carpeta": os.path.dirname(rel)})

if not rows:
    raise RuntimeError("No se encontro ninguna imagen de radiografia en %s (revisar el arbol de arriba)." % DATA_DIR)

df_index = pd.DataFrame(rows).reset_index(drop=True)
N_MASCARAS = len(mascaras)

# Emparejamiento imagen <-> mascara por el numero del nombre
MASCARA_DE = {}
for p in mascaras:
    MASCARA_DE.setdefault(num_id(os.path.basename(p)), p)
df_index["id_num"] = df_index["archivo"].map(num_id)
df_index["mascara"] = df_index["id_num"].map(MASCARA_DE)
df_index["tiene_mascara"] = df_index["mascara"].notna().astype(int)
MASCARAS_SIN_IMAGEN = sorted(k for k in MASCARA_DE if k not in set(df_index["id_num"]))

print("\\nRadiografias indexadas: %d | mascaras de segmentacion apartadas: %d" % (len(df_index), N_MASCARAS))
print("Imagenes con mascara: %d | sin mascara: %d | mascaras sin imagen: %d"
      % (df_index["tiene_mascara"].sum(), (df_index["tiene_mascara"] == 0).sum(), len(MASCARAS_SIN_IMAGEN)))
print("Por carpeta:")
print(df_index["carpeta"].value_counts().head(20).to_string())
print("Por particion:", df_index["split"].value_counts().to_dict())
'''

MEND_MASK_MD = '''
## Mascaras de segmentacion y muestra visual

Se abre cada mascara para registrar **que valores de etiqueta contiene** (por ejemplo 0 =
fondo, 1, 2... = estructuras segmentadas) y si su tamano coincide con el de su imagen.

La muestra visual sirve para confirmar a simple vista que las radiografias son **de cadera**
y que estan en **orientacion anatomica** (femur vertical, cabeza femoral arriba). Las
metricas de la auditoria no dependen de la orientacion (el hash canonico es invariante a
rotaciones y espejos), pero la armonizacion si.
'''

MEND_MASK_CODE = """
# ---------- Mascaras de segmentacion ----------
from collections import Counter

valores_por_imagen, fallidas_m = {}, []
MASCARAS_FORMA_DISTINTA = 0
con_mascara = df_index[df_index["tiene_mascara"] == 1]
for r in tqdm(con_mascara.itertuples(), total=len(con_mascara), desc="Mascaras"):
    try:
        m = load_mask(r.mascara)
    except Exception as e:
        fallidas_m.append((r.mascara, repr(e)[:100]))
        continue
    valores_por_imagen[r.path] = tuple(int(v) for v in np.unique(m))
    if m.shape != (r.alto, r.ancho):
        MASCARAS_FORMA_DISTINTA += 1

df_index["valores_mascara"] = df_index["path"].map(
    lambda p: " ".join(str(v) for v in valores_por_imagen[p]) if p in valores_por_imagen else "")
df_audit = df_index.copy()
CONTEO_VALORES = Counter(v for vals in valores_por_imagen.values() for v in vals)

print("Mascaras leidas: %d" % len(valores_por_imagen))
print("Valores de etiqueta (cuantas mascaras contienen cada valor):", dict(sorted(CONTEO_VALORES.items())))
print("Mascaras con tamano distinto al de su imagen: %d" % MASCARAS_FORMA_DISTINTA)
if fallidas_m:
    print("AVISO: %d mascaras no se pudieron leer: %s" % (len(fallidas_m), fallidas_m[:3]))
"""

MEND_SAMPLE_CODE = """
# ---------- Muestra visual (contorno rojo = mascara) ----------
import matplotlib.pyplot as plt

muestra = df_index.sample(min(8, len(df_index)), random_state=SEED)
fig, axes = plt.subplots(2, 4, figsize=(16, 8))
for ax, r in zip(axes.ravel(), muestra.itertuples()):
    arr = load_gray(r.path)
    ax.imshow(arr, cmap="gray")
    if isinstance(r.mascara, str):
        m = load_mask(r.mascara)
        if m.shape == arr.shape:
            ax.contour(m > 0, levels=[0.5], colors="r", linewidths=0.8)
    ax.set_title("%s  (%dx%d)" % (r.archivo, arr.shape[0], arr.shape[1]), fontsize=9)
    ax.axis("off")
for ax in axes.ravel()[len(muestra):]:
    ax.axis("off")
plt.suptitle("Verificar: son radiografias de cadera en orientacion anatomica (femur vertical)")
plt.tight_layout()
plt.show()
"""

MEND_EXTRA_REPORT = '''
    print("\\nMascaras de segmentacion apartadas del indice: %d" % N_MASCARAS)
    print("  Imagenes con mascara: %d de %d | mascaras sin imagen: %d"
          % (int(df_audit["tiene_mascara"].sum()), n, len(MASCARAS_SIN_IMAGEN)))
    print("  Valores de etiqueta (cuantas mascaras contienen cada valor):", dict(sorted(CONTEO_VALORES.items())))
    if MASCARAS_FORMA_DISTINTA:
        print("  AVISO: %d mascaras no tienen el mismo tamano que su imagen." % MASCARAS_FORMA_DISTINTA)
    print("Carpetas de origen:", df_audit["carpeta"].value_counts().head(10).to_dict())
'''

MEND_EXTRA_ROW = '''
    fila["n_mascaras"] = int(N_MASCARAS)
    fila["n_con_mascara"] = int(df_audit["tiene_mascara"].sum())
    fila["valores_mascara"] = " ".join(str(k) for k in sorted(CONTEO_VALORES))
'''

# ======================================================================
# Dataset 3 — PelviXNet (PXR-150)
# ======================================================================
PXR_DS = '''
# ============================================================
# QUE DATASET AUDITAR
# ============================================================
DATASET = "pelvixnet_cadera"

DATASETS = {
    "pelvixnet_cadera": {
        "nombre": "Pelvic X-ray images for PelviXNet (figshare 17185814)",
        "region": "cadera", "modalidad": "radiografia", "formato": "imagen",
        "tipo_etiqueta": "fractura",
        # Enlace de descarga que publica la API de figshare para pxr-150.zip (CC BY 4.0)
        "url": "https://ndownloader.figshare.com/files/32862986",
        "zip": "ds_pelvixnet.zip",
        "dir": "ds_pelvixnet",
    },
}
DS = DATASETS[DATASET]

# La etiqueta viene en el prefijo del nombre del archivo (p. ej. hipfx12.png)
PREFIJO_A_CLASE = {"hipfx": "fractura_cadera", "pelvicfx": "fractura_pelvis", "normal": "normal"}
'''

PXR_DOWNLOAD_MD = '''
## Descarga e indexado del dataset

Son 150 radiografias anteroposteriores de pelvis en una sola carpeta (`images_all`), sin
archivo de etiquetas. La clase sale del **prefijo del nombre del archivo**:

| Prefijo | Clase |
|---|---|
| `hipfx` | `fractura_cadera` |
| `pelvicfx` | `fractura_pelvis` |
| `normal` | `normal` |

Cualquier archivo con otro prefijo se reporta aparte en vez de asignarle una clase inventada.
El dataset no trae particion: todas las imagenes quedan como `unico`.
'''

PXR_DOWNLOAD = DOWNLOAD_HELPERS + '''

if os.path.isdir(DATA_DIR) and any(os.scandir(DATA_DIR)):
    print("Dataset ya extraido en", DATA_DIR)
else:
    descargar(DS["url"], DS["zip"])
    extraer(DS["zip"], DATA_DIR)

rows, sin_clase = [], []
for root, dirs, files in os.walk(DATA_DIR):
    dirs[:] = sorted(d for d in dirs if _dir_valido(d))
    for f in sorted(files):
        if not _es_imagen(f):
            continue
        m = re.match(r"([a-zA-Z]+)", f)
        clase = PREFIJO_A_CLASE.get(m.group(1).lower()) if m else None
        if clase is None:
            sin_clase.append(f)
            continue
        rows.append({"path": os.path.join(root, f), "clase": clase, "split": "unico", "archivo": f})

df_index = pd.DataFrame(rows).reset_index(drop=True)
print("Imagenes indexadas: %d" % len(df_index))
print(df_index["clase"].value_counts().to_string())
if sin_clase:
    print("\\nAVISO: %d archivos con un prefijo desconocido (no se indexan): %s" % (len(sin_clase), sin_clase[:10]))
'''

PXR_EXTRA_REPORT = '''
    print("\\nOrigen: estudio de lectores de PelviXNet (trauma pelvico, adultos). Una placa AP de")
    print("pelvis muestra ambas caderas: la unidad de analisis es la placa, no la cadera.")
'''

PXR_EXTRA_ROW = ""


NOTAS = {
    1: '''
> **Solo el subconjunto de cadera.** FracAtlas es un dataset musculoesqueletico de varias
> regiones; aqui se audita unicamente lo marcado como cadera en su `dataset.csv`. Ese
> subconjunto incluye placas que muestran otra region a la vez (`mixed`), placas con material
> metalico y algunas vistas no frontales: la auditoria las cuenta, no las descarta.
''',
    2: '''
> **Dataset de segmentacion, sin etiqueta diagnostica.** La ficha de Mendeley describe
> "radiografias de miembros inferiores tomadas en atencion clinica de rutina". Las imagenes
> vienen en formato **NIfTI** (`.nii.gz`) junto con sus mascaras de segmentacion.
>
> **Descarga:** la celda de configuracion trae el enlace del zip completo. Si dejara de
> funcionar, se puede subir el zip a Drive (opcion B de esa celda).
''',
    3: '''
> **Radiografias de trauma.** Son las 150 placas del estudio de lectores del modelo PelviXNet
> (Chang Gung Memorial Hospital, Taiwan; *Nature Communications*, 2021). Cada placa AP de
> pelvis muestra ambas caderas.
''',
}

SPECS = {
    1: dict(fuente="FracAtlas, figshare 22363012 (CC BY 4.0) — subconjunto de cadera",
            etiquetas="fractura (`fracturada` / `no_fracturada`). No hay etiqueta de osteoporosis.",
            ds=FRAC_DS, extra_cfg="", dl_md=FRAC_DOWNLOAD_MD, dl=FRAC_DOWNLOAD,
            rep=FRAC_EXTRA_REPORT, row=FRAC_EXTRA_ROW),
    2: dict(fuente="X-ray images of the hip joints, Mendeley Data zm6bxzhmfz (CC BY 4.0)",
            etiquetas="ninguna declarada (`sin_etiqueta`). No hay etiqueta de osteoporosis.",
            ds=MEND_DS, extra_cfg=MEND_EXTRA_CFG, dl_md=MEND_DOWNLOAD_MD, dl=MEND_DOWNLOAD,
            rep=MEND_EXTRA_REPORT, row=MEND_EXTRA_ROW,
            post=[md(MEND_MASK_MD), code(MEND_MASK_CODE), code(MEND_SAMPLE_CODE)]),
    3: dict(fuente="Pelvic X-ray images for PelviXNet, figshare 17185814 (CC BY 4.0)",
            etiquetas="trauma (`fractura_cadera` / `fractura_pelvis` / `normal`). No hay etiqueta de osteoporosis.",
            ds=PXR_DS, extra_cfg="", dl_md=PXR_DOWNLOAD_MD, dl=PXR_DOWNLOAD,
            rep=PXR_EXTRA_REPORT, row=PXR_EXTRA_ROW),
}


def build(n):
    s = SPECS[n]
    cells = [
        md(intro(n, s["fuente"], s["etiquetas"], NOTAS[n])),
        md("## Configuracion\n\nTodo lo ajustable esta en esta celda."),
        code(common_config(s["ds"], s["extra_cfg"])),
        md("## Instalacion e imports\n\nSolo lo necesario para la auditoria: no usa GPU, modelos ni embeddings."),
        code(INSTALL),
        code(IMPORTS),
        md(s["dl_md"]),
        code(s["dl"]),
        md(AUDIT_MD),
        code(AUDIT_CODE),
        md(DUP_MD),
        code(DUP_CODE),
        *s.get("post", []),
        code(report_code(s["rep"], s["row"])),
        md(EXPORT_MD),
        code(EXPORT),
    ]
    tpl = json.load(open(TEMPLATE, encoding="utf-8"))
    nb = {"nbformat": tpl["nbformat"], "nbformat_minor": tpl["nbformat_minor"],
          "metadata": copy.deepcopy(tpl.get("metadata", {})), "cells": cells}
    nb["metadata"].pop("widgets", None)
    colab = nb["metadata"].get("colab")
    if isinstance(colab, dict):
        colab["name"] = "auditoriaDatasetCadera%d.ipynb" % n
        colab.pop("provenance", None)
    out = os.path.join(ROOT, "auditoriaDatasetCadera%d.ipynb" % n)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("Escrito", out, "(%d celdas)" % len(cells))


if __name__ == "__main__":
    import sys
    for n in [int(x) for x in (sys.argv[1:] or ["1", "2", "3"])]:
        build(n)
