"""Indices y caches sustitutos con el formato de los de cadera, para probar los notebooks."""
import os, sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
os.makedirs("cache_cad", exist_ok=True)
base = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str, "hash_exacto": str})
rng = np.random.default_rng(0)

def caches(ds, idx, col_dedup="grupo_dup_confirmado"):
    d = idx.drop_duplicates(subset=col_dedup, keep="first").reset_index(drop=True)
    X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32).ravel() / 255 for p in d.path])
    for model, method, Z in [("DenseNet121-XRay", "identity", X), ("DenseNet121-XRay", "clahe", X + rng.normal(0, .05, X.shape)),
                             ("ResNet50-ImageNet", "identity", X[:, ::-1])]:
        np.savez_compressed("cache_cad/%s__%s__%s__full__dedup.npz" % (ds, model, method), X=np.abs(Z).astype(np.float32), paths=np.array(d.path))
    print(ds, "filas tras dedup:", len(d))

# FracAtlas sustituto
f = base.sample(400, random_state=1).reset_index(drop=True)
frac = rng.random(len(f)) < 0.25
f["clase"] = np.where(frac, "fracturada", "no_fracturada")
f["split"] = np.where(frac, rng.choice(["train", "valid", "test"], len(f)), "sin_particion")
f["hardware"] = (rng.random(len(f)) < 0.1).astype(int)
f["mixed"] = (rng.random(len(f)) < 0.45).astype(int)
f["vista"] = rng.choice(["frontal", "frontal", "frontal", "oblique", "frontal+lateral"], len(f))
f["alto"] = rng.choice([454, 373, 2880], len(f)); f["ancho"] = 373
f["archivo"] = ["IMG%07d.jpg" % k for k in range(len(f))]
f.to_csv("cache_cad/indice_auditado__fracatlas_cadera.csv", index=False)
caches("fracatlas_cadera", f)

# Mendeley cadera sustituto (sin etiqueta)
m = base.sample(140, random_state=2).reset_index(drop=True)
m["clase"], m["split"] = "sin_etiqueta", "unico"
m["alto"] = 512; m["ancho"] = rng.choice([327, 324, 328], len(m))
m["archivo"] = ["image_%03d.nii.gz" % k for k in range(len(m))]
m.to_csv("cache_cad/indice_auditado__mendeley_cadera.csv", index=False)
caches("mendeley_cadera", m)

# PelviXNet sustituto
p = base.sample(150, random_state=3).reset_index(drop=True)
p["clase"] = np.repeat(["fractura_cadera", "fractura_pelvis", "normal"], 50)
p["split"] = "unico"; p["alto"] = 2308; p["ancho"] = 2688
p["archivo"] = ["%s%03d.png" % (c, k) for k, c in enumerate(p.clase)]
p.to_csv("cache_cad/indice_auditado__pelvixnet_cadera.csv", index=False)
caches("pelvixnet_cadera", p)
