"""Genera figurasLegibles.ipynb: rehace las figuras de varios paneles de la bitacora del OE2 con menos paneles por fila y
letra mas grande, a partir de los resultados guardados (no recalcula nada)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Figuras legibles de la bitacora del OE2

Rehace, con como maximo dos o tres paneles por fila y letra mas grande, las figuras de la bitacora que tenian
muchos paneles en una sola fila. Usa los resultados que ya guardaron los notebooks de cada actividad (no
recalcula ningun experimento) y deja los PNG en `tesis_figuras_legibles/` con el numero de figura de la
bitacora. Las figuras originales se conservan en las carpetas de cada actividad.
""")

code(r'''
import os, sys, json, glob, textwrap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image
RAIZ = r"G:\Mi unidad"
SALIDA = os.path.join(RAIZ, "tesis_figuras_legibles")
V1 = os.path.join(RAIZ, "tesis_corpus", "v1")
CORPUS_LOCAL = r"C:\tesis_datos\tesis_corpus_v1"
M = os.path.join(RAIZ, "tesis_modelos")
os.makedirs(SALIDA, exist_ok=True)
plt.rcParams.update({"font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11, "xtick.labelsize": 10,
                     "ytick.labelsize": 10, "legend.fontsize": 10})
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
ORDEN = list(NOMBRE)


def guardar(fig, n):
    p = os.path.join(SALIDA, "figura_%02d.png" % n)
    fig.savefig(p, dpi=150, bbox_inches="tight", facecolor="white")
    plt.show()
    print("Figura %d ->" % n, p)
''')

md(r"""
## Figura 19 — Corpus v1 por particion y etiqueta
""")

code(r'''
C = pd.read_csv(os.path.join(V1, "corpus_v1.csv"), dtype=str)
NDS = {"mendeley_cadera": "Mendeley-cad", "mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan",
       "dentex_mandibula": "DENTEX"}
TIT = {"osteoporosis_rodilla": "Rodilla — osteoporosis", "kl_rodilla": "Rodilla (Kaggle/OAI) — grado KL",
       "fractura_fracatlas": "Cadera (FracAtlas) — fractura", "fractura_pelvixnet": "Cadera (PelviXNet) — fractura",
       "diagnostico_dental": "Mandíbula (DENTEX) — diagnóstico dental", "sin_etiqueta": "Sin etiqueta (preentrenamiento)"}
ORDEN_P = ["entrenamiento", "validacion", "prueba", "prueba_externa"]
fig, axs = plt.subplots(3, 2, figsize=(13, 14))
for ax, t in zip(axs.ravel(), TIT):
    sub = C[C["tarea"] == t]
    if t == "diagnostico_dental":
        sub = sub.assign(etiqueta=np.where(sub["etiqueta"].str.contains("Caries"), "con caries", "sin caries"))
    if t == "sin_etiqueta":
        sub = sub.assign(etiqueta=sub["dataset"].map(NDS))
    tab = pd.crosstab(sub["particion"], sub["etiqueta"]).reindex([p for p in ORDEN_P if p in set(sub["particion"])])
    tab.plot(kind="bar", stacked=True, ax=ax, width=0.7)
    ax.set_title(TIT[t])
    ax.set_xlabel("")
    ax.set_ylabel("Imágenes")
    ax.tick_params(axis="x", labelrotation=0)
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.3)
fig.suptitle("Corpus v1: imágenes por partición y etiqueta en cada tarea", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 19)
''')

md(r"""
## Figuras 21 a 23 — Variaciones del aumento por region
""")

