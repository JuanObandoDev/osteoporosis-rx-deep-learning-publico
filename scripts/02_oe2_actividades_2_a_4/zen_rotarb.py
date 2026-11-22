"""Busqueda con rotaciones arbitrarias: copias de Mendeley en Zenodo que el metodo de 8 rotaciones no ve."""
import sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
z = pd.read_csv("zen_origen.csv"); m = pd.read_csv("zen_vs_mend.csv")
L, C = 64, 0.6   # lado de la firma y fraccion central que se compara (evita bordes negros por la rotacion)
def centro(im):
    w, h = im.size; s = min(w, h) * C
    return im.crop(((w - s) / 2, (h - s) / 2, (w + s) / 2, (h + s) / 2)).resize((L, L), Image.BILINEAR)
def z_(a):
    a = np.asarray(a, np.float32).ravel(); return (a - a.mean()) / (a.std() + 1e-6)
Fz = np.stack([z_(centro(Image.open(p).convert("L"))) for p in z.path])
Iz = [Image.open(p).convert("L").resize((224, 224), Image.BILINEAR) for p in m.path]   # mismo tamano que Zenodo
best = np.full(len(z), -1, np.float32); best_m = np.zeros(len(z), int); best_a = np.zeros(len(z))
for ang in range(-45, 46, 3):
    for flip in (False, True):
        for k in range(4):
            T = []
            for im in Iz:
                im2 = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
                im2 = im2.rotate(90 * k, expand=True).rotate(ang, resample=Image.BILINEAR, expand=False)
                T.append(z_(centro(im2)))
            S = Fz @ np.stack(T).T / Fz.shape[1]
            r, j = S.max(1), S.argmax(1)
            upd = r > best
            best[upd], best_m[upd], best_a[upd] = r[upd], j[upd], ang
z["r_rot"], z["ang"], z["mend_rot"] = best, best_a, best_m
gmax = z.groupby("grupo")["r_mend"].transform("max")
g_lig8 = z.groupby("grupo")["r_mend"].max() >= 0.97
g_rot = z.groupby("grupo")["r_rot"].max()
for u in (0.97, 0.95, 0.93, 0.90):
    print("umbral %.2f centro rotado: grupos ligados total %d | nuevos (no ligados con 8 rotaciones) %d"
          % (u, int((g_rot >= u).sum()), int(((g_rot >= u) & ~g_lig8).sum())))
print("Grupos ligados con 8 rotaciones que el metodo rotado tambien encuentra (>=0.93):", int(((g_rot >= 0.93) & g_lig8).sum()), "de", int(g_lig8.sum()))
z.to_csv("zen_origen_rot.csv", index=False)
