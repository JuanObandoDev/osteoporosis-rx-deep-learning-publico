"""Genera notebooks/oe2_fase2_preparacion_datos/fuentesNuevasA1A6.ipynb: las fuentes nuevas del pipeline (MRKR y las
regiones nuevas de FracAtlas) pasan por las actividades 1 a 6 del OE2 antes de entrar al corpus.
Uso: python build_fuentes_nuevas.py <salida.ipynb>"""
import json, sys

CELDAS = []
md = lambda s: CELDAS.append(("markdown", s))
code = lambda s: CELDAS.append(("code", s))

md(r"""# Fuentes nuevas del pipeline: actividades 1 a 6

**Objetivo específico 2 · Tercera iteración (construcción del pipeline).** Antes de entrar al corpus, las fuentes
nuevas pasan por las mismas actividades que las del corpus v1:

| Fuente | Uso en el pipeline |
|---|---|
| MRKR (Emory, rodilla, DICOM) | Capa 1: artroplastias, osteosíntesis y metal (anomalía) y rodillas adultas válidas |
| FracAtlas: mano y hombro | Capa 2: «otra región» (con material metálico: anomalía de la capa 1) |
| FracAtlas: pierna revisada | 24 rodillas con osteosíntesis (anomalía) y 27 placas de pierna sin rodilla («otra región», con metal) |

El corpus v3 (2 997 radiografías revisadas, `corpus/v3/revision_v3.csv`) es la referencia para comparar.

- **A1** ficha de cada fuente · **A2** auditoría técnica y duplicados internos · **A3** exploratorio: señal frente a
  huella de fuente (sondas) · **A4** síntesis: duplicados con el corpus y huella por región · **A5** deduplicación ·
  **A6** armonización con la cadena ya elegida (G0+I0) y verificación de la conversión de DICOM a 8 bits.

Corre local (RTX 3050) con `.venv_gpu`.""")

md("## Configuración")
code(r"""import os, sys, json, hashlib, warnings
import numpy as np, pandas as pd
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from tqdm.auto import tqdm
import matplotlib.pyplot as plt

RAIZ = r"C:\tesis_datos\anomalia"
SALIDA = os.path.join(RAIZ, "a1a6")
REPO = os.path.abspath(os.path.join(os.getcwd(), "..", ".."))
CORPUS_V3 = r"C:\tesis_datos\tesis_corpus_v3"
CORPUS_V2 = r"C:\tesis_datos\tesis_corpus_v2"
REV_V3 = os.path.join(REPO, "corpus", "v3", "revision_v3.csv")
MRKR_REV = os.path.join(RAIZ, "mrkr", "revision_mrkr.csv")
MRKR_DCM = os.path.join(RAIZ, "mrkr", "dicom")
FRAC = os.path.join(RAIZ, "fracatlas", "extraido", "FracAtlas")
FRAC_PIERNA = os.path.join(RAIZ, "fracatlas", "hojas", "pierna_metal.csv")
PESOS_DIR = r"C:\tesis_datos\pesos"

SEED, N_FOLDS, C_SONDA, N_BOOT = 42, 5, 1.0, 1000
LADO_BASE = 1024            # lado mayor, igual que el corpus (A6/A7)
R_AUDITORIA = 0.97          # correlacion en 64 px para candidato a duplicado (A2 del OE2)
UMBRAL_COPIA = 0.977        # confirmacion en 128 px (umbral de copia de la A5)
MARGEN_A6 = 0.02            # regla de la A6
HILOS = 4
MUESTRA = None              # p. ej. 40 para una prueba rapida por fuente

sys.path.insert(0, os.path.join(REPO, "src"))
import entrenamiento as ent
ent.PESOS_DIR = PESOS_DIR
for c in ("armonizadas", "figuras", "cache"):
    os.makedirs(os.path.join(SALIDA, c), exist_ok=True)
warnings.filterwarnings("ignore", category=UserWarning)
print("Dispositivo:", ent.DEVICE)""")

