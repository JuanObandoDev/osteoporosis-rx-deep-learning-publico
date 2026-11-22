import sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw
df = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str})
d = df[(df.familia_nombre == "larga (Clase N)") & (df.formato_archivo == "jpeg") & (df.esquinas_negras <= 0.9)]
d = d.drop_duplicates("grupo_dup_confirmado")
rng = np.random.default_rng(3)
W, N = 120, 10
img = Image.new("L", (W * N + 90, W * 3), 255); dr = ImageDraw.Draw(img)
for r, c in enumerate(["Normal", "Osteopenia", "Osteoporosis"]):
    s = d[d.clase == c]
    dr.text((2, r * W + W // 2), c, fill=0)
    for k, p in enumerate(rng.choice(s.path.values, N, replace=False)):
        img.paste(Image.open(p).convert("L").resize((W, W)), (90 + k * W, r * W))
img.save("zen_mosaico_clases.png")
print(d.groupby("clase").size().to_dict())
