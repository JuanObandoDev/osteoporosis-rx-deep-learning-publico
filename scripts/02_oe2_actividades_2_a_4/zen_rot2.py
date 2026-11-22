"""Rotacion arbitraria + zoom, y modelo nulo (Mendeley contra otras radiografias de Mendeley)."""
import sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
z = pd.read_csv("zen_origen_rot.csv"); m = pd.read_csv("zen_vs_mend.csv")
L, C = 64, 0.6
def centro(im, c=C):
    w, h = im.size; s = min(w, h) * c
    return im.crop(((w - s) / 2, (h - s) / 2, (w + s) / 2, (h + s) / 2)).resize((L, L), Image.BILINEAR)
def z_(a):
    a = np.asarray(a, np.float32).ravel(); return (a - a.mean()) / (a.std() + 1e-6)
Fz = np.stack([z_(centro(Image.open(p).convert("L"))) for p in z.path])
Im = [Image.open(p).convert("L").resize((224, 224), Image.BILINEAR) for p in m.path]
Fm = np.stack([z_(centro(im)) for im in Im])            # Mendeley sin transformar (para el nulo)
# grupos de Mendeley por la firma completa con 8 rotaciones (como la auditoria)
def full(im): return np.asarray(im.resize((L, L), Image.BILINEAR), np.float32)
A = np.stack([full(im) for im in Im]); A = (A - A.mean((1, 2), keepdims=True)) / (A.std((1, 2), keepdims=True) + 1e-6)
Smm = np.full((len(A), len(A)), -1, np.float32)
for k in range(4):
    for fl in (False, True):
        r = np.rot90(A, k, axes=(1, 2)); r = r[:, :, ::-1] if fl else r
        np.maximum(Smm, A.reshape(len(A), -1) @ r.reshape(len(r), -1).T / (L * L), out=Smm)
mismo = Smm >= 0.97
best = np.full(len(z), -1, np.float32); best_m = np.zeros(len(z), int)
nulo = np.full(len(Im), -1, np.float32)
for zoom in (1.0, 1.2, 1.45):
    for ang in range(-45, 46, 3):
        for flip in (False, True):
            for k in range(4):
                T = []
                for im in Im:
                    im2 = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
                    T.append(z_(centro(im2.rotate(90 * k).rotate(ang, resample=Image.BILINEAR), C / zoom)))
                T = np.stack(T)
                S = Fz @ T.T / Fz.shape[1]
                r, j = S.max(1), S.argmax(1); u = r > best; best[u], best_m[u] = r[u], j[u]
                N = Fm @ T.T / Fm.shape[1]; N[mismo] = -1            # solo radiografias DISTINTAS de Mendeley
                np.maximum(nulo, N.max(1), out=nulo)
z["r_rz"], z["mend_rz"] = best, best_m
g = z.groupby("grupo")["r_rz"].max()
print("Nulo (Mendeley vs otras radiografias distintas de Mendeley, misma busqueda): cuantiles",
      np.round(np.quantile(nulo, [.5, .9, .99, 1]), 3))
for u in (0.97, 0.95, 0.93, 0.90):
    print("umbral %.2f: grupos de Zenodo ligados a Mendeley %d de %d | archivos %d de %d | nulo sobre umbral %d de %d"
          % (u, int((g >= u).sum()), len(g), int((z.r_rz >= u).sum()), len(z), int((nulo >= u).sum()), len(nulo)))
print("Imagenes de Mendeley usadas como origen (>=0.95):", z.loc[z.r_rz >= 0.95, "mend_rz"].nunique(), "de", len(m))
z.to_csv("zen_origen_rz.csv", index=False)