md(r"""## Tabla de imágenes

Cada fila es una radiografía con sus etiquetas para el pipeline: `anomalia` (capa 1), `region_capa2` (rodilla, cadera,
mandíbula u otra) y `grupo` (paciente en MRKR; en FracAtlas no hay paciente y el grupo sale de los duplicados de A2).""")
code(r"""m = pd.read_csv(MRKR_REV)
m = m[m.etiqueta_capa1 != "fuera"]
MRKR = pd.DataFrame({
    "clave": "mrkr|" + m.SOPInstanceUID_anon, "dataset": "mrkr_rodilla", "fuente": "MRKR",
    "path": [os.path.join(MRKR_DCM, s + ".dcm") for s in m.SOPInstanceUID_anon],
    "region_capa2": "rodilla", "anomalia": (m.etiqueta_capa1 == "anomalia").astype(int).values,
    "tipo_anomalia": m.revision.replace({"valida": ""}).values, "grupo": "mrkr|" + m.empi_anon.astype(str),
    "tipo_placa": m.tipo_placa.values})

f = pd.read_csv(os.path.join(FRAC, "dataset.csv"))
rutas_frac = {n: os.path.join(r, n) for r, _, fs in os.walk(os.path.join(FRAC, "images")) for n in fs}
base = f[(f.hip == 0) & (f.mixed == 0)]
filas = []
for col, ds in (("hand", "fracatlas_mano"), ("shoulder", "fracatlas_hombro")):
    s = base[base[col] == 1]
    filas.append(pd.DataFrame({"image_id": s.image_id, "dataset": ds, "region_capa2": "otra",
                               "anomalia": s.hardware.values, "tipo_anomalia": np.where(s.hardware == 1, "osteosintesis", "")}))
p = pd.read_csv(FRAC_PIERNA)
p = p[p.revision != "excluida"]
filas.append(pd.DataFrame({"image_id": p.image_id, "dataset": "fracatlas_pierna",
                           "region_capa2": np.where(p.revision == "rodilla_osteosintesis", "rodilla", "otra"),
                           "anomalia": 1, "tipo_anomalia": "osteosintesis"}))
FR = pd.concat(filas, ignore_index=True)
FR = FR.assign(clave="fracatlas|" + FR.image_id, fuente="FracAtlas", path=FR.image_id.map(rutas_frac),
               grupo="fracatlas|" + FR.image_id, tipo_placa="").drop(columns="image_id")
N = pd.concat([MRKR, FR], ignore_index=True)
if MUESTRA:
    N = pd.concat([g.sample(min(len(g), MUESTRA), random_state=SEED) for _, g in N.groupby(["dataset", "anomalia"])], ignore_index=True)
assert N.path.notna().all() and N.clave.is_unique

# Referencia: corpus v3 revisado
r = pd.read_csv(REV_V3)
# las 358 marcadas en la revision v3 no se copiaron al corpus v3 local; estan en el v2 con la misma ruta
en_v3 = lambda x: os.path.join(CORPUS_V3, x) if os.path.exists(os.path.join(CORPUS_V3, x)) else os.path.join(CORPUS_V2, x)
REF = pd.DataFrame({"clave": "v3|" + r.id, "dataset": r.dataset, "fuente": r.dataset,
                    "path": [en_v3(x) for x in r.ruta_armonizada],
                    "region_capa2": np.where(r.clasif_claude == "region", "otra", r.region),
                    "region_origen": r.region,
                    "anomalia": r.clasif_claude.isin(["metal", "pediatrico", "dudoso"]).astype(int),
                    "tipo_anomalia": r.clasif_claude.where(r.clasif_claude.isin(["metal", "pediatrico", "dudoso"]), ""),
                    "grupo": "v3|" + r.id})
assert all(os.path.exists(p) for p in REF.path), "faltan imagenes del corpus v3"
print("Nuevas:"); print(pd.crosstab([N.dataset, N.region_capa2], N.anomalia, margins=True))
print("\nReferencia corpus v3:"); print(pd.crosstab([REF.dataset, REF.region_capa2], REF.anomalia, margins=True))""")

md(r"""## A1. Ficha de cada fuente""")
code(r"""FICHA = pd.DataFrame([
    {"fuente": "MRKR (Emory Musculoskeletal Radiograph Knee)", "acceso": "Controlado (registro y aprobación, acuerdo de uso)",
     "licencia": "Acuerdo de uso de datos de Emory", "formato": "DICOM", "poblacion": "Adultos ≥19 años (EE. UU.)",
     "etiqueta_origen": "Artroplastia inferida por un modelo de aprendizaje profundo (metadatos)",
     "etiqueta_usada": "Revisión visual de cada placa: artroplastia, osteosíntesis, metal menor, válida",
     "seleccion": "Vista frontal, no invertida, una placa por paciente, semilla 42"},
    {"fuente": "FracAtlas (regiones nuevas)", "acceso": "Abierto (figshare 22363012 v7)", "licencia": "CC BY 4.0",
     "formato": "JPG 8 bits", "poblacion": "Hospitales de Bangladés, todas las edades",
     "etiqueta_origen": "Región (hand/leg/shoulder), hardware y fractura del archivo dataset.csv",
     "etiqueta_usada": "Mano y hombro: «otra región»; pierna con metal revisada a mano (rodilla u otra región)",
     "seleccion": "Sin cadera ni placas mixtas; la cadera de FracAtlas ya está en el corpus"}])
CONTEO = N.groupby(["dataset", "region_capa2", "anomalia"]).size().rename("n").reset_index()
FICHA.to_csv(os.path.join(SALIDA, "a1_fichas.csv"), index=False)
CONTEO.to_csv(os.path.join(SALIDA, "a1_conteo.csv"), index=False)
display(FICHA.T); display(CONTEO)""")

