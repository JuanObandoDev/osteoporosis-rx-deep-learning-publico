"""Genera resultadosUnificado.ipynb: analisis de la validacion cruzada del modelo unificado (sin GPU, sin usar la prueba)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Resultados del modelo unificado (validacion cruzada)

**Objetivo especifico 2 · Fase 3 — Actividad 13, segunda iteracion: analisis.**

Lee lo que guardo `modeloUnificado` en `tesis_modelos/unificado/cv/`. Cada imagen de entrenamiento + validacion se
predijo una vez, en el pliegue en que quedo afuera, asi que las metricas son fuera de pliegue y **no usan la
prueba** (Actividad 14). No necesita GPU.

- **Matriz de confusion 5 x 5 por modelo** (normal, osteopenia, osteoporosis, fractura, lesion), con todas las
  predicciones fuera de pliegue.
- **Metricas generales y para datos desbalanceados** por pliegue: exactitud, exactitud balanceada, F1 macro, MCC y
  AUC macro; y por region, la deteccion de hallazgo frente a normal.
- **Diagramas de cajas y bigotes** entre pliegues (variabilidad y valores atipicos).
- **Curvas de perdida de entrenamiento y de validacion, y su brecha**, una por modelo.
- **Tiempos** de entrenamiento y de prediccion.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, json, glob, textwrap
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")


def buscar_raiz():
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_corpus", "v2")):
            return c
    raise FileNotFoundError("No se encontro tesis_corpus/v2 en Google Drive")


RAIZ = buscar_raiz()
UNI = os.path.join(RAIZ, "tesis_modelos", os.environ.get("UNI_DIR", "unificado"))
CV = os.path.join(UNI, "cv")
SALIDA = os.path.join(UNI, "analisis")
os.makedirs(SALIDA, exist_ok=True)
CORPUS_CSV = os.path.join(RAIZ, "tesis_corpus", "v2", "corpus_v2.csv")
CLASES = ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]
NOMBRE_CLASE = {"normal": "Normal", "osteopenia": "Osteopenia", "osteoporosis": "Osteoporosis", "fractura": "Fractura",
                "lesion": "Lesión"}
ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
REGIONES = {"rodilla": "Rodilla — baja masa ósea vs. normal", "cadera": "Cadera — fractura vs. normal",
            "mandibula": "Mandíbula — lesión vs. normal"}
print("Resultados:", CV)
''')

code(r'''
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (balanced_accuracy_score, f1_score, matthews_corrcoef, roc_auc_score, confusion_matrix,
                             average_precision_score)

C = pd.read_csv(CORPUS_CSV, dtype=str)
INFO = C.set_index(C["dataset"] + "::" + C["path"])[["region", "dataset", "clase_unificada"]]
RES, PRED = {}, []
for f in sorted(glob.glob(os.path.join(CV, "res__cv__*.json"))):
    r = json.load(open(f, encoding="utf-8"))
    arq, k = r["cfg"]["arq"], int(r["cfg"]["nombre"].rsplit("__p", 1)[1])
    RES[(arq, k)] = r
    pz = np.load(os.path.join(CV, "pred__%s.npz" % r["cfg"]["nombre"]), allow_pickle=True)
    d = INFO.loc[pz["claves"]].reset_index(drop=True)
    d["modelo"], d["pliegue"], d["y"] = arq, k, d["clase_unificada"].map(CLASES.index)
    d[["p_" + c for c in CLASES]] = pz["proba"]
    d["pred"] = pz["proba"].argmax(1)
    PRED.append(d)
P = pd.concat(PRED, ignore_index=True)
MODELOS = [m for m in ORDEN if m in set(P["modelo"])]
print("Corridas:", len(RES), "| modelos:", MODELOS, "| pliegues:", sorted(P["pliegue"].unique()))
print(P.groupby(["modelo", "pliegue"]).size().unstack())
''')

code(r'''
# ---------- Metricas por pliegue ----------
def binaria_region(u, reg):
    """Hallazgo (cualquier clase distinta de normal) frente a normal, dentro de la region; se usa la probabilidad de
    no-normal y el umbral 0,5."""
    y = (u["y"] != 0).astype(int).values
    p = 1 - u["p_normal"].values
    pred = (p >= 0.5).astype(int)
    tp, tn = int(((pred == 1) & (y == 1)).sum()), int(((pred == 0) & (y == 0)).sum())
    fp, fn = int(((pred == 1) & (y == 0)).sum()), int(((pred == 0) & (y == 1)).sum())
    return {"%s_exactitud_balanceada" % reg: balanced_accuracy_score(y, pred), "%s_sensibilidad" % reg: tp / max(tp + fn, 1),
            "%s_especificidad" % reg: tn / max(tn + fp, 1), "%s_auc_pr" % reg: average_precision_score(y, p),
            "%s_auc_roc" % reg: roc_auc_score(y, p) if 0 < y.sum() < len(y) else np.nan}


filas = []
for (m, k), u in P.groupby(["modelo", "pliegue"]):
    y, pr = u["y"].values, u["pred"].values
    proba = u[["p_" + c for c in CLASES]].values
    fila = {"modelo": m, "pliegue": k, "exactitud": float((y == pr).mean()), "exactitud_balanceada": balanced_accuracy_score(y, pr),
            "f1_macro": f1_score(y, pr, average="macro"), "mcc": matthews_corrcoef(y, pr),
            "auc_macro": roc_auc_score(y, proba, multi_class="ovr", average="macro", labels=list(range(5))),
            "confusiones_entre_regiones": float(np.mean([CLASES[a] not in {"rodilla": ["normal", "osteopenia", "osteoporosis"],
                                                                        "cadera": ["normal", "fractura"],
                                                                        "mandibula": ["normal", "lesion"]}[r]
                                                         for a, r in zip(pr, u["region"])]))}
    for reg in REGIONES:
        fila.update(binaria_region(u[u["region"] == reg], reg))
    filas.append(fila)
F = pd.DataFrame(filas)
F.to_csv(os.path.join(SALIDA, "metricas_por_pliegue.csv"), index=False)
cols = ["exactitud", "exactitud_balanceada", "f1_macro", "mcc", "auc_macro", "confusiones_entre_regiones"] + \
       ["%s_exactitud_balanceada" % r for r in REGIONES]
resumen = F.groupby("modelo")[cols].agg(["mean", "std"]).reindex(MODELOS).round(3)
resumen.to_csv(os.path.join(SALIDA, "resumen_validacion_cruzada.csv"))
with pd.option_context("display.width", 260, "display.max_columns", 40):
    print(resumen.to_string())


def atipicos(v):
    q1, q3 = np.percentile(v, [25, 75])
    return [x for x in v if x < q1 - 1.5 * (q3 - q1) or x > q3 + 1.5 * (q3 - q1)]


print("\nPliegues atipicos (regla de 1,5 x rango intercuartil) en la exactitud balanceada:")
for m in MODELOS:
    v = F[F.modelo == m]["exactitud_balanceada"].values
    print("  %-16s %s" % (NOMBRE[m], [round(float(x), 3) for x in atipicos(v)] or "ninguno"))
''')

md(r"""
## Figuras
""")

code(r'''
# ---------- Cajas y bigotes ----------
PANELES = [("exactitud_balanceada", "Exactitud balanceada (5 clases)"), ("f1_macro", "F1 macro (5 clases)"),
           ("rodilla_exactitud_balanceada", REGIONES["rodilla"]), ("cadera_exactitud_balanceada", REGIONES["cadera"]),
           ("mandibula_exactitud_balanceada", REGIONES["mandibula"]), ("mcc", "MCC (5 clases)")]
fig, axs = plt.subplots(3, 2, figsize=(10, 11))
for ax, (col, tit) in zip(axs.ravel(), PANELES):
    datos = [F[F.modelo == m][col].values for m in MODELOS]
    ax.boxplot(datos, showmeans=True, widths=0.55, meanprops={"marker": "D", "markerfacecolor": "#d1495b", "markeredgecolor": "#d1495b", "markersize": 6})
    for i, v in enumerate(datos, 1):
        ax.scatter(np.full(len(v), i) + np.linspace(-0.12, 0.12, len(v)), v, s=22, color="#1f5aa6", alpha=0.75, zorder=3)
    ax.set_xticks(range(1, len(MODELOS) + 1))
    ax.set_xticklabels([NOMBRE[m] for m in MODELOS], rotation=25, ha="right", fontsize=10)
    ax.set_title(tit, fontsize=12)
    ax.grid(axis="y", alpha=0.3)
    ax.tick_params(axis="y", labelsize=10)
fig.suptitle("Modelo unificado: validación cruzada de 5 pliegues\n(puntos: pliegues; rombo: media)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(SALIDA, "unificado_cajas.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- Matriz de confusion 5 x 5 por modelo (predicciones fuera de pliegue) ----------
fig, axs = plt.subplots(3, 2, figsize=(10, 14.5))
for ax, m in zip(axs.ravel(), MODELOS):
    u = P[P.modelo == m]
    cm = confusion_matrix(u["y"], u["pred"], labels=list(range(5)))
    cr = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    ax.imshow(cr, cmap="Blues", vmin=0, vmax=1)
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, "%d\n(%.0f %%)" % (v, 100 * cr[i, j]), ha="center", va="center", fontsize=10,
                color="white" if cr[i, j] > 0.55 else "#222222")
    ax.set_xticks(range(5))
    ax.set_yticks(range(5))
    ax.set_xticklabels([NOMBRE_CLASE[c] for c in CLASES], rotation=30, ha="right", fontsize=10)
    ax.set_yticklabels([NOMBRE_CLASE[c] for c in CLASES], fontsize=10)
    ax.set_xlabel("Predicho", fontsize=10)
    ax.set_ylabel("Real", fontsize=10)
    ax.set_title("%s — exactitud balanceada %s" % (NOMBRE[m], ("%.3f" % balanced_accuracy_score(u["y"], u["pred"])).replace(".", ",")), fontsize=12)
fig.suptitle("Modelo unificado: matriz de confusión por modelo\n(validación cruzada, fuera de pliegue; % por clase real)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(SALIDA, "unificado_confusion.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- Curvas de perdida y brecha, una por modelo (media de los pliegues, franja = minimo y maximo) ----------
fig, axs = plt.subplots(3, 2, figsize=(10, 11), sharey=True)
for ax, m in zip(axs.ravel(), MODELOS):
    H = pd.concat([pd.DataFrame(RES[(mm, k)]["historia"]).assign(pliegue=k) for (mm, k) in RES if mm == m])
    g = H.groupby("epoca")
    for col, colr, nom in (("perdida", "#1f5aa6", "Pérdida de entrenamiento"), ("val_perdida", "#d1495b", "Pérdida de validación")):
        ax.plot(g[col].mean().index, g[col].mean(), color=colr, lw=2, label=nom)
        ax.fill_between(g[col].mean().index, g[col].min(), g[col].max(), color=colr, alpha=0.15)
    ax.fill_between(g["perdida"].mean().index, g["perdida"].mean(), g["val_perdida"].mean(), color="#e3a21a", alpha=0.18,
                    label="Brecha (validación − entrenamiento)")
    mejor = int(g["val_perdida"].mean().idxmin())
    ax.axvline(mejor, color="#888888", ls="--", lw=1)
    ax.set_title("%s (menor pérdida de validación: época %d)" % (NOMBRE[m], mejor), fontsize=11)
    ax.set_xlabel("Época", fontsize=10)
    ax.set_ylabel("Entropía cruzada", fontsize=10)
    ax.grid(alpha=0.3)
    ax.tick_params(labelsize=10)
axs[0, 0].legend(fontsize=10, frameon=False)
fig.suptitle("Modelo unificado: pérdida de entrenamiento y de validación por época\n(validación cruzada; franja: mínimo y máximo de los pliegues)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.96))
fig.savefig(os.path.join(SALIDA, "unificado_curvas.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()

BR = []
for m in MODELOS:
    H = pd.concat([pd.DataFrame(RES[(mm, k)]["historia"]) for (mm, k) in RES if mm == m]).groupby("epoca").mean(numeric_only=True)
    BR.append({"modelo": m, "epoca_min_val_perdida": int(H["val_perdida"].idxmin()), "val_perdida_min": H["val_perdida"].min(),
               "val_perdida_final": H["val_perdida"].iloc[-1], "brecha_final": H["brecha"].iloc[-1],
               "perdida_entrenamiento_final": H["perdida"].iloc[-1]})
BR = pd.DataFrame(BR)
BR.to_csv(os.path.join(SALIDA, "brecha.csv"), index=False)
print(BR.round(3).to_string(index=False))
''')

code(r'''
# ---------- Tiempos ----------
T = pd.DataFrame([{"modelo": m, "pliegue": k, "min_entrenamiento": r["tiempos"]["min_entrenamiento"],
                   "ms_por_imagen_prediccion": r["tiempos"]["ms_por_imagen_prediccion"], "epocas": r["cfg"]["epocas"],
                   "gpu": r.get("gpu", "")} for (m, k), r in RES.items()])
TT = T.groupby("modelo").agg(epocas=("epocas", "first"), min_entrenamiento=("min_entrenamiento", "mean"),
                             min_entrenamiento_sd=("min_entrenamiento", "std"), ms_por_imagen=("ms_por_imagen_prediccion", "mean"),
                             gpu=("gpu", "first")).reindex(MODELOS)
TT.to_csv(os.path.join(SALIDA, "tiempos.csv"))
print(TT.round(2).to_string())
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
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
