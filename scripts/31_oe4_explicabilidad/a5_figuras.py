"""OE4, Actividad 5: figuras de la bitacora. Los ejemplos se eligen por regla: mejor, mediano y peor enriquecimiento."""
import json, os
import a5_localizacion as X
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
A = X.A; FIG = os.path.join(X.OE4, "figuras")
NOM = {"rodilla": "Rodilla\n(articulación)", "cadera": "Cadera\n(articulación)", "mandibula": "Mandíbula\n(lesión)"}
AZ, NA, GR = "#1c66b0", "#c47a2c", "#777777"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
R = {p["region"]: p for p in json.load(open(os.path.join(X.SAL, "resumen_localizacion.json"), encoding="utf8"))["principal"]}

fig, ax = plt.subplots(1, 2, figsize=(9.6, 2.9), sharey=True)
for a, k, ref, t in zip(ax, ("enriquecimiento", "diferencia_intercambiado"), (1, 0),
                        ("Enriquecimiento frente al área", "Diferencia con el mapa de otra radiografía\n(puntos porcentuales)")):
    for y, r in enumerate(reversed(NOM)):
        v = R[r][k]; e = 100 if ref == 0 else 1; m, lo, hi = v["valor"] * e, v["ic98"][0] * e, v["ic98"][1] * e; ok = lo > ref
        a.plot([lo, hi], [y, y], color=AZ, lw=2.4, solid_capstyle="round"); a.plot(m, y, "o", ms=9, mfc=AZ if ok else "white", mec=AZ, mew=2)
        a.text(m, y + .2, f"{m:.2f}".replace(".", ",").replace("-", "−"), ha="center", fontsize=9)
    a.axvline(ref, color=GR, ls="--", lw=1.3); a.set_xlabel(t); a.set_yticks(range(3), list(NOM.values())[::-1]); a.set_ylim(-.5, 2.6); a.grid(axis="x", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
ax[0].set_xlim(0, 4)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a5_localizacion.png"), dpi=200); plt.close(fig)

CM = LinearSegmentedColormap.from_list("c", ["#ffd9a0", "#ff7a1a", "#c81e00"]); C = X.M.prueba().set_index("ruta_armonizada", drop=False); datos = X.leer_zonas(); ej = []
fig, ax = plt.subplots(3, 6, figsize=(12, 6.3), gridspec_kw={"wspace": .04, "hspace": .22})
for i, r in enumerate(NOM):
    D = pd.read_csv(os.path.join(X.SAL, f"localizacion_{r}.csv")); z = R[r]["zona"]
    D = D[(D.zona == z) & (D.tecnica == "gradcam") & (D.particion == "prueba") & (D.hallazgo == 1)].sort_values(["enriquecimiento", "ruta_armonizada"]).reset_index(drop=True)
    I, mapas, _ = X.cargar_mapas(r)
    for j, (t, n) in enumerate((("Mejor", len(D) - 1), ("Mediano", (len(D) - 1) // 2), ("Peor", 0))):
        d = D.loc[n]; k = I.index[I.ruta_armonizada == d.ruta_armonizada][0]; f = I.loc[k]; q, _ = A.cargar(C.loc[d.ruta_armonizada]); q = q[f.y0:f.y1, f.x0:f.x1]
        m, v = mapas(k, f)["gradcam"], X.zonas(r, f, datos)[z]; ej.append({"region": r, "caso": t, "ruta_armonizada": d.ruta_armonizada, "enriquecimiento": d.enriquecimiento, "activacion": d.activacion})
        for a, con in ((ax[i, 2 * j], False), (ax[i, 2 * j + 1], True)):
            a.imshow(q, cmap="gray", vmin=0, vmax=255); a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]
            if con: a.imshow(m / m.max(), cmap=CM, vmin=0, vmax=1, alpha=.65 * m / m.max())
            a.contour(v.astype(float), [.5], colors="#00e5ff", linewidths=1.3)
        ax[i, 2 * j].set_title(f"{t}: {d.enriquecimiento:.1f}".replace(".", ","), fontsize=10, loc="left")
    ax[i, 0].set_ylabel(NOM[r], fontsize=10)
fig.savefig(os.path.join(FIG, "a5_ejemplos.png"), dpi=170, bbox_inches="tight"); plt.close(fig)
json.dump(ej, open(os.path.join(X.SAL, "ejemplos.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