code(r'''
sys.path.insert(0, V1)
from aumento import aumentar
POL = {"suave": {"giro": 5, "escala": 0.05, "desplazamiento": 0.05, "espejo": 0.5, "brillo": 0.05, "contraste": 0.05, "gamma": [0.95, 1.05]},
       "moderada": {"giro": 10, "escala": 0.10, "desplazamiento": 0.10, "espejo": 0.5, "brillo": 0.10, "contraste": 0.10, "gamma": [0.90, 1.10]}}
GIRO_MAND = {"suave": 3, "moderada": 5}
REG = {"rodilla": (21, ["zenodo_rodilla", "kaggle_rodilla_kl"]), "cadera": (22, ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"]),
       "mandibula": (23, ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"])}
NOMBRE_DS = {"zenodo_rodilla": "Zenodo", "kaggle_rodilla_kl": "Kaggle", "fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley-cad",
             "pelvixnet_cadera": "PelviXNet", "mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan",
             "dentex_mandibula": "DENTEX"}
for reg, (n, dss) in REG.items():
    tr = C[(C["region"] == reg) & (C["particion"] == "entrenamiento")]
    fig, axs = plt.subplots(len(dss), 5, figsize=(15, 3.3 * len(dss)))
    axs = np.atleast_2d(axs)
    for i, ds in enumerate(dss):
        r = tr[tr["dataset"] == ds].iloc[0]
        img = np.asarray(Image.open(os.path.join(CORPUS_LOCAL, r["ruta_armonizada"].replace("\\", "/"))).convert("L"))
        vistas = [("original", img)]
        for niv in ("suave", "moderada"):
            p = dict(POL[niv])
            if reg == "mandibula":
                p["giro"] = GIRO_MAND[niv]
            vistas += [("%s %d" % (niv, k + 1), aumentar(img, p, np.random.default_rng(100 + k))) for k in range(2)]
        for j, (t, v) in enumerate(vistas):
            axs[i, j].imshow(v, cmap="gray", vmin=0, vmax=255)
            axs[i, j].set_xticks([])
            axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title(t)
        axs[i, 0].set_ylabel(NOMBRE_DS[ds], fontsize=12)
    fig.suptitle("%s: imagen original y variaciones con las políticas suave y moderada" % reg.capitalize().replace("Mandibula", "Mandíbula"), fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    guardar(fig, n)
''')

md(r"""
## Figura 24 — Sondas sin aumento y con aumento
""")

code(r'''
A = pd.read_csv(os.path.join(V1, "aumento_resultados.csv"))
COND = ["sin", "suave", "moderada"]
fig, axs = plt.subplots(3, 1, figsize=(11, 15))
for ax, reg in zip(axs, ["rodilla", "cadera", "mandibula"]):
    t = A[A["region"] == reg].copy()
    t["fila"] = t["sonda"] + ": " + t["objetivo"] + " (" + t["modelo"].str.split("-").str[0] + ")"
    filas = list(dict.fromkeys(t["fila"]))
    for k, (niv, col) in enumerate(zip(COND, ["#555555", "#1f5aa6", "#d1495b"])):
        u = t[t["nivel"] == niv].set_index("fila").reindex(filas)
        y = np.arange(len(filas)) + (k - 1) * 0.25
        ax.errorbar(u["exactitud"], y, xerr=[u["exactitud"] - u["ic_inf"], u["ic_sup"] - u["exactitud"]], fmt="o", ms=5,
                    capsize=2, color=col, label={"sin": "sin aumento", "suave": "suave", "moderada": "moderada"}[niv])
    ax.set_yticks(range(len(filas)))
    ax.set_yticklabels(filas)
    ax.invert_yaxis()
    ax.set_xlim(0, 1.02)
    ax.set_title(reg.capitalize().replace("Mandibula", "Mandíbula"))
    ax.set_xlabel("Exactitud balanceada (IC95)")
    ax.grid(axis="x", alpha=0.3)
axs[0].legend(frameon=False, loc="lower left")
fig.suptitle("Sondas sin aumento y con aumento (entrenadas con originales; huella con imágenes aumentadas)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 24)
''')

md(r"""
## Figura 26 — Preentrenamiento general frente a medico
""")

