"""Genera resultadosEntrenamiento.ipynb (OE2 - Fase 3 - Actividad 13: analisis de los resultados de validacion)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Resultados del entrenamiento (validacion)

**Objetivo especifico 2 · Fase 3 (Modelado) · Actividad 13 — Analisis de los resultados de validacion.**

Lee lo que guardo `entrenamientoModelos` en `tesis_modelos/a13/` (metricas, probabilidades de validacion e
historias por epoca) y calcula, **solo en validacion**: exactitud y exactitud balanceada, matrices de
confusion, curvas de entrenamiento, DENTEX por diagnostico y costo de entrenamiento. No necesita GPU, no
reentrena y no usa la prueba ni la prueba externa (Actividad 14). Salidas en `tesis_modelos/a13/analisis/`.

| Tarea | Region | Que detecta el modelo | Imagenes |
|---|---|---|---|
| Rodilla — baja masa osea vs. normal | Rodilla | normal / osteopenia u osteoporosis | Zenodo y Mendeley |
| Cadera (FracAtlas) — fractura vs. sin fractura | Cadera | sin fractura / fractura | FracAtlas |
| Cadera (PelviXNet) — fractura vs. normal | Cadera | normal / fractura de cadera o pelvis | PelviXNet |
| Mandibula (DENTEX) — diagnosticos dentales | Mandibula | cuatro diagnosticos (exploratoria) | DENTEX |
| Rodilla (Kaggle/OAI) — grado KL (control) | Rodilla | grado de artrosis 0-4 | Kaggle (OAI) |
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, json, glob
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")


def buscar_raiz():
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "a13")):
            return c
    raise FileNotFoundError("No se encontro tesis_modelos/a13 en Google Drive")


RAIZ = buscar_raiz()
A13 = os.path.join(RAIZ, "tesis_modelos", "a13")
CORPUS_CSV = os.path.join(RAIZ, "tesis_corpus", "v1", "corpus_v1.csv")
SALIDA = os.path.join(A13, "analisis")
os.makedirs(SALIDA, exist_ok=True)
ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
TAREAS = ["osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl"]
TITULO = {"osteoporosis_bin": "Rodilla — baja masa ósea vs. normal",
          "fracatlas": "Cadera (FracAtlas) — fractura vs. sin fractura",
          "pelvixnet_bin": "Cadera (PelviXNet) — fractura vs. normal",
          "dental": "Mandíbula (DENTEX) — diagnósticos dentales",
          "kl": "Rodilla (Kaggle/OAI) — grado KL (control)"}
DIAG = ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"]
POSITIVA = {"osteoporosis_bin": lambda e: int(e != "normal"), "fracatlas": lambda e: int(e == "fracturada"),
            "pelvixnet_bin": lambda e: int(e != "normal")}
print("Drive:", RAIZ, "| salida:", SALIDA)
''')

code(r'''
import textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, confusion_matrix

C = pd.read_csv(CORPUS_CSV, dtype=str)
ETQ = dict(zip(C["dataset"] + "::" + C["path"], C["etiqueta"]))
RES = {}
for f in glob.glob(os.path.join(A13, "res__*.json")):
    r = json.load(open(f, encoding="utf-8"))
    RES[(r["cfg"]["tarea"], r["cfg"]["arq"], r["cfg"]["semilla"])] = r
assert len(RES) == 78, len(RES)

filas, CM, dent, tiempos = [], {}, [], []
for (t, a, s), r in sorted(RES.items()):
    pz = np.load(os.path.join(A13, "pred__%s.npz" % r["cfg"]["nombre"]), allow_pickle=True)
    p, e = pz["proba"], [ETQ[k] for k in pz["claves"]]
    tiempos.append({"tarea": t, "modelo": a, "semilla": s, "minutos": r["minutos"], "epocas": r["cfg"]["epocas"]})
    base = {"tarea": t, "modelo": a, "semilla": s}
    if t in POSITIVA:
        y = np.array([POSITIVA[t](x) for x in e])
        pred = (p[:, 1] >= 0.5).astype(int)
        filas.append({**base, "exactitud": (pred == y).mean(), "exactitud_balanceada": balanced_accuracy_score(y, pred),
                      **{k: r["final"][k] for k in ("sensibilidad", "especificidad", "f1", "auc_roc", "auc_pr", "mcc")}})
        CM[(t, a)] = CM.get((t, a), 0) + confusion_matrix(y, pred, labels=[0, 1])
    elif t == "kl":
        y = np.array([int(x) for x in e])
        filas.append({**base, "exactitud": (p.argmax(1) == y).mean(), "exactitud_balanceada": balanced_accuracy_score(y, p.argmax(1)),
                      "auc_roc": r["final"]["auc"]})
    else:
        Y = np.array([[d in x.split(";") for d in DIAG] for x in e]).astype(int)
        por = []
        for j, dg in enumerate(DIAG):
            pr = (p[:, j] >= 0.5).astype(int)
            por.append({"modelo": a, "semilla": s, "diagnostico": dg, "prevalencia": Y[:, j].mean(),
                        "exactitud": (pr == Y[:, j]).mean(), "exactitud_balanceada": balanced_accuracy_score(Y[:, j], pr),
                        "auc_roc": roc_auc_score(Y[:, j], p[:, j])})
        dent += por
        filas.append({**base, **{k: np.mean([x[k] for x in por]) for k in ("exactitud", "exactitud_balanceada", "auc_roc")}})

M = pd.DataFrame(filas)
DEN = pd.DataFrame(dent)
TIE = pd.DataFrame(tiempos)
M.to_csv(os.path.join(SALIDA, "metricas_validacion.csv"), index=False)
DEN.to_csv(os.path.join(SALIDA, "dentex_por_diagnostico.csv"), index=False)
TIE.to_csv(os.path.join(SALIDA, "tiempos.csv"), index=False)
json.dump({"%s|%s" % k: v.tolist() for k, v in CM.items()}, open(os.path.join(SALIDA, "matrices_confusion.json"), "w"))
cols = [c for c in ["exactitud", "exactitud_balanceada", "sensibilidad", "especificidad", "f1", "auc_roc", "auc_pr", "mcc"] if c in M]
with pd.option_context("display.width", 250, "display.max_columns", 30):
    print(M.groupby(["tarea", "modelo"])[cols].mean().round(3).to_string())
    print(DEN.groupby(["diagnostico", "modelo"])[["prevalencia", "exactitud_balanceada", "auc_roc"]].mean().round(3).to_string())
    print(TIE.groupby(["modelo", "tarea"])["minutos"].mean().unstack().round(1).to_string())
''')

md(r"""
## Figuras
""")

code(r'''
# ---------- Exactitud balanceada por tarea y modelo ----------
fig, axs = plt.subplots(1, len(TAREAS), figsize=(17, 4.3))
for ax, t in zip(axs, TAREAS):
    u = M[M.tarea == t]
    for i, a in enumerate(ORDEN):
        v = u[u.modelo == a]["exactitud_balanceada"]
        ax.scatter(np.full(len(v), i), v, s=18, color="#1f5aa6", alpha=0.7, zorder=3)
        ax.plot([i - 0.25, i + 0.25], [v.mean()] * 2, color="#d1495b", lw=2)
    ax.set_xticks(range(len(ORDEN)))
    ax.set_xticklabels([NOMBRE[a] for a in ORDEN], rotation=45, ha="right", fontsize=7)
    ax.set_title("\n".join(textwrap.wrap(TITULO[t], 26)), fontsize=8.5)
    ax.grid(axis="y", alpha=0.25, linewidth=0.5)
    ax.tick_params(axis="y", labelsize=7)
axs[0].set_ylabel("Exactitud balanceada (validación)", fontsize=8)
fig.suptitle("Exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "a13_validacion.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- Matrices de confusion (tareas binarias) ----------
BIN = [("osteoporosis_bin", ["Normal", "Baja masa ósea"]), ("fracatlas", ["Sin fractura", "Fractura"]),
       ("pelvixnet_bin", ["Normal", "Fractura"])]
fig, axs = plt.subplots(len(BIN), len(ORDEN), figsize=(14, 7.6))
for i, (t, cl) in enumerate(BIN):
    for j, a in enumerate(ORDEN):
        m = CM[(t, a)] / 3.0
        mr = m / m.sum(1, keepdims=True)
        ax = axs[i, j]
        ax.imshow(mr, cmap="Blues", vmin=0, vmax=1)
        for (y, x), v in np.ndenumerate(m):
            ax.text(x, y, "%.1f\n(%.0f %%)" % (v, 100 * mr[y, x]), ha="center", va="center", fontsize=7,
                    color="white" if mr[y, x] > 0.6 else "#222222")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(cl, fontsize=7)
        ax.set_yticklabels(cl if j == 0 else ["", ""], fontsize=7)
        if i == 0:
            ax.set_title(NOMBRE[a], fontsize=8)
        if j == 0:
            ax.set_ylabel("\n".join(textwrap.wrap(TITULO[t], 22)) + "\n\nReal", fontsize=7.5)
        if i == len(BIN) - 1:
            ax.set_xlabel("Predicho", fontsize=8)
fig.suptitle("Matrices de confusión en validación (casos por semilla, promedio de 3; % por clase real)", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(SALIDA, "a13_confusion.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- Curvas de entrenamiento ----------
COL = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]       # Okabe-Ito, seguro para daltonismo
fig, axs = plt.subplots(2, len(TAREAS), figsize=(17, 6.6))
for j, t in enumerate(TAREAS):
    for a, col in zip(ORDEN, COL):
        h = pd.concat([pd.DataFrame(r["historia"]) for (tt, aa, s), r in RES.items() if tt == t and aa == a])
        h = h.groupby("epoca")[["perdida", "val_exactitud"]].mean()
        axs[0, j].plot(h.index, h["perdida"], color=col, lw=1.5, label=NOMBRE[a])
        axs[1, j].plot(h.index, h["val_exactitud"], color=col, lw=1.5, label=NOMBRE[a])
    axs[0, j].set_title("\n".join(textwrap.wrap(TITULO[t], 26)), fontsize=8.5)
    axs[1, j].set_xlabel("Época", fontsize=8)
    for i in (0, 1):
        axs[i, j].grid(alpha=0.25, linewidth=0.5)
        axs[i, j].tick_params(labelsize=7)
axs[0, 0].set_ylabel("Pérdida de entrenamiento", fontsize=8)
axs[1, 0].set_ylabel("Exactitud balanceada (validación)", fontsize=8)
hh, ll = axs[0, 0].get_legend_handles_labels()
fig.legend(hh, ll, loc="lower center", ncol=6, fontsize=8, frameon=False, bbox_to_anchor=(0.5, -0.01))
fig.suptitle("Curvas de entrenamiento por tarea y modelo (media de las semillas)", fontsize=10)
fig.tight_layout(rect=(0, 0.04, 1, 0.96))
fig.savefig(os.path.join(SALIDA, "a13_curvas.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
print("Guardado en", SALIDA)
''')


def build(path):
    cells = []
    for t, s in CELLS:
        cid = uuid.uuid4().hex[:12]
        c = {"cell_type": t, "id": cid, "metadata": {"id": cid}, "source": s.splitlines(keepends=True)}
        if t == "code":
            c["execution_count"] = None
            c["outputs"] = []
        cells.append(c)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}, "colab": {"provenance": []}},
          "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
