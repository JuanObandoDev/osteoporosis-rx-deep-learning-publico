"""Entrenamiento de un modelo por tarea (OE2, Fase 3, actividades 12 y 13).

Tareas binarias de la Actividad 13 (enfoque del estudio definido el 2026-10-14): hallazgo asociado a osteoporosis
frente a normal en cada region (rodilla: baja masa osea; cadera: fractura; mandibula: exploratoria con DENTEX).

Lo comparten protocoloEntrenamiento.ipynb (A12) y el entrenamiento final (A13), para que el protocolo aprobado sea
exactamente el que se usa. Solo se reutilizan modelos publicados: se reemplaza su ultima capa por una cabeza lineal.

Uso:
    import entrenamiento as ent
    datos = ent.preparar_datos(corpus_drive, corpus_local, cache_npz, ["osteoporosis"])
    res = ent.correr({"nombre": "resnet50__s42", "arq": "resnet50", "tarea": "osteoporosis", "epocas": 15,
                      "lr": 1e-4, "semilla": 42, "aumento": "politica"}, datos, salida, log)
"""
import json
import math
import os
import sys
import time
import zipfile

import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import (average_precision_score, balanced_accuracy_score, f1_score, matthews_corrcoef,
                             roc_auc_score)
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models as tv_models

TAREAS = {
    "osteoporosis": {"tarea": "osteoporosis_rodilla", "region": "rodilla", "tipo": "multiclase",
                     "clases": ["normal", "osteopenia", "osteoporosis"]},
    "kl": {"tarea": "kl_rodilla", "region": "rodilla", "tipo": "multiclase", "clases": ["0", "1", "2", "3", "4"]},
    "fracatlas": {"tarea": "fractura_fracatlas", "region": "cadera", "tipo": "multiclase",
                  "clases": ["no_fracturada", "fracturada"]},
    "pelvixnet": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                  "clases": ["normal", "fractura_cadera", "fractura_pelvis"]},
    "dental": {"tarea": "diagnostico_dental", "region": "mandibula", "tipo": "multietiqueta",
               "clases": ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"]},
    # Binarias (Actividad 13): la clase positiva es la segunda; "mapa" agrupa las etiquetas del corpus
    "osteoporosis_bin": {"tarea": "osteoporosis_rodilla", "region": "rodilla", "tipo": "multiclase",
                         "clases": ["normal", "baja_masa_osea"],
                         "mapa": {"normal": "normal", "osteopenia": "baja_masa_osea", "osteoporosis": "baja_masa_osea"}},
    "pelvixnet_bin": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                      "clases": ["normal", "fractura"],
                      "mapa": {"normal": "normal", "fractura_cadera": "fractura", "fractura_pelvis": "fractura"}},
    # Corpus v2: mandibula de Cluj-Napoca
    "lesion_mandibula": {"tarea": "lesion_mandibula", "region": "mandibula", "tipo": "multiclase", "clases": ["normal", "lesion"]},
    # Modelo unificado: una sola red por arquitectura con las tres regiones juntas (columna clase_unificada del corpus v2)
    "unificado": {"tareas_corpus": ["osteoporosis_rodilla", "fractura_fracatlas", "fractura_pelvixnet", "lesion_mandibula"],
                  "region": None, "tipo": "multiclase", "columna": "clase_unificada",
                  "clases": ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]},
    # Pipeline de tres capas (corpus v3): "filtro" = columna que marca las imagenes de la capa; "ruta" = imagen de
    # entrada (G0+I0 comun a todas las regiones); pesos por clase, region y fuente
    "capa1": {"filtro": "etiqueta_capa1", "region": None, "tipo": "multiclase", "columna": "etiqueta_capa1",
              "clases": ["valida", "anomalia"], "ruta": "ruta_capas12", "col_region": "region_pipeline", "peso_region": True},
    # capa 2: region de las validas (otra = no sigue a la capa 3); pesos por region y fuente
    "capa2": {"filtro": "etiqueta_capa2", "region": None, "tipo": "multiclase", "columna": "etiqueta_capa2",
              "clases": ["rodilla", "cadera", "mandibula", "otra"], "ruta": "ruta_capas12", "col_region": "region_pipeline"},
}
# capa 3: un modelo binario por region (normal / hallazgo) con la imagen armonizada de la Actividad 8; pesos por clase
# y fuente dentro de la region
for _r in ("rodilla", "cadera", "mandibula"):
    TAREAS["capa3_" + _r] = {"filtro": "etiqueta_capa3", "filtro_region": _r, "region": _r, "tipo": "multiclase",
                             "columna": "hallazgo_capa3", "clases": ["0", "1"]}