code(r'''
T = pd.read_csv(os.path.join(M, "cribado", "cribado_resultados.csv"))
PARES = [("ResNet50", ["resnet50", "resnet50_rin", "resnet50_xrv"]), ("DenseNet121", ["densenet121", "densenet121_rin", "densenet121_xrv"]),
         ("InceptionV3", ["inception_v3", "inception_v3_rin"]), ("ViT-B/14", ["dinov2_vitb14", "rad_dino"])]
PREENT = {"resnet50": "ImageNet", "densenet121": "ImageNet", "inception_v3": "ImageNet", "dinov2_vitb14": "DINOv2 (natural)",
          "resnet50_rin": "RadImageNet", "densenet121_rin": "RadImageNet", "inception_v3_rin": "RadImageNet",
          "resnet50_xrv": "Rayos X de tórax", "densenet121_xrv": "Rayos X de tórax", "rad_dino": "RAD-DINO (rayos X)"}
PANELES = [("osteoporosis (3 clases)", "Rodilla — osteoporosis (3 clases)", 1 / 3), ("KL 0-4 (control positivo)", "Rodilla (Kaggle/OAI) — grado KL", 0.2),
           ("fractura FracAtlas", "Cadera (FracAtlas) — fractura", 0.5), ("DENTEX: diente retenido", "Mandíbula (DENTEX) — diente retenido", 0.5)]
filas = []
for arq, cl in PARES:
    filas += [(arq, c) for c in cl] + [None]
filas = filas[:-1]
ypos = {f: i for i, f in enumerate(filas) if f}
fig, axs = plt.subplots(2, 2, figsize=(14, 11), sharey=True)
for ax, (obj, tit, azar) in zip(axs.ravel(), PANELES):
    u = T[T["objetivo"] == obj].set_index("clave")
    for (arq, c), y in ypos.items():
        med = PREENT[c] not in ("ImageNet", "DINOv2 (natural)")
        r = u.loc[c]
        ax.errorbar(r["exactitud"], y, xerr=[[r["exactitud"] - r["ic_inf"]], [r["ic_sup"] - r["exactitud"]]], fmt="s" if med else "o",
                    ms=7, color="#d1495b" if med else "#1f5aa6", capsize=3, lw=1.4)
    ax.axvline(azar, color="#888888", ls="--", lw=1)
    ax.set_title(tit)
    ax.set_xlabel("Exactitud balanceada (IC95)")
    ax.grid(axis="x", alpha=0.3)
for ax in axs[:, 0]:
    ax.set_yticks(list(ypos.values()))
    ax.set_yticklabels(["%s · %s" % (a, PREENT[c]) for a, c in ypos])
axs[0, 0].invert_yaxis()
h = [plt.Line2D([], [], marker="o", ls="", color="#1f5aa6", label="preentrenamiento general"),
     plt.Line2D([], [], marker="s", ls="", color="#d1495b", label="preentrenamiento médico"),
     plt.Line2D([], [], ls="--", color="#888888", label="azar")]
fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.55, -0.01))
fig.suptitle("Misma arquitectura, distinto preentrenamiento: sondas lineales sobre modelos congelados", fontsize=14)
fig.tight_layout(rect=(0, 0.04, 1, 0.97))
guardar(fig, 26)
''')

md(r"""
## Figuras 27 y 28 — Estrategias de modelado (Actividad 11)
""")