md(r"""## A2. Auditoría técnica y duplicados internos

Una sola lectura de cada imagen: metadatos técnicos, miniaturas para buscar duplicados (64 px, correlación ≥ 0,97 en
cualquiera de las 8 orientaciones, confirmada en 128 px con el umbral de copia de la A5) y la imagen armonizada de la A6
(lado mayor 1 024, mín-máx a 8 bits). En MRKR se guarda también la variante con percentiles 0,5–99,5 para la A6.""")
code(r"""from PIL import ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True       # FracAtlas trae JPG sin el marcador final; se registran en `truncada`


def leer(path):
    meta = {}
    if path.lower().endswith(".dcm"):
        import pydicom
        d = pydicom.dcmread(path)
        a = d.pixel_array.astype(np.float32) * float(getattr(d, "RescaleSlope", 1) or 1) + float(getattr(d, "RescaleIntercept", 0) or 0)
        foto = str(getattr(d, "PhotometricInterpretation", "")).strip()
        if foto == "MONOCHROME1":
            a = a.max() - a
        meta = {"formato": "DICOM", "bits": int(getattr(d, "BitsStored", 0) or 0), "fotometria": foto,
                "fabricante": str(getattr(d, "Manufacturer", "")), "transferencia": str(d.file_meta.TransferSyntaxUID.name),
                "truncada": False}
    else:
        with open(path, "rb") as fo:
            fo.seek(-2, 2)
            truncada = path.lower().endswith((".jpg", ".jpeg")) and fo.read() != b"\xff\xd9"
        im = Image.open(path)
        meta = {"formato": im.format, "bits": 8, "fotometria": im.mode, "fabricante": "", "transferencia": "",
                "truncada": bool(truncada)}
        a = np.asarray(im.convert("L"), dtype=np.float32)
    meta.update({"alto": a.shape[0], "ancho": a.shape[1], "md5_pixeles": hashlib.md5(a.tobytes()).hexdigest()})
    return a, meta


def reducir(a, lado):
    h, w = a.shape
    f = lado / max(h, w)
    if f >= 1:
        return a
    return np.asarray(Image.fromarray(a, mode="F").resize((max(1, round(w * f)), max(1, round(h * f))), Image.BILINEAR), np.float32)


def a_u8(a, lo, hi):
    return (np.clip((a - lo) / max(hi - lo, 1e-8), 0, 1) * 255).astype(np.uint8)


def mini(u8, lado):
    v = np.asarray(Image.fromarray(u8).resize((lado, lado), Image.BILINEAR), np.float32)
    return (v - v.mean()) / (v.std() + 1e-6)


def ruta_arm(fila, variante="I0"):
    nombre = hashlib.md5(fila.clave.encode()).hexdigest()[:16] + ("" if variante == "I0" else "_" + variante) + ".png"
    return os.path.join(SALIDA, "armonizadas", fila.region_capa2, fila.dataset, nombre)


def procesar(fila):
    a, meta = leer(fila.path)
    a = reducir(a, LADO_BASE)
    u8 = a_u8(a, a.min(), a.max())                                   # G0 + I0
    os.makedirs(os.path.dirname(ruta_arm(fila)), exist_ok=True)
    Image.fromarray(u8).save(ruta_arm(fila), optimize=True)
    if fila.dataset == "mrkr_rodilla":
        lo, hi = np.percentile(a, [0.5, 99.5])
        Image.fromarray(a_u8(a, lo, hi)).save(ruta_arm(fila, "I0p"), optimize=True)
    meta.update({"clave": fila.clave, "media_u8": float(u8.mean()), "desvio_u8": float(u8.std()),
                 "frac_negro": float((u8 < 5).mean()), "frac_blanco": float((u8 > 250).mean())})
    return meta, mini(u8, 64), mini(u8, 128)


cache = os.path.join(SALIDA, "cache", "a2_lectura.npz")
if os.path.exists(cache) and not MUESTRA:
    z = np.load(cache, allow_pickle=True)
    AUD, M64, M128 = pd.DataFrame(list(z["meta"])), z["m64"], z["m128"]
else:
    with ThreadPoolExecutor(HILOS) as ex:
        res = list(tqdm(ex.map(procesar, N.itertuples()), total=len(N), desc="Lectura"))
    AUD = pd.DataFrame([r[0] for r in res])
    M64, M128 = np.stack([r[1] for r in res]), np.stack([r[2] for r in res])
    if not MUESTRA:
        np.savez(cache, meta=np.array(AUD.to_dict("records")), m64=M64, m128=M128)
AUD = N[["clave", "dataset", "region_capa2", "anomalia"]].merge(AUD, on="clave")
resumen = AUD.groupby("dataset").agg(n=("clave", "size"), alto_med=("alto", "median"), ancho_med=("ancho", "median"),
                                     bits=("bits", lambda x: "/".join(map(str, sorted(set(x))))),
                                     fotometria=("fotometria", lambda x: "/".join(sorted(set(x)))),
                                     media_u8=("media_u8", "mean"), frac_negro=("frac_negro", "mean"),
                                     truncadas=("truncada", "sum"))
display(resumen.round(3))
display(AUD[AUD.dataset == "mrkr_rodilla"].fabricante.value_counts().head(8))""")
code(r"""def diedros(M):
    return [np.rot90(M, k, axes=(1, 2)) for k in range(4)] + [np.rot90(M[:, :, ::-1], k, axes=(1, 2)) for k in range(4)]


def r128_max(a, b):
    return max(float((a * d).mean()) for d in [np.rot90(b, k) for k in range(4)] + [np.rot90(b[:, ::-1], k) for k in range(4)])


def pares_duplicados(idx_a, idx_b=None):
    # correlacion maxima entre las 8 orientaciones de b; confirma en 128 px
    A = M64[idx_a].reshape(len(idx_a), -1) / M64[0].size
    misma = idx_b is None
    idx_b = idx_a if misma else idx_b
    mejor = np.full((len(idx_a), len(idx_b)), -1.0, np.float32)
    for D in diedros(M64[idx_b]):
        mejor = np.maximum(mejor, A @ D.reshape(len(idx_b), -1).T)
    if misma:
        mejor[np.tril_indices(len(idx_a))] = -1
    pares = []
    for i, j in zip(*np.where(mejor >= R_AUDITORIA)):
        a, b = idx_a[i], idx_b[j]
        pares.append((a, b, float(mejor[i, j]), r128_max(M128[a], M128[b])))
    return pd.DataFrame(pares, columns=["i", "j", "r64", "r128"])


INTERNOS = pd.concat([pares_duplicados(np.where(N.dataset.values == ds)[0]) for ds in N.dataset.unique()],
                     ignore_index=True).astype({"i": int, "j": int})
INTERNOS["clave_i"], INTERNOS["clave_j"] = N.clave.values[INTERNOS.i], N.clave.values[INTERNOS.j]
EXACTOS = AUD[AUD.duplicated("md5_pixeles", keep=False)]
print("Duplicados exactos (mismos pixeles):", len(EXACTOS))
print("Candidatos r64 >= %.2f: %d | confirmados r128 >= %.3f: %d" % (R_AUDITORIA, len(INTERNOS), UMBRAL_COPIA, (INTERNOS.r128 >= UMBRAL_COPIA).sum()))
if len(INTERNOS):
    INTERNOS["dataset"] = N.dataset.values[INTERNOS.i]
    display(INTERNOS.groupby("dataset").agg(candidatos=("i", "size"), confirmados=("r128", lambda x: (x >= UMBRAL_COPIA).sum())))
AUD.to_csv(os.path.join(SALIDA, "a2_auditoria.csv"), index=False)
INTERNOS.to_csv(os.path.join(SALIDA, "a2_duplicados_internos.csv"), index=False)""")
code(r"""fig, axs = plt.subplots(1, 3, figsize=(15, 3.8))
for ds, g in AUD.groupby("dataset"):
    axs[0].scatter(g.ancho, g.alto, s=6, alpha=0.5, label=ds)
    axs[1].hist(g.media_u8, bins=40, alpha=0.5, density=True, label=ds)
    axs[2].hist(g.frac_negro, bins=40, alpha=0.5, density=True, label=ds)
axs[0].set(xlabel="ancho original (px)", ylabel="alto original (px)", title="Tamaño original")
axs[1].set(xlabel="media de intensidad (8 bits, I0)", title="Brillo tras mín-máx")
axs[2].set(xlabel="fracción de píxeles casi negros", title="Fondo / relleno")
axs[0].legend(fontsize=8, markerscale=3)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "figuras", "a2_tecnica.png"), dpi=150); plt.show()""")

