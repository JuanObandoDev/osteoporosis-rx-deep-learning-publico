"""OE4, Actividad 2: figuras de la bitacora. Las de mapas usan solo radiografias de validacion."""
import json, os
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"          # en CPU, para no estorbar a la corrida de LIME
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import a2_marcado as Z
import a2_cajas_mandibula as K
import a2_seleccion_lime as A
import a2_mapas as M
from matplotlib.colors import LinearSegmentedColormap

FIG = os.path.join(A.RAIZ, "resultados", "oe4", "figuras"); os.makedirs(FIG, exist_ok=True)
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# 1. Zonas de interes: primera placa de cada region en la lista de revision y caso mediano de mandibula
R = pd.read_csv(os.path.join(A.RAIZ, "documentos", "oe4", "revision_zonas", "lista_revision.csv")); marcas = Z.leer_marcas()
fig, ax = plt.subplots(1, 3, figsize=(10, 3.9))
for a, l, t in zip(ax, "RC", ("Rodilla", "Cadera")):
    c = next(x for x in R.codigo if x[0] == l); im = Z.vista(c, 700)
    a.imshow(Z.dibujar(im, Z.zonas(marcas[c], im.size, l))); a.set_title(t)
D = [d for d in json.load(open(K.SAL.replace(".json", "_congeladas.json"), encoding="utf8"))["radiografias"]
     if d["particion"] == "prueba" and d["proporcion_area"] > 0]
ax[2].imshow(K.par(sorted(D, key=lambda d: d["proporcion_area"])[round(.5 * (len(D) - 1))])[1]); ax[2].set_title("Mandíbula (recorte que recibe el modelo)")
for a in ax: a.axis("off")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a2_zonas.png"), dpi=170); plt.close(fig)

# 2. Eleccion de los parametros de LIME
S = pd.DataFrame(json.load(open(os.path.join(A.SAL, "seleccion.json"), encoding="utf8"))["por_region"])
fig, ax = plt.subplots(1, 3, figsize=(9.5, 3.3), sharey=True)
for a, r in zip(ax, A.REGIONES):
    for rel, c, mk, t in (("media", "#1c66b0", "o", "Relleno con la media"), ("negro", "#c47a2c", "s", "Relleno negro")):
        g = S[(S.region == r) & (S.relleno == rel)].sort_values("segmentos")
        a.plot(range(3), g.jaccard, color=c, marker=mk, ms=7, lw=2, label=t)
    a.plot(range(3), g.azar, color="#777777", ls="--", lw=1.3, label="Esperado por azar")
    a.set_xticks(range(3), g.segmentos); a.set_xlim(-.25, 2.25); a.set_ylim(0, 1); a.set_title(NOM[r]); a.set_xlabel("Segmentos pedidos"); a.grid(axis="y", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
ax[0].set_ylabel("Coincidencia entre semillas (Jaccard)")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(os.path.join(FIG, "a2_lime_validacion.png"), dpi=200); plt.close(fig)

# 3. Las tres tecnicas en la primera radiografia con hallazgo de la muestra de validacion de cada region
p, _ = A.modelos(); m = A.muestra()
E = pd.read_json(os.path.join(A.SAL, "explicaciones.jsonl"), lines=True)
E = E[(E.segmentos == M.ELEGIDA["segmentos"]) & (E.relleno == M.ELEGIDA["relleno"]) & (E.semilla == 2026)].set_index("ruta_armonizada")
CM = LinearSegmentedColormap.from_list("c", ["#ffd9a0", "#ff7a1a", "#c81e00"])
fig, ax = plt.subplots(3, 4, figsize=(9.6, 7.6))
for i, r in enumerate(A.REGIONES):
    f = next(m[(m.region == r) & (m.hallazgo == 1)].itertuples()); q, caja = A.cargar(f); y0, y1, x0, x1 = caja; img = q[y0:y1, x0:x1]
    gc, pp, *_ = M.cams(p.config[r]["modelo"], p.config[r]["arq"], q)
    seg = A.L.segmentar(np.repeat(img[..., None], 3, 2), M.ELEGIDA["segmentos"]); w = np.zeros(seg.max() + 1)
    for k, v in E.loc[f.ruta_armonizada].pesos: w[k] = v
    for j, (t, z) in enumerate((("Radiografía", None), ("Grad-CAM", M.mapa_cam(gc, caja)), ("Grad-CAM++", M.mapa_cam(pp, caja)), ("LIME", M.mapa_lime(seg, w)))):
        ax[i, j].imshow(img, cmap="gray", vmin=0, vmax=255); ax[i, j].set_xticks([]); ax[i, j].set_yticks([])
        for s in ax[i, j].spines.values(): s.set_visible(False)
        if z is not None: ax[i, j].imshow(z / z.max(), cmap=CM, vmin=0, vmax=1, alpha=.65 * z / z.max())
        if i == 0: ax[i, j].set_title(t)
    ax[i, 0].set_ylabel(NOM[r], fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a2_tecnicas_validacion.png"), dpi=170); plt.close(fig)
