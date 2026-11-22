"""Indices y caches sustitutos con el esquema de Mendeley rodilla y de Kaggle (nombres reales)."""
import os, sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
D = "cache_rod"
os.makedirs(D, exist_ok=True)
base = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str, "hash_exacto": str})
COLS = ["path", "alto", "ancho", "aspecto", "brillo_medio", "contraste_std", "p01", "p99", "hash_exacto",
        "hash_canonico", "grupo_dup_confirmado", "dup_confirmado", "casi_duplicado", "esquinas_planas", "angulo_eje"]
rng = np.random.default_rng(0)


def caches(ds, idx, modelos):
    d = idx.drop_duplicates(subset="hash_canonico", keep="first").reset_index(drop=True)
    X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32).ravel() / 255 for p in d.path])
    for model, method in modelos:
        np.savez_compressed("%s/%s__%s__%s__full__dedup.npz" % (D, ds, model, method),
                            X=np.abs(X + rng.normal(0, .03, X.shape)).astype(np.float32), paths=np.array(d.path))
    print(ds, "filas tras dedup:", len(d))


# Mendeley rodilla
m = base.sample(239, random_state=5)[COLS].reset_index(drop=True)
m["clase"] = rng.choice(["normal", "osteopenia", "osteoporosis"], len(m), p=[.15, .65, .2])
m["split"] = "unico"
m["alto"] = rng.choice([1024, 1994, 2660, 2180], len(m)); m["ancho"] = rng.choice([1024, 2430, 2180], len(m))
m["archivo"] = ["%d.jpg" % k for k in range(len(m))]
m.to_csv("%s/indice_auditado__mendeley_rodilla.csv" % D, index=False)
caches("mendeley_rodilla", m, [("ResNet34-OAI-Knee", "identity"), ("ResNet34-OAI-Knee", "clahe"),
                               ("ResNet34-OAI-Knee-nativo512", "identity"), ("DenseNet121-XRay", "identity"),
                               ("DenseNet121-XRay", "nyul")])

# Kaggle: nombres de archivo reales (paciente OAI + lado), imagenes sustitutas
kn = pd.read_csv("kaggle_names.csv", dtype=str)
pac = kn[kn.split != "auto_test"].assign(p=lambda x: x.archivo.str[:7]).p.drop_duplicates().sample(250, random_state=1)
k = pd.concat([kn[kn.archivo.str[:7].isin(pac)]], ignore_index=True)
imgs = base.sample(len(k), random_state=7, replace=len(k) > len(base))[COLS].reset_index(drop=True)
k = pd.concat([k[["split", "clase", "archivo"]].reset_index(drop=True), imgs], axis=1)
mm = k.archivo.str.extract(r"^(\d{7})(?:([LR])|_(\d+))\.\w+$")
k["paciente_id"] = mm[0]
k["lado"] = mm[1].where(mm[1].notna(), "auto_" + mm[2].fillna("?"))
k["hash_canonico"] = [str(10**12 + i) for i in range(len(k))]      # sin dedup por hash en la prueba
k["alto"], k["ancho"], k["aspecto"] = 224, 224, 1.0
k.to_csv("%s/indice_auditado__kaggle_rodilla_kl.csv" % D, index=False)
print("Kaggle sustituto: %d imagenes, %d pacientes, particiones %s" % (len(k), k.paciente_id.nunique(), k.split.value_counts().to_dict()))
caches("kaggle_rodilla_kl", k, [("ResNet34-OAI-Knee", "identity"), ("ResNet34-OAI-Knee-nativo1024", "identity"),
                                ("ResNet34-OAI-Knee-nativo512", "identity"), ("DenseNet121-XRay", "identity"),
                                ("DenseNet121-XRay", "clahe")])
