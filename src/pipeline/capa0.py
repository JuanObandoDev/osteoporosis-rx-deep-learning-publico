"""Capa 0: filtra lo que no parece una radiografia antes de las capas 1 a 3 (no reentrena ningun modelo).

1. Color: las radiografias son grises; si una fraccion apreciable de la imagen tiene color, se rechaza.
2. Fuera de lo conocido: con las caracteristicas del modelo de la capa 2, se busca la radiografia de entrenamiento mas
   parecida (similitud coseno); si la distancia supera el limite, se rechaza.
Los limites se fijan con la particion de validacion (scripts/26_capa0/construir_capa0.py).
"""
import io

import numpy as np
import torch
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True
CROMA_MINIMA = 20          # diferencia entre el canal mayor y el menor (0-255) para contar un pixel como "con color"
DESVIACION_MINIMA = 8.0    # imagen casi uniforme: en 3 838 radiografias de entrenamiento y validacion el minimo es 14,5


def fraccion_color(origen, nombre=""):
    """Fraccion de pixeles con color (0 en DICOM y en imagenes de un solo canal)."""
    nombre = (nombre or (origen if isinstance(origen, str) else "")).lower()
    if nombre.endswith((".dcm", ".dicom")):
        return 0.0
    datos = open(origen, "rb").read() if isinstance(origen, str) else origen
    im = Image.open(io.BytesIO(datos))
    if im.mode not in ("RGB", "RGBA", "P", "CMYK", "YCbCr"):
        return 0.0
    im = im.convert("RGB")
    im.thumbnail((256, 256))
    a = np.asarray(im, dtype=np.int16)
    return float(((a.max(axis=2) - a.min(axis=2)) > CROMA_MINIMA).mean())


@torch.no_grad()
def caracteristicas(modelo, arq, imagenes_u8, ent, lote=16):
    """Vector del backbone (antes de la cabeza) normalizado, con la misma entrada que el entrenamiento."""
    out = []
    for k in range(0, len(imagenes_u8), lote):
        u8 = np.stack([ent.cuadrado(im) for im in imagenes_u8[k:k + lote]])
        x = ent.entrada(torch.from_numpy(u8).to(ent.DEVICE), arq)
        with torch.autocast("cuda", dtype=torch.float16, enabled=ent.DEVICE.type == "cuda"):
            f = modelo.backbone(x).float()
        out.append(torch.nn.functional.normalize(f, dim=1).cpu().numpy())
    return np.concatenate(out)


def distancia(f, referencia):
    """1 - similitud coseno con la radiografia de referencia mas parecida."""
    return 1.0 - (f @ referencia.T).max(axis=1)
