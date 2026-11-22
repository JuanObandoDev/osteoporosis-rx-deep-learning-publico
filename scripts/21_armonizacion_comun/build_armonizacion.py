"""Genera notebooks/oe2_fase2_preparacion_datos/armonizacionComun.ipynb: medicion de recetas de armonizacion comunes a las
tres regiones sobre el corpus v3, con sondas lineales y sin entrenar modelos. Uso: python build_armonizacion.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Armonizacion comun entre regiones (medicion)

**Objetivo especifico 2 · Fase 2 — complemento de la Actividad 6, sobre el corpus v3.**

La Actividad 6 eligio la armonizacion dentro de cada region: rodilla y cadera G0 + I0, mandibula G3 + I1. Esta medicion
pregunta si una misma receta de intensidad para las tres regiones conserva la senal diagnostica. No entrena modelos, no
modifica el corpus y no usa la prueba ni la prueba externa.

**Receta actual (`actual`):** capas 1 y 2 con G0 + I0; capa 3 con G0 + I0 en rodilla y cadera, y G3 + I1 en mandibula.

| Intensidad | Que hace | Necesita conocer la fuente |
|---|---|---|
| I0 | Reescala lineal por imagen | No |
| I2 | Ecualizacion de histograma por imagen, sobre el contenido | No |
| I4c | Nyul-Udupa con una sola escala para todas las regiones, ajustada con entrenamiento | No |
| I5 | Z-score por imagen, sobre el contenido, recortado a +-3 | No |

**Recetas comunes:** `C_I0`, `C_I2`, `C_I4c` y `C_I5` usan la misma intensidad y la placa completa en todas las regiones.
`M_I2`, `M_I4c` y `M_I5` usan la misma intensidad, pero conservan el recorte dental G3 en la capa 3 de mandibula, porque es
propio de esa anatomia. Las capas 1 y 2 nunca recortan: todavia no conocen la region.

**Criterios** (sondas lineales de la Actividad 6: `DenseNet121-XRay` y `ResNet34-OAI`, validacion cruzada por grupo, IC95):
senal de hallazgo por region y fuente; controles de capa 1 (anomalia) y capa 2 (region); huella de origen dentro de rodilla
y cadera; y distancia de Wasserstein entre las intensidades de las fuentes y de las regiones.

**Regla de seleccion (fijada antes de correr):** una receta es admisible si ninguna senal ni control baja mas de 0,02 frente a
la receta actual, salvo que su IC95 aun alcance el valor actual. Entre las admisibles gana la de menor huella media; si
dos quedan a menos de 0,005, gana la de menor distancia entre regiones. Si ninguna es admisible, se mantiene la receta
actual y se documenta. La receta `actual` no compite: es la referencia.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, json, glob, hashlib, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from PIL import Image
import matplotlib.pyplot as plt
import torch
import torch.nn.functional as F
import torchxrayvision as xrv
from skimage import exposure
from scipy.stats import wasserstein_distance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42
RAIZ = os.environ.get("TESIS_DRIVE", r"G:\Mi unidad")
TRABAJO = os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v3")
LOCAL = os.path.join(TRABAJO, "tesis_corpus_v3_pipeline")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "armonizacion_comun")
CACHE = os.path.join(TRABAJO, "armonizacion_comun")
PRUEBA_RAPIDA = os.environ.get("CAPA_PRUEBA") == "1"
INTENSIDADES = ["I0", "I2", "I4c", "I5"]
NYUL_PERCENTILES = [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 99]
N_AJUSTE = 100
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200
MARGEN_NO_INFERIOR, EMPATE = 0.02, 0.005
if PRUEBA_RAPIDA:
    CACHE += "_prueba"
    SALIDA += "_prueba"
for d in (SALIDA, CACHE):
    os.makedirs(d, exist_ok=True)
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.join(RAIZ, "tesis_modelos", "codigo"))
import entrenamiento as ent
ent.PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
assert torch.cuda.is_available(), "No hay GPU disponible"
print(torch.cuda.get_device_name(0), "| prueba", PRUEBA_RAPIDA)
''')

md("## Datos: solo entrenamiento y validacion")

code(r'''
C = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), dtype=str)
D = C[C["etiqueta_capa1"].notna() & C["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
D["clave"] = D["dataset"] + "::" + D["path"]
for col in ("ruta_capas12", "ruta_armonizada"):
    D[col] = D[col].str.replace("\\", "/", regex=False)
if PRUEBA_RAPIDA:
    D = pd.concat([g.sample(min(len(g), 40), random_state=SEED) for _, g in D.groupby(["dataset", "etiqueta_capa1"])]).reset_index(drop=True)
assert not set(D["particion"]) & {"prueba", "prueba_externa"}
assert all(os.path.exists(os.path.join(LOCAL, r)) for r in D["ruta_capas12"]), "Falta descomprimir el corpus v3 en " + LOCAL
print(len(D), "imagenes")
print(pd.crosstab(D["dataset"], D["hallazgo_capa3"].fillna("-")))
''')

md("## Geometria e intensidad")

code(r'''
def norm01(a):
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / (hi - lo + 1e-8), 0, 1)


def mascara_contenido(a):
    an = norm01(a)
    return (an > 0.03) & (an < 0.99)


def recorte_contenido(a, margen=0.01):
    m = mascara_contenido(a)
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


def roi_mandibula(a):
    a = recorte_contenido(a)
    h, w = a.shape
    return a[int(0.15 * h):int(0.95 * h), int(0.2 * w):int(0.8 * w)]


def leer(ruta):
    return np.asarray(Image.open(os.path.join(LOCAL, ruta)).convert("L"))


def _creciente(v, eps=1e-6):
    v = np.asarray(v, dtype=np.float64).copy()
    for i in range(1, len(v)):
        if v[i] <= v[i - 1]:
            v[i] = v[i - 1] + eps
    return v


def ajustar_nyul():
    """Una escala para todas las regiones: promedio de las fuentes de cada region y luego de las regiones (sin etiquetas)."""
    E = D[D["particion"] == "entrenamiento"]
    por_region = []
    for _, gr in E.groupby("region_pipeline"):
        por_fuente = []
        for _, gf in gr.groupby("dataset"):
            lm = []
            for r in gf.sample(min(N_AJUSTE, len(gf)), random_state=SEED)["ruta_capas12"]:
                a = leer(r).astype(np.float64)
                v = a[mascara_contenido(a)]
                if v.size > 10:
                    p = np.percentile(v, NYUL_PERCENTILES)
                    if p[-1] - p[0] > 1e-8:
                        lm.append((p - p[0]) / (p[-1] - p[0]) * 255.0)
            if lm:
                por_fuente.append(np.mean(lm, axis=0))
        por_region.append(np.mean(por_fuente, axis=0))
    return _creciente(np.mean(por_region, axis=0))


NYUL = ajustar_nyul()
BINS = np.linspace(0, 256, 65)


def intensidad(u8, I):
    if I == "I0":
        return u8
    a = u8.astype(np.float64)
    m = mascara_contenido(a)
    v = a[m] if m.sum() > 10 else a.ravel()
    if I == "I2":
        return (exposure.equalize_hist(a, mask=m if m.sum() > 10 else None) * 255).astype(np.uint8)
    if I == "I4c":
        return np.clip(np.interp(a, _creciente(np.percentile(v, NYUL_PERCENTILES)), NYUL), 0, 255).astype(np.uint8)
    if I == "I5":
        z = np.clip((a - v.mean()) / (v.std() + 1e-8), -3, 3)
        return ((z + 3) / 6 * 255).astype(np.uint8)
    raise ValueError(I)


def procesar(ruta, I, roi):
    a = leer(ruta)
    if roi:
        a = roi_mandibula(a)
    u8 = ent.cuadrado(intensidad(a, I))
    m = mascara_contenido(u8.astype(np.float64))
    return u8, np.histogram(u8[m] if m.sum() > 10 else u8, bins=BINS)[0].astype(np.float32)
''')

md("## Modelos y representaciones")

code(r'''
DEVICE = ent.DEVICE
XRV = xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(DEVICE)
OAI, _ = ent.cargar_resnet34_oai()
OAI = OAI.eval().to(DEVICE)


@torch.no_grad()
def embeber(lote):
    x = torch.from_numpy(lote).to(DEVICE)
    v = F.interpolate(x[:, None].float(), size=(224, 224), mode="bilinear", align_corners=False) / 255.0 * 2048.0 - 1024.0
    a = torch.flatten(F.adaptive_avg_pool2d(F.relu(XRV.features(v)), 1), 1).cpu().numpy()
    return a, OAI(ent.entrada(x, "resnet34_oai")).cpu().numpy()


def representar(nombre, rutas, I, roi):
    p = os.path.join(CACHE, nombre + ".npz")
    if os.path.exists(p):
        z = np.load(p)
        if len(z["xrv"]) == len(rutas):
            return z["xrv"], z["oai"], z["hist"]
    xs, os_, hs = [], [], []
    with ThreadPoolExecutor(4) as ex:
        for k in range(0, len(rutas), 32):
            r = list(ex.map(lambda t: procesar(t, I, roi), rutas[k:k + 32]))
            a, b = embeber(np.stack([t[0] for t in r]))
            xs.append(a); os_.append(b); hs.append(np.stack([t[1] for t in r]))
    xs, os_, hs = np.concatenate(xs), np.concatenate(os_), np.concatenate(hs)
    np.savez_compressed(p, xrv=xs, oai=os_, hist=hs)
    print("listo", nombre, xs.shape, flush=True)
    return xs, os_, hs


TODAS = D["ruta_capas12"].tolist()
MH = np.where((D["region_pipeline"] == "mandibula") & D["hallazgo_capa3"].notna())[0]
G0 = {I: representar("G0_" + I, TODAS, I, False) for I in INTENSIDADES}
G3 = {I: representar("G3_" + I, D["ruta_capas12"].iloc[MH].tolist(), I, True) for I in INTENSIDADES if I != "I0"}
ACTUAL_M = representar("actual_mandibula", D["ruta_armonizada"].iloc[MH].tolist(), "I0", False)
''')

md("## Sondas")

code(r'''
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
    clases = np.unique(y)
    if len(clases) < 2 or min(len(set(grupos[y == c])) for c in clases) < N_FOLDS:
        return None
    pred = np.empty(len(y), dtype=object)
    for tr, te in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "azar": 1 / len(clases), "exactitud": float(balanced_accuracy_score(y, pred)), "ic_inf": lo, "ic_sup": hi}


# nombre, tipo, filas, etiqueta; las de senal de mandibula usan la imagen de la capa 3
OBJETIVOS = []
for ds, g in D[D["hallazgo_capa3"].notna()].groupby("dataset"):
    OBJETIVOS.append(("hallazgo %s" % ds, "senal", g.index.values, g["hallazgo_capa3"].values))
g = D[D["etiqueta_capa2"].notna()]
OBJETIVOS.append(("capa 2: region", "control", g.index.values, g["etiqueta_capa2"].values))
OBJETIVOS.append(("capa 1: anomalia", "control", D.index.values, D["etiqueta_capa1"].values))
for reg in ("rodilla", "cadera"):
    g = D[(D["region_pipeline"] == reg) & (D["etiqueta_capa1"] == "valida")]
    if g["dataset"].nunique() > 1:
        OBJETIVOS.append(("huella %s" % reg, "huella", g.index.values, g["dataset"].values))
print([o[0] for o in OBJETIVOS])


def matrices(receta):
    """Representaciones e histogramas de una receta, fila a fila de D."""
    I = "I0" if receta == "actual" else receta.split("_")[1]
    x, o, h = G0[I][0].copy(), G0[I][1].copy(), G0[I][2].copy()
    if receta == "actual":
        x[MH], o[MH], h[MH] = ACTUAL_M
    elif receta.startswith("M_"):
        x[MH], o[MH], h[MH] = G3[I]
    return x, o, h


RECETAS = ["actual", "C_I0", "C_I2", "C_I4c", "C_I5", "M_I2", "M_I4c", "M_I5"]
FILAS = []
for rec in RECETAS:
    I = "I0" if rec == "actual" else rec.split("_")[1]
    x, o, _ = matrices(rec)
    for nombre, tipo, idx, y in OBJETIVOS:
        # las capas 1 y 2 y la huella no usan el recorte de mandibula: la region aun no se conoce
        ex, eo = (x, o) if tipo == "senal" else (G0[I][0], G0[I][1])
        for mod, X in (("DenseNet121-XRay", ex), ("ResNet34-OAI", eo)):
            r = sonda(X[idx], y, D["grupo_particion"].values[idx])
            if r:
                FILAS.append({"receta": rec, "objetivo": nombre, "tipo": tipo, "modelo": mod, **r})
    print("sondas", rec, flush=True)
T = pd.DataFrame(FILAS)
T.to_csv(os.path.join(SALIDA, "armonizacion_comun_sondas.csv"), index=False)
''')

md("## Resumen y seleccion")

code(r'''
CENTROS = (BINS[:-1] + BINS[1:]) / 2


def distancia(hist, grupos):
    prom = {g: hist[grupos == g].mean(0) for g in np.unique(grupos)}
    ks = list(prom)
    d = [wasserstein_distance(CENTROS, CENTROS, prom[a] + 1e-8, prom[b] + 1e-8) for i, a in enumerate(ks) for b in ks[i + 1:]]
    return float(np.mean(d)) if d else np.nan


BASE = T[T["receta"] == "actual"].set_index(["objetivo", "modelo"])
RES = []
for rec in RECETAS:
    t = T[(T["receta"] == rec)]
    caidas = []
    if rec != "actual":
        for _, f in t[t["tipo"] != "huella"].iterrows():
            b = BASE.loc[(f["objetivo"], f["modelo"]), "exactitud"]
            if f["exactitud"] < b - MARGEN_NO_INFERIOR and f["ic_sup"] < b:
                caidas.append("%s / %s (%.3f -> %.3f)" % (f["objetivo"], f["modelo"], b, f["exactitud"]))
    _, _, h = matrices(rec)
    c3 = D["hallazgo_capa3"].notna().values
    dist_fuentes = np.nanmean([distancia(h[(D["region_pipeline"].values == r) & c3], D["dataset"].values[(D["region_pipeline"].values == r) & c3])
                               for r in ("rodilla", "cadera", "mandibula")])
    fila = {"receta": rec, "huella_media": t[t["tipo"] == "huella"]["exactitud"].mean(),
            "dist_regiones": distancia(h[c3], D["region_pipeline"].values[c3]), "dist_fuentes": dist_fuentes,
            "admisible": rec != "actual" and not caidas, "caidas": "; ".join(caidas)}
    for nombre in t[t["tipo"] != "huella"]["objetivo"].unique():
        fila[nombre] = t[t["objetivo"] == nombre]["exactitud"].mean()
    RES.append(fila)
R = pd.DataFrame(RES)
R.to_csv(os.path.join(SALIDA, "armonizacion_comun_resumen.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 120)
print(R.drop(columns=["caidas"]).round(3).to_string(index=False))
print()
for _, f in R[R["caidas"] != ""].iterrows():
    print(f["receta"], "->", f["caidas"])

A = R[R["admisible"]].sort_values("huella_media")
if len(A):
    cerca = A[A["huella_media"] <= A["huella_media"].iloc[0] + EMPATE].sort_values("dist_regiones")
    print("\nSegun la regla, gana:", cerca["receta"].iloc[0], "| admisibles:", list(A["receta"]))
else:
    print("\nNinguna receta comun es admisible: se mantiene la receta actual.")
''')

md("## Revision visual")

code(r'''
vis = [("rodilla", "zenodo_rodilla"), ("cadera", "pelvixnet_cadera"), ("cadera", "fracatlas_cadera"), ("mandibula", "cluj_mandibula")]
fil = {f: D[(D["dataset"] == f) & D["hallazgo_capa3"].notna()].sample(1, random_state=SEED).iloc[0] for _, f in vis}
recs = [("C_I0", "I0", False), ("C_I2", "I2", False), ("C_I4c", "I4c", False), ("C_I5", "I5", False)]
fig, ax = plt.subplots(len(vis), len(recs) + 1, figsize=(3 * (len(recs) + 1), 3 * len(vis)))
for i, (reg, f) in enumerate(vis):
    for j, (n, I, _) in enumerate(recs):
        ax[i, j].imshow(procesar(fil[f]["ruta_capas12"], I, False)[0], cmap="gray", vmin=0, vmax=255)
        ax[i, j].set_title("%s | %s" % (f.split("_")[0], n), fontsize=8)
    ax[i, -1].imshow(procesar(fil[f]["ruta_capas12"], "I2", reg == "mandibula")[0], cmap="gray", vmin=0, vmax=255)
    ax[i, -1].set_title("M_I2" if reg == "mandibula" else "(igual a C_I2)", fontsize=8)
for a in ax.ravel():
    a.axis("off")
plt.tight_layout()
fig.savefig(os.path.join(SALIDA, "armonizacion_comun_mosaico.png"), dpi=90)
plt.show()
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
