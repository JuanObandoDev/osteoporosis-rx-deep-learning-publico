"""Figuras propias para la propuesta v3 (reemplazan las figuras generadas con IA)."""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
from PIL import Image

SP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SP, "fig_prop")
os.makedirs(OUT, exist_ok=True)
LOCAL = r"C:/tesis_datos/tesis_corpus_v2"
C = pd.read_csv(r"G:/Mi unidad/tesis_corpus/v2/corpus_v2.csv", dtype=str)
AZUL, ROJO, GRIS = "#1f5aa6", "#c0392b", "#555555"


def imagen(dataset, clase, k=0):
    u = C[(C.dataset == dataset) & (C.clase_unificada == clase)].sort_values("ruta_armonizada")
    return np.array(Image.open(os.path.join(LOCAL, u.iloc[k].ruta_armonizada)).convert("L"))


# ---------- Figura 1: aprendizaje profundo (representacion jerarquica) ----------
fig, ax = plt.subplots(figsize=(11, 3.6))
ax.axis("off")
ax.set_xlim(0, 11)
ax.set_ylim(-0.5, 3.6)
ax.imshow(imagen("mendeley_rodilla", "osteoporosis", 2), cmap="gray", extent=(0.1, 1.9, 0.7, 3.1))
ax.text(1.0, 0.35, "Radiografía\n(entrada)", ha="center", va="center", fontsize=10)
cajas = [(2.5, "Capas\niniciales", "bordes y\ncontrastes"), (4.4, "Capas\nintermedias", "texturas y\ntrabeculado"),
         (6.3, "Capas\nprofundas", "formas y\nestructuras"), (8.2, "Clasificador", "probabilidad\npor clase")]
for x, t, s in cajas:
    ax.add_patch(FancyBboxPatch((x, 1.0), 1.6, 1.8, boxstyle="round,pad=0.05", fc="#eaf1fb", ec=AZUL, lw=1.5))
    ax.text(x + 0.8, 2.35, t, ha="center", va="center", fontsize=9.5, weight="bold", color=AZUL)
    ax.text(x + 0.8, 1.45, s, ha="center", va="center", fontsize=9)
for x0, x1 in [(1.95, 2.45), (4.15, 4.35), (6.05, 6.25), (7.95, 8.15), (9.85, 10.15)]:
    ax.add_patch(FancyArrowPatch((x0, 1.9), (x1, 1.9), arrowstyle="-|>", mutation_scale=14, color=GRIS))
ax.text(10.55, 1.9, "Normal\no\nhallazgo", ha="center", va="center", fontsize=10, weight="bold")
ax.text(5.9, -0.35, "Las primeras capas aprenden patrones simples y las siguientes los combinan en representaciones más abstractas",
        ha="center", fontsize=9, style="italic", color=GRIS)
