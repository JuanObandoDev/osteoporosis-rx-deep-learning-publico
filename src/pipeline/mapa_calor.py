"""Mapa de calor Grad-CAM preliminar para la interfaz (sin validar; la validacion de las explicaciones es del OE4).

No cambia la decision del pipeline: recibe el resultado ya calculado y solo vuelve a pasar la imagen de la capa 3 por
su modelo, en float32 y con gradientes, para obtener el mapa de la clase que el pipeline eligio.
"""
import base64
import io
import os
import sys

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import entrenamiento as ent  # noqa: E402
from pipeline import preprocesamiento as pre  # noqa: E402

# Escala de color igual a la de la interfaz (--calor): azul, verde, amarillo, rojo
_PARADAS = np.array([0, .42, .72, 1.0])
_COLORES = np.array([[0x15, 0x64, 0xff], [0x17, 0xc9, 0xa0], [0xff, 0xd0, 0x00], [0xff, 0x3b, 0x1f]], float)


def _capa_objetivo(modelo, arq):
    """Ultimo mapa de activaciones espaciales antes del promedio global."""
    if arq.startswith("swin"):
        return modelo.backbone.norm, True          # (B, H, W, C): Swin trabaja con canales al final
    if arq.startswith("efficientnet"):
        return modelo.backbone.features[-1], False
    if arq.startswith("densenet"):
        return modelo.backbone.features, False
    if arq.startswith("resnet"):
        return modelo.backbone.layer4, False
    raise ValueError(arq)


def _caja_contenido(h, w, lado=ent.LADO):
    """Zona de la imagen dentro del cuadrado con relleno negro (misma cuenta que entrenamiento.cuadrado)."""
    s = lado / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    y0, x0 = (lado - nh) // 2, (lado - nw) // 2
    return y0, x0, nh, nw


def _png(arreglo, modo):
    buf = io.BytesIO()
    Image.fromarray(arreglo, modo).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _jpg(u8):
    buf = io.BytesIO()
    Image.fromarray(u8, "L").save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def gradcam(pipeline, origen, nombre, resultado):
    """Devuelve {'imagen', 'calor'} como data URL, o None si el resultado no llega a la capa 3."""
    if resultado.get("estado") != "resultado":
        return None
    region = resultado["region"]
    c = pipeline.config[region]
    modelo, arq = c["modelo"], c["arq"]
    b = pre.base(origen, nombre)
    x3 = pre.mandibula_g3i1(b) if region == "mandibula" else pre.g0i0(b)
    u8 = ent.cuadrado(x3)
    x = ent.entrada(torch.from_numpy(u8[None]).to(ent.DEVICE), arq)

    capa, canales_al_final = _capa_objetivo(modelo, arq)
    guardado = {}

    def adelante(_m, _e, salida):
        salida.retain_grad()
        guardado["a"] = salida

    gancho = capa.register_forward_hook(adelante)
    try:
        with torch.enable_grad():
            z = modelo(x.float()).float()
            clase = 1 if resultado["hallazgo"] else 0
            (z[0, clase] - z[0, 1 - clase]).backward()   # evidencia de la clase elegida frente a la otra
        a, g = guardado["a"], guardado["a"].grad
    finally:
        gancho.remove()
        modelo.zero_grad(set_to_none=True)
    if canales_al_final:
        a, g = a.permute(0, 3, 1, 2), g.permute(0, 3, 1, 2)
    pesos = g.mean((2, 3), keepdim=True)
    cam = F.relu((pesos * a).sum(1, keepdim=True))
    cam = F.interpolate(cam, size=u8.shape, mode="bilinear", align_corners=False)[0, 0].detach().cpu().numpy()

    y0, x0, nh, nw = _caja_contenido(*x3.shape)
    cam, vista = cam[y0:y0 + nh, x0:x0 + nw], u8[y0:y0 + nh, x0:x0 + nw]
    tope = float(cam.max())
    cam = cam / tope if tope > 0 else cam
    # El mapa es suave: a 1/4 de resolucion pesa mucho menos y el navegador lo amplia sin que se note
    pequeno = Image.fromarray(cam.astype(np.float32), "F").resize((max(1, nw // 4), max(1, nh // 4)), Image.BILINEAR)
    cam = np.asarray(pequeno)
    rgb = np.stack([np.interp(cam, _PARADAS, _COLORES[:, k]) for k in range(3)], -1)
    alfa = np.clip((cam - 0.15) / 0.55, 0, 1) * 255      # lo de baja influencia queda transparente
    rgba = np.dstack([rgb, alfa]).astype(np.uint8)
    return {"imagen": _jpg(vista), "calor": _png(rgba, "RGBA"), "metodo": "Grad-CAM", "clase": "hallazgo" if clase else "normal"}
