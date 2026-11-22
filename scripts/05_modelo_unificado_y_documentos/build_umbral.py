"""Genera umbralUnificado.ipynb: umbral de decision por region del modelo unificado (sin GPU, sin usar la prueba)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Umbral de decision por region del modelo unificado

**Objetivo especifico 2 · Fase 3 — Actividad 13, segunda iteracion: ajuste del umbral (antes de la Actividad 14).**

Con el umbral 0,5 la mandibula casi no reconoce los casos normales (especificidad 0,09–0,29) aunque el AUC-ROC es
0,76–0,81: el modelo ordena los casos, pero el corte no le sirve. Aqui se decide, **solo con la validacion**, si
conviene otro umbral por region. No se mira la prueba.

- **Decision por region.** La region de la radiografia es un dato conocido (la parte del cuerpo examinada), no una
  prediccion: como la clase *normal* es comun a las tres regiones, la region no se puede deducir bien de las
  probabilidades en los casos normales. Dentro de la region, la probabilidad de hallazgo es `1 - p(normal)`; si
  supera el umbral, la clase es la de mayor probabilidad entre los hallazgos de esa region.
- **Umbral elegido** con el indice de Youden (maximo de sensibilidad + especificidad - 1) sobre las predicciones
  fuera de pliegue de la validacion cruzada, por modelo y region.
- **Ganancia medida sin sesgo:** el umbral se elige con 4 pliegues y se mide en el quinto, rotando; IC95 por
  bootstrap estratificado.
- **Regla:** se adopta el umbral nuevo si la ganancia media en exactitud balanceada es de al menos 0,02; si no, se
  deja 0,5.
- **Comprobacion informativa** en la validacion de los modelos finales (semillas 42–44), que no se usa para elegir.
- Salida: `tesis_modelos/unificado/umbrales.json`, que la Actividad 14 aplica sin cambios a la prueba.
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
FINAL = os.path.join(UNI, "final")
SALIDA = os.path.join(UNI, "analisis")
os.makedirs(SALIDA, exist_ok=True)
CORPUS_CSV = os.path.join(RAIZ, "tesis_corpus", "v2", "corpus_v2.csv")
CLASES = ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]
HALLAZGOS = {"rodilla": [1, 2], "cadera": [3], "mandibula": [4]}
ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
REGIONES = {"rodilla": "Rodilla — baja masa ósea vs. normal", "cadera": "Cadera — fractura vs. normal",
            "mandibula": "Mandíbula — lesión vs. normal"}
ETIQUETAS = {"rodilla": ["Normal", "Baja masa ósea"], "cadera": ["Normal", "Fractura"], "mandibula": ["Normal", "Lesión"]}
GANANCIA_MIN = 0.02
N_BOOT = 2000
print("Validacion cruzada:", CV)
''')

code(r'''
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import balanced_accuracy_score, roc_curve, roc_auc_score, confusion_matrix

C = pd.read_csv(CORPUS_CSV, dtype=str)
INFO = C.set_index(C["dataset"] + "::" + C["path"])[["region", "dataset", "clase_unificada"]]


def leer(npz):
    pz = np.load(npz, allow_pickle=True)
    d = INFO.loc[pz["claves"]].reset_index(drop=True)
    d["y"] = d["clase_unificada"].map(CLASES.index)
    d[["p_" + c for c in CLASES]] = pz["proba"]
    d["hallazgo"] = (d["y"] != 0).astype(int)
    d["puntaje"] = 1 - d["p_normal"]
    return d


P = []
for f in sorted(glob.glob(os.path.join(CV, "res__cv__*.json"))):
    r = json.load(open(f, encoding="utf-8"))
    d = leer(os.path.join(CV, "pred__%s.npz" % r["cfg"]["nombre"]))
    d["modelo"], d["pliegue"] = r["cfg"]["arq"], int(r["cfg"]["nombre"].rsplit("__p", 1)[1])
    P.append(d)
P = pd.concat(P, ignore_index=True)
MODELOS = [m for m in ORDEN if m in set(P["modelo"])]
print("Predicciones fuera de pliegue:", len(P), "| modelos:", len(MODELOS))
print(P[P.modelo == MODELOS[0]].groupby(["region", "clase_unificada"]).size().to_string())
''')

code(r'''
# ---------- Umbral de Youden y ganancia medida en el pliegue que queda afuera ----------
def youden(y, s):
    fpr, tpr, thr = roc_curve(y, s)
    i = int(np.argmax(tpr - fpr))
    return float(min(thr[i], 1.0))


def ba(y, s, t):
    return balanced_accuracy_score(y, (s >= t).astype(int))


def sens_esp(y, s, t):
    pr = (s >= t).astype(int)
    return float(pr[y == 1].mean()), float(1 - pr[y == 0].mean())


rng = np.random.default_rng(2026)
filas = []
for m in MODELOS:
    for reg in REGIONES:
        u = P[(P.modelo == m) & (P.region == reg)]
        y, s, k = u["hallazgo"].values, u["puntaje"].values, u["pliegue"].values
        # umbral elegido con los otros 4 pliegues, aplicado al pliegue que queda afuera
        t_fuera = np.empty(len(u))
        gan_pl = []
        for kk in np.unique(k):
            t = youden(y[k != kk], s[k != kk])
            t_fuera[k == kk] = t
            gan_pl.append(ba(y[k == kk], s[k == kk], t) - ba(y[k == kk], s[k == kk], 0.5))
        pr_nuevo, pr_base = (s >= t_fuera).astype(int), (s >= 0.5).astype(int)
        # bootstrap estratificado por clase de la diferencia de exactitud balanceada
        i0, i1 = np.where(y == 0)[0], np.where(y == 1)[0]
        boot = []
        for _ in range(N_BOOT):
            ii = np.concatenate([rng.choice(i0, len(i0)), rng.choice(i1, len(i1))])
            boot.append(balanced_accuracy_score(y[ii], pr_nuevo[ii]) - balanced_accuracy_score(y[ii], pr_base[ii]))
        t_final = youden(y, s)
        se05, sp05 = sens_esp(y, s, 0.5)
        sef, spf = sens_esp(y, s, t_final)
        gan = float(np.mean(gan_pl))
        filas.append({"modelo": m, "region": reg, "n_normales": int((y == 0).sum()), "n_hallazgos": int((y == 1).sum()),
                      "auc_roc": roc_auc_score(y, s), "ba_05": ba(y, s, 0.5), "sens_05": se05, "esp_05": sp05,
                      "ganancia_fuera": gan, "ic_inf": float(np.percentile(boot, 2.5)), "ic_sup": float(np.percentile(boot, 97.5)),
                      "umbrales_por_pliegue": [round(float(x), 3) for x in sorted(set(t_fuera))],
                      "umbral_youden": t_final, "adopta": gan >= GANANCIA_MIN,
                      "ba_youden_en_muestra": ba(y, s, t_final), "sens_youden": sef, "esp_youden": spf})
U = pd.DataFrame(filas)
U["umbral"] = np.where(U["adopta"], U["umbral_youden"], 0.5)
U.to_csv(os.path.join(SALIDA, "umbrales_por_region.csv"), index=False)
with pd.option_context("display.width", 250, "display.max_columns", 30):
    print(U[["modelo", "region", "n_normales", "auc_roc", "ba_05", "sens_05", "esp_05", "ganancia_fuera", "ic_inf", "ic_sup",
             "umbral_youden", "adopta", "umbral"]].round(3).to_string(index=False))
''')

code(r'''
# ---------- Comprobacion en la validacion de los modelos finales (informativa, no se usa para elegir) ----------
UM = {(r.modelo, r.region): r.umbral for r in U.itertuples()}
fil = []
for f in sorted(glob.glob(os.path.join(FINAL, "res__final__*.json"))):
    r = json.load(open(f, encoding="utf-8"))
    d = leer(os.path.join(FINAL, "pred__%s.npz" % r["cfg"]["nombre"]))
    m = r["cfg"]["arq"]
    for reg in REGIONES:
        u = d[d.region == reg]
        y, s = u["hallazgo"].values, u["puntaje"].values
        se0, sp0 = sens_esp(y, s, 0.5)
        se1, sp1 = sens_esp(y, s, UM[(m, reg)])
        fil.append({"modelo": m, "semilla": r["cfg"]["semilla"], "region": reg, "n_normales": int((y == 0).sum()),
                    "ba_05": ba(y, s, 0.5), "ba_umbral": ba(y, s, UM[(m, reg)]), "esp_05": sp0, "esp_umbral": sp1,
                    "sens_05": se0, "sens_umbral": se1})
FV = pd.DataFrame(fil)
FV.to_csv(os.path.join(SALIDA, "umbrales_comprobacion_finales.csv"), index=False)
resu = FV.groupby(["modelo", "region"])[["n_normales", "ba_05", "ba_umbral", "sens_05", "sens_umbral", "esp_05", "esp_umbral"]].mean()
print(resu.reindex(MODELOS, level=0).round(3).to_string())
''')

code(r'''
# ---------- Efecto en las 5 clases (validacion cruzada, umbral final por region) ----------
def predecir(d, umbrales):
    """Clase final: normal si la probabilidad de hallazgo de la region no alcanza el umbral; si no, el hallazgo
    mas probable de esa region."""
    pred = np.zeros(len(d), dtype=int)
    for reg, cl in HALLAZGOS.items():
        i = (d["region"] == reg).values
        sub = d.loc[i, ["p_" + CLASES[c] for c in cl]].values
        pred[i] = np.where(d.loc[i, "puntaje"].values >= umbrales[reg], np.array(cl)[sub.argmax(1)], 0)
    return pred


cinco = []
for m in MODELOS:
    for k in sorted(P.pliegue.unique()):
        u = P[(P.modelo == m) & (P.pliegue == k)]
        b = balanced_accuracy_score(u["y"], predecir(u, {r: 0.5 for r in REGIONES}))
        n = balanced_accuracy_score(u["y"], predecir(u, {r: UM[(m, r)] for r in REGIONES}))
        cinco.append({"modelo": m, "pliegue": k, "ba5_05": b, "ba5_umbral": n})
B5 = pd.DataFrame(cinco).groupby("modelo")[["ba5_05", "ba5_umbral"]].agg(["mean", "std"]).reindex(MODELOS)
print("Exactitud balanceada de 5 clases (umbral final en muestra; referencia):")
print(B5.round(3).to_string())

json.dump({"criterio": "Youden sobre predicciones fuera de pliegue; se adopta si la ganancia fuera de pliegue >= %.2f" % GANANCIA_MIN,
           "puntaje": "1 - p(normal) dentro de la region conocida de la radiografia",
           "umbrales": {m: {reg: float(UM[(m, reg)]) for reg in REGIONES} for m in MODELOS}},
          open(os.path.join(UNI, "umbrales.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print("Guardado", os.path.join(UNI, "umbrales.json"))
''')

md("## Figuras")

code(r'''
# ---------- Matrices de confusion 2 x 2 por region: umbral 0,5 y umbral adoptado ----------
def matrices(titulo, archivo, umbral_de):
    fig, axs = plt.subplots(len(MODELOS), 3, figsize=(8.5, 15.5))
    for i, m in enumerate(MODELOS):
        for j, reg in enumerate(REGIONES):
            u = P[(P.modelo == m) & (P.region == reg)]
            t = umbral_de(m, reg)
            cm = confusion_matrix(u["hallazgo"], (u["puntaje"] >= t).astype(int), labels=[0, 1])
            cr = cm / np.maximum(cm.sum(1, keepdims=True), 1)
            ax = axs[i, j]
            ax.imshow(cr, cmap="Blues", vmin=0, vmax=1)
            for (a, b), v in np.ndenumerate(cm):
                ax.text(b, a, "%d\n(%.0f %%)" % (v, 100 * cr[a, b]), ha="center", va="center", fontsize=11,
                        color="white" if cr[a, b] > 0.6 else "#222222")
            ax.set_xticks([0, 1])
            ax.set_yticks([0, 1])
            ax.set_xticklabels(ETIQUETAS[reg], fontsize=9.5)
            ax.set_yticklabels(ETIQUETAS[reg], fontsize=9.5, rotation=90, va="center")
            sub = "umbral " + ("0,5" if t == 0.5 else ("%.4f" % t).replace(".", ","))
            ax.set_title(("\n".join(textwrap.wrap(REGIONES[reg], 22)) + "\n" if i == 0 else "") + sub, fontsize=10.5)
            if j == 0:
                ax.set_ylabel("%s\nReal" % NOMBRE[m], fontsize=11)
            if i == len(MODELOS) - 1:
                ax.set_xlabel("Predicho")
    fig.suptitle(titulo, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(os.path.join(SALIDA, archivo), dpi=150, bbox_inches="tight", facecolor="white")
    plt.show()


matrices("Modelo unificado: matrices de confusión por región con umbral 0,5\n(validación cruzada, fuera de pliegue; % por clase real)",
         "unificado_confusion_region_05.png", lambda m, r: 0.5)
matrices("Modelo unificado: matrices de confusión por región con el umbral adoptado\n(validación cruzada, fuera de pliegue; % por clase real)",
         "unificado_confusion_region_umbral.png", lambda m, r: UM[(m, r)])
''')

code(r'''
# ---------- Curvas ROC por region con el umbral 0,5 y el de Youden ----------
COL = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00"]
fig, axs = plt.subplots(2, 2, figsize=(11, 10))
axs.ravel()[-1].axis("off")
for ax, reg in zip(axs.ravel(), REGIONES):
    for m, col in zip(MODELOS, COL):
        u = P[(P.modelo == m) & (P.region == reg)]
        y, s = u["hallazgo"].values, u["puntaje"].values
        fpr, tpr, _ = roc_curve(y, s)
        ax.plot(fpr, tpr, color=col, lw=1.8, label="%s (AUC %.2f)" % (NOMBRE[m], roc_auc_score(y, s)))
        for t, mk in ((0.5, "o"), (UM[(m, reg)], "*")):
            se, sp = sens_esp(y, s, t)
            ax.scatter(1 - sp, se, marker=mk, s=60 if mk == "o" else 160, color=col, edgecolor="black", lw=0.6, zorder=4)
    ax.plot([0, 1], [0, 1], color="#999999", ls=":", lw=1)
    ax.set_title(REGIONES[reg], fontsize=12)
    ax.set_xlabel("1 − especificidad")
    ax.set_ylabel("Sensibilidad")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=10, loc="lower right", frameon=False)
fig.suptitle("Curvas ROC por región (validación cruzada)\ncírculo: umbral 0,5; estrella: umbral adoptado", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(os.path.join(SALIDA, "unificado_roc_umbral.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
''')

code(r'''
# ---------- Ganancia fuera de pliegue con IC95 ----------
fig, axs = plt.subplots(2, 2, figsize=(11, 9))
axs.ravel()[-1].axis("off")
for ax, reg in zip(axs.ravel(), REGIONES):
    u = U[U.region == reg].set_index("modelo").reindex(MODELOS)
    x = np.arange(len(MODELOS))
    ax.errorbar(x, u["ganancia_fuera"], yerr=[u["ganancia_fuera"] - u["ic_inf"], u["ic_sup"] - u["ganancia_fuera"]],
                fmt="o", color="#1f5aa6", capsize=5, ms=7)
    ax.axhline(0, color="#999999", lw=1)
    ax.axhline(GANANCIA_MIN, color="#d1495b", ls="--", lw=1.2, label="Ganancia mínima (%.2f)" % GANANCIA_MIN)
    ax.set_xticks(x)
    ax.set_xticklabels([NOMBRE[m] for m in MODELOS], rotation=25, ha="right")
    ax.set_title(REGIONES[reg], fontsize=12)
    ax.grid(axis="y", alpha=0.3)
for ax in axs[:, 0]:
    ax.set_ylabel("Ganancia en exactitud balanceada")
axs[0, 0].legend(frameon=False)
fig.suptitle("Ganancia del umbral de Youden frente a 0,5\n(elegido con 4 pliegues, medido en el quinto; IC95 por bootstrap)", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(os.path.join(SALIDA, "unificado_ganancia_umbral.png"), dpi=150, bbox_inches="tight", facecolor="white")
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
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
