"""Aumento de datos controlado del corpus de la tesis (OE2, Actividad 8).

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
