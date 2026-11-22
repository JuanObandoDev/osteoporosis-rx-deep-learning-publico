"""Crea embeddings sustitutos (miniaturas de pixeles) con el nombre de cache del notebook 1,
para probar el notebook en modo CACHE_ONLY sin torch. NO son embeddings de la red."""
import sys, types
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv",
                 dtype={"clase": str, "split": str, "hash_exacto": str, "hash_canonico": str})
df = df.drop_duplicates(subset="hash_canonico", keep="first").reset_index(drop=True)
print("filas tras dedup:", len(df))
X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32), Image.BILINEAR), dtype=np.float32).ravel() / 255
              for p in df.path])
rng = np.random.default_rng(0)
for model, method, Z in [("DenseNet121-XRay", "identity", X),
                         ("DenseNet121-XRay", "clahe", X + rng.normal(0, 0.05, X.shape)),
                         ("ResNet34-OAI-Knee", "identity", X[:, ::2]),
                         ("ResNet34-OAI-Knee-nativo1024", "identity", X[:, 1::2])]:
    np.savez_compressed("cache_local/%s__%s__full__dedup.npz" % (model, method), X=np.abs(Z).astype(np.float32))
# un cache ajeno con prefijo de dataset: el notebook 1 debe ignorarlo
np.savez_compressed("cache_local/mendeley_rodilla__DenseNet121-XRay__identity__full__dedup.npz", X=np.zeros((5, 3)))
print("caches sustitutos listos")
