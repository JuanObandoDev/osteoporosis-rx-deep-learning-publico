"""Indices y caches sustitutos con el esquema de 73n3kz2k4k (partes) y DENTEX (subconjuntos y diagnosticos)."""
import os, sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
D = "cache_mand"
os.makedirs(D, exist_ok=True)
base = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str, "hash_exacto": str})
COLS = ["path", "alto", "ancho", "aspecto", "brillo_medio", "contraste_std", "p01", "p99", "hash_exacto",
        "hash_canonico", "dup_confirmado", "casi_duplicado", "esquinas_planas", "angulo_eje"]
rng = np.random.default_rng(0)


def caches(ds, idx):
    d = idx.drop_duplicates(subset="grupo_dup_confirmado", keep="first").reset_index(drop=True)
    X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32).ravel() / 255 for p in d.path])
    for model, method in [("ResNet34-OAI-Knee-nativo512", "identity"), ("DenseNet121-XRay", "identity"), ("DenseNet121-XRay", "clahe")]:
        np.savez_compressed("%s/%s__%s__%s__full__dedup.npz" % (D, ds, model, method),
                            X=np.abs(X + rng.normal(0, .03, X.shape)).astype(np.float32), paths=np.array(d.path))
    print(ds, "filas tras dedup:", len(d))
    return d


# 73n3kz2k4k: partes
m = base.sample(275, random_state=11)[COLS].reset_index(drop=True)
m["grupo_dup_confirmado"] = np.arange(len(m)); m["grupo_dup_confirmado"][150:] = rng.integers(0, 150, len(m) - 150)
m["clase"] = "sin_etiqueta"
m["parte"] = rng.choice(["parte1_suelta", "Secondpart.rar", "secondpanoramicdataset.rar", "thirdpartpanoramicdataset.rar"], len(m))
m["split"] = m["parte"]
m["archivo"] = ["%d.jpg" % k for k in range(len(m))]
m.to_csv("%s/indice_auditado__mendeley_panoramica.csv" % D, index=False)
caches("mendeley_panoramica", m)

# DENTEX: cada panoramica anotada aparece PRIMERO en 'quadrant' (sin diagnosticos) y despues en el
# subconjunto de diagnostico; asi la deduplicacion conserva la copia sin diagnosticos.
n = 300
img = base.sample(n, random_state=12)[COLS].reset_index(drop=True)
diags = ["Caries", "Deep Caries", "Impacted", "Periapical Lesion"]
filas = []
for g in range(n):
    r = img.iloc[g].to_dict()
    anotada = g < 200
    dg = ";".join(sorted(set(rng.choice(diags, rng.integers(0, 3), replace=False)))) if anotada else ""
    filas.append({**r, "grupo_dup_confirmado": g, "subconjunto": "quadrant", "split": "training:quadrant",
                  "n_anotaciones": 4, "diagnosticos": ""})
    if anotada:
        filas.append({**r, "grupo_dup_confirmado": g, "subconjunto": "quadrant-enumeration-disease",
                      "split": "training:quadrant-enumeration-disease", "n_anotaciones": 5, "diagnosticos": dg})
x = pd.DataFrame(filas)
x["clase"] = "sin_etiqueta"; x["archivo"] = ["train_%d.png" % k for k in range(len(x))]
x.to_csv("%s/indice_auditado__dentex_mandibula.csv" % D, index=False)
d = caches("dentex_mandibula", x)
print("DENTEX: copias que conserva la dedup en el subconjunto de diagnostico:",
      int((d.subconjunto == "quadrant-enumeration-disease").sum()), "de", len(d))
