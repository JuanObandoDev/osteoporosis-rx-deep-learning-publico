"""Pipeline de tres capas con la configuracion fijada en el OE2 (scripts/24_pipeline_formado/pipeline_formado.json).

Capa 1: anomalia (no cumple los criterios del estudio) frente a valida.
Capa 2: region (rodilla, cadera, mandibula u otra; otra = region no disponible).
Capa 3: hallazgo frente a normal, con el modelo y el umbral de la region.
"""
import json
import os
import sys

import numpy as np
import torch
import torch.nn as nn
from torchvision import models as tv_models

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import entrenamiento as ent  # noqa: E402  (cuadrado, entrada y DEVICE iguales a los del entrenamiento)
from pipeline import capa0, preprocesamiento as pre  # noqa: E402

CONFIG = os.path.join(RAIZ, "scripts", "24_pipeline_formado", "pipeline_formado.json")
CONFIG_CAPA0 = os.path.join(RAIZ, "scripts", "26_capa0", "capa0.json")
# Pesos en la copia local de Drive dentro del repositorio (fuera de git); PIPELINE_PESOS permite apuntar a otra carpeta
PESOS = os.environ.get("PIPELINE_PESOS", os.path.join(RAIZ, "resultados", "tesis_modelos", "pipeline"))
ARQ = {"EfficientNet-B3": "efficientnet_b3", "ResNet34-OAI": "resnet34_oai", "Swin-T": "swin_t", "ResNet50": "resnet50",
       "DenseNet121": "densenet121", "VGG19-BN": "vgg19_bn"}
POSICION = {"Capa 1": "capa1", "Capa 2": "capa2", "Rodilla": "rodilla", "Cadera": "cadera", "Mandíbula": "mandibula"}
REGIONES = ["rodilla", "cadera", "mandibula", "otra"]
# Solo para mostrar el resultado (no cambia la decision): puntaje reescalado para que el umbral de cada region quede en
# 0,5, y "cerca del limite" entre 0,30 y 0,70. En validacion cruzada, "cerca del limite" acierta 64-73 % en rodilla y
# cadera frente a 90-92 % del resto; en mandibula reune el 31 % de las placas y acierta 28 %.
BANDA_LIMITE = (0.30, 0.70)


def puntaje(p, umbral):
    return 0.5 * p / umbral if p < umbral else 0.5 + 0.5 * (p - umbral) / (1 - umbral)


class _Clasificador(nn.Module):
    """Misma estructura que entrenamiento.Clasificador, sin descargar pesos preentrenados (se cargan los finales)."""
    def __init__(self, arq, n_salidas):
        super().__init__()
        if arq == "resnet34_oai":
            m, dim = tv_models.resnet34(weights=None), 512
            m.fc = nn.Identity()
        else:
            m = getattr(tv_models, arq)(weights=None)
            if arq.startswith("resnet"):
                dim, m.fc = m.fc.in_features, nn.Identity()
            elif arq.startswith(("densenet", "efficientnet")):
                dim = m.classifier[-1].in_features if isinstance(m.classifier, nn.Sequential) else m.classifier.in_features
                m.classifier = nn.Identity()
            elif arq.startswith("vgg"):
                m, dim = ent.GAP(m.features), 512
            elif arq.startswith("swin"):
                dim, m.head = m.head.in_features, nn.Identity()
            else:
                raise ValueError(arq)
        self.backbone, self.drop, self.cabeza = m, nn.Dropout(0.2), nn.Linear(dim, n_salidas)

    def forward(self, x):
        return self.cabeza(self.drop(self.backbone(x)))


def _ruta_pesos(pos, arq, semilla):
    if pos in ("capa1", "capa2"):
        return os.path.join(PESOS, "%s_pesos" % pos, "pesos__final__%s__s%d.pt" % (arq, semilla))
    return os.path.join(PESOS, "capa3_pesos", pos, "pesos__final__%s__%s__s%d.pt" % (pos, arq, semilla))


