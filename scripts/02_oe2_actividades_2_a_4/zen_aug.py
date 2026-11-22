import sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str})
def rasgos(p):
    a = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
    h, w = a.shape; c = max(4, h // 12)
    esquinas = np.concatenate([a[:c, :c].ravel(), a[:c, -c:].ravel(), a[-c:, :c].ravel(), a[-c:, -c:].ravel()])
    return pd.Series({"esquinas_negras": float((esquinas < 3).mean() > 0.9),
                      "horizontal": float(a[h//3:2*h//3, :].mean() > a[:, w//3:2*w//3].mean() * 1.15)})
r = df.path.apply(rasgos)
d = pd.concat([df[["clase", "split", "familia_nombre", "es_aug_nombre"]], r], axis=1)
print("Fraccion de imagenes ROTADAS (esquinas negras) por familia y clase:")
print(d.pivot_table(index="familia_nombre", columns="clase", values="esquinas_negras").round(3).to_string())
print("\nFraccion con archivo '_aug' por familia y clase:")
print(d.pivot_table(index="familia_nombre", columns="clase", values="es_aug_nombre").round(3).to_string())
print("\nRotadas segun si el archivo es '_aug':")
print(d.pivot_table(index="es_aug_nombre", columns="clase", values="esquinas_negras").round(3).to_string())
