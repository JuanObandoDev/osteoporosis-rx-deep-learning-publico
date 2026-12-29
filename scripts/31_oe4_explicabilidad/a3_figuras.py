"""OE4, Actividad 3: figuras de la bitacora (caida del parecido por etapa y un ejemplo por region elegido por regla)."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
import a3_cordura as K
A, M = K.A, K.M
FIG = os.path.join(A.RAIZ, "resultados", "oe4", "figuras")
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
TEC = {"gradcam": ("Grad-CAM", "#1c66b0", "o"), "gradcam_pp": ("Grad-CAM++", "#c47a2c", "s"), "lime": ("LIME", "#2a8f6b", "^")}
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# 1. Cascada
R = pd.DataFrame(json.load(open(os.path.join(K.SAL, "resumen_cordura.json"), encoding="utf8"))["por_etapa"])
fig, ax = plt.subplots(1, 3, figsize=(10, 3.7), sharey=True)
for a, r in zip(ax, A.REGIONES):
    for (t, (n, c, mk)), dx in zip(TEC.items(), (-.09, 0, .09)):
        g = R[(R.tecnica == t) & (R.region == r)].sort_values("etapa"); x, y = g.etapa.values + dx, g.spearman_abs_mediana.values
        ic = np.array(g.ic95.tolist()); a.vlines(x, ic[:, 0], ic[:, 1], color=c, lw=1.3, alpha=.75)
        a.plot(x, y, color=c, marker=mk, ms=6.5, lw=2, label=n)
        q = g.sin_comparar.values > K.E3["max_sin_comparar"]; a.plot(x[q], y[q], mk, ms=6.5, mfc="white", mec=c, mew=1.6, zorder=5)
    a.axhline(.5, color="#777777", ls="--", lw=1.2, label="Límite del criterio (0,5)")
    a.set_ylim(0, 1); a.set_xlim(.6, 6.4); a.set_xticks(range(1, 7)); a.set_title(NOM[r]); a.grid(axis="y", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
    a.set_xlabel("Etapas con pesos al azar (6 = todo el modelo)")
ax[0].set_ylabel("Parecido con el mapa original\n(Spearman absoluto)")
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, frameon=False)
fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(os.path.join(FIG, "a3_cascada.png"), dpi=200); plt.close(fig)

# 2. Ejemplos: con hallazgo y en la muestra de LIME, la mediana (inferior) del Spearman absoluto de Grad-CAM en la etapa 6; semilla 2026
D = pd.read_csv(os.path.join(K.SAL, "comparacion_cam.csv")); m = K.muestra(); p, _ = A.modelos()
CM = LinearSegmentedColormap.from_list("c", ["#ffd9a0", "#ff7a1a", "#c81e00"])
fig, ax = plt.subplots(3, 7, figsize=(13, 5.9)); eleg = {}
for i, r in enumerate(A.REGIONES):
    L_ = m[(m.region == r) & (m.lime == 1) & (m.hallazgo == 1)].set_index("ruta_armonizada", drop=False)
    g = D[(D.region == r) & (D.tecnica == "gradcam") & (D.etapa == 6) & D.ruta_armonizada.isin(L_.index)]
    o = g.groupby("ruta_armonizada").spearman.apply(lambda s: s.abs().mean()).dropna().sort_values(); k = o.index[(len(o) - 1) // 2]; eleg[r] = k
    q, caja = A.cargar(next(L_.loc[[k]].itertuples(index=False))); y0, y1, x0, x1 = caja; img = q[y0:y1, x0:x1]
    zc, zl = np.load(os.path.join(M.SAL, f"cam_{r}.npz")), np.load(os.path.join(M.SAL, f"lime_{r}.npz")); j = zc["ruta"].tolist().index(k)
    seg = zl["segmentos"][j][y0:y1, x0:x1].astype(int); w0 = zl["pesos"][j][:seg.max() + 1]
    w1 = next(d["pesos"] for d in map(json.loads, open(os.path.join(K.SAL, f"lime_{r}.jsonl"), encoding="utf8")) if (d["ruta_armonizada"], d["semilla"], d["etapa"]) == (k, 2026, 6))
    mod = next(K.cascada(p.config[r]["modelo"], p.config[r]["arq"], 2026, (6,)))[1]; gc, pp, *_ = M.cams(mod, p.config[r]["arq"], q)
    V = [None, M.mapa_cam(zc["gradcam"][j], caja), M.mapa_cam(gc, caja), M.mapa_cam(zc["gradcam_pp"][j], caja), M.mapa_cam(pp, caja), M.mapa_lime(seg, w0), M.mapa_lime(seg, w1)]
    for c, z in enumerate(V):
        a = ax[i, c]; a.imshow(img, cmap="gray", vmin=0, vmax=255); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values(): s.set_visible(False)
        if z is not None and z.max() > 0: a.imshow(z / z.max(), cmap=CM, vmin=0, vmax=1, alpha=.65 * z / z.max())
        if i == 0: a.set_title("Radiografía" if c == 0 else list(TEC.values())[(c - 1) // 2][0] + ("\nentrenado" if c % 2 else "\npesos al azar"), fontsize=10)
    ax[i, 0].set_ylabel(NOM[r], fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a3_ejemplos.png"), dpi=170); plt.close(fig)
json.dump(eleg, open(os.path.join(K.SAL, "ejemplos.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); print(eleg)
