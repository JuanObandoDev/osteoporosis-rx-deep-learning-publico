# OE3, Actividad 6 (GPU, RTX 3050): probabilidades de la prueba interna (1) con perturbaciones controladas y (2) con las
# tres semillas de cada arquitectura elegida. Solo guarda probabilidades; las metricas se calculan en a6_robustez.py.
# Perturbaciones del plan (sobre la imagen armonizada uint8): contraste +-20 % (alrededor de la media), brillo +-20 %
# (factor multiplicativo), ruido gaussiano sigma 5 y 10, rotacion +-5 grados (bilineal, relleno con negro).
import json, os, sys, tempfile
import numpy as np, pandas as pd
from PIL import Image
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline, CONFIG, REGIONES  # noqa: E402
from pipeline import capa0  # noqa: E402
import entrenamiento as ent  # noqa: E402

LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
SALIDA = os.path.join(RAIZ, "resultados", "oe3", "a6")
os.makedirs(SALIDA, exist_ok=True)
T = pd.read_csv(os.path.join(RAIZ, "resultados", "oe3", "predicciones_prueba.csv"))
T = T[T.particion == "prueba"].reset_index(drop=True)
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
T = T.merge(C.drop_duplicates("clave")[["clave", "ruta_capas12", "ruta_armonizada", "etiqueta_capa2", "hallazgo_capa3"]],
            on="clave", how="left")
leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
X12 = [leer(r) for r in T.ruta_capas12]
I3 = {r: np.where(T.hallazgo_capa3.notna() & (T.etiqueta_capa2 == r))[0] for r in ("rodilla", "cadera", "mandibula")}
X3 = {r: [leer(T.ruta_armonizada[i]) for i in I3[r]] for r in I3}
rng = np.random.default_rng(2026)


def perturbar(x, tipo, v):
    x = x.astype(np.float32)
    if tipo == "contraste":
        y = (x - x.mean()) * (1 + v) + x.mean()
    elif tipo == "brillo":
        y = x * (1 + v)
    elif tipo == "ruido":
        y = x + rng.normal(0, v, x.shape)
    elif tipo == "rotacion":
        return np.asarray(Image.fromarray(x.astype(np.uint8)).rotate(v, resample=Image.BILINEAR, fillcolor=0))
    else:
        y = x
    return np.clip(np.round(y), 0, 255).astype(np.uint8)


def correr(P, x12, x3):
    c0 = P.capa0
    m2 = P.config["capa2"]
    out = {"desviacion": np.array([float(x.std()) for x in x12]),
           "distancia": capa0.distancia(capa0.caracteristicas(m2["modelo"], m2["arq"], x12, ent), c0["referencia"]),
           "p1": P.probabilidades("capa1", x12)[:, 1], "p2": P.probabilidades("capa2", x12)}
    for r in I3:
        out["p3_" + r] = P.probabilidades(r, x3[r])[:, 1]
    return out


NIVELES = [("base", 0)] + [("contraste", -0.2), ("contraste", 0.2), ("brillo", -0.2), ("brillo", 0.2), ("ruido", 5),
                           ("ruido", 10), ("rotacion", -5), ("rotacion", 5)]
P = Pipeline()
for tipo, v in NIVELES:
    nombre = "%s_%s" % (tipo, v)
    x12 = [perturbar(x, tipo, v) for x in X12]
    x3 = {r: [perturbar(x, tipo, v) for x in X3[r]] for r in X3}
    np.savez_compressed(os.path.join(SALIDA, "perturbacion__%s.npz" % nombre), **correr(P, x12, x3))
    print("listo", nombre, flush=True)
del P

# Semillas: misma arquitectura de cada posicion con las semillas 42, 43 y 44 (sin perturbacion)
base = json.load(open(CONFIG, encoding="utf-8"))
for s in (42, 43, 44):
    cfg = [{**c, "semilla": s} for c in base]
    f = os.path.join(tempfile.gettempdir(), "config_semilla_%d.json" % s)
    json.dump(cfg, open(f, "w", encoding="utf-8"), ensure_ascii=False)
    P = Pipeline(config=f)
    np.savez_compressed(os.path.join(SALIDA, "semilla__%d.npz" % s), **correr(P, X12, X3))
    del P
    print("listo semilla", s, flush=True)
json.dump({"claves": T.clave.tolist(), "indices_capa3": {r: v.tolist() for r, v in I3.items()}},
          open(os.path.join(SALIDA, "indices.json"), "w", encoding="utf-8"))
