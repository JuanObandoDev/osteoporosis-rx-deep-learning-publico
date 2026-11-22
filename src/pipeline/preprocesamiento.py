"""Preprocesamiento del pipeline: de la radiografia original a la imagen armonizada de cada capa.

Copia las funciones que construyeron el corpus, sin cambiarlas:
- lectura en escala de grises (DICOM, 16 bits y color) y reduccion a lado mayor 1 024: corpusArmonizado.ipynb (P5);
- G0 + I0 (min-max a 0-255, sin recorte): entrada de las capas 1 y 2 y de la capa 3 de rodilla y cadera;
- G3 + I1 de mandibula (recorte dental, z-score de Cluj-Napoca y relleno a cuadrado): corpusV2.ipynb.
La imagen que entra al modelo (cuadrado de 512 y normalizacion de cada arquitectura) es la de src/entrenamiento.py.
"""
import io

import numpy as np
from PIL import Image, ImageFile

# Igual que en fuentesNuevasA1A6: algunos JPG (p. ej. de FracAtlas) vienen sin el marcador final y se leen igual
ImageFile.LOAD_TRUNCATED_IMAGES = True
LADO_BASE = 1024
# z-score de Cluj-Napoca calculado con su entrenamiento (tesis_corpus/v3/parametros_armonizacion.json)
ZSCORE_CLUJ = (121.02576420591994, 50.67660136192255)


def leer_gris(origen, nombre=""):
    """origen: ruta, bytes o arreglo. Devuelve float32 en escala de grises. Del DICOM solo se usan los pixeles."""
    if isinstance(origen, np.ndarray):
        a = origen.astype(np.float32)
        return a.mean(axis=2) if a.ndim == 3 else a
    nombre = (nombre or (origen if isinstance(origen, str) else "")).lower()
    datos = open(origen, "rb").read() if isinstance(origen, str) else origen
    if nombre.endswith((".dcm", ".dicom")):
        import pydicom
        dcm = pydicom.dcmread(io.BytesIO(datos), force=True)
        a = dcm.pixel_array.astype(np.float32) * float(getattr(dcm, "RescaleSlope", 1) or 1) \
            + float(getattr(dcm, "RescaleIntercept", 0) or 0)
        if str(getattr(dcm, "PhotometricInterpretation", "")).strip() == "MONOCHROME1":
            a = a.max() - a
        return a[0] if a.ndim > 2 else a
    im = Image.open(io.BytesIO(datos))
    if im.mode in ("RGB", "RGBA", "P", "LA", "CMYK", "YCbCr"):
        return np.asarray(im.convert("L"), dtype=np.float32)
    return np.asarray(im).astype(np.float32)


def reducir(a, lado=LADO_BASE):
    """Reduce (nunca amplia) para que el lado mayor sea `lado`, sin deformar."""
    h, w = a.shape
    f = lado / max(h, w)
    if f >= 1:
        return a.astype(np.float32)
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(
        (max(1, round(w * f)), max(1, round(h * f))), Image.BILINEAR), dtype=np.float32)


def a_uint8(a):
    """I0: min-max a 0-255."""
    lo, hi = float(a.min()), float(a.max())
    if hi - lo < 1e-8:
        return np.zeros(a.shape, dtype=np.uint8)
    return ((a - lo) / (hi - lo) * 255.0).astype(np.uint8)


def _norm01(a):
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / (hi - lo + 1e-8), 0, 1)


def _mascara_contenido(a):
    an = _norm01(a)
    return (an > 0.03) & (an < 0.99)


def _recorte_contenido(a, margen=0.01):
    m = _mascara_contenido(a)
    filas = np.where(m.mean(axis=1) > 0.05)[0]
    cols = np.where(m.mean(axis=0) > 0.05)[0]
    h, w = a.shape
    if len(filas) < 2 or len(cols) < 2:
        return a
    y0, y1, x0, x1 = filas[0], filas[-1] + 1, cols[0], cols[-1] + 1
    if (y1 - y0) * (x1 - x0) < 0.2 * h * w:
        return a
    dy, dx = int(margen * h), int(margen * w)
    return a[max(0, y0 - dy):min(h, y1 + dy), max(0, x0 - dx):min(w, x1 + dx)]


def _roi_mandibula(a):
    a = _recorte_contenido(a)
    h, w = a.shape
    return a[int(0.15 * h):int(0.95 * h), int(0.2 * w):int(0.8 * w)]


def _a_cuadrado(u8):
    h, w = u8.shape
    s = max(h, w)
    out = np.zeros((s, s), dtype=np.uint8)
    out[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = u8
    return out


def base(origen, nombre=""):
    """Radiografia original -> imagen base (float32, lado mayor 1 024)."""
    return reducir(leer_gris(origen, nombre))


def g0i0(b):
    """Entrada de las capas 1 y 2 y de la capa 3 de rodilla y cadera."""
    return a_uint8(b)


def mandibula_g3i1(b):
    """Entrada de la capa 3 de mandibula."""
    a = _roi_mandibula(b)
    z = np.clip((a - ZSCORE_CLUJ[0]) / ZSCORE_CLUJ[1], -3, 3)
    return _a_cuadrado(((z + 3) / 6 * 255).astype(np.uint8))