md(r"""## A3. Exploratorio: señal frente a huella de fuente

*Embeddings* de la penúltima capa de DenseNet121-XRay (NIH) y ResNet34-OAI, los mismos modelos de las actividades 3 y 6.
Sondas: regresión logística con validación cruzada agrupada (5 pliegues), exactitud balanceada e IC95 por *bootstrap*
de grupos.

| Sonda | Pregunta |
|---|---|
| C1-señal | ¿Se distingue la anomalía **dentro de MRKR** (misma fuente)? Es la señal real. |
| C1-huella | ¿Se distingue MRKR de las rodillas válidas del corpus (Zenodo y Mendeley)? Es el atajo posible. |
| C1-anomalías | ¿Se distinguen las anomalías de MRKR de las de FracAtlas (las dos con metal)? |
| C1-conjunto | Anomalía frente a válida con todas las rodillas juntas. |
| C2-región | Rodilla, cadera, mandíbula u otra, con todas las radiografías válidas. |
| C2-FracAtlas | Cadera frente a otra región **dentro de FracAtlas** (misma fuente): señal de región sin atajo. |
| C2-otra | Dentro de «otra región»: FracAtlas frente a las placas «sin región» del corpus. |""")
code(r"""import torch, torch.nn.functional as F, torchxrayvision as xrv
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import balanced_accuracy_score

TODAS = pd.concat([N.assign(origen="nueva"), REF.assign(origen="corpus_v3")], ignore_index=True)
TODAS["ruta_emb"] = [ruta_arm(f) if f.origen == "nueva" else f.path for f in TODAS.itertuples()]
EXTRA = N[N.dataset == "mrkr_rodilla"].assign(origen="nueva_I0p")
EXTRA["ruta_emb"] = [ruta_arm(f, "I0p") for f in EXTRA.itertuples()]

_xrv = xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(ent.DEVICE)
_oai = ent.cargar_resnet34_oai()[0].eval().to(ent.DEVICE)


@torch.no_grad()
def embeber(rutas, lote=32):
    out = {"xrv": [], "oai": []}
    for k in tqdm(range(0, len(rutas), lote), desc="Embeddings"):
        u8 = [np.asarray(Image.open(p).convert("L")) for p in rutas[k:k + lote]]
        x = torch.from_numpy(np.stack([ent.cuadrado(u, 224) for u in u8])).float().to(ent.DEVICE)[:, None]
        x = x / 255.0 * 2048 - 1024
        out["xrv"].append(torch.flatten(F.adaptive_avg_pool2d(F.relu(_xrv.features(x)), 1), 1).cpu().numpy())
        x = torch.from_numpy(np.stack([ent.cuadrado(u, 512) for u in u8])).to(ent.DEVICE)
        out["oai"].append(_oai(ent.entrada(x, "resnet34_oai")).cpu().numpy())
    return {k: np.concatenate(v) for k, v in out.items()}


cache = os.path.join(SALIDA, "cache", "a3_embeddings.npz")
if os.path.exists(cache) and not MUESTRA:
    z = np.load(cache, allow_pickle=True)
    assert list(z["claves"]) == list(TODAS.clave) + ["I0p|" + c for c in EXTRA.clave]
    EMB = {"xrv": z["xrv"], "oai": z["oai"]}
else:
    EMB = embeber(list(TODAS.ruta_emb) + list(EXTRA.ruta_emb))
    if not MUESTRA:
        np.savez(cache, claves=np.array(list(TODAS.clave) + ["I0p|" + c for c in EXTRA.clave]), **EMB)
n0 = len(TODAS)
EMB_I0P = {k: v[n0:] for k, v in EMB.items()}
EMB = {k: v[:n0] for k, v in EMB.items()}
print({k: v.shape for k, v in EMB.items()})""")
code(r"""def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    orden = np.argsort(inv, kind="stable")
    miembros = np.split(orden, np.cumsum(np.bincount(inv))[:-1])
    rng, vals = np.random.default_rng(seed), []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in rng.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def sonda(X, y, grupos):
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    if len(np.unique(y)) < 2 or min(len(set(grupos[y == c])) for c in np.unique(y)) < N_FOLDS:
        return None
    pred = np.empty(len(y), dtype=object)
    for tr, te in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X, y, grupos):
        mdl = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        pred[te] = mdl.fit(X[tr], y[tr]).predict(X[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "clases": len(np.unique(y)), "azar": 1 / len(np.unique(y)),
            "exactitud_bal": float(balanced_accuracy_score(y, pred)), "ic_inf": lo, "ic_sup": hi}


T = TODAS
rod_val_corpus = (T.origen == "corpus_v3") & (T.region_capa2 == "rodilla") & (T.anomalia == 0)
SONDAS = {
    "C1-señal (anomalía dentro de MRKR)": (T.dataset == "mrkr_rodilla", "anomalia"),
    "C1-huella (MRKR válidas vs corpus rodilla válidas)": (((T.dataset == "mrkr_rodilla") & (T.anomalia == 0)) | rod_val_corpus, "fuente"),
    "C1-anomalías (MRKR vs FracAtlas, rodilla)": ((T.region_capa2 == "rodilla") & (T.anomalia == 1) & (T.origen == "nueva"), "fuente"),
    "C1-conjunto (anomalía, todas las rodillas)": (T.region_capa2 == "rodilla", "anomalia"),
    "C2-región (4 clases, válidas)": (T.anomalia == 0, "region_capa2"),
    "C2-FracAtlas (cadera vs otra, misma fuente)": (T.dataset.str.startswith("fracatlas") & (T.anomalia == 0) & T.region_capa2.isin(["cadera", "otra"]), "region_capa2"),
    "C2-otra (FracAtlas vs «sin región» del corpus)": ((T.region_capa2 == "otra") & (T.anomalia == 0), "origen"),
}
filas = []
for nombre, (mask, col) in SONDAS.items():
    mask = mask.values
    for mod, X in EMB.items():
        r = sonda(X[mask], T[col].values[mask], T.grupo.values[mask])
        if r:
            filas.append({"sonda": nombre, "modelo": mod, **r})
SON = pd.DataFrame(filas)
SON.to_csv(os.path.join(SALIDA, "a3_sondas.csv"), index=False)
display(SON.round(3))""")
code(r"""from sklearn.manifold import TSNE
from sklearn.decomposition import PCA

Z = TSNE(2, perplexity=30, random_state=0, init="pca").fit_transform(PCA(50, random_state=0).fit_transform(StandardScaler().fit_transform(EMB["xrv"])))
fig, axs = plt.subplots(1, 2, figsize=(15, 6.5))
for ds, g in T.groupby("dataset"):
    ix = g.index.values
    axs[0].scatter(Z[ix, 0], Z[ix, 1], s=5, alpha=0.6, label=ds)
for (reg, an), g in T.groupby(["region_capa2", "anomalia"]):
    ix = g.index.values
    axs[1].scatter(Z[ix, 0], Z[ix, 1], s=5 if an == 0 else 14, marker="o" if an == 0 else "x", alpha=0.6,
                   label="%s%s" % (reg, " · anomalía" if an else ""))
axs[0].set_title("t-SNE DenseNet121-XRay: color = fuente", loc="left")
axs[1].set_title("color = región (capa 2); x = anomalía (capa 1)", loc="left")
for ax in axs:
    ax.set_xticks([]); ax.set_yticks([]); ax.legend(fontsize=8, markerscale=2.5, loc="best")
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "figuras", "a3_tsne.png"), dpi=150); plt.show()""")

