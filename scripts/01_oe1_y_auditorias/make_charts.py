# -*- coding: utf-8 -*-
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

OUT_DIR = r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\a1029603-ca56-4ef9-b240-fa932f80b470\scratchpad"

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SEC = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
BASELINE = "#c3c2b7"

BLUE = "#2a78d6"
ORANGE = "#eb6834"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "axes.edgecolor": BASELINE,
    "text.color": INK,
    "axes.labelcolor": INK_SEC,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
})

def style_axes(ax, xlabel=None):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(BASELINE)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.yaxis.grid(False)
    ax.set_axisbelow(True)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10, color=INK_SEC)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", length=0, labelsize=9.5)

# ------------------------------------------------------------------
# Chart 1 - Precision: sensibilidad y especificidad por metodo
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 3.0), dpi=300)

methods = ["Deep Learning\nsobre radiografía simple", "QCT frente a DXA"]
sens = [81.0, 92.8]
spec = [87.0, 81.2]

y = [0, 1]
h = 0.32
ax.barh([p + h/2 for p in y], sens, height=h, color=BLUE, label="Sensibilidad",
        edgecolor=SURFACE, linewidth=1.5)
ax.barh([p - h/2 for p in y], spec, height=h, color=ORANGE, label="Especificidad",
        edgecolor=SURFACE, linewidth=1.5)

for p, v in zip([pp + h/2 for pp in y], sens):
    ax.text(v + 1.5, p, f"{v:.1f}%", va="center", ha="left", fontsize=9.5, color=INK)
for p, v in zip([pp - h/2 for pp in y], spec):
    ax.text(v + 1.5, p, f"{v:.1f}%", va="center", ha="left", fontsize=9.5, color=INK)

ax.set_yticks(y)
ax.set_yticklabels(methods, fontsize=10)
ax.set_xlim(0, 105)
ax.set_xlabel("Porcentaje (%)", labelpad=8)
style_axes(ax)
ax.legend(loc="upper center", frameon=False, fontsize=9.5, ncol=2,
          bbox_to_anchor=(0.5, -0.48))
ax.set_title("Desempeño diagnóstico según el método", fontsize=11.5, color=INK,
             loc="left", pad=10, fontweight="bold")

fig.savefig(OUT_DIR + r"\chart1_precision.png", facecolor=SURFACE, bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------
# Chart 2 - Oportunidad: barreras organizacionales
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 3.0), dpi=300)

labels = [
    "No adherencia\ndel paciente",
    "Preocupación del médico\npor el costo",
    "Restricciones de tiempo\nen la consulta",
    "Baja prioridad\nclínica asignada",
]
values = [63, 56, 51, 45]

order = sorted(range(len(values)), key=lambda i: values[i])
labels = [labels[i] for i in order]
values = [values[i] for i in order]

y = range(len(values))
ax.barh(y, values, height=0.55, color=BLUE, edgecolor=SURFACE, linewidth=1.5)
for p, v in zip(y, values):
    ax.text(v + 1.5, p, f"{v}%", va="center", ha="left", fontsize=10, color=INK)

ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=10)
ax.set_xlim(0, 75)
ax.set_xlabel("Porcentaje de médicos que reportan la barrera (%)")
style_axes(ax)
ax.set_title("Barreras organizacionales reportadas por los médicos",
             fontsize=11.5, color=INK, loc="left", pad=10, fontweight="bold")

fig.tight_layout()
fig.savefig(OUT_DIR + r"\chart2_oportunidad.png", facecolor=SURFACE, bbox_inches="tight")
plt.close(fig)

# ------------------------------------------------------------------
# Chart 3 - Consistencia: kappa inter/intra-observador
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=300)

bands = [
    (0.00, 0.20, "Leve", "#f4f3f0"),
    (0.20, 0.40, "Débil", "#eceae4"),
    (0.40, 0.60, "Moderada", "#f4f3f0"),
    (0.60, 0.80, "Sustancial", "#eceae4"),
    (0.80, 1.00, "Casi perfecta", "#f4f3f0"),
]
for lo, hi, name, color in bands:
    ax.axvspan(lo, hi, color=color, zorder=0)
    ax.text((lo + hi) / 2, 1.62, name, ha="center", va="bottom", fontsize=8,
             color=MUTED)

rows = [
    ("Inter-observador\n(entre distintos profesionales)", 0.347, 0.691, None),
    ("Intra-observador\n(mismo profesional, repeticiones)", 0.38, 0.47, 0.54),
]

for i, (label, lo, hi, point) in enumerate(rows):
    yv = len(rows) - 1 - i
    ax.plot([lo, hi], [yv, yv], color=BLUE, linewidth=6, solid_capstyle="round", zorder=3)
    ax.plot([lo, hi], [yv, yv], color=SURFACE, linewidth=6, solid_capstyle="round",
             zorder=2, alpha=0)
    ax.text(lo - 0.015, yv, f"{lo:.2f}", ha="right", va="center", fontsize=9, color=INK)
    if point is not None:
        ax.text((lo + hi) / 2, yv - 0.26, f"{lo:.2f}–{hi:.2f} en repeticiones",
                 ha="center", va="top", fontsize=8, color=MUTED)
        ax.scatter([point], [yv], color=ORANGE, s=55, zorder=4,
                   edgecolor=SURFACE, linewidth=1.2)
        ax.text(point, yv + 0.26, f"promedio {point:.2f}", ha="center", fontsize=8.5,
                 color=INK)
    else:
        ax.text(hi + 0.015, yv, f"{hi:.2f}", ha="left", va="center", fontsize=9, color=INK)

ax.set_yticks([len(rows) - 1 - i for i in range(len(rows))])
ax.set_yticklabels([r[0] for r in rows], fontsize=9.5)
ax.set_xlim(0, 1)
ax.set_ylim(-0.6, 1.9)
ax.set_xlabel("Coeficiente kappa")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
ax.spines["bottom"].set_color(BASELINE)
ax.tick_params(axis="y", length=0)
ax.tick_params(axis="x", length=0, labelsize=9)
ax.grid(False)
ax.set_title("Acuerdo entre observadores en la detección de osteopenia por radiografía",
             fontsize=11, color=INK, loc="left", pad=6, fontweight="bold")

fig.tight_layout()
fig.savefig(OUT_DIR + r"\chart3_consistencia.png", facecolor=SURFACE, bbox_inches="tight")
plt.close(fig)

print("Charts saved.")