# Los seis modelos seleccionados en la Actividad 10 y la entrada que espera cada uno
BACKBONES = {"resnet50": "imagenet", "densenet121": "imagenet", "vgg19_bn": "imagenet", "efficientnet_b3": "imagenet",
             "swin_t": "imagenet", "resnet34_oai": "oai"}
OAI_URL = "https://zenodo.org/records/11479344/files/2020_03_DLTLMT_ModelWeights.zip?download=1"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
LADO = 512
PESOS_DIR = None            # carpeta con resnet34_oai_best_weights.pth (la fija el notebook)


# ---------------------------------------------------------------- datos
def cuadrado(u8, lado=LADO):
    """Imagen en un cuadrado de lado x lado con relleno negro, sin deformarla."""
    h, w = u8.shape
    s = lado / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    out = np.zeros((lado, lado), np.uint8)
    y0, x0 = (lado - nh) // 2, (lado - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = np.asarray(Image.fromarray(u8).resize((nw, nh), Image.BILINEAR))
    return out


def preparar_datos(corpus_drive, corpus_local, cache_npz, tareas, particiones=("entrenamiento", "validacion"), extension=None, lado=LADO):
    """Carga el corpus verificado, deja en memoria las imagenes de las tareas pedidas y arma, por tarea y particion,
    indices, etiquetas, pesos de muestreo y grupos. Devuelve un dict con BASE, DATOS, POLITICA y aumentar. extension:
    carpeta con corpus_ext.csv y corpus_ext.zip, filas que se suman al corpus sin modificarlo. lado: lado de la imagen
    de entrada."""
    sys.path.insert(0, corpus_drive)
    from cargar_corpus import cargar_corpus
    from aumento import aumentar
    corpus, info = cargar_corpus(corpus_drive)
    if extension:
        ext = pd.read_csv(os.path.join(extension, "corpus_ext.csv"), dtype=str)
        assert not set(ext["dataset"] + "::" + ext["path"]) & set(corpus["dataset"] + "::" + corpus["path"]), "extension repetida"
        corpus = pd.concat([corpus, ext], ignore_index=True)
        if not all(os.path.exists(os.path.join(corpus_local, r)) for r in ext["ruta_armonizada"]):
            with zipfile.ZipFile(os.path.join(extension, "corpus_ext.zip")) as z:
                z.extractall(corpus_local)
    corpus["ruta_armonizada"] = corpus["ruta_armonizada"].str.replace("\\", "/", regex=False)
    for reg in ("rodilla", "cadera", "mandibula", "otra"):
        zp = os.path.join(corpus_drive, "corpus_%s.zip" % reg)
        if os.path.exists(zp) and not os.path.isdir(os.path.join(corpus_local, reg)):
            with zipfile.ZipFile(zp) as z:
                z.extractall(corpus_local)
    rutas = {TAREAS[t].get("ruta", "ruta_armonizada") for t in tareas}
    assert len(rutas) == 1, "todas las tareas de una corrida deben usar la misma imagen de entrada"
    ruta = rutas.pop()
    corpus[ruta] = corpus[ruta].str.replace("\\", "/", regex=False)
    tareas_corpus = sorted({tc for t in tareas if "filtro" not in TAREAS[t]
                            for tc in (TAREAS[t].get("tareas_corpus") or [TAREAS[t]["tarea"]])})
    sel = corpus["tarea"].isin(tareas_corpus)
    for t in tareas:
        if "filtro" in TAREAS[t]:
            sel = sel | corpus[TAREAS[t]["filtro"]].notna()
    D = corpus[sel & corpus["particion"].isin(list(particiones))].reset_index(drop=True)
    D["clave"] = D["dataset"] + "::" + D["path"]
    if not all(os.path.exists(os.path.join(corpus_local, r)) for r in D[ruta]):
        # carpeta local de otra version o incompleta: se vuelve a descomprimir
        for reg in ("rodilla", "cadera", "mandibula", "otra"):
            zp = os.path.join(corpus_drive, "corpus_%s.zip" % reg)
            if os.path.exists(zp):
                with zipfile.ZipFile(zp) as z:
                    z.extractall(corpus_local)
    base = None
    if os.path.exists(cache_npz):
        d = np.load(cache_npz, allow_pickle=True)
        if list(d["claves"]) == list(D["clave"]) and d["base"].shape[1] == lado:
            base = d["base"]
    if base is None:
        base = np.stack([cuadrado(np.asarray(Image.open(os.path.join(corpus_local, r)).convert("L")), lado)
                         for r in D[ruta]])
        np.savez(cache_npz, base=base, claves=np.array(D["clave"]))
    datos = {}
    for t in tareas:
        v = TAREAS[t]
        for part in particiones:
            en = D[v["filtro"]].notna() if "filtro" in v else D["tarea"].isin(v.get("tareas_corpus", [v.get("tarea")]))
            if "filtro_region" in v:
                en = en & (D["etiqueta_capa2"] == v["filtro_region"])
            s = D[en & (D["particion"] == part)]
            region = s[v.get("col_region", "region")].values
            if v["tipo"] == "multiclase":
                etiq = s[v["columna"]] if "columna" in v else (s["etiqueta"].map(v["mapa"]) if "mapa" in v else s["etiqueta"])
                assert set(etiq) <= set(v["clases"]), (t, set(etiq) - set(v["clases"]))
                y = etiq.map({c: i for i, c in enumerate(v["clases"])}).values.astype(np.int64)
            else:
                lab = s["etiqueta"].fillna("").str.split(";")
                y = np.stack([lab.apply(lambda l, c=c: c in l).values for c in v["clases"]], 1).astype(np.float32)
            peso = s["peso_muestreo"].values.astype(float) if part == "entrenamiento" else None
            if peso is not None and "columna" in v:
                peso = pesos_jerarquicos(etiq.values, s["dataset"].values, region if v.get("peso_region") else None)
            elif peso is not None and "mapa" in v:
                # los pesos del corpus balancean las clases originales; se recalculan para las clases agrupadas (x fuente)
                clave_cf = etiq.astype(str) + "|" + s["dataset"]
                peso = (1.0 / clave_cf.map(clave_cf.value_counts())).values.astype(float)
            datos[(t, part)] = {"idx": s.index.values, "y": y, "peso": peso, "grupos": s["grupo_particion"].values,
                                "claves": s["clave"].values, "region": region, "fuente": s["dataset"].values}
    politica = {r: v["parametros"] for r, v in info["politica_aumento"]["regiones"].items()}
    politica.setdefault("otra", politica.get("cadera"))      # otra region (FracAtlas): la politica suave de cadera
    return {"BASE": base, "DATOS": datos, "POLITICA": politica, "aumentar": aumentar, "version": info["version"]}