class Pipeline:
    def __init__(self, config=CONFIG, usar_capa0=True):
        self.config = {}
        for c in json.load(open(config, encoding="utf-8")):
            pos, arq = POSICION[c["posicion"]], ARQ[c["arquitectura"]]
            modelo = _Clasificador(arq, 4 if pos == "capa2" else 2)
            estado = torch.load(_ruta_pesos(pos, arq, c["semilla"]), map_location="cpu")
            modelo.load_state_dict(estado)
            self.config[pos] = {"arq": arq, "semilla": c["semilla"], "umbral": c["umbral"],
                                "modelo": modelo.to(ent.DEVICE).eval()}
        # Capa 0 (opcional): si falta su referencia, el pipeline funciona sin ella
        self.capa0 = None
        ref = os.path.join(PESOS, "capa0", "referencia.npz")
        if usar_capa0 and os.path.exists(ref) and os.path.exists(CONFIG_CAPA0):
            self.capa0 = {**json.load(open(CONFIG_CAPA0, encoding="utf-8")),
                          "referencia": np.load(ref)["referencia"].astype(np.float32)}

    def filtro_capa0(self, origen, nombre, x12):
        """Devuelve el motivo si la imagen no parece una radiografia, o None."""
        return self.revisar_capa0(origen, nombre, x12)[0]

    def revisar_capa0(self, origen, nombre, x12):
        """(motivo o None, valores medidos frente a sus limites). Misma decision que antes; los valores son para la traza."""
        c = self.capa0
        if c is None:
            return None, None
        d = {"color": float(capa0.fraccion_color(origen, nombre)), "limite_color": c["limite_color"]}
        if d["color"] > c["limite_color"]:
            return "color", d
        d.update(desviacion=float(x12.std()), desviacion_minima=c["desviacion_minima"])
        if d["desviacion"] < c["desviacion_minima"]:
            return "uniforme", d
        m = self.config["capa2"]
        f = capa0.caracteristicas(m["modelo"], m["arq"], [x12], ent)
        d.update(distancia=float(capa0.distancia(f, c["referencia"])[0]), limite_distancia=c["limite_distancia"])
        if d["distancia"] > c["limite_distancia"]:
            return "fuera_de_lo_conocido", d
        return None, d

    @torch.no_grad()
    def probabilidades(self, pos, imagenes_u8, lote=16):
        """Probabilidades de una posicion para imagenes ya armonizadas (uint8), igual que entrenamiento.predecir."""
        c = self.config[pos]
        out = []
        for k in range(0, len(imagenes_u8), lote):
            u8 = np.stack([ent.cuadrado(im) for im in imagenes_u8[k:k + lote]])
            x = ent.entrada(torch.from_numpy(u8).to(ent.DEVICE), c["arq"])
            with torch.autocast("cuda", dtype=torch.float16, enabled=ent.DEVICE.type == "cuda"):
                z = c["modelo"](x).float()
            if not torch.isfinite(z).all():
                z = c["modelo"](x).float()
            out.append(torch.softmax(z, 1).cpu().numpy())
        return np.concatenate(out)

    def analizar(self, origen, nombre=""):
        """Radiografia original (ruta, bytes o arreglo) -> resultado del pipeline."""
        b = pre.base(origen, nombre)
        x12 = pre.g0i0(b)
        # traza: lo que midio cada capa, en orden, hasta donde llego la radiografia (no cambia ninguna decision)
        traza = []
        motivo, d0 = self.revisar_capa0(origen, nombre, x12)
        if d0 is not None:
            traza.append({"capa": 0, "pasa": motivo is None, "motivo": motivo, **d0})
        if motivo:
            return {"estado": "no_radiografia", "motivo": motivo, "traza": traza}
        p1 = float(self.probabilidades("capa1", [x12])[0, 1])
        u1 = self.config["capa1"]["umbral"]
        traza.append({"capa": 1, "pasa": p1 < u1, "salida": p1, "umbral": u1, "arquitectura": self.config["capa1"]["arq"]})
        if p1 >= u1:
            return {"estado": "anomalia", "probabilidad_anomalia": p1, "traza": traza}
        p2 = self.probabilidades("capa2", [x12])[0]
        region = REGIONES[int(p2.argmax())]
        traza.append({"capa": 2, "pasa": region != "otra", "region": region, "salidas": dict(zip(REGIONES, map(float, p2))),
                      "arquitectura": self.config["capa2"]["arq"]})
        salida = {"probabilidad_anomalia": p1, "probabilidades_region": dict(zip(REGIONES, map(float, p2)))}
        if region == "otra":
            return {"estado": "region_no_disponible", **salida, "traza": traza}
        x3 = pre.mandibula_g3i1(b) if region == "mandibula" else x12
        p3 = float(self.probabilidades(region, [x3])[0, 1])
        umbral = self.config[region]["umbral"]
        s = puntaje(p3, umbral)
        nivel = "cerca_del_limite" if BANDA_LIMITE[0] <= s <= BANDA_LIMITE[1] else "claro"
        traza.append({"capa": 3, "pasa": True, "region": region, "salida": p3, "umbral": umbral, "hallazgo": p3 >= umbral,
                      "arquitectura": self.config[region]["arq"]})
        return {"estado": "resultado", "region": region, "hallazgo": p3 >= umbral, "probabilidad": p3, "umbral": umbral,
                "puntaje": s, "nivel": nivel, **salida, "traza": traza}
