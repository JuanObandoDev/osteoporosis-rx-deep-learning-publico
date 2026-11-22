"""Correlacion de miniaturas entre TODOS los pares de Zenodo, comparada con la base del nombre."""
import sys, time
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv("zen_names2.csv").reset_index(drop=True)
LADO = 64


def firma(path):
    a = np.asarray(Image.open(path).convert("L").resize((LADO, LADO), Image.BILINEAR), dtype=np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


import os
if os.path.exists("zen_best_t.npy"):
    best, best_t = np.load("zen_best.npy"), np.load("zen_best_t.npy")
    n = len(best)
else:
    t = time.time()
    F = np.stack([firma(p) for p in df.path])
    print("firmas", F.shape, "%.0fs" % (time.time() - t))
    A = F.reshape(len(F), -1)
    n = len(A)
    best = np.full((n, n), -1.0, dtype=np.float32)
    best_t = np.zeros((n, n), dtype=np.int8)
    t = 0
    for k in range(4):
        for flip in (False, True):
            V = np.rot90(F, k, axes=(1, 2))
            if flip:
                V = V[:, :, ::-1]
            S = (A @ V.reshape(n, -1).T) / A.shape[1]
            upd = S > best
            best[upd] = S[upd]
            best_t[upd] = t
            t += 1
    np.fill_diagonal(best, -1)
    np.save("zen_best.npy", best)
    np.save("zen_best_t.npy", best_t)

base = pd.factorize(df.base)[0]
same = base[:, None] == base[None, :]
iu = np.triu_indices(n, 1)
s_same, s_diff = best[iu][same[iu]], best[iu][~same[iu]]
q = [0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
print("\nCorrelacion entre copias de la MISMA base (%d pares):" % len(s_same), np.round(np.quantile(s_same, q), 3))
print("Transformacion que maximiza (misma base):", pd.Series(best_t[iu][same[iu]]).value_counts().to_dict())
print("  (0=identidad, 1=espejo, 2..=rotaciones 90/180/270 con o sin espejo)")
mx_diff = np.where(same, -1, best).max(axis=1)
print("\nMaxima correlacion de cada imagen con una imagen de OTRA base:", np.round(np.quantile(mx_diff, q), 3))
for u in (0.90, 0.95, 0.97, 0.99):
    print("  imagenes con un 'gemelo' de otra base con r >= %.2f: %d" % (u, int((mx_diff >= u).sum())))
mx_same = np.where(same, best, -1).max(axis=1)
tiene = df.groupby("base").base.transform("size").values > 1
print("\nMaxima correlacion con otra copia de su MISMA base (solo bases con >1 archivo):",
      np.round(np.quantile(mx_same[tiene], q), 3))

# pares de bases distintas casi identicas: de que familia/clase vienen
ii, jj = np.where(np.triu((best >= 0.97) & ~same, 1))
pares = pd.DataFrame({"fa": df.familia.to_numpy(dtype=object)[ii], "fb": df.familia.to_numpy(dtype=object)[jj],
                      "ca": df.clase.to_numpy(dtype=object)[ii], "cb": df.clase.to_numpy(dtype=object)[jj],
                      "sa": df.split.to_numpy(dtype=object)[ii], "sb": df.split.to_numpy(dtype=object)[jj]})
print("\nPares de BASES DISTINTAS con r >= 0.97:", len(pares))
if len(pares):
    pares["familias"] = np.where(pares.fa == pares.fb, pares.fa, "entre familias")
    pares["misma_clase"] = pares.ca == pares.cb
    pares["misma_particion"] = pares.sa == pares.sb
    print(pares.groupby(["familias", "misma_clase", "misma_particion"]).size().to_string())
