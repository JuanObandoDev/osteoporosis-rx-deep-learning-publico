"""Prueba las celdas nuevas con datos sinteticos: senal real en un modelo, atajo por brillo."""
import json, sys, os, tempfile
import matplotlib
matplotlib.use("Agg")
sys.stdout.reconfigure(encoding="utf-8")

nb = json.load(open(sys.argv[1], encoding="utf-8"))
src = ["".join(c["source"]) for c in nb["cells"]]
dedup = [s for s in src if "Conflictos de etiqueta (Actividad 2)" in s][0]
dedup = dedup[dedup.index("# ---------- Conflictos"):dedup.index("# ---------- Deduplicacion")]
k = [i for i, s in enumerate(src) if s.startswith("## PREGUNTA C")][0]
sondas, veredicto = src[k + 1], src[k + 2]
concl = [s for s in src if "6) SONDAS LINEALES" in s][0]
concl = concl[concl.index('print("\\n6) SONDAS'):]

import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from sklearn.preprocessing import StandardScaler
from tqdm.auto import tqdm

rng = np.random.default_rng(0)
CLASSES = ["Normal", "Osteopenia", "Osteoporosis"]
n = 450
clase = rng.choice(CLASSES, n)
df_index = pd.DataFrame({
    "clase": clase,
    "hash_canonico": [str(h) for h in rng.integers(0, 2000, n)],  # hay copias y algunos conflictos
    "split": rng.choice(["train", "val", "test"], n),
    "alto": rng.choice([1024, 2430], n), "ancho": 1994,
    "brillo_medio": rng.normal(60, 10, n) + 8 * (clase == "Normal"),   # atajo de adquisicion
    "contraste_std": rng.normal(66, 5, n), "p01": 0.0, "p99": 255.0, "aspecto": 1.0,
})
g = dict(np=np, pd=pd, plt=plt, sns=sns, StandardScaler=StandardScaler, tqdm=tqdm, os=os,
         SEED=42, CLASSES=CLASSES, CACHE_DIR=tempfile.mkdtemp(), df_index=df_index)
if len(sys.argv) > 2:
    g["DS"] = {"nombre": "prueba", "es_control": True}
    g["DATASET"] = "prueba"
exec(dedup, g)
df = g["df_index"].drop_duplicates(subset="hash_canonico").reset_index(drop=True)
g["df_index"] = df
y = df["clase"].values
g["Y_TRUE"] = y
codif = (np.asarray(y, dtype=str)[:, None] == np.array(CLASSES)).astype(float)
g["EMBEDDINGS"] = {
    ("ConSenal", "identity"): np.abs(rng.normal(size=(len(df), 64)) + np.pad(codif * 1.5, ((0, 0), (0, 61)))),
    ("ConSenal", "clahe"): np.abs(rng.normal(size=(len(df), 64))),
    ("SinSenal", "identity"): np.abs(rng.normal(size=(len(df), 64))),
}
exec(sondas, g)
exec(veredicto, g)
exec(concl, g)
print("\nPRUEBA OK")