def pesos_jerarquicos(clase, fuente, region=None):
    """Muestreo balanceado por clase y, dentro de cada clase, por fuente: cada clase pesa lo mismo en una epoca y,
    dentro de ella, cada dataset que la aporta tambien. Con region (capas del pipeline): clase, luego region y luego
    fuente."""
    clase, fuente = np.asarray(clase).astype(str), np.asarray(fuente).astype(str)
    region = np.full(len(clase), "-") if region is None else np.asarray(region).astype(str)
    k = len(np.unique(clase))
    w = np.zeros(len(clase))
    for c in np.unique(clase):
        mc = clase == c
        regiones = np.unique(region[mc])
        for r in regiones:
            mr = mc & (region == r)
            fuentes = np.unique(fuente[mr])
            for f in fuentes:
                m = mr & (fuente == f)
                w[m] = 1.0 / (k * len(regiones) * len(fuentes) * m.sum())
    return w


def politica_aumento(cfg, datos, region=None):
    """'politica' = la de la Actividad 8 para la region (en el modelo unificado, la region de cada imagen); 'sin'; o
    un dict de parametros."""
    a = cfg.get("aumento", "politica")
    if a == "politica":
        return datos["POLITICA"][region or TAREAS[cfg["tarea"]]["region"]]
    return None if a == "sin" else a


