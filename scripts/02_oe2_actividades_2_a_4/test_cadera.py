import json, sys, os, tempfile
import numpy as np, pandas as pd
from PIL import Image
from tqdm.auto import tqdm
sys.stdout.reconfigure(encoding="utf-8")
nb = json.load(open("C:/Users/Ryzen 7/Downloads/INVEST/auditoriaDatasetCadera1.ipynb", encoding="utf-8"))
S = ["".join(c["source"]) for c in nb["cells"]]
corr = [s for s in S if s.startswith("# ---------- Duplicados por correlacion de pixeles, entre TODOS")][0]
comp = [s for s in S if s.startswith("# ---------- Fila de este dataset en la tabla comparativa")][0]
idx = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv").sample(300, random_state=0).reset_index(drop=True)
df_index = idx[["path", "alto", "ancho", "hash_exacto", "hash_canonico"]].copy()
df_index["clase"] = np.where(idx.clase == "Normal", "no_fracturada", "fracturada")
df_index["split"] = idx.split
tmp = tempfile.mkdtemp()
COMP = os.path.join(tmp, "auditoria_comparativa.csv")
pd.DataFrame([{"dataset": "fracatlas_cadera", "formato": "imagen", "bits": "8", "n_imagenes": 1}]).to_csv(COMP, index=False)


def load_gray(p):
    return np.asarray(Image.open(p).convert("L"), dtype=np.float32)


def to_uint8(arr):
    lo, hi = float(arr.min()), float(arr.max())
    return ((arr - lo) / (hi - lo + 1e-8) * 255.0).astype(np.uint8)


g = dict(np=np, pd=pd, Image=Image, tqdm=tqdm, os=os, df_index=df_index, load_gray=load_gray, to_uint8=to_uint8,
         DATASET="fracatlas_cadera", DS={"nombre": "FracAtlas", "region": "cadera"}, COMPARATIVA_CSV=COMP)
exec(corr, g)
exec(comp, g)
print(pd.read_csv(COMP).T)
