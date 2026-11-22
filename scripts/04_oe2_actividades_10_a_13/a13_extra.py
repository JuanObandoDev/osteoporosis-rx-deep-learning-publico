"""Metricas adicionales de validacion de la Actividad 13 (exactitud, matrices de confusion, curvas, DENTEX por diagnostico,
tiempos) a partir de lo guardado en tesis_modelos/a13 (sin reentrenar ni tocar la prueba)."""
import os, sys, json, glob
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, confusion_matrix
sys.stdout.reconfigure(encoding="utf-8")
A13 = r"G:/Mi unidad/tesis_modelos/a13"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
C = pd.read_csv(r"G:/Mi unidad/tesis_corpus/v1/corpus_v1.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
ETQ = dict(zip(C["clave"], C["etiqueta"]))
ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
TAREAS = ["osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl"]
TIT = {"osteoporosis_bin": "Rodilla: baja masa ósea", "fracatlas": "Cadera: FracAtlas", "pelvixnet_bin": "Cadera: PelviXNet",
       "dental": "Mandíbula: DENTEX (promedio)", "kl": "Rodilla: grado KL (control)"}
DIAG = ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"]
POS = {"osteoporosis_bin": lambda e: int(e != "normal"), "fracatlas": lambda e: int(e == "fracturada"),
       "pelvixnet_bin": lambda e: int(e != "normal")}

res = {}
for f in glob.glob(os.path.join(A13, "res__*.json")):
    r = json.load(open(f, encoding="utf-8"))
    res[(r["cfg"]["tarea"], r["cfg"]["arq"], r["cfg"]["semilla"])] = r

filas_acc, cms, dent, tiempos = [], {}, [], []
for (t, a, s), r in sorted(res.items()):
    pz = np.load(os.path.join(A13, "pred__%s.npz" % r["cfg"]["nombre"]), allow_pickle=True)
    p, claves = pz["proba"], pz["claves"]
    e = [ETQ[k] for k in claves]
    tiempos.append({"tarea": t, "modelo": a, "semilla": s, "minutos": r["minutos"], "epocas": r["cfg"]["epocas"]})
    if t in POS:
        y = np.array([POS[t](x) for x in e])
        pred = (p[:, 1] >= 0.5).astype(int)
        filas_acc.append({"tarea": t, "modelo": a, "semilla": s, "exactitud_simple": float((pred == y).mean()),
                          "exactitud_balanceada": float(balanced_accuracy_score(y, pred))})
        cms[(t, a)] = cms.get((t, a), 0) + confusion_matrix(y, pred, labels=[0, 1])
    elif t == "kl":
        y = np.array([int(x) for x in e])
        filas_acc.append({"tarea": t, "modelo": a, "semilla": s, "exactitud_simple": float((p.argmax(1) == y).mean()),
                          "exactitud_balanceada": float(balanced_accuracy_score(y, p.argmax(1)))})
    else:
        Y = np.array([[d in x.split(";") for d in DIAG] for x in e]).astype(int)
        accs = []
        for j, dg in enumerate(DIAG):
            pr = (p[:, j] >= 0.5).astype(int)
            accs.append((pr == Y[:, j]).mean())
            dent.append({"modelo": a, "semilla": s, "diagnostico": dg, "prevalencia": Y[:, j].mean(),
                         "exactitud_simple": (pr == Y[:, j]).mean(), "exactitud_balanceada": balanced_accuracy_score(Y[:, j], pr),
                         "auc": roc_auc_score(Y[:, j], p[:, j])})
        filas_acc.append({"tarea": t, "modelo": a, "semilla": s, "exactitud_simple": float(np.mean(accs)),
                          "exactitud_balanceada": float(np.mean([x["exactitud_balanceada"] for x in dent[-4:]]))})

ACC = pd.DataFrame(filas_acc)
ACC.to_csv(os.path.join(OUT, "a13_exactitud.csv"), index=False)
DEN = pd.DataFrame(dent)
DEN.to_csv(os.path.join(OUT, "a13_dentex_diagnostico.csv"), index=False)
TIE = pd.DataFrame(tiempos)
TIE.to_csv(os.path.join(OUT, "a13_tiempos.csv"), index=False)
json.dump({"%s|%s" % k: v.tolist() for k, v in cms.items()}, open(os.path.join(OUT, "a13_confusion.json"), "w"))
print(ACC.groupby(["tarea", "modelo"])[["exactitud_simple", "exactitud_balanceada"]].mean().round(3))
print(DEN.groupby(["diagnostico", "modelo"])[["prevalencia", "exactitud_balanceada", "auc"]].mean().round(3))
print(TIE.groupby(["modelo", "tarea"])["minutos"].mean().unstack().round(1))

# ---------- Figura: curvas de entrenamiento (media de las semillas) ----------
COL = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]          # Okabe-Ito (seguro para daltonismo)
fig, axs = plt.subplots(2, len(TAREAS), figsize=(16, 6.2))
for j, t in enumerate(TAREAS):
    for a, col in zip(ORDEN, COL):
        hs = [pd.DataFrame(r["historia"]) for (tt, aa, s), r in res.items() if tt == t and aa == a]
        if not hs:
            continue
        h = pd.concat(hs).groupby("epoca")[["perdida", "val_exactitud"]].mean()
        axs[0, j].plot(h.index, h["perdida"], color=col, lw=1.5, label=NOMBRE[a])
        axs[1, j].plot(h.index, h["val_exactitud"], color=col, lw=1.5, label=NOMBRE[a])
    axs[0, j].set_title(TIT[t], fontsize=9)
    axs[1, j].set_xlabel("Época", fontsize=8)
    for i in (0, 1):
        axs[i, j].grid(alpha=0.25, linewidth=0.5)
        axs[i, j].tick_params(labelsize=7)
axs[0, 0].set_ylabel("Pérdida de entrenamiento", fontsize=8)
axs[1, 0].set_ylabel("Exactitud balanceada (validación)", fontsize=8)
h_, l_ = axs[0, 0].get_legend_handles_labels()
fig.legend(h_, l_, loc="lower center", ncol=6, fontsize=8, frameon=False, bbox_to_anchor=(0.5, -0.01))
fig.suptitle("Curvas de entrenamiento por tarea y modelo (media de las semillas)", fontsize=10)
fig.tight_layout(rect=(0, 0.04, 1, 0.97))
fig.savefig(os.path.join(OUT, "a13_curvas.png"), dpi=150, bbox_inches="tight", facecolor="white")

# ---------- Figura: matrices de confusion (validacion, promedio por semilla) ----------
BIN = [("osteoporosis_bin", ["Normal", "Baja masa"]), ("fracatlas", ["Sin fractura", "Fractura"]),
       ("pelvixnet_bin", ["Normal", "Fractura"])]
fig, axs = plt.subplots(len(BIN), len(ORDEN), figsize=(14, 7.2))
for i, (t, cl) in enumerate(BIN):
    for j, a in enumerate(ORDEN):
        m = cms[(t, a)] / 3.0
        ax = axs[i, j]
        mr = m / m.sum(1, keepdims=True)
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
            ax.set_ylabel("%s\nReal" % TIT[t].split(": ")[1], fontsize=8)
        if i == len(BIN) - 1:
            ax.set_xlabel("Predicho", fontsize=8)
fig.suptitle("Matrices de confusión en validación (casos por semilla, promedio de 3; % por fila real)", fontsize=10)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(OUT, "a13_confusion.png"), dpi=150, bbox_inches="tight", facecolor="white")
print("listo")
