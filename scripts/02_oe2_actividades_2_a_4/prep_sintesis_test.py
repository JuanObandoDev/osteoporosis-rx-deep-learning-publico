"""Carpeta que imita la de Drive para probar sintesisComparativaDatasets.ipynb."""
import os, glob, shutil, sys
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
D = "drive_sim"
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
rng = np.random.default_rng(0)
# indices
for src in ["cache_local/indice_auditado__zenodo_rodilla.csv", "cache_rod/indice_auditado__mendeley_rodilla.csv",
            "cache_rod/indice_auditado__kaggle_rodilla_kl.csv"] + glob.glob("cache_cad/indice_auditado__*.csv") \
        + glob.glob("cache_mand/indice_auditado__*.csv"):
    shutil.copy(src, D)
# embeddings con prefijo (todos menos Zenodo)
for src in glob.glob("cache_rod/*__full__dedup.npz") + glob.glob("cache_cad/*__full__dedup.npz") + glob.glob("cache_mand/*__full__dedup.npz"):
    shutil.copy(src, D)
# Kaggle y cadera necesitan nativo512 / DenseNet identity en los tres de la region (ya estan en cache_rod y cache_cad)
# Zenodo: caches SIN prefijo, como los del notebook 1
z = pd.read_csv("cache_local/indice_auditado__zenodo_rodilla.csv", dtype={"hash_canonico": str})
z = z.drop_duplicates("hash_canonico", keep="first").reset_index(drop=True)
X = np.stack([np.asarray(Image.open(p).convert("L").resize((32, 32)), dtype=np.float32).ravel() / 255 for p in z.path])
for model in ("DenseNet121-XRay", "ResNet34-OAI-Knee-nativo512"):
    np.savez_compressed("%s/%s__identity__full__dedup.npz" % (D, model), X=X, paths=np.array(z.path))
# cadera: OAI nativo512 ya esta; mendeley_cadera/pelvixnet fueron creados con DenseNet y ResNet50 -> agregar nativo512
for ds in ("fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"):
    d = np.load("%s/%s__DenseNet121-XRay__identity__full__dedup.npz" % (D, ds), allow_pickle=True)
    np.savez_compressed("%s/%s__ResNet34-OAI-Knee-nativo512__identity__full__dedup.npz" % (D, ds), X=d["X"], paths=d["paths"])
# tabla comparativa
filas = []
for ds, reg, n, u, cc, cs, nt, tm in [
        ("zenodo_rodilla", "rodilla", 5400, 3394, 105, 529, 1, "224x224"), ("mendeley_rodilla", "rodilla", 239, 215, 8, 0, 12, "1994x2430"),
        ("kaggle_rodilla_kl", "rodilla", 9786, 7446, 364, 402, 1, "224x224"), ("fracatlas_cadera", "cadera", 337, 332, 0, 2, 4, "454x373"),
        ("mendeley_cadera", "cadera", 140, 140, np.nan, 0, 8, "512x327"), ("pelvixnet_cadera", "cadera", 150, 150, 0, 0, 43, "2308x2688"),
        ("mendeley_mandibula_seg", "mandibula", 116, 115, 0, 0, 96, "1100x2900"), ("mendeley_panoramica", "mandibula", 275, 149, 0, 113, 3, "1309x2888"),
        ("dentex_mandibula", "mandibula", 3653, 2716, 0, 633, 365, "1504x2872")]:
    filas.append(dict(dataset=ds, region=reg, n_imagenes=n, n_unicas_confirmadas=u, grupos_confirmados_cruzan_clases=cc,
                      grupos_confirmados_cruzan_splits=cs, n_tamanos=nt, tamano_mas_comun=tm))
pd.DataFrame(filas).to_csv("%s/auditoria_comparativa.csv" % D, index=False)
# sondas
for src in glob.glob("reg_all/sondas__*.csv"):
    if "rodilla_conjunto" not in src:
        shutil.copy(src, D)
print("carpeta de prueba lista:", len(os.listdir(D)), "archivos")
