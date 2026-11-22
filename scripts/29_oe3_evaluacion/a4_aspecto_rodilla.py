# OE3, Actividad 4: tipo de placa de rodilla (bilateral frente a una rodilla) por relacion de aspecto del contenido.
# Regla fijada antes de cruzar con etiquetas o predicciones: ancho/alto del recuadro con contenido > 1,3 = bilateral.
# Las imagenes del corpus estan rellenadas a cuadrado con ceros; el recuadro se mide sobre filas/columnas no vacias.
import os, sys
import numpy as np, pandas as pd
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
LIMITE = 1.3
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
T = C[C.particion.isin(["prueba", "prueba_externa"]) & (C.etiqueta_capa2 == "rodilla")].drop_duplicates("clave")


def aspecto(r):
    x = np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
    filas, cols = np.where(x.max(1) > 8)[0], np.where(x.max(0) > 8)[0]
    return (cols[-1] - cols[0] + 1) / (filas[-1] - filas[0] + 1)


T = T.assign(aspecto=[aspecto(r) for r in T.ruta_capas12])
T["tipo_placa"] = np.where(T.aspecto > LIMITE, "bilateral", "una_rodilla")
T[["clave", "dataset", "particion", "aspecto", "tipo_placa"]].to_csv(os.path.join(RAIZ, "resultados", "oe3", "a4_tipo_placa_rodilla.csv"), index=False)
print(T.groupby(["particion", "dataset", "tipo_placa"]).size())
print(T.groupby("dataset").aspecto.describe())
# Muestra para revisar la regla a ojo: 12 de cada tipo (solo imagenes, sin etiquetas)
fig, ax = plt.subplots(4, 6, figsize=(12, 8.4))
M = pd.concat([g.sample(min(12, len(g)), random_state=2026) for _, g in T.groupby("tipo_placa")])
for a, (_, r) in zip(ax.ravel(), M.iterrows()):
    a.imshow(Image.open(os.path.join(LOCAL, r.ruta_capas12)), cmap="gray"); a.axis("off")
    a.set_title("%s %.2f" % (r.tipo_placa, r.aspecto), fontsize=8)
for a in ax.ravel()[len(M):]:
    a.axis("off")
fig.tight_layout(); fig.savefig(os.path.join(RAIZ, "resultados", "oe3", "figuras", "a4_muestra_tipo_placa.png"), dpi=90)
