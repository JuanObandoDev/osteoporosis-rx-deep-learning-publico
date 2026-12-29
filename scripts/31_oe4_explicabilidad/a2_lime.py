"""OE4: LIME (paquete lime 0.2.0.1) sobre los modelos de la capa 3, con las perturbaciones armadas en la GPU.

Mismas perturbaciones, distancias y regresion que el paquete; solo cambia donde se arman las imagenes. Detalles fijados en
la Enmienda 2: diferencia de logits, SLIC en tres canales, y el relleno negro del cuadrado no se segmenta ni se perturba.
"""
import os, sys
import numpy as np
import torch
from lime import lime_image
from skimage.segmentation import slic

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import entrenamiento as ent  # noqa: E402


def segmentar(img3, n):
    s = slic(img3, n_segments=n, compactness=10, sigma=1, start_label=0, channel_axis=-1)
    return np.unique(s, return_inverse=True)[1].reshape(s.shape)


class Modelo:
    def __init__(self, pipeline, region):
        c = pipeline.config[region]
        self.arq, self.m = c["arq"], c["modelo"].to(memory_format=torch.channels_last)

    @torch.inference_mode()
    def logit(self, x_u8):
        """uint8 (B, 512, 512) en GPU -> logit de hallazgo menos logit de normal."""
        x = ent.entrada(x_u8, self.arq).contiguous(memory_format=torch.channels_last)
        with torch.autocast("cuda", dtype=torch.float16):
            z = self.m(x).float()
        if not torch.isfinite(z).all():
            z = self.m(x).float()
        return z[:, 1] - z[:, 0]


class LimeGPU(lime_image.LimeImageExplainer):
    """cuadro: imagen de 512 completa; caja (y0, y1, x0, x1): contenido sin el relleno, que es lo que se explica."""
    def __init__(self, modelo, cuadro, caja, lote=32, **k):
        super().__init__(**k)
        self.modelo, self.lote, self.caja = modelo, lote, caja
        self.cuadro = torch.from_numpy(cuadro.copy()).to(ent.DEVICE)

    @torch.inference_mode()
    def data_labels(self, image, fudged_image, segments, classifier_fn, num_samples, batch_size=10):
        n = int(segments.max()) + 1
        data = self.random_state.randint(0, 2, num_samples * n).reshape((num_samples, n))
        data[0, :] = 1
        g = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(ent.DEVICE)
        img, fud, seg, d = g(image[..., 0]), g(fudged_image[..., 0]), g(segments.astype(np.int64)), g(data.astype(bool))
        y0, y1, x0, x1 = self.caja
        z = []
        for k in range(0, num_samples, self.lote):
            b = d[k:k + self.lote]
            x = self.cuadro.expand(len(b), -1, -1).clone()
            x[:, y0:y1, x0:x1] = torch.where(b[:, seg], img, fud)
            z.append(self.modelo.logit(x))
        z = torch.cat(z).cpu().numpy()
        return data, np.c_[-z, z]


def color(img, relleno):
    return 0 if relleno == "negro" else int(img.mean())


def explicar(modelo, cuadro, caja, n_seg, relleno, semilla, muestras=1000, segmentos=None, lote=32):
    """Devuelve (explicacion de lime, segmentos). Los pesos estan en exp.local_exp[1]."""
    y0, y1, x0, x1 = caja
    img = cuadro[y0:y1, x0:x1]
    seg = segmentar(np.repeat(img[..., None], 3, 2), n_seg) if segmentos is None else segmentos
    e = LimeGPU(modelo, cuadro, caja, lote, random_state=semilla).explain_instance(
        img, None, labels=(1,), top_labels=None, hide_color=color(img, relleno), num_features=100000,
        num_samples=muestras, segmentation_fn=lambda _: seg, random_seed=semilla)
    return e, seg
