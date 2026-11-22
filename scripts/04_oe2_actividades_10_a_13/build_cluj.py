"""Genera complementoMandibulaCluj.ipynb: aplica al dataset complementario de mandibula (Cluj-Napoca, Zenodo 15487430)
las actividades de las fases 1 y 2 (seleccion de etiquetas, auditoria, exploratorio, deduplicacion y armonizacion),
sin construir todavia el corpus v2."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Dataset complementario de mandibula: Cluj-Napoca (Zenodo 15487430)

**Objetivo especifico 2 · Fases 1 y 2 aplicadas a un dataset complementario.**

Panoramicas de adultos del Departamento de Cirugia Maxilofacial y Radiologia de Cluj-Napoca (Rumania), con
anotaciones en formato YOLO de 14 hallazgos (CC BY 4.0, solo uso no comercial). Se incorpora para tener en
mandibula las clases **normal** y **lesion** del mismo origen:

- **Lesion:** periodontitis apical (clase 7) o reabsorcion osea (clase 5).
- **Normal:** sin ningun hallazgo patologico ni dispositivos quirurgicos u ortodonticos; puede tener obturaciones,
  coronas, endodoncias o implantes (todas sus clases dentro de {0, 1, 2, 3}).
- **Excluida:** el resto (caries u otros hallazgos sin lesion osea, dispositivos quirurgicos u ortodonticos).

Pasos, con los mismos metodos que los otros datasets: P1 etiquetas (A1); P2 auditoria tecnica y duplicados
internos (A2); P3 analisis exploratorio de senal, atajo y huella de origen (A3); P4 deduplicacion contra el
corpus v1 (A5); P5 armonizacion con la cadena de mandibula de la A6 (G3 + I1) y su evaluacion. **No se construye
el corpus v2**: queda para decidir el balanceo. Corre en local (GPU para los embeddings).
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys
SEED = 42
ZIP = r"C:\tesis_datos\cluj_zenodo\panoramic_radiography_yolo_dataset_14_classes.zip"
EXTRAIDO = r"C:\tesis_datos\cluj_zenodo\extraido"          # solo imagenes y anotaciones (datos)
TRABAJO = r"C:\tesis_datos\cluj_trabajo"                    # imagenes de trabajo y armonizadas (local)
RAIZ = r"G:\Mi unidad"
SALIDA = os.path.join(RAIZ, "tesis_complemento", "cluj")
CACHE = os.path.join(RAIZ, "tesis_clustering_cache")        # embeddings de mandibula de la Actividad 6
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
CORPUS_CSV = os.path.join(RAIZ, "tesis_corpus", "v1", "corpus_v1.csv")
CORPUS_LOCAL = r"C:\tesis_datos\tesis_corpus_v1"            # imagenes armonizadas del corpus v1
DS = "cluj_mandibula"
SPLIT = {"train": "train", "valid": "valid", "test": "test", "test_alte_cabinete/Ext-validation": "externa"}
CLASES_NORMAL = {0, 1, 2, 3}          # implante, restauracion protesica, obturacion, endodoncia
CLASES_LESION = {5, 7}                # reabsorcion osea, periodontitis apical
NOMBRES = ["Implant", "Prosthetic restoration", "Obturation", "Endodontic treatment", "Carious lesion", "Bone resorption",
           "Impacted tooth", "Apical periodontitis", "Root fragment", "Furcation lesion", "Apical surgery", "Root resorption",
           "Orthodontic device", "Surgical device"]
LADO_BASE = 1024
UMBRAL_DUP = 0.97                     # correlacion de pixeles (Actividades 2 y 5)
XRV_LADO, OAI_LADO, BATCH = 224, 512, 16
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200
for d in (EXTRAIDO, TRABAJO, SALIDA):
    os.makedirs(d, exist_ok=True)
''')

code(r'''
import io, glob, json, zipfile, hashlib, time, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score
import torch
import torch.nn.functional as F
from torchvision import models as tv_models
warnings.filterwarnings("ignore")
Image.MAX_IMAGE_PIXELS = None
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Device:", DEVICE, torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
''')

md(r"""
## P1. Etiquetas (complemento de la Actividad 1)
""")

code(r'''
# ---------- P1: extraccion y etiquetas ----------
with zipfile.ZipFile(ZIP) as z:
    miembros = [m for m in z.namelist() if m.lower().endswith((".jpg", ".png", ".txt")) and "/" in m]
    pend = [m for m in miembros if not os.path.exists(os.path.join(EXTRAIDO, m))]
    for m in tqdm(pend, desc="extraer"):
        z.extract(m, EXTRAIDO)
filas = []
for sp_dir, sp in SPLIT.items():
    for img in sorted(glob.glob(os.path.join(EXTRAIDO, *sp_dir.split("/"), "images", "*"))):
        base = os.path.splitext(os.path.basename(img))[0]
        lab = os.path.join(EXTRAIDO, *sp_dir.split("/"), "labels", base + ".txt")
        cls = sorted({int(l.split()[0]) for l in open(lab, encoding="utf-8").read().splitlines() if l.strip()}) if os.path.exists(lab) else None
        if cls is None:
            etq = "sin_anotacion"
        elif set(cls) & CLASES_LESION:
            etq = "lesion"
        elif set(cls) <= CLASES_NORMAL:
            etq = "normal"
        else:
            etq = "excluida"
        filas.append({"dataset": DS, "split_original": sp, "path": os.path.relpath(img, EXTRAIDO).replace("\\", "/"),
                      "clases": ";".join(NOMBRES[c] for c in cls) if cls else "", "etiqueta": etq})
M = pd.DataFrame(filas)
M["clave"] = M["dataset"] + "::" + M["path"]
print(pd.crosstab(M["etiqueta"], M["split_original"], margins=True))
''')

md(r"""
## P2. Auditoria tecnica (complemento de la Actividad 2)
""")

code(r'''
# ---------- P2: lectura, formato, tamanos y duplicados internos ----------
def leer(path):
    im = Image.open(os.path.join(EXTRAIDO, path))
    modo, tam = im.mode, im.size
    a = np.asarray(im.convert("L"), dtype=np.float32)
    return a, modo, tam


def reducir(a, lado):
    h, w = a.shape
    f = lado / max(h, w)
    if f >= 1:
        return a.astype(np.float32)
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize(
        (max(1, round(w * f)), max(1, round(h * f))), Image.BILINEAR), dtype=np.float32)


def ruta_base(clave):
    return os.path.join(TRABAJO, "base", hashlib.md5(clave.encode()).hexdigest() + ".npy")


os.makedirs(os.path.join(TRABAJO, "base"), exist_ok=True)


def auditar(fila):
    try:
        a, modo, (w, h) = leer(fila.path)
    except Exception as e:
        return {"clave": fila.clave, "legible": False, "error": repr(e)[:120]}
    if not os.path.exists(ruta_base(fila.clave)):
        np.save(ruta_base(fila.clave), reducir(a, LADO_BASE))
    t = lambda s: np.asarray(Image.fromarray(a).resize((s, s), Image.BILINEAR), dtype=np.float32).ravel()
    return {"clave": fila.clave, "legible": True, "modo": modo, "ancho": w, "alto": h, "proporcion": w / h,
            "bytes": os.path.getsize(os.path.join(EXTRAIDO, fila.path)), "media": float(a.mean()), "desvio": float(a.std()),
            "_t64": t(64), "_t224": t(224)}


with ThreadPoolExecutor(4) as ex:
    AUD = list(tqdm(ex.map(auditar, M.itertuples()), total=len(M), desc="auditoria"))
A = pd.DataFrame([{k: v for k, v in r.items() if not k.startswith("_")} for r in AUD])
M = M.merge(A, on="clave")
print("legibles: %d de %d" % (M["legible"].sum(), len(M)))
print(M.groupby("modo").size().to_dict())
print(M.groupby(["ancho", "alto"]).size().sort_values(ascending=False).head(8).to_string())


def zcorr(T):
    T = T - T.mean(1, keepdims=True)
    return T / (np.linalg.norm(T, axis=1, keepdims=True) + 1e-8)


T64 = zcorr(np.stack([r["_t64"] for r in AUD]))
T224 = zcorr(np.stack([r["_t224"] for r in AUD]))
S = T64 @ T64.T
np.fill_diagonal(S, -1)
cand = np.argwhere(np.triu(S >= UMBRAL_DUP - 0.02, 1))
pares = [(i, j, float(T224[i] @ T224[j])) for i, j in cand]
pares = [(i, j, c) for i, j, c in pares if c >= UMBRAL_DUP]
padre = list(range(len(M)))


def raiz(i):
    while padre[i] != i:
        padre[i] = padre[padre[i]]
        i = padre[i]
    return i


for i, j, _ in pares:
    padre[raiz(i)] = raiz(j)
M["grupo_dup"] = [raiz(i) for i in range(len(M))]
M["grupo_particion"] = DS + "|" + M["grupo_dup"].astype(str)
tam_g = M.groupby("grupo_dup").size()
print("pares duplicados (r >= %.2f): %d | grupos con mas de una imagen: %d | imagenes en esos grupos: %d" % (
    UMBRAL_DUP, len(pares), int((tam_g > 1).sum()), int(tam_g[tam_g > 1].sum())))
cruzados = M.groupby("grupo_dup")["split_original"].nunique()
print("grupos repartidos entre particiones originales (fuga en el dataset original):", int((cruzados > 1).sum()))
conf = M[M["etiqueta"].isin(["normal", "lesion"])].groupby("grupo_dup")["etiqueta"].nunique()
print("grupos con etiquetas distintas:", int((conf > 1).sum()))
''')

md(r"""
## P3. Analisis exploratorio: senal, atajo y huella de origen (complemento de la Actividad 3)

