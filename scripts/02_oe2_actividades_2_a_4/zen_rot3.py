"""Busqueda gruesa (64 px, top-3 candidatos con parametros) + confirmacion fina a 192 px. Mismo proceso para el nulo."""
import sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
z = pd.read_csv("zen_origen.csv"); m = pd.read_csv("zen_vs_mend.csv")
C = 0.6
def centro(im, c, L):
    w, h = im.size; s = min(w, h) * c
    return im.crop(((w - s) / 2, (h - s) / 2, (w + s) / 2, (h + s) / 2)).resize((L, L), Image.BILINEAR)
def z_(a):
    a = np.asarray(a, np.float32).ravel(); return (a - a.mean()) / (a.std() + 1e-6)
def tf(im, fl, k, ang, zoom, L):
    im2 = im.transpose(Image.FLIP_LEFT_RIGHT) if fl else im
    return z_(centro(im2.rotate(90 * k).rotate(ang, resample=Image.BILINEAR), C / zoom, L))
IZ = [Image.open(p).convert("L") for p in z.path]
IM = [Image.open(p).convert("L").resize((448, 448), Image.BILINEAR) for p in m.path]
Q = {"z": IZ, "m": IM}
# grupos de Mendeley (mismas radiografias) para excluirlas del nulo
L = 64
A = np.stack([np.asarray(im.resize((L, L)), np.float32) for im in IM]); A = (A - A.mean((1, 2), keepdims=True)) / (A.std((1, 2), keepdims=True) + 1e-6)
Smm = np.full((len(A), len(A)), -1, np.float32)
for k in range(4):
    for fl in (False, True):
        r = np.rot90(A, k, axes=(1, 2)); r = r[:, :, ::-1] if fl else r
        np.maximum(Smm, A.reshape(len(A), -1) @ r.reshape(len(r), -1).T / (L * L), out=Smm)
mismo = Smm >= 0.97
Fq = {"z": np.stack([z_(centro(im, C, L)) for im in IZ]), "m": np.stack([z_(centro(im, C, L)) for im in IM])}
TOP = 3
cand = {q: [] for q in Q}   # lista de (r, j, params) por consulta
params = [(fl, k, a, zm) for zm in (1.0, 1.2, 1.45) for a in range(-45, 46, 3) for fl in (False, True) for k in range(4)]
best = {q: [[] for _ in Q[q]] for q in Q}
for p in params:
    T = np.stack([tf(im, *p, L) for im in IM])
    for q in Q:
        S = Fq[q] @ T.T / T.shape[1]
        if q == "m": S[mismo] = -1
        j = S.argmax(1); r = S.max(1)
        for i in range(len(r)):
            best[q][i].append((r[i], j[i], p))
for q in Q:
    for i in range(len(best[q])):
        b = sorted(best[q][i], key=lambda t: -t[0])
        vis, keep = set(), []
        for t in b:
            if t[1] not in vis: vis.add(t[1]); keep.append(t)
            if len(keep) == TOP: break
        best[q][i] = keep
# confirmacion fina a 192 px alrededor de los parametros del candidato
LF = 192
def fino(q, i):
    x = z_(centro(Q[q][i], C, LF)); mejor = -1
    for r0, j, (fl, k, a, zm) in best[q][i]:
        for da in (-1.5, -0.75, 0, 0.75, 1.5):
            for dz in (-0.08, 0, 0.08):
                mejor = max(mejor, float(x @ tf(IM[j], fl, k, a + da, zm + dz, LF)) / len(x))
    return mejor
z["r_fino"] = [fino("z", i) for i in range(len(IZ))]
nulo = np.array([fino("m", i) for i in range(len(IM))])
print("Nulo fino 192 px (Mendeley vs otras radiografias distintas): cuantiles 50/90/99/max",
      np.round(np.quantile(nulo, [.5, .9, .99, 1]), 3))
g = z.groupby("grupo")["r_fino"].max()
for u in (0.95, 0.92, 0.90, 0.85):
    print("umbral %.2f: grupos Zenodo ligados %d de %d | archivos %d de %d | nulo sobre umbral %d de %d"
          % (u, int((g >= u).sum()), len(g), int((z.r_fino >= u).sum()), len(z), int((nulo >= u).sum()), len(nulo)))
print("Cuantiles r_fino en Zenodo:", np.round(np.quantile(z.r_fino, [.1, .25, .5, .75, .9]), 3))
z.to_csv("zen_origen_fino.csv", index=False); np.save("nulo_fino.npy", nulo)
