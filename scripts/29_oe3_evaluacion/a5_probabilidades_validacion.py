# OE3, Actividad 5: probabilidades de la particion de validacion con el modulo src/pipeline en la RTX 3050 (mismos modelos
# finales). Sirven para comparar validacion y prueba y para ajustar la recalibracion de Platt sin tocar la prueba.
import os, sys
import numpy as np, pandas as pd
from PIL import Image
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline  # noqa: E402
LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
V = C[(C.particion == "validacion") & C.etiqueta_capa1.notna()].drop_duplicates("clave").reset_index(drop=True)
P = Pipeline(usar_capa0=False)
leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
x12 = [leer(r) for r in V.ruta_capas12]
V["p_capa1_anomalia"] = P.probabilidades("capa1", x12)[:, 1]
p3 = np.full(len(V), np.nan)
for r in ("rodilla", "cadera", "mandibula"):
    i = np.where(V.hallazgo_capa3.notna() & (V.etiqueta_capa2 == r))[0]
    p3[i] = P.probabilidades(r, [leer(x) for x in V.ruta_armonizada.iloc[i]])[:, 1]
V["p_capa3_region_real"] = p3
V[["clave", "dataset", "grupo_particion", "etiqueta_capa1", "etiqueta_capa2", "hallazgo_capa3", "p_capa1_anomalia",
   "p_capa3_region_real"]].to_csv(os.path.join(RAIZ, "resultados", "oe3", "a5_probabilidades_validacion.csv"), index=False)
print(len(V), np.isfinite(p3).sum())