Mismos dos modelos congelados y sondas lineales que en las actividades 3 a 6 (DenseNet121-XRay y
ResNet34-OAI), sobre las imagenes con etiqueta normal o lesion. La huella de origen se mide juntando Cluj con
los embeddings de mandibula guardados en la Actividad 6 (Mendeley-seg, Mendeley-pan y DENTEX), sin
armonizar (G0 + I0) y con la cadena elegida (G3 + I1).
""")

code(r'''
# ---------- Geometria e intensidad (las mismas funciones de la Actividad 6 para mandibula) ----------
def norm01(a):
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / (hi - lo + 1e-8), 0, 1)


def mascara_contenido(a):
    an = norm01(a)
    return (an > 0.03) & (an < 0.99)


def recorte_contenido(a, margen=0.01):
    m = mascara_contenido(a)
    filas_ = np.where(m.mean(axis=1) > 0.05)[0]
    cols = np.where(m.mean(axis=0) > 0.05)[0]
    h, w = a.shape
    if len(filas_) < 2 or len(cols) < 2:
        return a, True
    y0, y1, x0, x1 = filas_[0], filas_[-1] + 1, cols[0], cols[-1] + 1
    if (y1 - y0) * (x1 - x0) < 0.2 * h * w:
        return a, True
    dy, dx = int(margen * h), int(margen * w)
    return a[max(0, y0 - dy):min(h, y1 + dy), max(0, x0 - dx):min(w, x1 + dx)], False


def roi_mandibula(a):
    a, _ = recorte_contenido(a)
    h, w = a.shape
    return a[int(0.15 * h):int(0.95 * h), int(0.2 * w):int(0.8 * w)]


def to_uint8(a):
    lo, hi = float(a.min()), float(a.max())
    return np.zeros(a.shape, np.uint8) if hi - lo < 1e-8 else ((a - lo) / (hi - lo) * 255.0).astype(np.uint8)


def a_cuadrado(u8):
    h, w = u8.shape
    s = max(h, w)
    out = np.zeros((s, s), dtype=np.uint8)
    out[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = u8
    return out


def procesar(clave, combo, zs=None):
    """combo 'G0I0': imagen sin cambios; 'G3I1': ROI dental + z-score de la fuente (ajustado con entrenamiento)."""
    a = np.load(ruta_base(clave))
    if combo == "G0I0":
        u8 = to_uint8(a)
        img = u8
    else:
        a = roi_mandibula(a)
        z = np.clip((a - zs[0]) / zs[1], -3, 3)
        u8 = ((z + 3) / 6 * 255).astype(np.uint8)
        img = a_cuadrado(u8)
    h, w = u8.shape
    feats = [float(u8.mean()), float(u8.std()), float(np.percentile(u8, 1)), float(np.percentile(u8, 99)), h / w]
    return img, feats


E = M[M["legible"] & M["etiqueta"].isin(["normal", "lesion"])].reset_index(drop=True)
tr = E[E["split_original"] == "train"]
s, s2, n = 0.0, 0.0, 0
for c in tqdm(tr["clave"], desc="z-score (entrenamiento)"):
    a = roi_mandibula(np.load(ruta_base(c)))
    v = a[mascara_contenido(a)].astype(np.float64)
    s, s2, n = s + v.sum(), s2 + (v ** 2).sum(), n + v.size
ZS = (s / n, float(np.sqrt(max(s2 / n - (s / n) ** 2, 0)) + 1e-8))
print("z-score de Cluj (ROI, entrenamiento): media %.2f, desvio %.2f, con %d imagenes" % (ZS[0], ZS[1], len(tr)))
''')

code(r'''
# ---------- Modelos congelados (los mismos de las actividades 3 a 6) ----------
import torchxrayvision as xrv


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
    st = torch.load(os.path.join(PESOS_DIR, "resnet34_oai_best_weights.pth"), map_location="cpu", weights_only=False)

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
    m = MultiOutputKneeModel(base, nf)
    m.load_state_dict(st)
    return m.eval().to(DEVICE)


MOD = {"DenseNet121-XRay": xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(DEVICE),
       "ResNet34-OAI-Knee-nativo512": cargar_oai()}


@torch.no_grad()
def embeber(nombre, imgs):
    if nombre == "DenseNet121-XRay":
        x = torch.from_numpy(np.stack([entrada_xrv(u) for u in imgs])).float().to(DEVICE)
        return torch.flatten(F.adaptive_avg_pool2d(F.relu(MOD[nombre].features(x)), (1, 1)), 1).cpu().numpy()
    x = torch.from_numpy(np.stack([preprocesado_oai_nativo(u, OAI_LADO) for u in imgs])).float().to(DEVICE)
    return MOD[nombre](x).cpu().numpy()


EMB = {}
for combo in ("G0I0", "G3I1"):
    p = os.path.join(TRABAJO, "emb_%s.npz" % combo)
    if os.path.exists(p) and list(np.load(p, allow_pickle=True)["claves"]) == list(E["clave"]):
        EMB[combo] = dict(np.load(p, allow_pickle=True))
        continue
    X, feats = {k: [] for k in MOD}, []
    for k0 in tqdm(range(0, len(E), BATCH), desc=combo):
        res = [procesar(c, combo, ZS) for c in E["clave"].iloc[k0:k0 + BATCH]]
        feats += [r[1] for r in res]
        for nm in MOD:
            X[nm].append(embeber(nm, [r[0] for r in res]))
    EMB[combo] = {"claves": np.array(E["clave"]), "feats": np.array(feats), **{"X__" + k: np.concatenate(v) for k, v in X.items()}}
    np.savez_compressed(p, **EMB[combo])
print("Embeddings listos:", {k: v["X__DenseNet121-XRay"].shape for k, v in EMB.items()})
''')

code(r'''
# ---------- Sondas ----------
def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    miembros = np.split(np.argsort(inv, kind="stable"), np.cumsum(np.bincount(inv))[:-1])
    r = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in r.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return (float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))) if vals else (np.nan, np.nan)


def sonda(X, y, grupos):
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    pred = np.empty(len(y), dtype=object)
    for a, b in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[a], y[a])
        pred[b] = m.predict(X[b])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"azar": 1 / len(np.unique(y)), "exactitud": float(balanced_accuracy_score(y, pred)), "ic_inf": lo, "ic_sup": hi, "n": len(y)}


def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


R = []
y, g = E["etiqueta"].values, E["grupo_particion"].values
for combo in ("G0I0", "G3I1"):
    for nm in MOD:
        R.append({"sonda": "senal: normal vs lesion", "combo": combo, "modelo": nm, **sonda(l2(EMB[combo]["X__" + nm]), y, g)})
    R.append({"sonda": "atajo sin imagen: normal vs lesion", "combo": combo, "modelo": "media, desvio, p1, p99, proporcion",
              **sonda(EMB[combo]["feats"], y, g)})

# Huella de origen: Cluj junto a las tres fuentes de mandibula de la Actividad 6
A6 = {"G0I0": "a6v1__mandibula__G0__I0.npz", "G3I1": "a6v1__mandibula__G3__I1.npz"}
rng = np.random.default_rng(SEED)
for combo, f in A6.items():
    d = np.load(os.path.join(CACHE, f), allow_pickle=True)
    ds_a6 = np.array([c.split("::")[0] for c in d["claves"]])
    for nm in MOD:
        X = np.concatenate([l2(d["X__" + nm]), l2(EMB[combo]["X__" + nm])])
        dsv = np.concatenate([ds_a6, np.full(len(E), DS)])
        gv = np.concatenate([np.array(["a6|%d" % i for i in range(len(ds_a6))]), g])
        R.append({"sonda": "huella de origen (4 fuentes)", "combo": combo, "modelo": nm, **sonda(X, dsv, gv)})
        m3 = ds_a6 != "x"
        R.append({"sonda": "huella de origen (3 fuentes, referencia A6)", "combo": combo, "modelo": nm,
                  **sonda(l2(d["X__" + nm])[m3], ds_a6[m3], np.array(["a6|%d" % i for i in range(len(ds_a6))])[m3])})
RES = pd.DataFrame(R)
RES.to_csv(os.path.join(SALIDA, "sondas_cluj.csv"), index=False)
with pd.option_context("display.width", 220, "display.max_colwidth", 45):
    print(RES[["sonda", "combo", "modelo", "n", "azar", "exactitud", "ic_inf", "ic_sup"]].round(3).to_string(index=False))
''')

md(r"""
## P4. Deduplicacion contra el corpus v1 (complemento de la Actividad 5)

