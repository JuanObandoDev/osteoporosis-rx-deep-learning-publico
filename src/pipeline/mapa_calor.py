"""Mapas de explicacion de la capa 3 para la interfaz: Grad-CAM, Grad-CAM++ y LIME.

Explican la clase que eligio el pipeline (hallazgo o normal) y no cambian su decision. Es la misma configuracion evaluada en
el OE4 (scripts/31_oe4_explicabilidad): diferencia de logits, solo la evidencia a favor y sin el relleno negro del cuadrado.
LIME: 50 segmentos SLIC, relleno con la media, 1 000 muestras y semilla 2026.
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

SEGMENTOS, MUESTRAS, SEMILLA, LOTE = 50, 1000, 2026, 32
LOTE_CPU = 4       # sin GPU: mismas muestras, en grupos pequenos para gastar menos memoria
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


def entrada_capa3(origen, nombre, region):
    """Cuadrado de 512 que recibe el modelo y caja (y0, y1, x0, x1) del contenido sin el relleno negro."""
    b = pre.base(origen, nombre)
    if region != "mandibula":
        x3 = pre.g0i0(b)
        y, x, h, w = _caja_contenido(*x3.shape)
        return ent.cuadrado(x3), (y, y + h, x, x + w)
    x3 = pre.mandibula_g3i1(b)                      # ya viene en un cuadrado: la caja sale del recorte
    h, w = pre._roi_mandibula(b).shape
    s = max(h, w)
    e, y, x = ent.LADO / s, (s - h) // 2, (s - w) // 2
    return ent.cuadrado(x3), (int(np.ceil(y * e)), int((y + h) * e), int(np.ceil(x * e)), int((x + w) * e))


def rejillas_cam(modelo, arq, cuadro, signo):
    """Rejillas de Grad-CAM y Grad-CAM++ para hallazgo (signo 1) o normal (signo -1), en float32."""
    capa, canales_al_final = _capa_objetivo(modelo, arq)
    guardado = {}

    def adelante(_m, _e, salida):
        salida.retain_grad()
        guardado["a"] = salida

    gancho = capa.register_forward_hook(adelante)
    try:
        with torch.enable_grad():
            x = ent.entrada(torch.from_numpy(cuadro[None].copy()).to(ent.DEVICE), arq)
            z = modelo(x.float()).float()
            (signo * (z[0, 1] - z[0, 0])).backward()
        a, d = guardado["a"].detach().double(), guardado["a"].grad.double()
    finally:
        gancho.remove()
        modelo.zero_grad(set_to_none=True)
    if canales_al_final:
        a, d = a.permute(0, 3, 1, 2), d.permute(0, 3, 1, 2)
    gc = (d.mean((2, 3), keepdim=True) * a).sum(1)[0]
    den = 2 * d ** 2 + a.sum((2, 3), keepdim=True) * d ** 3
    alfa = torch.where(d != 0, d ** 2 / torch.where(den != 0, den, torch.ones_like(den)), torch.zeros_like(d))
    pp = ((alfa * F.relu(d)).sum((2, 3), keepdim=True) * a).sum(1)[0]
    return gc.cpu().numpy(), pp.cpu().numpy()


def mapa_cam(rejilla, caja):
    """Rejilla -> evidencia a favor en el contenido de la imagen."""
    y0, y1, x0, x1 = caja
    m = F.interpolate(F.relu(torch.as_tensor(np.asarray(rejilla, np.float64)))[None, None], size=(ent.LADO, ent.LADO),
                      mode="bilinear", align_corners=False)[0, 0].numpy()
    return m[y0:y1, x0:x1]


def pesos_lime(modelo, arq, cuadro, caja, avance=None):
    """(segmentos, pesos con signo hacia hallazgo). Las perturbaciones se arman en la GPU; lo demas es el paquete lime.
    avance(fraccion) se llama tras cada grupo; si lanza una excepcion, el calculo se detiene."""
    from lime import lime_image
    from skimage.segmentation import slic
    y0, y1, x0, x1 = caja
    img = cuadro[y0:y1, x0:x1]
    s = slic(np.repeat(img[..., None], 3, 2), n_segments=SEGMENTOS, compactness=10, sigma=1, start_label=0, channel_axis=-1)
    seg = np.unique(s, return_inverse=True)[1].reshape(s.shape)
    base = torch.from_numpy(cuadro.copy()).to(ent.DEVICE)
    cpu = ent.DEVICE.type == "cpu"
    lote = LOTE_CPU if cpu else LOTE
    # Sin GPU, EfficientNet va mas rapido con los canales al final (solo cambia el orden de los datos en memoria)
    orden = torch.channels_last if cpu and arq.startswith("efficientnet") else torch.preserve_format
    if orden is torch.channels_last:
        modelo = modelo.to(memory_format=orden)

    class Explicador(lime_image.LimeImageExplainer):
        @torch.inference_mode()
        def data_labels(self, image, fudged_image, segments, classifier_fn, num_samples, batch_size=10):
            n = int(segments.max()) + 1
            datos = self.random_state.randint(0, 2, num_samples * n).reshape((num_samples, n))
            datos[0, :] = 1
            g = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(ent.DEVICE)
            im, fu, sg, d = g(image[..., 0]), g(fudged_image[..., 0]), g(segments.astype(np.int64)), g(datos.astype(bool))
            z = []
            for k in range(0, num_samples, lote):
                b = d[k:k + lote]
                x = base.expand(len(b), -1, -1).clone()
                x[:, y0:y1, x0:x1] = torch.where(b[:, sg], im, fu)
                e = ent.entrada(x, arq).to(memory_format=orden)
                with torch.autocast(ent.DEVICE.type, dtype=torch.float16, enabled=ent.DEVICE.type == "cuda"):
                    r = modelo(e).float()
                if not torch.isfinite(r).all():
                    r = modelo(e).float()
                z.append(r[:, 1] - r[:, 0])
                if avance:
                    avance(min(1.0, (k + lote) / num_samples))
            z = torch.cat(z).cpu().numpy()
            return datos, np.c_[-z, z]

    e = Explicador(random_state=SEMILLA).explain_instance(
        img, None, labels=(1,), top_labels=None, hide_color=int(img.mean()), num_features=100000, num_samples=MUESTRAS,
        segmentation_fn=lambda _: seg, random_seed=SEMILLA)
    w = np.zeros(int(seg.max()) + 1)
    w[[k for k, _ in e.local_exp[1]]] = [v for _, v in e.local_exp[1]]
    return seg, w


def _png(arreglo, modo):
    buf = io.BytesIO()
    Image.fromarray(arreglo, modo).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _jpg(u8):
    buf = io.BytesIO()
    Image.fromarray(u8, "L").save(buf, "JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _pintar(m, suave):
    """Mapa -> PNG con transparencia, o None si no hay evidencia a favor de la clase."""
    tope = float(m.max())
    if tope <= 0:
        return None
    # A menor resolucion pesa mucho menos y el navegador lo amplia; los segmentos de LIME conservan su borde
    f = 4 if suave else 2
    cam = np.asarray(Image.fromarray((m / tope).astype(np.float32), "F").resize(
        (max(1, m.shape[1] // f), max(1, m.shape[0] // f)), Image.BILINEAR if suave else Image.NEAREST))
    rgb = np.stack([np.interp(cam, _PARADAS, _COLORES[:, k]) for k in range(3)], -1)
    alfa = np.clip((cam - 0.15) / 0.55, 0, 1) * 255      # lo de baja influencia queda transparente
    return _png(np.dstack([rgb, alfa]).astype(np.uint8), "RGBA")


def _preparar(pipeline, origen, nombre, resultado):
    region = resultado["region"]
    c = pipeline.config[region]
    cuadro, caja = entrada_capa3(origen, nombre, region)
    return c["modelo"], c["arq"], cuadro, caja, 1 if resultado["hallazgo"] else -1


def mapas_cam(pipeline, origen, nombre, resultado):
    """{'imagen', 'clase', 'calores': {'gradcam', 'gradcam_pp'}} o None si no llega a la capa 3. Un calor None no tiene evidencia."""
    if resultado.get("estado") != "resultado":
        return None
    modelo, arq, cuadro, caja, signo = _preparar(pipeline, origen, nombre, resultado)
    gc, pp = rejillas_cam(modelo, arq, cuadro, signo)
    y0, y1, x0, x1 = caja
    return {"imagen": _jpg(cuadro[y0:y1, x0:x1]), "clase": "hallazgo" if signo > 0 else "normal",
            "calores": {"gradcam": _pintar(mapa_cam(gc, caja), True), "gradcam_pp": _pintar(mapa_cam(pp, caja), True)}}


def mapa_lime(pipeline, origen, nombre, resultado, avance=None):
    """Calor de LIME (PNG) para la clase elegida, o None si no hay evidencia a favor."""
    modelo, arq, cuadro, caja, signo = _preparar(pipeline, origen, nombre, resultado)
    seg, w = pesos_lime(modelo, arq, cuadro, caja, avance)
    return _pintar(np.maximum(signo * w, 0)[seg], False)