code(r'''
A11 = os.path.join(M, "a11")
R11 = pd.read_csv(os.path.join(A11, "a11_resultados.csv"))
EST = ["E2", "E1", "E3", "E4"]
COL_E = {"E1": "#7a7a7a", "E2": "#1f5aa6", "E3": "#d1495b", "E4": "#e3a21a"}
MAR_E = {"E1": "o", "E2": "s", "E3": "D", "E4": "^"}
NOM_E = {"E1": "E1 por tarea", "E2": "E2 por región", "E3": "E3 general", "E4": "E4 general + ajuste"}
TAR = ["osteoporosis", "kl", "fracatlas", "pelvixnet", "dental"]
NOM_T = {"osteoporosis": "Rodilla — osteoporosis", "kl": "Rodilla (Kaggle/OAI) — grado KL", "fracatlas": "Cadera (FracAtlas) — fractura",
         "pelvixnet": "Cadera (PelviXNet) — fractura", "dental": "Mandíbula (DENTEX) — promedio"}
fig, axs = plt.subplots(2, 1, figsize=(11, 11), sharex=True)
for ax, a in zip(axs, ["resnet50", "efficientnet_b3"]):
    for k, e in enumerate(EST):
        u = R11[(R11.backbone == a) & (R11.estrategia == e)].set_index("tarea").reindex(TAR)
        y = np.arange(len(TAR)) + (k - 1.5) * 0.18
        ax.errorbar(u["exactitud"], y, xerr=[u["exactitud"] - u["ic_inf"], u["ic_sup"] - u["exactitud"]], fmt=MAR_E[e], ms=7,
                    color=COL_E[e], capsize=2, lw=1.2, label=NOM_E[e])
    ax.set_yticks(range(len(TAR)))
    ax.set_yticklabels([NOM_T[t] for t in TAR])
    ax.invert_yaxis()
    ax.set_title(NOMBRE[a])
    ax.grid(axis="x", alpha=0.3)
axs[1].set_xlabel("Exactitud balanceada en validación (IC95)")
axs[0].legend(frameon=False, loc="lower left", ncol=2)
fig.suptitle("Estrategias de modelado: exactitud por tarea en validación", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 27)

fig, axs = plt.subplots(2, 1, figsize=(11, 10), sharey=True)
for ax, a in zip(axs, ["resnet50", "efficientnet_b3"]):
    for e in EST:
        p = os.path.join(A11, "res__%s__%s.json" % (a, e))
        hs = json.load(open(p, encoding="utf-8"))["historias"]
        h = next(v for k, v in hs.items() if "osteoporosis" in k.split("+"))
        x = [f["epoca"] + (15 if e == "E4" else 0) for f in h]
        ax.plot(x, [f["val_osteoporosis"] for f in h], marker=MAR_E[e], ms=5, lw=1.8, color=COL_E[e], label=NOM_E[e])
    ax.set_title(NOMBRE[a])
    ax.set_ylabel("Osteoporosis: exactitud balanceada")
    ax.grid(alpha=0.3)
axs[1].set_xlabel("Época (E4 continúa después de las 15 de E3)")
axs[0].legend(frameon=False, ncol=2)
fig.suptitle("Exactitud de osteoporosis en validación por época y estrategia", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 28)
''')

md(r"""
## Figura 30 — Tasa de aprendizaje y epocas (Actividad 12)
""")

code(r'''
A12 = os.path.join(M, "a12")
PROTO = json.load(open(os.path.join(A12, "protocolo_a12.json"), encoding="utf-8"))["modelos"]
fig, axs = plt.subplots(3, 2, figsize=(13, 14), sharey=True)
for ax, arq in zip(axs.ravel(), ORDEN):
    for lr, col in zip([1e-4, 3e-5], ["#1f5aa6", "#d1495b"]):
        h = pd.DataFrame(json.load(open(os.path.join(A12, "res__B__%s__lr%g.json" % (arq, lr)), encoding="utf-8"))["historia"])
        ax.plot(h["epoca"], h["val_exactitud"], color=col, lw=1, alpha=0.4)
        ax.plot(h["epoca"], h["val_exactitud"].rolling(3).mean(), color=col, lw=2.2, label="tasa %g" % lr)
    ax.axvline(PROTO[arq]["epocas"], color="#888888", ls="--", lw=1)
    ax.set_title("%s (tasa %g, %d épocas)" % (NOMBRE[arq], PROTO[arq]["lr"], PROTO[arq]["epocas"]))
    ax.grid(alpha=0.3)
for ax in axs[-1]:
    ax.set_xlabel("Época")
for ax in axs[:, 0]:
    ax.set_ylabel("Osteoporosis: exactitud balanceada")
axs[0, 0].legend(frameon=False, loc="lower right")
fig.suptitle("Curvas de validación por tasa de aprendizaje (línea gruesa: media móvil de 3 épocas; discontinua: épocas elegidas)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 30)
''')

md(r"""
## Figuras 31 a 33 — Entrenamiento por tarea (Actividad 13, primera iteracion)
""")

