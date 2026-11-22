"""Pregunta 4: que parte de Zenodo deriva de Mendeley y que parte no."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
zen = pd.read_csv("zen_names2.csv")
zen = zen[zen.clase.isin(["Normal", "Osteopenia", "Osteoporosis"])].reset_index(drop=True)
men = pd.read_csv("zen_vs_mend.csv")
def firma(p, lado=64):
    a = np.asarray(Image.open(p).convert("L").resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    return ((a - a.mean()) / (a.std() + 1e-6))
def dihedral(v):
    out = []
    for k in range(4):
        r = np.rot90(v, k, axes=(1, 2)); out += [r, r[:, :, ::-1]]
    return out
Fz = np.stack([firma(p) for p in zen.path]); Fm = np.stack([firma(p) for p in men.path])
n = Fz.shape[1] * Fz.shape[2]
# Zenodo vs Mendeley
S = np.full((len(Fz), len(Fm)), -1, np.float32)
for v in dihedral(Fm):
    np.maximum(S, Fz.reshape(len(Fz), -1) @ v.reshape(len(v), -1).T / n, out=S)
zen["r_mend"] = S.max(1); zen["mend_idx"] = S.argmax(1)
# grupos dentro de Zenodo (64 px, por representante, sin encadenar)
Z = Fz.reshape(len(Fz), -1)
T = np.full((len(Fz), len(Fz)), -1, np.float32)
for v in dihedral(Fz):
    np.maximum(T, Z @ v.reshape(len(v), -1).T / n, out=T)
grupo = -np.ones(len(Fz), int); g = 0
for i in range(len(Fz)):
    if grupo[i] >= 0: continue
    m = (T[i] >= 0.97) & (grupo < 0); grupo[m] = g; grupo[i] = g; g += 1
zen["grupo"] = grupo
der = zen.r_mend >= 0.97
gd = zen.groupby("grupo")["r_mend"].max() >= 0.97
print("Zenodo archivos:", len(zen), "| radiografias distintas (64 px):", zen.grupo.nunique())
print("Archivos que son copia de una imagen de Mendeley (r>=0.97):", int(der.sum()))
print("Grupos (radiografias) de Zenodo ligados a Mendeley:", int(gd.sum()), "| no ligados:", int((~gd).sum()))
for u in (0.90, 0.80):
    print("  grupos no ligados con mejor r frente a Mendeley >= %.2f: %d" % (u, int(((zen.groupby('grupo')['r_mend'].max() >= u) & ~gd).sum())))
nl = zen[~zen.grupo.map(gd)]
print("Archivos no ligados por familia de nombre:", nl.familia.value_counts().to_dict())
print("Archivos no ligados por clase:", nl.clase.value_counts().to_dict())
print("Grupos no ligados por clase:", nl.groupby('grupo').clase.first().value_counts().to_dict())
print("Archivos ligados por familia:", zen[der].familia.value_counts().to_dict())
zen.to_csv("zen_origen.csv", index=False)
