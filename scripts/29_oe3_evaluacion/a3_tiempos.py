# OE3, Actividad 3: tiempo por radiografia del pipeline completo (Pipeline.analizar, capas 0 a 3, con lectura y
# preprocesamiento), sobre 100 radiografias de la prueba interna elegidas al azar (semilla 2026). Uso: a3_tiempos.py [gpu|cpu]
import json, os, sys, time
import numpy as np, pandas as pd
modo = sys.argv[1]
if modo == "cpu":
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
import torch
from pipeline.pipeline import Pipeline
import entrenamiento as ent
print("dispositivo", ent.DEVICE)
LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
T = pd.read_csv(os.path.join(RAIZ, "resultados", "oe3", "a3_destinos_prueba.csv"))
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
T = T.merge(C.drop_duplicates("clave")[["clave", "ruta_capas12"]], on="clave").sample(100, random_state=2026)
if modo == "cpu":
    import entrenamiento as ent
    ent.DEVICE = torch.device("cpu")
    torch.set_num_threads(8)
P = Pipeline()
rutas = [os.path.join(LOCAL, r) for r in T["ruta_capas12"]]
for r in rutas[:3]:
    P.analizar(r)
ms = []
for r in rutas:
    t = time.perf_counter()
    P.analizar(r)
    if modo == "gpu":
        torch.cuda.synchronize()
    ms.append(1000 * (time.perf_counter() - t))
ms = np.array(ms)
f = os.path.join(RAIZ, "resultados", "oe3", "a3_tiempos.json")
o = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
o[modo] = {"equipo": torch.cuda.get_device_name(0) if modo == "gpu" else "CPU, 8 hilos", "n": len(ms),
           "mediana_ms": float(np.median(ms)), "p95_ms": float(np.percentile(ms, 95)), "media_ms": float(ms.mean())}
json.dump(o, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(modo, o[modo])
