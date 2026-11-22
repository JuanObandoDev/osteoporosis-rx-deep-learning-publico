"""Cuanta fuga queda tras la deduplicacion por hash, y cuanto infla una sonda."""
import sys, time
import numpy as np, pandas as pd
from PIL import Image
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
n = len(df)


def to_uint8(arr):
    lo, hi = float(arr.min()), float(arr.max())
    return ((arr - lo) / (hi - lo + 1e-8) * 255.0).astype(np.uint8)


def bits(b):
    o = 0
    for x in b:
        o = (o << 1) | int(x)
    return o


def hashes(arr):   # identico al de auditoriaDatasetRodilla1
    s = np.asarray(Image.fromarray(to_uint8(arr)).resize((8, 8), Image.BILINEAR), dtype=np.float32)
    v = []
    for k in range(4):
        r = np.rot90(s, k)
        v += [r, np.fliplr(r)]
    return min(bits((x > x.mean()).flatten()) for x in v)


# el notebook indexa train, test, val en ese orden y ordena por nombre
df["orden_split"] = df.split.map({"train": 0, "test": 1, "val": 2})
df = df.sort_values(["orden_split", "clase", "archivo"]).reset_index()
best = best[np.ix_(df["index"].values, df["index"].values)]
arrs = [np.asarray(Image.open(p).convert("L"), dtype=np.float32) for p in df.path]
df["hash_canonico"] = [hashes(a) for a in arrs]
keep = ~df.duplicated("hash_canonico", keep="first").values
print("dedup por hash: %d -> %d" % (n, keep.sum()))

k_idx = np.where(keep)[0]
B = best[np.ix_(k_idx, k_idx)]
for u in (0.99, 0.97, 0.95):
    print("tras la dedup, imagenes con una gemela r >= %.2f entre las que quedan: %d de %d"
          % (u, int((B >= u).any(axis=1).sum()), len(k_idx)))


def componentes(M, u):
    A = csr_matrix(M >= u)
    return connected_components(A, directed=False)[1]


y = df.clase.to_numpy(dtype=object)[k_idx].astype(str)
th = np.stack([np.asarray(Image.fromarray(to_uint8(arrs[i])).resize((32, 32), Image.BILINEAR),
                          dtype=np.float32).ravel() for i in k_idx])
th = (th - th.mean(1, keepdims=True)) / (th.std(1, keepdims=True) + 1e-6)
modelo = make_pipeline(StandardScaler(), PCA(100, random_state=0),
                       LogisticRegression(C=0.1, max_iter=3000, class_weight="balanced"))
print("\nSonda sobre PIXELES 32x32 (proxy de la sonda de embeddings), exactitud balanceada:")
esquemas = {"grupo = hash (como hoy)": np.arange(len(k_idx))}
for u in (0.99, 0.97, 0.95, 0.92):
    g = componentes(B, u)
    tam = np.bincount(g)
    esquemas["grupo = correlacion >= %.2f" % u] = g
    print("  componentes a r>=%.2f: %d grupos, el mayor con %d imagenes" % (u, len(tam), tam.max()))
for nombre, g in esquemas.items():
    cv = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    pred = cross_val_predict(modelo, th, y, groups=g, cv=cv)
    print("  %-30s %.3f" % (nombre, balanced_accuracy_score(y, pred)))
np.save("zen_keep_idx.npy", df["index"].values[k_idx])