fig.savefig(os.path.join(OUT, "fig1_deep_learning.png"), dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------- Figura 2: hallazgos por region en radiografias reales del estudio ----------
pares = [("Rodilla", "mendeley_rodilla", "normal", "osteoporosis", "Osteoporosis", 1, 1),
         ("Cadera", "pelvixnet_cadera", "normal", "fractura", "Fractura", 0, 4),
         ("Mandíbula", "cluj_mandibula", "normal", "lesion", "Lesión ósea", 1, 4)]
fig, axs = plt.subplots(2, 3, figsize=(10.5, 7))
for j, (reg, ds, cn, ch, nh, kn, kh) in enumerate(pares):
    for i, (cl, tit, kk) in enumerate([(cn, "Normal", kn), (ch, nh, kh)]):
        ax = axs[i, j]
        ax.imshow(imagen(ds, cl, kk), cmap="gray")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title("%s — %s" % (reg, tit), fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2_hallazgos.png"), dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------- Figura 3: matriz de confusion y F1 ----------
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.axis("off")
ax.set_xlim(0, 10)
ax.set_ylim(0, 4.2)
celdas = [(1.2, 2.0, "VP", "verdaderos\npositivos", "#d6eadf"), (2.8, 2.0, "FN", "falsos\nnegativos", "#f6d5d1"),
          (1.2, 0.4, "FP", "falsos\npositivos", "#f6d5d1"), (2.8, 0.4, "VN", "verdaderos\nnegativos", "#d6eadf")]
for x, y, s, t, c in celdas:
    ax.add_patch(FancyBboxPatch((x, y), 1.5, 1.5, boxstyle="square,pad=0", fc=c, ec="#333333"))
    ax.text(x + 0.75, y + 1.0, s, ha="center", va="center", fontsize=15, weight="bold")
    ax.text(x + 0.75, y + 0.45, t, ha="center", va="center", fontsize=8.5)
ax.text(2.75, 3.75, "Predicción", ha="center", fontsize=10, weight="bold")
ax.text(1.95, 3.6 - 0.05, "hallazgo", ha="center", fontsize=9)
ax.text(3.55, 3.6 - 0.05, "normal", ha="center", fontsize=9)
ax.text(0.35, 1.9, "Real", ha="center", va="center", fontsize=10, weight="bold", rotation=90)
ax.text(1.0, 2.75, "hallazgo", ha="right", va="center", fontsize=9)
ax.text(1.0, 1.15, "normal", ha="right", va="center", fontsize=9)
form = [r"Precisión $=\dfrac{VP}{VP+FP}$", r"Sensibilidad $=\dfrac{VP}{VP+FN}$",
        r"$F_1 = 2\cdot\dfrac{\mathrm{precisión}\cdot\mathrm{sensibilidad}}{\mathrm{precisión}+\mathrm{sensibilidad}}$"]
for k, f in enumerate(form):
    ax.text(5.1, 3.2 - k * 1.25, f, fontsize=13, va="center")
fig.savefig(os.path.join(OUT, "fig3_f1.png"), dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------- Figura 4: CRISP-DM y objetivos especificos ----------
fig, ax = plt.subplots(figsize=(8.5, 8.5))
ax.axis("off")
ax.set_xlim(-5, 5)
ax.set_ylim(-5, 5)
fases = [("Comprensión\ndel negocio", "OE1"), ("Comprensión\nde los datos", "OE2"), ("Preparación\nde los datos", "OE2"),
         ("Modelado", "OE2"), ("Evaluación", "OE3"), ("Despliegue\n(explicabilidad)", "OE4")]
col = {"OE1": "#8e6c8a", "OE2": AZUL, "OE3": "#2e8b57", "OE4": "#d4880f"}
R = 3.3
pos = []
for k, (f, oe) in enumerate(fases):
    a = np.pi / 2 - k * 2 * np.pi / 6
    x, y = R * np.cos(a), R * np.sin(a)
    pos.append((x, y))
    ax.add_patch(Circle((x, y), 1.15, fc="white", ec=col[oe], lw=2.5))
    ax.text(x, y + 0.15, f, ha="center", va="center", fontsize=10.5)
    ax.text(x, y - 0.7, oe, ha="center", va="center", fontsize=10, weight="bold", color=col[oe])
for k in range(6):
    (x0, y0), (x1, y1) = pos[k], pos[(k + 1) % 6]
    d = np.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / d, (y1 - y0) / d
    ax.add_patch(FancyArrowPatch((x0 + ux * 1.2, y0 + uy * 1.2), (x1 - ux * 1.2, y1 - uy * 1.2), arrowstyle="-|>",
                                 mutation_scale=16, color=GRIS, connectionstyle="arc3,rad=-0.15"))
ax.add_patch(Circle((0, 0), 1.2, fc="#f2f2f2", ec=GRIS))
ax.text(0, 0, "Datos\n(corpus\nversionado)", ha="center", va="center", fontsize=10)
fig.savefig(os.path.join(OUT, "fig4_crispdm.png"), dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)
print("listo", os.listdir(OUT))