md(r"""## A4. Síntesis: duplicados con el corpus y huella por región

Un par entre una fuente nueva y el corpus (o entre fuentes nuevas) es **candidato** si su similitud coseno en los
*embeddings* de DenseNet121-XRay supera el percentil 99,9 de los pares al azar entre esas dos fuentes, y se **confirma**
con la correlación de píxeles en 128 px (≥ 0,977, en cualquiera de las 8 orientaciones). La huella por región es la
sonda de fuente entre todas las fuentes de esa región.""")
code(r"""Xn = EMB["xrv"] / np.linalg.norm(EMB["xrv"], axis=1, keepdims=True)


RUTA_DE = dict(zip(T.clave, T.ruta_emb))


@__import__("functools").lru_cache(maxsize=None)
def mini_clave(c):
    return mini(np.asarray(Image.open(RUTA_DE[c]).convert("L")), 128)


rng = np.random.default_rng(SEED)
CRUCES = [("mrkr_rodilla", ["zenodo_rodilla", "mendeley_rodilla"]),
          ("fracatlas_pierna", ["fracatlas_cadera", "mrkr_rodilla", "zenodo_rodilla", "mendeley_rodilla"]),
          ("fracatlas_mano", ["fracatlas_cadera", "fracatlas_hombro", "fracatlas_pierna"]),
          ("fracatlas_hombro", ["fracatlas_cadera", "fracatlas_pierna"])]
filas = []
for a, bs in CRUCES:
    ia = T.index[(T.dataset == a) & (T.origen == "nueva")].values
    for b in bs:
        ib = T.index[T.dataset == b].values
        if not len(ia) or not len(ib):
            continue
        S = Xn[ia] @ Xn[ib].T
        nulo = S[rng.integers(0, len(ia), 20000), rng.integers(0, len(ib), 20000)]
        u = float(np.quantile(nulo, 0.999))
        for i, j in zip(*np.where(S >= u)):
            filas.append({"fuente_nueva": a, "otra": b, "clave_i": T.clave[ia[i]], "clave_j": T.clave[ib[j]],
                          "coseno": float(S[i, j]), "umbral_coseno": u})
CAND = pd.DataFrame(filas)
if len(CAND):
    CAND["r128"] = [r128_max(mini_clave(ci), mini_clave(cj)) for ci, cj in tqdm(zip(CAND.clave_i, CAND.clave_j), total=len(CAND), desc="Confirmación")]
    CAND["copia"] = CAND.r128 >= UMBRAL_COPIA
    display(CAND.groupby(["fuente_nueva", "otra"]).agg(candidatos=("copia", "size"), copias=("copia", "sum"),
                                                       umbral=("umbral_coseno", "first")).round(3))
else:
    print("Sin candidatos")
CAND.to_csv(os.path.join(SALIDA, "a4_duplicados_entre_fuentes.csv"), index=False)

HUELLA = []
for reg in ["rodilla", "cadera", "otra"]:
    mask = ((T.region_capa2 == reg) & (T.anomalia == 0)).values
    for mod, X in EMB.items():
        r = sonda(X[mask], T.dataset.values[mask], T.grupo.values[mask])
        if r:
            HUELLA.append({"region": reg, "modelo": mod, "fuentes": ", ".join(sorted(T.dataset[mask].unique())), **r})
HUELLA = pd.DataFrame(HUELLA)
HUELLA.to_csv(os.path.join(SALIDA, "a4_huella_por_region.csv"), index=False)
display(HUELLA.round(3))""")

