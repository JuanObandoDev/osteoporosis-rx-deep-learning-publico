"""Busqueda de copias rotadas en angulos arbitrarios (cada 15 grados, con espejo), en un disco central."""
import sys, time
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.metrics import balanced_accuracy_score
sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv("zen_names2.csv").reset_index(drop=True)
best = np.load("zen_best.npy")
n, L = len(df), 48
yy, xx = np.mgrid[:L, :L]
disco = ((yy - (L - 1) / 2) ** 2 + (xx - (L - 1) / 2) ** 2) <= (0.45 * L) ** 2


def vec(img):
    a = np.asarray(img.resize((L, L), Image.BILINEAR), dtype=np.float32)[disco]
    return (a - a.mean()) / (a.std() + 1e-6)


t0 = time.time()
base_imgs = [Image.open(p).convert("L") for p in df.path]
A = np.stack([vec(im) for im in base_imgs])
rot = np.full((n, n), -1.0, dtype=np.float32)
for ang in range(0, 360, 15):
    for flip in (False, True):
        V = np.stack([vec((im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im).rotate(ang, Image.BILINEAR))
                      for im in base_imgs])
        np.maximum(rot, (A @ V.T) / A.shape[1], out=rot)
np.fill_diagonal(rot, -1)
rot = np.maximum(rot, rot.T)
np.save("zen_rot.npy", rot)
print("busqueda con rotaciones: %.0fs" % (time.time() - t0))

keep = np.load("zen_keep_idx.npy")
R = rot[np.ix_(keep, keep)]
D = best[np.ix_(keep, keep)]
for u in (0.97, 0.95, 0.93):
    extra = (R >= u).any(1) & ~(D >= 0.97).any(1)
    print("r_rot >= %.2f: %d de las %d que quedan tras el hash tienen gemela; %d NO las detecta la busqueda de 90 grados"
          % (u, int((R >= u).any(1).sum()), len(keep), int(extra.sum())))

# montaje de ejemplos nuevos (solo detectados con rotacion)
ii, jj = np.where(np.triu((R >= 0.95) & (D < 0.9), 1))
rng = np.random.default_rng(1)
sel = rng.choice(len(ii), min(8, len(ii)), replace=False) if len(ii) else []
W = 160
m = Image.new("L", (W * 4, W * ((len(sel) + 1) // 2)), 255)
for c, s in enumerate(sel):
    for k, idx in enumerate((keep[ii[s]], keep[jj[s]])):
        m.paste(base_imgs[idx].resize((W, W)), ((c % 2) * 2 * W + k * W, (c // 2) * W))
m.save("zen_rot_montaje.png")
print("pares nuevos (r_rot >= 0.95 y r_90 < 0.90):", len(ii))

y = df.clase.to_numpy(dtype=object)[keep].astype(str)
th = np.stack([np.asarray(base_imgs[i].resize((32, 32), Image.BILINEAR), dtype=np.float32).ravel() for i in keep])
th = (th - th.mean(1, keepdims=True)) / (th.std(1, keepdims=True) + 1e-6)
modelo = make_pipeline(StandardScaler(), PCA(100, random_state=0),
                       LogisticRegression(C=0.1, max_iter=3000, class_weight="balanced"))
M = np.maximum(R, D)
for u in (0.97, 0.95, 0.93):
    g = connected_components(csr_matrix(M >= u), directed=False)[1]
    pred = cross_val_predict(modelo, th, y, groups=g, cv=StratifiedGroupKFold(5, shuffle=True, random_state=42))
    print("grupos a r>=%.2f (90 grados o rotacion): %d grupos, mayor %d | sonda pixeles %.3f"
          % (u, g.max() + 1, np.bincount(g).max(), balanced_accuracy_score(y, pred)))
