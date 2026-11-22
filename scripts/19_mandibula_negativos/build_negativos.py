"""Genera notebooks/oe2_fase2_preparacion_datos/negativosMandibula.ipynb: extension de negativos de mandibula (Cluj-Napoca)
para el experimento de la capa 3. No modifica el corpus v3. Uso: python build_negativos.py <salida>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "04_oe2_actividades_10_a_13"))
import build_unif as B

B.CELLS.clear()
md, code = B.md, B.code

md(r"""
# Extension de negativos de mandibula (Cluj-Napoca)

**Objetivo especifico 2 · Fase 3 — Actividad 13, tercera iteracion, capa 3 de mandibula.**

La capa 3 de mandibula tiene pocas placas normales (52 frente a 611 lesiones en entrenamiento + validacion). Esta
extension agrega placas de Cluj que antes quedaron fuera, sin modificar el corpus v3.

**Definicion de la clase `normal` en mandibula:** sin periodontitis apical ni reabsorcion osea. La placa puede presentar
caries, dientes impactados, fragmentos radiculares o restauraciones, porque el modelo no evalua esas condiciones.

Criterios de seleccion, sobre las placas de Cluj con `etiqueta = excluida` en `manifiesto_cluj.csv`:

- Fuera: dispositivos quirurgicos u ortodonticos (mismo criterio de la capa 1).
- Fuera: lesion de furcacion, reabsorcion radicular y cirugia apical.
- Fuera: implantes, como en las normales actuales.
- Fuera: copias cercanas de una placa del corpus; de cada grupo de copias queda una.
- Fuera: las placas de `EXCLUIDAS_REVISION`, tras revisar las que la capa 1 senala como posible anomalia.

Las particiones siguen la regla del corpus v2: otras clinicas a prueba externa y el resto 70 / 15 / 15 por grupo. La
imagen es la misma armonizada G3 + I1 de Cluj, con el z-score original.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, json, glob, hashlib, zipfile
import numpy as np
import pandas as pd
import torch
from PIL import Image

SEED = 42
RAIZ = r"G:\Mi unidad"
MANIFIESTO = os.path.join(RAIZ, "tesis_complemento", "cluj", "manifiesto_cluj.csv")
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v3")
SALIDA = os.path.join(RAIZ, "tesis_corpus", "v3_ext_mandibula")
PESOS_CAPA1 = os.path.join(RAIZ, "tesis_modelos", "pipeline", "capa1_pesos")
TRABAJO = r"C:\tesis_datos\cluj_trabajo"
FUERA = {"Surgical device", "Orthodontic device", "Furcation lesion", "Root resorption", "Apical surgery", "Implant"}
PROPORCION = {"entrenamiento": 0.70, "validacion": 0.15}
EXCLUIDAS_REVISION = []              # claves descartadas tras la revision visual (celda de revision)
os.makedirs(SALIDA, exist_ok=True)
''')

md("## 1. Seleccion y particiones")

code(r'''
M = pd.read_csv(MANIFIESTO, dtype=str)
M["clases"] = M["clases"].fillna("")
C = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), dtype=str)
C = C[C["dataset"] == "cluj_mandibula"]
E = M[M["etiqueta"] == "excluida"]
print("excluidas en Cluj:", len(E))
E = E[~E["clases"].map(lambda s: bool(set(s.split(";")) & FUERA))]
print("sin dispositivos, furcacion, reabsorcion radicular, cirugia apical ni implantes:", len(E))
assert not E["clases"].map(lambda s: bool(set(s.split(";")) & {"Bone resorption", "Apical periodontitis"})).any()
ocupados = set(M[M["etiqueta"] != "excluida"]["grupo_particion"])
E = E[~E["grupo_particion"].isin(ocupados)]
print("sin copias de placas con etiqueta:", len(E))
E = E.sort_values("clave").groupby("grupo_particion", as_index=False).first()
print("una por grupo de copias:", len(E))
E = E[~E["clave"].isin(EXCLUIDAS_REVISION)].reset_index(drop=True)
print("tras la revision:", len(E))

rng = np.random.default_rng(SEED)
grupos = sorted(E["grupo_particion"])
ext = set(E.loc[E["split_original"] == "externa", "grupo_particion"])
asig = {g: "prueba_externa" for g in ext}
gs = [g for g in grupos if g not in ext]
rng.shuffle(gs)
n_tr, n_va = int(round(PROPORCION["entrenamiento"] * len(gs))), int(round(PROPORCION["validacion"] * len(gs)))
for i, g in enumerate(gs):
    asig[g] = "entrenamiento" if i < n_tr else ("validacion" if i < n_tr + n_va else "prueba")
E["particion"] = E["grupo_particion"].map(asig)
assert not set(E["grupo_particion"]) & set(C["grupo_particion"]), "fuga de grupos con el corpus v3"
assert not set(E["clave"]) & set(C["dataset"] + "::" + C["path"]), "placa ya presente en el corpus v3"
print(E["particion"].value_counts().to_dict())
pd.Series(E["clases"].str.split(";").explode()).value_counts().to_frame("placas")
''')

md(r"""
## 2. Revision con la capa 1

La capa 1 se aplica como filtro (efficientnet_b3, media de las semillas 42, 43 y 44) sobre la imagen G0 + I0. Las placas
senaladas se revisan a mano en el mosaico y las descartadas pasan a `EXCLUIDAS_REVISION`. El modelo no decide por si solo.
""")

code(r'''
sys.path.insert(0, os.path.join(RAIZ, "tesis_modelos", "codigo"))
import entrenamiento as ent
ent.PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")