def pliegues(datos, tarea, k=5, semilla=42):
    """Validacion cruzada: junta entrenamiento y validacion y los reparte en k pliegues por grupo de particion (sin
    fuga), estratificados por clase y fuente. Devuelve una lista de datos, uno por pliegue (la prueba no se usa)."""
    from sklearn.model_selection import StratifiedGroupKFold
    tr, va = datos["DATOS"][(tarea, "entrenamiento")], datos["DATOS"][(tarea, "validacion")]
    U = {c: np.concatenate([tr[c], va[c]]) for c in ("idx", "y", "grupos", "claves", "region", "fuente")}
    estr = np.char.add(np.char.add(U["y"].astype(str), "|"), U["fuente"].astype(str))
    salida = []
    for a, b in StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=semilla).split(U["idx"], estr, U["grupos"]):
        d = dict(datos)
        d["DATOS"] = dict(datos["DATOS"])
        clases = np.array(TAREAS[tarea]["clases"])[U["y"][a]] if U["y"].ndim == 1 else U["y"][a]
        d["DATOS"][(tarea, "entrenamiento")] = {**{c: U[c][a] for c in U}, "peso": pesos_jerarquicos(clases, U["fuente"][a],
                                                                                         U["region"][a] if TAREAS[tarea].get("peso_region") else None)}
        d["DATOS"][(tarea, "validacion")] = {**{c: U[c][b] for c in U}, "peso": None}
        salida.append(d)
    return salida


# ---------------------------------------------------------------- modelo
def cargar_resnet34_oai():
    destino = os.path.join(PESOS_DIR, "resnet34_oai_best_weights.pth")
    if not os.path.exists(destino):
        zp = os.path.join(os.path.dirname(destino), "2020_03_DLTLMT_ModelWeights.zip")
        if not os.path.exists(zp):
            import urllib.request
            urllib.request.urlretrieve(OAI_URL, zp)
        with zipfile.ZipFile(zp) as z:
            cand = sorted(x for x in z.namelist() if x.endswith("best_weights.pth"))
            with z.open(cand[0]) as fi, open(destino, "wb") as fo:
                fo.write(fi.read())
    try:
        st = torch.load(destino, map_location="cpu")
    except Exception:
        st = torch.load(destino, map_location="cpu", weights_only=False)
    m = tv_models.resnet34(weights=None)
    m.fc = nn.Identity()
    nucleo = {k[len("resnet_model."):]: v for k, v in st.items() if k.startswith("resnet_model.")}
    faltan = m.load_state_dict(nucleo, strict=False)
    assert not faltan.missing_keys, faltan.missing_keys
    return m, 512


class GAP(nn.Module):
    def __init__(self, features):
        super().__init__()
        self.features = features

    def forward(self, x):
        return torch.flatten(F.adaptive_avg_pool2d(self.features(x), 1), 1)


class Clasificador(nn.Module):
    """Modelo publicado sin su ultima capa y una cabeza lineal (con dropout) para la tarea."""
    def __init__(self, arq, n_salidas):
        super().__init__()
        if arq == "resnet34_oai":
            m, dim = cargar_resnet34_oai()
        else:
            m = getattr(tv_models, arq)(weights="DEFAULT")
            if arq.startswith("resnet"):
                dim, m.fc = m.fc.in_features, nn.Identity()
            elif arq.startswith(("densenet", "efficientnet")):
                dim, m.classifier = m.classifier[-1].in_features if isinstance(m.classifier, nn.Sequential) \
                    else m.classifier.in_features, nn.Identity()
            elif arq.startswith("vgg"):
                m, dim = GAP(m.features), 512
            elif arq.startswith("swin"):
                dim, m.head = m.head.in_features, nn.Identity()
            else:
                raise ValueError(arq)
        self.backbone, self.drop, self.cabeza = m, nn.Dropout(0.2), nn.Linear(dim, n_salidas)

    def forward(self, x):
        return self.cabeza(self.drop(self.backbone(x)))


_MEDIA = torch.tensor([0.485, 0.456, 0.406], device=DEVICE).view(1, 3, 1, 1)
_DESV = torch.tensor([0.229, 0.224, 0.225], device=DEVICE).view(1, 3, 1, 1)


def entrada(u8_lote, arq):
    """uint8 (B, LADO, LADO) en GPU -> tensor de entrada del modelo."""
    x = u8_lote[:, None].float()
    if BACKBONES[arq] == "imagenet":
        return (x / 255.0 - _MEDIA) / _DESV
    # ResNet34-OAI: preprocesado del repositorio original (p5-p99, centrado, escala, recorte 896/1024)
    q = torch.quantile(x.flatten(1), torch.tensor([0.05, 0.99], device=x.device), dim=1).T
    x = torch.maximum(torch.minimum(x, q[:, 1].view(-1, 1, 1, 1)), q[:, 0].view(-1, 1, 1, 1))
    x = x - x.mean((1, 2, 3), keepdim=True)
    x = x / torch.sqrt(10.0 + (x ** 2).mean((1, 2, 3), keepdim=True)).clamp_min(1e-8)
    lado = x.shape[-1]
    c = int(round(lado * 896 / 1024))
    o = (lado - c) // 2
    return x[:, :, o:o + c, o:o + c].expand(-1, 3, -1, -1)


