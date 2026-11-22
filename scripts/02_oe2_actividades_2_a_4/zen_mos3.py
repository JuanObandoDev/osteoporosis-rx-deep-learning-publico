import pandas as pd
from PIL import Image, ImageDraw
z = pd.read_csv("zen_origen_rot.csv"); m = pd.read_csv("zen_vs_mend.csv")
lig8 = z.groupby("grupo")["r_mend"].transform("max") >= 0.97
W = 120; bandas = [(0.985, 1.01), (0.97, 0.985), (0.95, 0.97), (0.93, 0.95)]
img = Image.new("L", (W * 10, W * len(bandas)), 255); d = ImageDraw.Draw(img)
for r, (lo, hi) in enumerate(bandas):
    s = z[~lig8 & (z.r_rot >= lo) & (z.r_rot < hi)].drop_duplicates("grupo")
    s = s.sample(min(5, len(s)), random_state=3)
    for k, (_, f) in enumerate(s.iterrows()):
        img.paste(Image.open(f.path).convert("L").resize((W, W)), (k * 2 * W, r * W))
        img.paste(Image.open(m.path[int(f.mend_rot)]).convert("L").resize((W, W)), (k * 2 * W + W, r * W))
        d.text((k * 2 * W + 3, r * W + 3), "%.3f %+d" % (f.r_rot, f.ang), fill=255)
img.save("zen_rot_nuevas.png")