Se comparan las panoramicas de Cluj, armonizadas con la misma cadena (G3 + I1), contra todas las imagenes de
mandibula del corpus v1, por correlacion de pixeles (invariante a cambios lineales de intensidad).
""")

code(r'''
# ---------- P4 + P5: armonizacion de Cluj y duplicados entre datasets ----------
DIR_ARM = os.path.join(TRABAJO, "armonizadas")
os.makedirs(DIR_ARM, exist_ok=True)


def armonizar(clave):
    destino = os.path.join(DIR_ARM, hashlib.md5(clave.encode()).hexdigest()[:16] + ".png")
    if not os.path.exists(destino):
        Image.fromarray(procesar(clave, "G3I1", ZS)[0]).save(destino, optimize=True)
    return destino


TODAS = M[M["legible"]].reset_index(drop=True)
with ThreadPoolExecutor(4) as ex:
    TODAS["ruta_armonizada_local"] = list(tqdm(ex.map(armonizar, TODAS["clave"]), total=len(TODAS), desc="armonizar"))


def mini(path, s=64):
    return np.asarray(Image.open(path).convert("L").resize((s, s), Image.BILINEAR), dtype=np.float32).ravel()


C1 = pd.read_csv(CORPUS_CSV, dtype=str)
C1 = C1[C1["region"] == "mandibula"].reset_index(drop=True)
V64 = zcorr(np.stack([mini(os.path.join(CORPUS_LOCAL, r.replace("\\", "/"))) for r in tqdm(C1["ruta_armonizada"], desc="corpus v1")]))
K64 = zcorr(np.stack([mini(p) for p in TODAS["ruta_armonizada_local"]]))
SC = K64 @ V64.T
best = SC.max(1)
cand = np.argwhere(SC >= UMBRAL_DUP - 0.02)
cruz = []
for i, j in cand:
    a = zcorr(mini(TODAS["ruta_armonizada_local"][i], 224)[None])[0]
    b = zcorr(mini(os.path.join(CORPUS_LOCAL, C1["ruta_armonizada"][j].replace("\\", "/")), 224)[None])[0]
    if float(a @ b) >= UMBRAL_DUP:
        cruz.append({"clave_cluj": TODAS["clave"][i], "clave_v1": C1["dataset"][j] + "::" + C1["path"][j], "r224": float(a @ b)})
print("Similitud maxima de cada panoramica de Cluj con el corpus v1: mediana %.3f, p99 %.3f, maximo %.3f" % (
    np.median(best), np.quantile(best, 0.99), best.max()))
print("Duplicados entre Cluj y el corpus v1 (r >= %.2f): %d" % (UMBRAL_DUP, len(cruz)))
pd.DataFrame(cruz).to_csv(os.path.join(SALIDA, "duplicados_cluj_vs_v1.csv"), index=False)
''')

md(r"""
## P5. Armonizacion (complemento de la Actividad 6) y resumen
""")

code(r'''
# ---------- Manifiesto final y figuras ----------
dup_v1 = {c["clave_cluj"] for c in cruz}
TODAS["duplicado_v1"] = TODAS["clave"].isin(dup_v1)
rep = TODAS.sort_values("clave").groupby("grupo_dup")["clave"].first()
TODAS["representante"] = TODAS["clave"].isin(set(rep))
conflicto = TODAS[TODAS["etiqueta"].isin(["normal", "lesion"])].groupby("grupo_dup")["etiqueta"].nunique()
TODAS["conflicto"] = TODAS["grupo_dup"].isin(set(conflicto[conflicto > 1].index))   # Actividad 5: se excluye el grupo completo
TODAS["decision"] = np.where(~TODAS["etiqueta"].isin(["normal", "lesion"]), "excluir (etiqueta)",
                     np.where(TODAS["conflicto"], "excluir (copias con etiquetas distintas)",
                     np.where(TODAS["duplicado_v1"], "excluir (duplicado del corpus v1)",
                     np.where(~TODAS["representante"], "excluir (copia interna)", "conservar"))))
cols = ["dataset", "split_original", "path", "clave", "clases", "etiqueta", "modo", "ancho", "alto", "grupo_particion",
        "decision"]
TODAS[cols].to_csv(os.path.join(SALIDA, "manifiesto_cluj.csv"), index=False)
with open(os.path.join(SALIDA, "parametros_armonizacion_cluj.json"), "w", encoding="utf-8") as f:
    json.dump({"dataset": DS, "cadena": ["G3", "I1"], "zscore_entrenamiento": ZS, "lado_base": LADO_BASE}, f, indent=1)
print(pd.crosstab(TODAS["decision"], TODAS["split_original"], margins=True))
print(pd.crosstab(TODAS[TODAS.decision == "conservar"]["etiqueta"], TODAS[TODAS.decision == "conservar"]["split_original"], margins=True))

# Mosaico: normal y lesion, antes y despues de armonizar
ej = [("normal", c) for c in E[E.etiqueta == "normal"].sample(3, random_state=SEED)["clave"]] + \
     [("lesion", c) for c in E[E.etiqueta == "lesion"].sample(3, random_state=SEED)["clave"]]
fig, axs = plt.subplots(3, 4, figsize=(13, 8))
for k, (etq, c) in enumerate(ej):
    fila, col = k % 3, (k // 3) * 2
    axs[fila, col].imshow(to_uint8(np.load(ruta_base(c))), cmap="gray")
    axs[fila, col + 1].imshow(procesar(c, "G3I1", ZS)[0], cmap="gray", vmin=0, vmax=255)
    axs[fila, col].set_title("%s: original" % etq, fontsize=9)
    axs[fila, col + 1].set_title("%s: armonizada (G3 + I1)" % etq, fontsize=9)
for ax in axs.ravel():
    ax.axis("off")
fig.suptitle("Cluj-Napoca: panorámicas normales y con lesión, originales y armonizadas", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "cluj_mosaico.png"), dpi=130, bbox_inches="tight", facecolor="white")
plt.show()

# Sondas
fig, ax = plt.subplots(figsize=(10, 5.6))
T = RES.copy()
T["fila"] = T["sonda"] + " · " + T["modelo"].str.replace("-Knee-nativo512", "").str.replace("media, desvio, p1, p99, proporcion", "sin imagen")
filas_ = list(dict.fromkeys(T["fila"]))
for k, (combo, colr) in enumerate([("G0I0", "#7a7a7a"), ("G3I1", "#1f5aa6")]):
    u = T[T.combo == combo].set_index("fila").reindex(filas_)
    yv = np.arange(len(filas_)) + (k - 0.5) * 0.3
    ax.errorbar(u["exactitud"], yv, xerr=[u["exactitud"] - u["ic_inf"], u["ic_sup"] - u["exactitud"]], fmt="o", ms=4,
                color=colr, capsize=2, label={"G0I0": "sin armonizar (G0 + I0)", "G3I1": "armonizada (G3 + I1)"}[combo])
ax.set_yticks(range(len(filas_)))
ax.set_yticklabels(filas_, fontsize=8)
ax.invert_yaxis()
ax.set_xlim(0.4, 1.02)
ax.set_xlabel("Exactitud balanceada (IC95)", fontsize=9)
ax.grid(axis="x", alpha=0.25, linewidth=0.5)
ax.legend(fontsize=9, frameon=False, loc="upper center", bbox_to_anchor=(0.35, -0.13), ncol=2)
ax.set_title("Cluj-Napoca: señal, atajo y huella de origen", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "cluj_sondas.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
print("Guardado en", SALIDA, "| el corpus v2 no se construye en este notebook")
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
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