# ---------------------------------------------------------------- metricas
def metricas(tipo, y, p):
    """Exactitud balanceada y AUC (macro); en multietiqueta, promedio de las etiquetas evaluables."""
    if tipo == "multiclase":
        ex = balanced_accuracy_score(y, p.argmax(1))
        try:
            auc = roc_auc_score(y, p[:, 1]) if p.shape[1] == 2 else \
                roc_auc_score(y, p, multi_class="ovr", labels=list(range(p.shape[1])))
        except ValueError:
            auc = np.nan
        return float(ex), float(auc)
    exs, aucs = [], []
    for j in range(y.shape[1]):
        if 0 < y[:, j].sum() < len(y):
            exs.append(balanced_accuracy_score(y[:, j], p[:, j] > 0.5))
            aucs.append(roc_auc_score(y[:, j], p[:, j]))
    return (float(np.mean(exs)) if exs else np.nan), (float(np.mean(aucs)) if aucs else np.nan)


def metricas_binarias(y, p):
    """Metricas para datos desbalanceados (clase positiva = 1, umbral 0,5)."""
    pos = p[:, 1] if p.ndim == 2 else p
    pred = (pos >= 0.5).astype(int)
    tp, tn = int(((pred == 1) & (y == 1)).sum()), int(((pred == 0) & (y == 0)).sum())
    fp, fn = int(((pred == 1) & (y == 0)).sum()), int(((pred == 0) & (y == 1)).sum())
    return {"exactitud_balanceada": float(balanced_accuracy_score(y, pred)),
            "sensibilidad": tp / max(tp + fn, 1), "especificidad": tn / max(tn + fp, 1),
            "f1": float(f1_score(y, pred, zero_division=0)), "mcc": float(matthews_corrcoef(y, pred)),
            "auc_roc": float(roc_auc_score(y, pos)) if 0 < y.sum() < len(y) else float("nan"),
            "auc_pr": float(average_precision_score(y, pos)) if y.sum() > 0 else float("nan"),
            "prevalencia": float(y.mean()), "vp": tp, "vn": tn, "fp": fp, "fn": fn}


def remuestreos(grupos, n=1000, seed=42):
    """Remuestreos bootstrap por grupo (los mismos para todas las corridas: permiten comparaciones pareadas)."""
    _, inv = np.unique(grupos, return_inverse=True)
    miembros = np.split(np.argsort(inv, kind="stable"), np.cumsum(np.bincount(inv))[:-1])
    r = np.random.default_rng(seed)
    return [np.concatenate([miembros[k] for k in r.integers(0, len(miembros), len(miembros))]) for _ in range(n)]


def exactitud_boot(tipo, y, p, rm):
    return np.array([metricas(tipo, y[i], p[i])[0] for i in rm])


# ---------------------------------------------------------------- entrenamiento
@torch.no_grad()
def predecir(modelo, cfg, datos, particion="validacion", tiempos=None):
    modelo.eval()
    t, dv, base = cfg["tarea"], datos["DATOS"][(cfg["tarea"], particion)], datos["BASE"]
    out = []
    if DEVICE.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.time()
    lote = cfg.get("batch_pred", 32)
    for k in range(0, len(dv["idx"]), lote):
        x = entrada(torch.from_numpy(base[dv["idx"][k:k + lote]]).to(DEVICE), cfg["arq"])
        with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
            z = modelo(x).float()
        if not torch.isfinite(z).all():          # desborde de fp16: se repite en fp32
            z = modelo(x).float()
        assert torch.isfinite(z).all(), "predicciones no finitas"
        out.append((torch.softmax(z, 1) if TAREAS[t]["tipo"] == "multiclase" else torch.sigmoid(z)).cpu().numpy())
    if DEVICE.type == "cuda":
        torch.cuda.synchronize()
    if tiempos is not None:
        tiempos.append((time.time() - t0, len(dv["idx"])))
    return np.concatenate(out)


