import sys, os, math
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; LOCAL = r"C:\tesis_datos\tesis_corpus_v2"
C = pd.read_csv(r"G:\Mi unidad\tesis_corpus\v2\corpus_v2.csv", dtype=str)
U = C[C.clase_unificada.notna()].copy()
PRE = {"fracatlas_cadera": "FA", "pelvixnet_cadera": "PX", "zenodo_rodilla": "ZE", "mendeley_rodilla": "ME", "cluj_mandibula": "CL"}
U = U.sort_values(["dataset", "path"]).reset_index(drop=True)
U["id"] = [PRE[d] + "%04d" % (i + 1) for d, i in zip(U.dataset, U.groupby("dataset").cumcount())]
A = pd.read_csv(r"G:\Mi unidad\tesis_clustering_cache\indice_auditado__fracatlas_cadera.csv", dtype=str)
hw = dict(zip(A.path, A.hardware)); mx = dict(zip(A.path, A.mixed))
U["fa_hardware"] = U.path.map(hw); U["fa_mixed"] = U.path.map(mx)
U[["id", "dataset", "region", "particion", "path", "ruta_armonizada", "fa_hardware", "fa_mixed"]].to_csv(os.path.join(W, "lista.csv"), index=False)
print(U.dataset.value_counts().to_dict())
try:
    F = ImageFont.truetype("arial.ttf", 22)
except Exception:
    F = ImageFont.load_default()
CFG = {"FA": (4, 3, 420), "PX": (4, 3, 420), "ZE": (6, 5, 230), "ME": (4, 3, 420), "CL": (3, 4, 520)}
for pre, (cols, rows, cel) in CFG.items():
    S = U[U.id.str.startswith(pre)]
    n = cols * rows
    for h in range(math.ceil(len(S) / n)):
        parte = S.iloc[h * n:(h + 1) * n]
        lam = Image.new("RGB", (cols * cel, rows * (cel + 30)), "white")
        d = ImageDraw.Draw(lam)
        for k, (_, f) in enumerate(parte.iterrows()):
            im = Image.open(os.path.join(LOCAL, f.ruta_armonizada.replace("\\", "/"))).convert("L")
            im.thumbnail((cel - 6, cel - 6))
            x, y = (k % cols) * cel, (k // cols) * (cel + 30)
            lam.paste(im.convert("RGB"), (x + (cel - im.width) // 2, y + 30 + (cel - im.height) // 2))
            d.text((x + 6, y + 4), f.id, fill="red", font=F)
        lam.save(os.path.join(W, "lam_%s_%02d.png" % (pre, h + 1)))
    print(pre, math.ceil(len(S) / n), "laminas")