md(r"""## A5. Deduplicación

Mismas reglas de la Actividad 5: los duplicados confirmados forman un grupo; se conserva un representante; si el grupo
mezcla etiquetas (anomalía o región distintas) se excluye completo; si una imagen nueva es copia de una del corpus, se
excluye la nueva (el corpus ya la tiene). El `grupo_particion` es el que se usará para repartir sin fuga.""")
code(r"""padre = {c: c for c in T.clave}


def raiz(c):
    while padre[c] != c:
        padre[c] = padre[padre[c]]
        c = padre[c]
    return c


uniones = []
if len(INTERNOS):
    conf = INTERNOS[INTERNOS.r128 >= UMBRAL_COPIA]
    uniones += list(zip(conf.clave_i, conf.clave_j))
for col in ["md5_pixeles"]:
    for _, g in AUD.groupby(col):
        uniones += [(g.clave.iloc[0], c) for c in g.clave.iloc[1:]]
if len(CAND):
    uniones += list(zip(CAND.clave_i[CAND.copia], CAND.clave_j[CAND.copia]))
for a, b in uniones:
    padre[raiz(a)] = raiz(b)

MAN = N.copy()
MAN["grupo_global"] = [raiz(c) for c in MAN.clave]
en_corpus = {raiz(c) for c in REF.clave}
grp = T.assign(grupo_global=[raiz(c) for c in T.clave]).groupby("grupo_global")
conflicto = grp.apply(lambda g: g.anomalia.nunique() > 1 or g.region_capa2.nunique() > 1)
MAN["decision"], MAN["motivo"] = "conservar", "representante"
MAN.loc[MAN.grupo_global.isin(en_corpus), ["decision", "motivo"]] = ["excluir", "copia de una imagen del corpus"]
MAN.loc[MAN.grupo_global.map(conflicto).fillna(False).astype(bool) & (MAN.decision == "conservar"), ["decision", "motivo"]] = ["excluir", "conflicto de etiqueta"]
dup = MAN[MAN.decision == "conservar"].duplicated("grupo_global")
MAN.loc[dup[dup].index, ["decision", "motivo"]] = ["excluir", "copia (no representante)"]
# grupo de particion: paciente (MRKR) unido con el grupo de duplicados
MAN["grupo_particion"] = np.where(MAN.dataset == "mrkr_rodilla", MAN.grupo, MAN.grupo_global)
MAN["ruta_armonizada"] = [os.path.relpath(ruta_arm(f), os.path.join(SALIDA, "armonizadas")) for f in MAN.itertuples()]
MAN.to_csv(os.path.join(SALIDA, "a5_manifiesto_fuentes_nuevas.csv"), index=False)
print(pd.crosstab([MAN.dataset], [MAN.decision, MAN.motivo]))
print("\nConservadas por capa:"); print(pd.crosstab([MAN[MAN.decision == "conservar"].region_capa2], MAN[MAN.decision == "conservar"].anomalia, margins=True))""")