def perdida_np(tipo, y, p):
    """Perdida de validacion (entropia cruzada) a partir de las probabilidades."""
    p = np.clip(p, 1e-7, 1 - 1e-7)
    if tipo == "multiclase":
        return float(-np.mean(np.log(p[np.arange(len(y)), y])))
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def entrenar(cfg, datos, log=print, progreso=None):
    """cfg: arq, tarea, epocas, lr (backbone; cabeza = 10x), semilla, aumento, batch (8), wd (1e-4), por_epoca
    (None = todo el entrenamiento), suavizado (de etiquetas, 0), mixup (alfa, 0), batch_pred (32). Devuelve modelo, historia por epoca y probabilidades de validacion."""
    t, arq = cfg["tarea"], cfg["arq"]
    tipo, batch, wd = TAREAS[t]["tipo"], cfg.get("batch", 8), cfg.get("wd", 1e-4)
    dt, base, aumentar = datos["DATOS"][(t, "entrenamiento")], datos["BASE"], datos["aumentar"]
    dv = datos["DATOS"][(t, "validacion")]
    suavizado, mixup = cfg.get("suavizado", 0.0), cfg.get("mixup", 0.0)
    assert tipo == "multiclase" or not (suavizado or mixup), "suavizado y mixup solo en multiclase"
    rng_mixup = np.random.default_rng(cfg["semilla"] + 1)
    por_region = TAREAS[t].get("region") is None and cfg.get("aumento", "politica") == "politica"
    pol = None if por_region else politica_aumento(cfg, datos)
    torch.manual_seed(cfg["semilla"])
    rng = np.random.default_rng(cfg["semilla"])
    modelo = Clasificador(arq, len(TAREAS[t]["clases"])).to(DEVICE)
    opt = torch.optim.AdamW([{"params": modelo.backbone.parameters(), "lr": cfg["lr"]},
                             {"params": modelo.cabeza.parameters(), "lr": cfg["lr"] * 10}], weight_decay=wd)
    n = cfg.get("por_epoca") or len(dt["idx"])
    n_lotes = math.ceil(n / batch)
    total = cfg["epocas"] * n_lotes
    calent = min(200, max(1, total // 20))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / calent if s < calent else
                                              0.5 * (1 + math.cos(math.pi * (s - calent) / max(1, total - calent))))
    scaler = torch.amp.GradScaler("cuda", enabled=DEVICE.type == "cuda")
    pos_weight = None
    if tipo == "multietiqueta":
        pos_weight = torch.from_numpy(((len(dt["y"]) - dt["y"].sum(0)) / np.maximum(dt["y"].sum(0), 1)).astype(np.float32)).to(DEVICE)
    buffers = [b for b in modelo.buffers() if b.is_floating_point()]
    historia, t0 = [], time.time()
    for ep in range(1, cfg["epocas"] + 1):
        modelo.train()
        perdidas, omitidos = [], 0
        if DEVICE.type == "cuda":
            torch.cuda.synchronize()
        t_ep = time.time()
        pos = rng.choice(len(dt["idx"]), size=n, replace=True, p=dt["peso"] / dt["peso"].sum())
        for k in range(0, n, batch):
            b = pos[k:k + batch]
            if por_region:
                pols = [politica_aumento(cfg, datos, r) for r in dt["region"][b]]
                u8 = np.stack([aumentar(base[i], pp, rng) if pp else base[i] for i, pp in zip(dt["idx"][b], pols)])
            else:
                u8 = np.stack([aumentar(base[i], pol, rng) if pol else base[i] for i in dt["idx"][b]])
            x = entrada(torch.from_numpy(u8).to(DEVICE), arq)
            y = torch.from_numpy(dt["y"][b]).to(DEVICE)
            if mixup:
                lam, perm = float(rng_mixup.beta(mixup, mixup)), torch.from_numpy(rng_mixup.permutation(len(b))).to(DEVICE)
                x = lam * x + (1 - lam) * x[perm]
            copia = [c.clone() for c in buffers]
            with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
                z = modelo(x).float()
            l = F.cross_entropy(z, y, label_smoothing=suavizado) if tipo == "multiclase" else F.binary_cross_entropy_with_logits(z, y, pos_weight=pos_weight)
            if mixup:
                l = lam * l + (1 - lam) * F.cross_entropy(z, y[perm], label_smoothing=suavizado)
            if not torch.isfinite(l) or not all(torch.isfinite(c).all() for c in buffers):
                # desborde de fp16: se restauran las estadisticas de BatchNorm y se omite el paso
                for c, cc in zip(buffers, copia):
                    c.copy_(cc)
                omitidos += 1
                sched.step()
                continue
            opt.zero_grad(set_to_none=True)
            scaler.scale(l).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            perdidas.append(l.item())
        if DEVICE.type == "cuda":
            torch.cuda.synchronize()
        seg_fit = time.time() - t_ep
        tp = []
        pv = predecir(modelo, cfg, datos, tiempos=tp)
        ex, auc = metricas(tipo, dv["y"], pv)
        perd = float(np.mean(perdidas)) if perdidas else np.nan
        vperd = perdida_np(tipo, dv["y"], pv)
        fila = {"epoca": ep, "min": (time.time() - t0) / 60, "perdida": perd, "val_perdida": vperd, "brecha": vperd - perd,
                "val_exactitud": ex, "val_auc": auc, "pasos_omitidos": omitidos, "seg_entrenamiento": seg_fit,
                "seg_prediccion_val": tp[0][0], "ms_por_imagen_prediccion": 1000 * tp[0][0] / max(tp[0][1], 1)}
        historia.append(fila)
        log("%s | ep %d/%d | %.1f min | perdida %.3f | val perdida %.3f | val %.3f%s" % (cfg["nombre"], ep, cfg["epocas"],
            fila["min"], fila["perdida"], vperd, ex, " | omitidos %d" % omitidos if omitidos else ""))
    return modelo, historia, predecir(modelo, cfg, datos)


def correr(cfg, datos, salida, log=print, guardar_pesos=False, particiones_pred=("validacion",)):
    """Entrena una configuracion si no estaba hecha. Guarda res__<nombre>.json (configuracion, historia y metricas
    finales de validacion), pred__<nombre>.npz (probabilidades de validacion), pred__<nombre>__<particion>.npz para las
    demas particiones pedidas y, si se pide, pesos__<nombre>.pt (guardar_pesos=True: en salida; o una carpeta)."""
    rj = os.path.join(salida, "res__%s.json" % cfg["nombre"])
    if os.path.exists(rj):
        log("%s ya estaba hecho" % cfg["nombre"])
        return json.load(open(rj, encoding="utf-8"))
    t0 = time.time()
    modelo, historia, proba = entrenar(cfg, datos, log)
    dv = datos["DATOS"][(cfg["tarea"], "validacion")]
    ex, auc = metricas(TAREAS[cfg["tarea"]]["tipo"], dv["y"], proba)
    np.savez_compressed(os.path.join(salida, "pred__%s.npz" % cfg["nombre"]), proba=proba, claves=dv["claves"])
    for part in particiones_pred:
        if part != "validacion" and len(datos["DATOS"].get((cfg["tarea"], part), {"idx": []})["idx"]):
            np.savez_compressed(os.path.join(salida, "pred__%s__%s.npz" % (cfg["nombre"], part)),
                                proba=predecir(modelo, cfg, datos, part), claves=datos["DATOS"][(cfg["tarea"], part)]["claves"])
    if guardar_pesos:
        carpeta = salida if guardar_pesos is True else guardar_pesos
        os.makedirs(carpeta, exist_ok=True)
        torch.save(modelo.state_dict(), os.path.join(carpeta, "pesos__%s.pt" % cfg["nombre"]))
    final = {"exactitud": ex, "auc": auc}
    if TAREAS[cfg["tarea"]]["tipo"] == "multiclase" and len(TAREAS[cfg["tarea"]]["clases"]) == 2:
        final.update(metricas_binarias(dv["y"], proba))
    h = historia
    tiempos = {"min_entrenamiento": sum(f.get("seg_entrenamiento", 0) for f in h) / 60,
               "ms_por_imagen_prediccion": float(np.median([f["ms_por_imagen_prediccion"] for f in h if "ms_por_imagen_prediccion" in f]))
               if any("ms_por_imagen_prediccion" in f for f in h) else None}
    res = {"cfg": cfg, "minutos": (time.time() - t0) / 60, "historia": historia, "tiempos": tiempos,
           "final": final, "version_corpus": datos["version"]["version"],
           "torch": torch.__version__, "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"}
    with open(rj, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    log("%s terminado en %.1f min | val %.3f (AUC %.3f)" % (cfg["nombre"], res["minutos"], ex, auc))
    del modelo
    torch.cuda.empty_cache()
    return res