code(r'''
A13 = os.path.join(M, "a13")
MV = pd.read_csv(os.path.join(A13, "analisis", "metricas_validacion.csv"))
TAREAS = ["osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl"]
TITULO = {"osteoporosis_bin": "Rodilla — baja masa ósea vs. normal", "fracatlas": "Cadera (FracAtlas) — fractura vs. sin fractura",
          "pelvixnet_bin": "Cadera (PelviXNet) — fractura vs. normal", "dental": "Mandíbula (DENTEX) — diagnósticos dentales",
          "kl": "Rodilla (Kaggle/OAI) — grado KL (control)"}
fig, axs = plt.subplots(3, 2, figsize=(13, 14))
for ax, t in zip(axs.ravel(), TAREAS):
    u = MV[MV.tarea == t]
    for i, a in enumerate(ORDEN):
        v = u[u.modelo == a]["exactitud_balanceada"]
        ax.scatter(np.full(len(v), i), v, s=40, color="#1f5aa6", alpha=0.75, zorder=3)
        ax.plot([i - 0.28, i + 0.28], [v.mean()] * 2, color="#d1495b", lw=2.5)
    ax.set_xticks(range(len(ORDEN)))
    ax.set_xticklabels([NOMBRE[a] for a in ORDEN], rotation=25, ha="right")
    ax.set_title(TITULO[t])
    ax.set_ylabel("Exactitud balanceada")
    ax.grid(axis="y", alpha=0.3)
axs.ravel()[-1].axis("off")
fig.suptitle("Exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media)", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.97))
guardar(fig, 31)

CM = {tuple(k.split("|")): np.array(v) for k, v in json.load(open(os.path.join(A13, "analisis", "matrices_confusion.json"))).items()}
BIN = [("osteoporosis_bin", ["Normal", "Baja masa ósea"]), ("fracatlas", ["Sin fractura", "Fractura"]), ("pelvixnet_bin", ["Normal", "Fractura"])]
fig, axs = plt.subplots(len(ORDEN), 3, figsize=(13, 24))
for j, (t, cl) in enumerate(BIN):
    for i, a in enumerate(ORDEN):
        m = CM[(t, a)] / 3.0
        mr = m / m.sum(1, keepdims=True)
        ax = axs[i, j]
        ax.imshow(mr, cmap="Blues", vmin=0, vmax=1)
        for (y, x), v in np.ndenumerate(m):
            ax.text(x, y, "%.1f\n(%.0f %%)" % (v, 100 * mr[y, x]), ha="center", va="center", fontsize=11,
                    color="white" if mr[y, x] > 0.6 else "#222222")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(cl)
        ax.set_yticklabels(cl)
        if i == 0:
            ax.set_title("\n".join(textwrap.wrap(TITULO[t], 26)))
        if j == 0:
            ax.set_ylabel("%s\nReal" % NOMBRE[a], fontsize=12)
        if i == len(ORDEN) - 1:
            ax.set_xlabel("Predicho")
fig.suptitle("Matrices de confusión en validación (casos por semilla, promedio de 3; % por clase real)", fontsize=14)
fig.tight_layout(rect=(0, 0, 1, 0.98))
guardar(fig, 32)

COL = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]
RES = {}
for f in glob.glob(os.path.join(A13, "res__*.json")):
    r = json.load(open(f, encoding="utf-8"))
    RES[(r["cfg"]["tarea"], r["cfg"]["arq"], r["cfg"]["semilla"])] = r
fig, axs = plt.subplots(len(TAREAS), 2, figsize=(13, 25))
for i, t in enumerate(TAREAS):
    for a, col in zip(ORDEN, COL):
        h = pd.concat([pd.DataFrame(r["historia"]) for (tt, aa, s), r in RES.items() if tt == t and aa == a]).groupby("epoca")[["perdida", "val_exactitud"]].mean()
        axs[i, 0].plot(h.index, h["perdida"], color=col, lw=2, label=NOMBRE[a])
        axs[i, 1].plot(h.index, h["val_exactitud"], color=col, lw=2, label=NOMBRE[a])
    axs[i, 0].set_title("%s — pérdida de entrenamiento" % TITULO[t], fontsize=11)
    axs[i, 1].set_title("%s — exactitud de validación" % TITULO[t], fontsize=11)
    for ax in axs[i]:
        ax.grid(alpha=0.3)
        ax.set_xlabel("Época")
hh, ll = axs[0, 0].get_legend_handles_labels()
fig.legend(hh, ll, loc="lower center", ncol=6, frameon=False, bbox_to_anchor=(0.5, -0.005))
fig.suptitle("Curvas de entrenamiento por tarea y modelo (media de las semillas)", fontsize=14)
fig.tight_layout(rect=(0, 0.02, 1, 0.98))
guardar(fig, 33)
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
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
