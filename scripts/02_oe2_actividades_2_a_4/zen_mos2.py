import pandas as pd, numpy as np
from PIL import Image, ImageDraw
z = pd.read_csv("zen_origen.csv"); m = pd.read_csv("zen_vs_mend.csv")
gmax = z.groupby("grupo")["r_mend"].transform("max")
W = 140; rows = []
for lo, hi in [(0.93, 0.97), (0.90, 0.93), (0.80, 0.85)]:
    s = z[(gmax < 0.97) & (z.r_mend >= lo) & (z.r_mend < hi)].drop_duplicates("grupo").sample(4, random_state=1)
    rows.append((lo, hi, s))
img = Image.new("L", (W * 8, W * 3), 255); d = ImageDraw.Draw(img)
for r, (lo, hi, s) in enumerate(rows):
    for k, (_, f) in enumerate(s.iterrows()):
        img.paste(Image.open(f.path).convert("L").resize((W, W)), (k * 2 * W, r * W))
        img.paste(Image.open(m.path[int(f.mend_idx)]).convert("L").resize((W, W)), (k * 2 * W + W, r * W))
        d.text((k * 2 * W + 3, r * W + 3), "r=%.3f" % f.r_mend, fill=255)
img.save("zen_no_ligadas.png")
