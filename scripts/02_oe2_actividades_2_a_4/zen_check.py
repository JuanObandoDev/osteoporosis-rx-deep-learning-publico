"""Verifica a resolucion completa si los pares de alta correlacion en 64x64 son la misma radiografia."""
import sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding="utf-8")

df = pd.read_csv("zen_names2.csv").reset_index(drop=True)
best, best_t = np.load("zen_best.npy"), np.load("zen_best_t.npy")
n = len(df)
rng = np.random.default_rng(0)


def full(i, t=0):
    a = np.asarray(Image.open(df.path[i]).convert("L").resize((224, 224), Image.BILINEAR), dtype=np.float32)
    k, flip = t // 2, t % 2 == 1
    a = np.rot90(a, k)
    if flip:
        a = a[:, ::-1]
    return a


def zs(a):
    return (a - a.mean()) / (a.std() + 1e-6)


def dihedral_best_full(i, j):
    a = zs(full(i))
    out = []
    for t in range(8):
        b = zs(full(j, t))
        out.append((float((a * b).mean()), t))
    return max(out)


iu = np.triu_indices(n, 1)
vals = best[iu]
bandas = [(0.80, 0.90), (0.90, 0.95), (0.95, 0.97), (0.97, 0.99), (0.99, 0.999), (0.999, 1.01)]
filas, ejemplos = [], {}
for lo, hi in bandas:
    sel = np.where((vals >= lo) & (vals < hi))[0]
    if len(sel) == 0:
        continue
    pick = rng.choice(sel, min(60, len(sel)), replace=False)
    rf, dif = [], []
    for p in pick:
        i, j = iu[0][p], iu[1][p]
        r, t = dihedral_best_full(i, j)
        rf.append(r)
        # diferencia absoluta media tras igualar media y desvio
        a, b = zs(full(i)), zs(full(j, t))
        dif.append(float(np.abs(a - b).mean()))
    filas.append({"banda_64px": "%.3f-%.3f" % (lo, hi), "pares": len(sel),
                  "r_224_mediana": np.median(rf), "r_224_p10": np.quantile(rf, 0.1),
                  "dif_abs_mediana(z)": np.median(dif)})
    ejemplos[(lo, hi)] = [(iu[0][p], iu[1][p]) for p in pick[:4]]
print(pd.DataFrame(filas).round(3).to_string(index=False))

# montaje: 4 pares por banda, lado a lado
W = 224
bandas_ok = [b for b in bandas if b in ejemplos]
img = Image.new("L", (W * 8 + 70, W * len(bandas_ok) + 20), 255)
d = ImageDraw.Draw(img)
for r_, b in enumerate(bandas_ok):
    d.text((2, r_ * W + W // 2), "%.2f" % b[0], fill=0)
    for c, (i, j) in enumerate(ejemplos[b]):
        t = int(best_t[i, j])
        for s, (idx, tt) in enumerate(((i, 0), (j, t))):
            a = full(idx, tt)
            a = ((a - a.min()) / (a.max() - a.min() + 1e-6) * 255).astype(np.uint8)
            img.paste(Image.fromarray(np.ascontiguousarray(a)), (70 + (2 * c + s) * W, r_ * W))
img.resize((img.width // 2, img.height // 2)).save("zen_montaje.png")
print("montaje guardado")
for b in bandas_ok[-3:]:
    for i, j in ejemplos[b][:4]:
        print(b, "|", df.split[i], df.clase[i], df.archivo[i], "<->", df.split[j], df.clase[j], df.archivo[j])
