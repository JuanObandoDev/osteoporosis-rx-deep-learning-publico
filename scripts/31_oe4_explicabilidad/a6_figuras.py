"""OE4, Actividad 6: figuras de la bitacora (fidelidad y AUC al tapar el hueso o el fondo)."""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OE4 = os.path.join(RAIZ, "resultados", "oe4"); FIG = os.path.join(OE4, "figuras")
J = json.load(open(os.path.join(OE4, "atajos_fidelidad", "resumen_atajos_fidelidad.json"), encoding="utf8"))
AZ, NA, GR = "#1c66b0", "#c47a2c", "#777777"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
barra = lambda a, y, v, c, m, t: a.errorbar(v[0], y, xerr=[[v[0] - v[1]], [v[2] - v[0]]], fmt=m, ms=7, color=c, lw=1.8, label=t)

fig, ax = plt.subplots(1, 3, figsize=(10, 3.1), sharey=True, sharex=True)
for a, (r, n) in zip(ax, {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}.items()):
    for y, t in enumerate(("lime", "gradcam_pp", "gradcam")):
        q = next(f for f in J["fidelidad"] if (f["region"], f["particion"], f["hallazgo"], f["tecnica"]) == (r, "prueba", 1, t))["mediana"]
        for d, k, c, m, l in ((.2, "caida_activa", AZ, "o", "Zona más activa"), (0, "caida_control", NA, "s", "Al azar, con cambio similar"), (-.2, "caida_azar", GR, "D", "Al azar")): barra(a, y + d, q[k], c, m, l if y == 0 else None)
    a.axvline(0, color="#999999", lw=1); a.set_yticks(range(3), ["LIME", "Grad-CAM++", "Grad-CAM"]); a.set_title(n); a.set_xlabel("Caída de la evidencia de hallazgo"); a.grid(axis="x", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, .09, 1, 1)); fig.savefig(os.path.join(FIG, "a6_fidelidad.png"), dpi=200); plt.close(fig)

fig, a = plt.subplots(figsize=(7.4, 3)); G = [("rodilla", "prueba", "Rodilla, interna"), ("rodilla", "prueba_externa", "Rodilla, externa"), ("cadera", "prueba", "Cadera")]
for y, (r, g, n) in enumerate(reversed(G)):
    q = next(f for f in J["tapar_hueso"] if (f["region"], f["grupo"]) == (r, g))
    for d, k, c, m, l in ((.2, "auc_original", "#111111", "D", "Imagen completa"), (0, "auc_solo_hueso", AZ, "o", "Solo el hueso"), (-.2, "auc_sin_hueso", NA, "s", "Hueso tapado")): barra(a, y + d, q[k], c, m, l if y == 0 else None)
a.axvline(.5, color=GR, ls="--", lw=1.3); a.set_yticks(range(3), [n for *_, n in reversed(G)]); a.set_xlim(.2, 1.02); a.set_xlabel("AUC (0,5 = azar)"); a.grid(axis="x", color="#e6e6e6", lw=.8); a.set_axisbelow(True)
h, l = a.get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, .09, 1, 1)); fig.savefig(os.path.join(FIG, "a6_tapar_hueso.png"), dpi=200); plt.close(fig)