md(r"""## A6. Armonización: cadena ya elegida y conversión de DICOM

No se vuelve a elegir método: rodilla, cadera y «otra región» usan **G0+I0** (lado mayor 1 024 y mín-máx a 8 bits), como
el corpus. Lo nuevo es la conversión de DICOM de MRKR (12–16 bits): se compara mín-máx (I0, la del corpus) con
percentiles 0,5–99,5 (I0p). Regla de la A6: se cambia a I0p solo si baja la huella frente al corpus en más de 0,02 sin
bajar la señal en más de 0,02.""")
code(r"""from scipy.stats import wasserstein_distance

BINS = np.linspace(0, 256, 65)
CENT = (BINS[:-1] + BINS[1:]) / 2


def hist(p):
    u = np.asarray(Image.open(p).convert("L"))
    h = np.histogram(u[u >= 5] if (u >= 5).sum() > 10 else u, bins=BINS)[0].astype(np.float64)
    return h / h.sum()


ref_rod = T[rod_val_corpus]
H_ref = np.mean([hist(p) for p in tqdm(ref_rod.ruta_emb.sample(min(len(ref_rod), 600), random_state=SEED), desc="Hist corpus")], axis=0)
mr = T[T.dataset == "mrkr_rodilla"]
H = {"I0": np.mean([hist(p) for p in tqdm(mr.ruta_emb, desc="Hist I0")], axis=0),
     "I0p": np.mean([hist(p) for p in tqdm(EXTRA.ruta_emb, desc="Hist I0p")], axis=0)}

im = (T.dataset == "mrkr_rodilla").values
mh = (((T.dataset == "mrkr_rodilla") & (T.anomalia == 0)) | rod_val_corpus).values
filas = []
for var in ["I0", "I0p"]:
    for mod in EMB:
        Xs = EMB[mod][im] if var == "I0" else EMB_I0P[mod]
        Xh = EMB[mod][mh].copy()
        if var == "I0p":
            pos = {c: k for k, c in enumerate(EXTRA.clave)}
            sel = np.where(mh & im)[0]
            Xh[np.isin(np.where(mh)[0], sel)] = EMB_I0P[mod][[pos[c] for c in T.clave.values[sel]]]
        s = sonda(Xs, T.anomalia.values[im], T.grupo.values[im])
        h = sonda(Xh, T.fuente.values[mh], T.grupo.values[mh])
        filas.append({"variante": var, "modelo": mod, "señal_anomalia": s["exactitud_bal"], "señal_ic": "%.3f–%.3f" % (s["ic_inf"], s["ic_sup"]),
                      "huella_vs_corpus": h["exactitud_bal"], "huella_ic": "%.3f–%.3f" % (h["ic_inf"], h["ic_sup"]),
                      "distancia_intensidad": wasserstein_distance(CENT, CENT, H[var] + 1e-12, H_ref + 1e-12)})
A6 = pd.DataFrame(filas)
med = A6.groupby("variante")[["señal_anomalia", "huella_vs_corpus", "distancia_intensidad"]].mean()
cambia = (med.loc["I0", "huella_vs_corpus"] - med.loc["I0p", "huella_vs_corpus"] > MARGEN_A6) and \
         (med.loc["I0", "señal_anomalia"] - med.loc["I0p", "señal_anomalia"] <= MARGEN_A6)
ELEGIDA = "I0p" if cambia else "I0"
A6.to_csv(os.path.join(SALIDA, "a6_conversion_dicom.csv"), index=False)
display(A6.round(3)); display(med.round(3)); print("Conversión elegida para MRKR:", ELEGIDA)

fig, ax = plt.subplots(figsize=(7, 3.6))
ax.plot(CENT, H_ref, label="corpus rodilla válidas", color="#55544f")
ax.plot(CENT, H["I0"], label="MRKR mín-máx (I0)")
ax.plot(CENT, H["I0p"], label="MRKR percentiles 0,5–99,5 (I0p)")
ax.set(xlabel="intensidad (8 bits)", ylabel="proporción", title="Histograma medio (sin fondo)")
ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "figuras", "a6_histogramas.png"), dpi=150); plt.show()""")

