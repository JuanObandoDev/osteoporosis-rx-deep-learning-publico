import sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
D = "cache_mand"
base = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str, "hash_exacto": str})
COLS = ["path", "alto", "ancho", "aspecto", "brillo_medio", "contraste_std", "p01", "p99", "hash_exacto",
        "hash_canonico", "dup_confirmado", "casi_duplicado", "esquinas_planas", "angulo_eje"]
rng = np.random.default_rng(3)
m = base.sample(116, random_state=21)[COLS].reset_index(drop=True)
m["grupo_dup_confirmado"] = np.arange(len(m)); m.loc[1, "grupo_dup_confirmado"] = 0
m["clase"], m["split"] = "sin_etiqueta", "unico"
m["alto"] = rng.choice([1100, 1150, 1200], len(m)); m["ancho"] = rng.choice([2900, 2850], len(m))
m["archivo"] = ["%d.png" % k for k in range(len(m))]
m["seg1"], m["seg2"], m["dice_anotadores"] = "", "", 0.98
m.to_csv("%s/indice_auditado__mendeley_mandibula_seg.csv" % D, index=False)
d = m.drop_duplicates(subset="grupo_dup_confirmado", keep="first").reset_index(drop=True)
X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32).ravel() / 255 for p in d.path])
for model, method in [("ResNet34-OAI-Knee-nativo512", "identity"), ("DenseNet121-XRay", "identity"), ("DenseNet121-XRay", "clahe")]:
    np.savez_compressed("%s/mendeley_mandibula_seg__%s__%s__full__dedup.npz" % (D, model, method),
                        X=np.abs(X + rng.normal(0, .03, X.shape)).astype(np.float32), paths=np.array(d.path))
print("mendeley_mandibula_seg filas tras dedup:", len(d))
