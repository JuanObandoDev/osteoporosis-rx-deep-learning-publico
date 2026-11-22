"""Gruesa 64 px (plantillas de 224) -> mejor candidato -> confirmacion fina 160 px (plantilla 448, cache). Nulo igual."""
import sys
from functools import lru_cache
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
raw = [Image.open(p).convert("L") for p in m.path]
IM224 = [im.resize((224, 224), Image.BILINEAR) for im in raw]
IM448 = [im.resize((448, 448), Image.BILINEAR) for im in raw]
L = 64
A = np.stack([np.asarray(im.resize((L, L)), np.float32) for im in IM224]); A = (A - A.mean((1, 2), keepdims=True)) / (A.std((1, 2), keepdims=True) + 1e-6)
Smm = np.full((len(A), len(A)), -1, np.float32)
for k in range(4):
    for fl in (False, True):
        r = np.rot90(A, k, axes=(1, 2)); r = r[:, :, ::-1] if fl else r
        np.maximum(Smm, A.reshape(len(A), -1) @ r.reshape(len(r), -1).T / (L * L), out=Smm)
mismo = Smm >= 0.97
Fz = np.stack([z_(centro(im, C, L)) for im in IZ]); Fm = np.stack([z_(centro(im, C, L)) for im in IM224])
params = [(fl, k, a, zm) for zm in (1.0, 1.2, 1.45) for a in range(-45, 46, 3) for fl in (False, True) for k in range(4)]
bz = np.full(len(Fz), -1, np.float32); jz = np.zeros(len(Fz), int); pz = np.zeros(len(Fz), int)
bm = np.full(len(Fm), -1, np.float32); jm = np.zeros(len(Fm), int); pm = np.zeros(len(Fm), int)
for ip, p in enumerate(params):
    T = np.stack([tf(im, *p, L) for im in IM224])
    S = Fz @ T.T / T.shape[1]; r, j = S.max(1), S.argmax(1); u = r > bz; bz[u], jz[u], pz[u] = r[u], j[u], ip
    N = Fm @ T.T / T.shape[1]; N[mismo] = -1; r, j = N.max(1), N.argmax(1); u = r > bm; bm[u], jm[u], pm[u] = r[u], j[u], ip
print("gruesa lista", flush=True)
LF = 160
@lru_cache(maxsize=None)
def plantilla(j, ip, da, dz):
    fl, k, a, zm = params[ip]; return tf(IM448[j], fl, k, a + da, zm + dz, LF)
def fino(img, j, ip):
    x = z_(centro(img, C, LF))
    return max(float(x @ plantilla(int(j), int(ip), da, dz)) / len(x) for da in (-1.5, 0, 1.5) for dz in (-0.1, 0, 0.1))
z["r_grueso"] = bz
z["r_fino"] = [fino(IZ[i], jz[i], pz[i]) for i in range(len(IZ))]
z["mend_idx_rot"] = jz
nulo = np.array([fino(IM224[i], jm[i], pm[i]) for i in range(len(IM224))])
print("Nulo fino (Mendeley vs radiografias DISTINTAS de Mendeley) cuantiles 50/90/99/max:", np.round(np.quantile(nulo, [.5, .9, .99, 1]), 3))
g = z.groupby("grupo")["r_fino"].max()
for u in (0.95, 0.92, 0.90, 0.85, 0.80):
    print("umbral %.2f: grupos Zenodo ligados %d de %d | archivos %d de %d | nulo sobre umbral %d de %d"
          % (u, int((g >= u).sum()), len(g), int((z.r_fino >= u).sum()), len(z), int((nulo >= u).sum()), len(nulo)))
print("Cuantiles r_fino en Zenodo 10/25/50/75/90:", np.round(np.quantile(z.r_fino, [.1, .25, .5, .75, .9]), 3))
z.to_csv("zen_origen_fino.csv", index=False); np.save("nulo_fino.npy", nulo)