def base(clave):
    return np.load(os.path.join(TRABAJO, "base", hashlib.md5(clave.encode()).hexdigest() + ".npy"))


def to_uint8(a):
    lo, hi = float(a.min()), float(a.max())
    return np.zeros(a.shape, np.uint8) if hi - lo < 1e-8 else ((a - lo) / (hi - lo) * 255.0).astype(np.uint8)


U8 = np.stack([ent.cuadrado(to_uint8(base(c))) for c in E["clave"]])
P = []
for s in (42, 43, 44):
    m = ent.Clasificador("efficientnet_b3", 2).to(ent.DEVICE)
    m.load_state_dict(torch.load(os.path.join(PESOS_CAPA1, "pesos__final__efficientnet_b3__s%d.pt" % s), map_location=ent.DEVICE))
    m.eval()
    pr = []
    with torch.no_grad():
        for k in range(0, len(U8), 8):
            x = ent.entrada(torch.from_numpy(U8[k:k + 8]).to(ent.DEVICE), "efficientnet_b3")
            pr.append(torch.softmax(m(x), 1)[:, 1].cpu().numpy())
    P.append(np.concatenate(pr))
    del m
E["prob_anomalia"] = np.mean(P, 0)
print("senaladas (prob >= 0,5): %d de %d" % ((E["prob_anomalia"] >= 0.5).sum(), len(E)))
S = E[E["prob_anomalia"] >= 0.5].sort_values("prob_anomalia", ascending=False)
S[["clave", "prob_anomalia", "clases"]].to_csv(os.path.join(SALIDA, "senaladas_capa1.csv"), index=False)
print(S[["clave", "prob_anomalia"]].round(3).to_string())
''')

code(r'''
import matplotlib.pyplot as plt
if len(S):
    n = min(len(S), 24)
    fig, axs = plt.subplots(max(1, (n + 3) // 4), 4, figsize=(16, 3.2 * max(1, (n + 3) // 4)), squeeze=False)
    for ax in axs.ravel():
        ax.axis("off")
    for ax, (_, f) in zip(axs.ravel(), S.head(n).iterrows()):
        ax.imshow(to_uint8(base(f["clave"])), cmap="gray")
        ax.set_title("%s  p=%.2f" % (os.path.basename(f["path"]), f["prob_anomalia"]), fontsize=8)
    plt.tight_layout()
    fig.savefig(os.path.join(SALIDA, "senaladas_capa1.png"), dpi=70)
    plt.show()
''')

md("## 3. Extension: tabla, imagenes y verificacion")

code(r'''
def nombre(clave):
    return hashlib.md5(clave.encode()).hexdigest()[:16] + ".png"


X = pd.DataFrame({"dataset": E["dataset"], "region": "mandibula", "path": E["path"],
                  "ruta_armonizada": ["mandibula_ext/cluj_mandibula/" + nombre(c) for c in E["clave"]],
                  "tarea": "lesion_mandibula", "etiqueta": "normal", "grupo_particion": E["grupo_particion"],
                  "particion": E["particion"], "split_original": E["split_original"], "clase_unificada": "normal",
                  "origen": "extension_negativos", "etiqueta_capa1": "valida", "etiqueta_capa2": "mandibula",
                  "region_pipeline": "mandibula", "etiqueta_capa3": "normal", "hallazgo_capa3": "0", "clases_cluj": E["clases"]})
X.to_csv(os.path.join(SALIDA, "corpus_ext.csv"), index=False)
ZP = os.path.join(SALIDA, "corpus_ext.zip")
with zipfile.ZipFile(ZP, "w", zipfile.ZIP_STORED) as z:
    for c, r in zip(E["clave"], X["ruta_armonizada"]):
        z.write(os.path.join(TRABAJO, "armonizadas", nombre(c)), r)
sha = hashlib.sha256(open(ZP, "rb").read()).hexdigest()
with zipfile.ZipFile(ZP) as z:
    assert z.testzip() is None and set(z.namelist()) == set(X["ruta_armonizada"])
json.dump({"version": "v3_ext_mandibula", "base": "v3", "imagenes": len(X), "particiones": X["particion"].value_counts().to_dict(),
           "sha256_zip": sha, "excluidas_revision": EXCLUIDAS_REVISION,
           "definicion_normal": "sin periodontitis apical ni reabsorcion osea; puede presentar caries, dientes impactados, "
                                "fragmentos radiculares o restauraciones; el modelo no evalua esas condiciones"},
          open(os.path.join(SALIDA, "version_ext.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("Extension: %d placas | %s | sha256 %s" % (len(X), X["particion"].value_counts().to_dict(), sha[:16]))
''')

if __name__ == "__main__":
    B.build(sys.argv[1])
    print("ok")