md("## Resumen")
code(r"""R = {"fecha": pd.Timestamp.now().isoformat(timespec="minutes"), "muestra": MUESTRA,
     "imagenes_nuevas": int(len(N)), "conservadas": int((MAN.decision == "conservar").sum()),
     "excluidas": MAN[MAN.decision == "excluir"].motivo.value_counts().to_dict(),
     "duplicados_internos_confirmados": int((INTERNOS.r128 >= UMBRAL_COPIA).sum()) if len(INTERNOS) else 0,
     "copias_con_otras_fuentes": int(CAND.copia.sum()) if len(CAND) else 0,
     "conversion_dicom": ELEGIDA,
     "conservadas_por_capa": {"%s|anomalia=%s" % k: int(v) for k, v in
                              MAN[MAN.decision == "conservar"].groupby(["region_capa2", "anomalia"]).size().items()},
     "sondas": SON.round(3).to_dict("records"), "huella_region": HUELLA.round(3).to_dict("records")}
with open(os.path.join(SALIDA, "resumen_a1a6.json"), "w", encoding="utf-8") as fo:
    json.dump(R, fo, indent=1, ensure_ascii=False, default=str)
print(json.dumps({k: v for k, v in R.items() if k not in ("sondas", "huella_region")}, indent=1, ensure_ascii=False, default=str))""")

nb = {"cells": [{"cell_type": t, "metadata": {}, "source": s} if t == "markdown" else
                {"cell_type": t, "metadata": {}, "execution_count": None, "outputs": [], "source": s} for t, s in CELDAS],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", len(CELDAS), "celdas")
