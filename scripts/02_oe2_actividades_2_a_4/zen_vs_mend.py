"""Confirmacion por pixeles: imagenes de Mendeley fxjm8fb6mw dentro de Zenodo 20053147."""
import sys, re
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
sys.stdout.reconfigure(encoding="utf-8")

zen = pd.read_csv("zen_names2.csv")
zen = zen[zen.clase.isin(["Normal", "Osteopenia", "Osteoporosis"])].reset_index(drop=True)
men = pd.DataFrame({"path": [str(p) for p in Path("mend").rglob("*") if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png")]})
men["clase"] = men.path.apply(lambda p: Path(p).parent.name)
men["archivo"] = men.path.apply(lambda p: Path(p).name)
men["base"] = men.archivo.str.extract(r"^([A-Za-z]+\d+)")[0].str.upper()
print("Mendeley:", len(men), men.clase.value_counts().to_dict())


def gray(p):
    return Image.open(p).convert("L")


def firma(im, lado):
    a = np.asarray(im.resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    return (a - a.mean()) / (a.std() + 1e-6)


def dihedral(v):
    out = []
    for k in range(4):
        r = np.rot90(v, k, axes=(1, 2))
        out += [r, r[:, :, ::-1]]
    return out


Iz = [gray(p) for p in zen.path]
Im = [gray(p) for p in men.path]
Fz = np.stack([firma(i, 64) for i in Iz]).reshape(len(Iz), -1)
Fm = np.stack([firma(i, 64) for i in Im])
S = np.full((len(Im), len(Iz)), -1.0, dtype=np.float32)
for v in dihedral(Fm):
    np.maximum(S, v.reshape(len(v), -1) @ Fz.T / Fz.shape[1], out=S)
best_j = S.argmax(axis=1)
best64 = S.max(axis=1)

# confirmacion a 224 px del mejor candidato de cada imagen de Mendeley
r224 = []
for i, j in enumerate(best_j):
    a = firma(Im[i], 224)[None]
    b = firma(Iz[j], 224)
    r224.append(max(float((v[0] * b).mean()) for v in dihedral(a)))
men["r64"], men["r224"] = best64, np.array(r224)
men["zen_archivo"] = zen.archivo.values[best_j]
men["zen_clase"] = zen.clase.values[best_j]
men["zen_familia"] = zen.familia.values[best_j]
zb = zen.archivo.str.extract(r"^([A-Za-z]+\d+)")[0].str.upper()
men["zen_base"] = zb.values[best_j]

for u in (0.97, 0.95, 0.90):
    print("Mendeley con gemela en Zenodo a 224 px r >= %.2f: %d de %d" % (u, int((men.r224 >= u).sum()), len(men)))
c = men[men.r224 >= 0.97]
print("\nDe las confirmadas (r224 >= 0.97):")
print("  la gemela es de la convencion corta (N/OP/OS):", int((c.zen_familia.str.startswith("corta")).sum()), "de", len(c))
print("  mismo numero de base en el nombre (p. ej. N26 <-> N26):", int((c.base == c.zen_base).sum()))
cl = {"normal": "Normal", "osteopenia": "Osteopenia", "osteoporosis": "Osteoporosis"}
print("  misma clase en los dos datasets:", int((c.clase.map(cl) == c.zen_clase).sum()), "de", len(c))
# cuantas imagenes de Zenodo son copias (aumentaciones) de imagenes de Mendeley
Sz = S.max(axis=0)
print("\nImagenes de Zenodo con r64 >= 0.97 frente a alguna de Mendeley:", int((Sz >= 0.97).sum()), "de", len(Iz),
      "| de la convencion corta:", int(((Sz >= 0.97) & zen.familia.str.startswith("corta")).sum()), "de",
      int(zen.familia.str.startswith("corta").sum()))
print("\nDistribucion de r224 (mejor gemela por imagen de Mendeley):", np.round(np.quantile(men.r224, [.05, .25, .5, .75, .95]), 3))
men.to_csv("zen_vs_mend.csv", index=False)

# mosaico: 6 pares confirmados y 3 no confirmados
W = 150
sel = list(men.sort_values("r224", ascending=False).index[:6]) + list(men.sort_values("r224").index[:3])
img = Image.new("L", (W * 2 * 3, W * 3 + 30), 255)
dr = ImageDraw.Draw(img)
for k, i in enumerate(sel):
    x, y = (k % 3) * 2 * W, (k // 3) * W
    img.paste(Im[i].resize((W, W)), (x, y))
    img.paste(Iz[best_j[i]].resize((W, W)), (x + W, y))
    dr.text((x + 3, y + 3), "r=%.3f" % men.r224[i], fill=255)
img.save("zen_vs_mend.png")
