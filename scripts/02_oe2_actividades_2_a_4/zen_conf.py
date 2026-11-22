import sys
import numpy as np, pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("zen_names2.csv").reset_index(drop=True)
best = np.load("zen_best.npy")
cl = pd.factorize(df.clase)[0]; sp = pd.factorize(df.split)[0]
for u in (0.999, 0.99, 0.97):
    g = connected_components(csr_matrix(best >= u), directed=False)[1]
    d = pd.DataFrame({"g": g, "clase": df.clase.astype(str), "split": df.split.astype(str)})
    t = d.groupby("g").agg(n=("clase", "size"), nc=("clase", "nunique"), ns=("split", "nunique"))
    multi = t[t.n > 1]
    print("r>=%.3f: %d radiografias distintas | grupos con copias %d | que mezclan CLASES %d (%d imagenes) | que cruzan PARTICIONES %d"
          % (u, len(t), len(multi), int((multi.nc > 1).sum()), int(multi[multi.nc > 1].n.sum()), int((multi.ns > 1).sum())))
    if u == 0.99:
        combos = d[d.g.isin(multi[multi.nc > 1].index)].groupby("g").clase.apply(lambda s: " + ".join(sorted(set(s)))).value_counts()
        print("   combinaciones de clases en los grupos mezclados:", combos.to_dict())
