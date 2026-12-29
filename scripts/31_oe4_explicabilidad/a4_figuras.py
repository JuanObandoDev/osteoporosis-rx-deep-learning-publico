"""OE4, Actividad 4: figuras de la bitacora (estabilidad de LIME y acuerdo entre tecnicas)."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAL, FIG = os.path.join(RAIZ, "resultados", "oe4", "estabilidad"), os.path.join(RAIZ, "resultados", "oe4", "figuras")
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
PAR = {"gradcam|gradcam_pp": "Grad-CAM y Grad-CAM++", "gradcam|lime": "Grad-CAM y LIME", "gradcam_pp|lime": "Grad-CAM++ y LIME"}
AZ, NA, GR = "#1c66b0", "#c47a2c", "#777777"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
R = json.load(open(os.path.join(SAL, "resumen_estabilidad.json"), encoding="utf8")); E = pd.read_csv(os.path.join(SAL, "estabilidad_lime.csv"))

fig, a = plt.subplots(figsize=(6.6, 3.6)); rng = np.random.default_rng(0)
for i, r in enumerate(NOM):
    v = E[E.region == r].jaccard.values; q = next(x for x in R["estabilidad_lime"] if x["region"] == r); m, lo, hi = q["jaccard"]
    a.scatter(i + rng.uniform(-.17, .17, len(v)), v, s=34, color=AZ, alpha=.5, lw=0, label="Una radiografía" if i == 0 else None)
    a.errorbar(i + .32, m, [[m - lo], [hi - m]], fmt="D", ms=7, color="#111111", lw=1.6, label="Media e IC95" if i == 0 else None)
    a.plot([i - .3, i + .4], [q["azar"]] * 2, color=GR, ls="--", lw=1.4, label="Esperado por azar" if i == 0 else None)
a.set_xticks(range(3), NOM.values()); a.set_xlim(-.5, 2.6); a.set_ylim(0, 1.03); a.set_ylabel("Coincidencia entre 5 semillas (Jaccard)")
a.grid(axis="y", color="#e6e6e6", lw=.8); a.set_axisbelow(True); fig.legend(loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(os.path.join(FIG, "a4_estabilidad_lime.png"), dpi=200); plt.close(fig)

A = pd.DataFrame(R["acuerdo"]); A = A[A.particion == "prueba"]
fig, ax = plt.subplots(1, 3, figsize=(10, 2.9), sharey=True)
for a, r in zip(ax, NOM):
    for y, p in enumerate(reversed(PAR)):
        g = A[(A.region == r) & (A.par == p)].iloc[0]; m, lo, hi = g.spearman
        a.plot([g.otra, m], [y, y], color="#cccccc", lw=2, zorder=1); a.plot(g.otra, y, "s", ms=7, color=NA, label="Otra radiografía" if y == 0 else None)
        a.hlines(y, lo, hi, color=AZ, lw=1.8); a.plot(m, y, "o", ms=8, color=AZ, label="Misma radiografía (IC95)" if y == 0 else None)
    a.set_yticks(range(3), list(PAR.values())[::-1]); a.set_ylim(-.5, 2.5); a.set_xlim(-.1, 1.04); a.set_title(NOM[r]); a.grid(axis="x", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
    a.set_xlabel("Spearman, mediana")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False)
fig.tight_layout(rect=(0, .1, 1, 1)); fig.savefig(os.path.join(FIG, "a4_acuerdo.png"), dpi=200); plt.close(fig)
