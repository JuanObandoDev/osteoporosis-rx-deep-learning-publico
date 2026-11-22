"""Genera notebooks/oe2_fase3_modelado/diagnosticoEntrenamiento.ipynb (OE2, Actividad 13, segunda iteración)."""
import sys
import nbformat as nbf

DEST = sys.argv[1]
C = []


def md(s):
    C.append(nbf.v4.new_markdown_cell(s.strip("\n")))


def code(s):
    C.append(nbf.v4.new_code_cell(s.strip("\n")))


md(r"""
# Diagnóstico del entrenamiento del modelo unificado

**Objetivo específico 2 · Fase 3 — Actividad 13, segunda iteración.**

Análisis para entender **qué produjo** los resultados del modelo unificado (corpus v2, seis arquitecturas, cinco clases).
Solo usa las predicciones **fuera de pliegue de la validación cruzada** (semillas 2026–2030) y la **validación** de los
modelos finales (semillas 42–44). **No carga la prueba ni la prueba externa**: su evaluación pertenece al OE3.

1. Proporción efectiva de clases que ve el modelo en cada región al entrenar (pesos de muestreo jerárquicos).
2. Distribución de la probabilidad de hallazgo por región y clase real, con el umbral 0,5.
3. Calibración por región (diagrama de confiabilidad, ECE, Brier, saturación).
4. Dinámica del entrenamiento: pérdida de validación frente a AUC y exactitud balanceada por época.
5. Acuerdo entre arquitecturas y ensamble promedio.
6. Errores por fuente y casos que fallan todas las arquitecturas.
7. Representaciones aprendidas (GPU): sondas lineales y t-SNE de la penúltima capa, preentrenada frente a ajustada.

Salidas en `tesis_modelos/unificado/diagnostico`. Las partes 1–6 corren sin GPU; la 7 necesita GPU (`DIAG_GPU=0` la omite).
""")

code(r"""
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, json, glob
IN_COLAB = "google.colab" in sys.modules


def buscar_raiz():
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    if os.environ.get("TESIS_DRIVE"):
        cands.insert(0, os.environ["TESIS_DRIVE"])
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_corpus", "v2")):
            return c
    raise FileNotFoundError("No se encontro tesis_corpus/v2 en Google Drive")


RAIZ = buscar_raiz()
UNI = os.path.join(RAIZ, "tesis_modelos", os.environ.get("UNI_DIR", "unificado"))
CV, FINAL = os.path.join(UNI, "cv"), os.path.join(UNI, "final")
PESOS_UNI = os.path.join(RAIZ, "tesis_modelos", os.environ.get("UNI_PESOS", "unificado_pesos"))
SALIDA = os.path.join(UNI, "diagnostico")
os.makedirs(SALIDA, exist_ok=True)
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v2")
CORPUS_CSV = os.path.join(CORPUS, "corpus_v2.csv")
TRABAJO = os.environ.get("TESIS_TRABAJO", "/content" if IN_COLAB else r"C:\tesis_datos")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v2")
USAR_GPU = os.environ.get("DIAG_GPU", "1") == "1"
CLASES = ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]
REGIONES = ["rodilla", "cadera", "mandibula"]
NREG = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
HALL = {"rodilla": "Baja masa ósea", "cadera": "Fractura", "mandibula": "Lesión"}
ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
FUENTE = {"zenodo_rodilla": "Zenodo", "fracatlas_cadera": "FracAtlas", "pelvixnet_cadera": "PelviXNet", "cluj_mandibula": "Cluj-Napoca"}
# paleta categorica validada (orden fijo) y colores de clase
COL = dict(zip(ORDEN, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]))
C_NORMAL, C_HALL = "#2a78d6", "#eb6834"
print("Drive:", RAIZ, "| salida:", SALIDA, "| GPU:", USAR_GPU)
""")

code(r"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score, balanced_accuracy_score, brier_score_loss

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e6e5e0", "grid.linewidth": 0.6, "axes.axisbelow": True})
CORP = pd.read_csv(CORPUS_CSV, dtype=str)
INFO = CORP.set_index(CORP["dataset"] + "::" + CORP["path"])[["region", "dataset", "clase_unificada", "particion",
                                                               "ruta_armonizada", "grupo_particion"]]
assert not INFO.loc[INFO.index.duplicated()].shape[0]


def leer(npz):
    pz = np.load(npz, allow_pickle=True)
    d = INFO.loc[pz["claves"]].reset_index().rename(columns={"index": "clave"})
    d["y"] = d["clase_unificada"].map(CLASES.index)
    d[["p_" + c for c in CLASES]] = pz["proba"]
    d["hallazgo"] = (d["y"] != 0).astype(int)
    d["puntaje"] = 1 - d["p_normal"]
    return d


P, H = [], []
for f in sorted(glob.glob(os.path.join(CV, "res__cv__*.json"))):
    r = json.load(open(f, encoding="utf-8"))
    d = leer(os.path.join(CV, "pred__%s.npz" % r["cfg"]["nombre"]))
    assert set(d["particion"]) <= {"entrenamiento", "validacion"}, "la validacion cruzada no debe incluir la prueba"
    d["modelo"], d["pliegue"] = r["cfg"]["arq"], int(r["cfg"]["nombre"].rsplit("__p", 1)[1])
    P.append(d)
    h = pd.DataFrame(r["historia"]); h["modelo"], h["pliegue"] = d["modelo"].iloc[0], d["pliegue"].iloc[0]
    H.append(h)
P, H = pd.concat(P, ignore_index=True), pd.concat(H, ignore_index=True)
P["umbral"] = 0.5                                  # umbral fijo (no se ajusta por region)
P["pred"] = (P["puntaje"] >= P["umbral"]).astype(int)
P["error"] = (P["pred"] != P["hallazgo"]).astype(int)
MODELOS = [m for m in ORDEN if m in set(P["modelo"])]
print("Predicciones fuera de pliegue:", len(P), "| por modelo:", len(P) // len(MODELOS))
print(P[P.modelo == MODELOS[0]].groupby(["region", "dataset", "clase_unificada"]).size().to_string())
""")

md(r"""
## 1. Proporción efectiva de clases por región en el entrenamiento

El muestreo usa `pesos_jerarquicos`: cada una de las 5 clases recibe 1/5 de las muestras por época y, dentro de cada clase,
cada fuente que la aporta recibe la misma parte. La clase *normal* la aportan cuatro fuentes (una por región, dos en cadera),
así que cada fuente de normales recibe 1/20. Aquí se calcula, con el mismo código del entrenamiento, qué proporción de
hallazgo y normal ve el modelo **dentro de cada región**, cuántas veces se muestrea en promedio cada imagen por época y
con qué frecuencia se repite cada imagen.
""")

code(r"""
sys.path.insert(0, os.path.join(RAIZ, "tesis_modelos", "codigo"))
import entrenamiento as ent

TV = CORP[CORP["clase_unificada"].notna() & CORP["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
TR = TV[TV["particion"] == "entrenamiento"].reset_index(drop=True)      # el modelo final usa solo entrenamiento
w = ent.pesos_jerarquicos(TR["clase_unificada"].values, TR["dataset"].values)
TR["masa"] = w / w.sum()
n_epoca = len(TR)                                                        # muestras por epoca = tamano del entrenamiento
filas = []
for (reg, ds, cl), g in TR.groupby(["region", "dataset", "clase_unificada"]):
    filas.append({"region": reg, "fuente": FUENTE.get(ds, ds), "clase": cl, "imagenes": len(g),
                  "masa_por_epoca": g["masa"].sum(), "veces_por_imagen_por_epoca": g["masa"].sum() * n_epoca / len(g)})
MUESTREO = pd.DataFrame(filas)
prior = []
for reg in REGIONES:
    g = TR[TR.region == reg]
    pi = g.loc[g.clase_unificada != "normal", "masa"].sum() / g["masa"].sum()
    nat = (TV[TV.region == reg].clase_unificada != "normal").mean()
    prior.append({"region": reg, "hallazgo_en_muestreo": pi, "razon_hallazgo_normal": pi / (1 - pi),
                  "hallazgo_en_datos": nat})
PRIOR = pd.DataFrame(prior)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(MUESTREO.to_string(index=False)); print(); print(PRIOR.to_string(index=False))
MUESTREO.to_csv(os.path.join(SALIDA, "muestreo_efectivo.csv"), index=False)
PRIOR.to_csv(os.path.join(SALIDA, "prior_por_region.csv"), index=False)
""")

md(r"""
## 2. Distribución de la probabilidad de hallazgo por región y clase real

Escala logit de `1 - p(normal)` (las probabilidades se saturan cerca de 0 y 1). Línea: umbral 0,5.
""")

code(r"""
def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


fig, axs = plt.subplots(3, 1, figsize=(11, 10.5), sharex=False)
for ax, reg in zip(axs, REGIONES):
    for i, m in enumerate(MODELOS):
        d = P[(P.modelo == m) & (P.region == reg)]
        for lado, (h, col) in enumerate([(0, C_NORMAL), (1, C_HALL)]):
            v = logit(d.loc[d.hallazgo == h, "puntaje"].values)
            parts = ax.violinplot([v], positions=[i + (lado - 0.5) * 0.36], widths=0.34, showextrema=False)
            for b in parts["bodies"]:
                b.set_facecolor(col); b.set_alpha(0.55); b.set_edgecolor(col)
            ax.plot([i + (lado - 0.5) * 0.36] * 2, np.percentile(v, [25, 75]), color=col, lw=3)
    ax.axhline(0, color="#52514e", lw=0.8)
    ax.set_xticks(range(len(MODELOS))); ax.set_xticklabels([NOMBRE[m] for m in MODELOS])
    ax.set_ylabel("logit de p(hallazgo)")
    nn = P[(P.modelo == MODELOS[0]) & (P.region == reg)].hallazgo.value_counts()
    ax.set_title("%s — normal (azul, n=%d) frente a %s (naranja, n=%d); línea: umbral 0,5"
                 % (NREG[reg], nn.get(0, 0), HALL[reg].lower(), nn.get(1, 0)), fontsize=10.5, loc="left")
fig.suptitle("Probabilidad de hallazgo fuera de pliegue por región y clase real (validación cruzada)", y=1.0)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "diag_distribuciones.png"), dpi=170, bbox_inches="tight"); plt.show()

# separacion: diferencia de medianas en logit y solapamiento
sep = []
for reg in REGIONES:
    for m in MODELOS:
        d = P[(P.modelo == m) & (P.region == reg)]
        a, b = logit(d.loc[d.hallazgo == 0, "puntaje"]), logit(d.loc[d.hallazgo == 1, "puntaje"])
        sep.append({"region": reg, "modelo": m, "mediana_normal_logit": np.median(a), "mediana_hallazgo_logit": np.median(b),
                    "normales_con_p_mayor_0.5": float((d.loc[d.hallazgo == 0, "puntaje"] > 0.5).mean()),
                    "normales_con_p_mayor_0.99": float((d.loc[d.hallazgo == 0, "puntaje"] > 0.99).mean())})
SEP = pd.DataFrame(sep)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(SEP.groupby("region")[["mediana_normal_logit", "mediana_hallazgo_logit", "normales_con_p_mayor_0.5",
                                 "normales_con_p_mayor_0.99"]].agg(["min", "max"]).to_string())
""")

md(r"""
## 3. Calibración por región

Diagrama de confiabilidad de `1 - p(normal)` (10 intervalos por cuantiles, todas las arquitecturas), error de calibración
esperado (ECE), puntuación de Brier y fracción de predicciones saturadas (por debajo de 0,01 o por encima de 0,99).
""")

code(r"""
def ece(y, p, n=10):
    q = np.unique(np.quantile(p, np.linspace(0, 1, n + 1)))
    idx = np.clip(np.searchsorted(q, p, side="right") - 1, 0, len(q) - 2)
    return float(sum(abs(y[idx == k].mean() - p[idx == k].mean()) * (idx == k).mean() for k in range(len(q) - 1) if (idx == k).any()))


CAL = []
fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.6))
for ax, reg in zip(axs, REGIONES):
    ax.plot([0, 1], [0, 1], color="#8a8984", lw=1, ls="--")
    for m in MODELOS:
        d = P[(P.modelo == m) & (P.region == reg)]
        y, p = d.hallazgo.values, d.puntaje.values
        q = np.unique(np.quantile(p, np.linspace(0, 1, 11)))
        idx = np.clip(np.searchsorted(q, p, side="right") - 1, 0, len(q) - 2)
        xs = [p[idx == k].mean() for k in range(len(q) - 1) if (idx == k).any()]
        ys = [y[idx == k].mean() for k in range(len(q) - 1) if (idx == k).any()]
        ax.plot(xs, ys, marker="o", ms=4, lw=1.6, color=COL[m], label=NOMBRE[m])
        CAL.append({"region": reg, "modelo": m, "ece": ece(y, p), "brier": brier_score_loss(y, p),
                    "saturadas": float(((p < 0.01) | (p > 0.99)).mean()), "prevalencia": y.mean()})
    ax.set_title(NREG[reg], loc="left"); ax.set_xlabel("probabilidad de hallazgo predicha")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
axs[0].set_ylabel("frecuencia observada de hallazgo")
axs[-1].legend(fontsize=8, loc="lower right")
fig.suptitle("Calibración fuera de pliegue por región (validación cruzada)", y=1.02)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_calibracion.png"), dpi=170, bbox_inches="tight"); plt.show()
CAL = pd.DataFrame(CAL)
CAL.to_csv(os.path.join(SALIDA, "calibracion.csv"), index=False)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(CAL.pivot(index="modelo", columns="region", values=["ece", "brier", "saturadas"]).loc[MODELOS].to_string())
""")

md(r"""
## 4. Dinámica del entrenamiento: pérdida de validación frente a AUC y exactitud balanceada

Media de los 5 pliegues por época. Si la pérdida de validación sube mientras el AUC se mantiene, el sobreajuste afecta a la
**confianza** (calibración) y no a la capacidad de **ordenar** los casos.
""")

code(r"""
G = H.groupby(["modelo", "epoca"])[["perdida", "val_perdida", "val_auc", "val_exactitud"]].mean().reset_index()
fig, axs = plt.subplots(1, 3, figsize=(14, 4.4))
for m in MODELOS:
    g = G[G.modelo == m]
    axs[0].plot(g.epoca, g.val_perdida, color=COL[m], lw=1.8, label=NOMBRE[m])
    axs[0].plot(g.epoca, g.perdida, color=COL[m], lw=1, ls=":")
    axs[1].plot(g.epoca, g.val_auc, color=COL[m], lw=1.8)
    axs[2].plot(g.epoca, g.val_exactitud, color=COL[m], lw=1.8)
axs[0].set_title("Pérdida (continua: validación; punteada: entrenamiento)", loc="left", fontsize=10)
axs[1].set_title("AUC de validación (5 clases, macro)", loc="left", fontsize=10)
axs[2].set_title("Exactitud balanceada de validación (5 clases)", loc="left", fontsize=10)
for a in axs:
    a.set_xlabel("época")
axs[0].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_dinamica.png"), dpi=170, bbox_inches="tight"); plt.show()
din = []
for m in MODELOS:
    g = G[G.modelo == m].set_index("epoca")
    e_min = int(g.val_perdida.idxmin())
    din.append({"modelo": m, "epoca_min_val_perdida": e_min, "val_perdida_min": g.val_perdida.min(),
                "val_perdida_final": g.val_perdida.iloc[-1], "auc_en_min": g.val_auc.loc[e_min], "auc_final": g.val_auc.iloc[-1],
                "ba_en_min": g.val_exactitud.loc[e_min], "ba_final": g.val_exactitud.iloc[-1],
                "perdida_entrenamiento_final": g.perdida.iloc[-1]})
DIN = pd.DataFrame(din)
DIN.to_csv(os.path.join(SALIDA, "dinamica.csv"), index=False)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(DIN.to_string(index=False))
""")

md(r"""
## 4b. Curvas ROC por región

Curvas ROC de hallazgo frente a normal en cada región, con las predicciones fuera de pliegue; el círculo marca el umbral 0,5.
""")

code(r"""
from sklearn.metrics import roc_curve
fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.6))
for ax, reg in zip(axs, REGIONES):
    ax.plot([0, 1], [0, 1], color="#8a8984", lw=1, ls="--")
    for m in MODELOS:
        d = P[(P.modelo == m) & (P.region == reg)]
        fpr, tpr, thr = roc_curve(d.hallazgo, d.puntaje)
        ax.plot(fpr, tpr, color=COL[m], lw=1.6, label="%s (AUC %.2f)" % (NOMBRE[m], roc_auc_score(d.hallazgo, d.puntaje)))
        p05 = d.puntaje >= 0.5
        ax.plot(1 - (~p05[d.hallazgo == 0]).mean(), p05[d.hallazgo == 1].mean(), "o", color=COL[m], ms=7, mec="white")
    ax.set_title(NREG[reg], loc="left"); ax.set_xlabel("1 − especificidad"); ax.legend(fontsize=7.5, loc="lower right")
axs[0].set_ylabel("sensibilidad")
fig.suptitle("Curvas ROC por región (validación cruzada, fuera de pliegue); círculo: umbral 0,5", y=1.02)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_roc.png"), dpi=170, bbox_inches="tight"); plt.show()
""")

md(r"""
## 5. Acuerdo entre arquitecturas y ensamble promedio

Correlación (Spearman) de las probabilidades de hallazgo entre arquitecturas, cantidad de arquitecturas que se equivocan en
cada imagen (con el umbral 0,5) y ensamble por promedio de probabilidades frente a cada modelo. Si los errores son los
mismos en todas las arquitecturas, dependen de los datos y no del modelo.
""")

code(r"""
from scipy.stats import spearmanr

W = P.pivot_table(index=["clave", "region", "hallazgo", "dataset"], columns="modelo", values="puntaje").reset_index()
E = P.pivot_table(index=["clave", "region", "hallazgo", "dataset"], columns="modelo", values="error").reset_index()
E["n_errores"] = E[MODELOS].sum(axis=1)
fig = plt.figure(figsize=(15, 8.2))
gs = fig.add_gridspec(2, 3, height_ratios=[1.15, 1])
corr_res = {}
for k, reg in enumerate(REGIONES):
    ax = fig.add_subplot(gs[0, k])
    x = W[W.region == reg][MODELOS]
    c = x.rank().corr().values
    corr_res[reg] = float(c[np.triu_indices(len(MODELOS), 1)].mean())
    ax.imshow(c, vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(len(MODELOS))); ax.set_yticks(range(len(MODELOS)))
    ax.set_xticklabels([NOMBRE[m] for m in MODELOS], rotation=60, ha="right", fontsize=8)
    ax.set_yticklabels([NOMBRE[m] for m in MODELOS], fontsize=8)
    for i in range(len(MODELOS)):
        for j in range(len(MODELOS)):
            ax.text(j, i, "%.2f" % c[i, j], ha="center", va="center", fontsize=7, color="white" if c[i, j] > 0.6 else "black")
    ax.set_title("%s: correlación de Spearman (media %.2f)" % (NREG[reg], corr_res[reg]), loc="left", fontsize=10)
    ax.grid(False)
    ax = fig.add_subplot(gs[1, k])
    for h, col, dx, nom in [(0, C_NORMAL, -0.2, "normal"), (1, C_HALL, 0.2, HALL[reg].lower())]:
        e = E[(E.region == reg) & (E.hallazgo == h)]
        cnt = e["n_errores"].value_counts().reindex(range(7), fill_value=0) / len(e)
        ax.bar(np.arange(1, 7) + dx, cnt.values[1:], width=0.38, color=col, label="%s (n=%d)" % (nom, len(e)))
    ax.set_xticks(range(1, 7)); ax.set_xlabel("arquitecturas que se equivocan en la imagen")
    ax.set_ylabel("fracción de imágenes de la clase" if k == 0 else "")
    ax.legend(fontsize=8.5, loc="upper left")
fig.suptitle("Acuerdo entre arquitecturas (validación cruzada, fuera de pliegue; umbral 0,5)", y=1.0)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_acuerdo.png"), dpi=170, bbox_inches="tight"); plt.show()

ens = []
for reg in REGIONES:
    w_ = W[W.region == reg]
    y = w_.hallazgo.values
    p_ens = w_[MODELOS].mean(axis=1).values
    aucs = [roc_auc_score(y, w_[m]) for m in MODELOS]
    e_ = E[E.region == reg]
    ens.append({"region": reg, "auc_min_individual": min(aucs), "auc_max_individual": max(aucs),
                "auc_ensamble": roc_auc_score(y, p_ens), "correlacion_media": corr_res[reg],
                "errores_de_todas_normal": int(((e_.n_errores == 6) & (e_.hallazgo == 0)).sum()),
                "errores_de_todas_hallazgo": int(((e_.n_errores == 6) & (e_.hallazgo == 1)).sum()),
                "errores_de_alguna": int((e_.n_errores > 0).sum()), "imagenes": len(e_)})
ENS = pd.DataFrame(ens)
ENS.to_csv(os.path.join(SALIDA, "acuerdo_ensamble.csv"), index=False)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(ENS.to_string(index=False))
""")

md(r"""
## 6. Errores por fuente y casos que fallan todas las arquitecturas

En cadera se comparan sensibilidad y especificidad por fuente (FracAtlas y PelviXNet) con el umbral 0,5. El mosaico
muestra imágenes en las que se equivocan las seis arquitecturas (validación cruzada).
""")

code(r"""
from PIL import Image

fu = []
for m in MODELOS:
    for ds in ["fracatlas_cadera", "pelvixnet_cadera"]:
        d = P[(P.modelo == m) & (P.dataset == ds)]
        fu.append({"modelo": m, "fuente": FUENTE[ds], "n_fractura": int(d.hallazgo.sum()), "n_normal": int((1 - d.hallazgo).sum()),
                   "sensibilidad": float(d.loc[d.hallazgo == 1, "pred"].mean()),
                   "especificidad": float(1 - d.loc[d.hallazgo == 0, "pred"].mean()),
                   "auc": float(roc_auc_score(d.hallazgo, d.puntaje))})
FU = pd.DataFrame(fu)
FU.to_csv(os.path.join(SALIDA, "cadera_por_fuente.csv"), index=False)
with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
    print(FU.to_string(index=False))
    print(FU.groupby("fuente")[["sensibilidad", "especificidad", "auc"]].agg(["min", "max"]).to_string())

TODAS = E[E.n_errores == 6].merge(W[["clave"] + MODELOS].rename(columns={m: "p_" + m for m in MODELOS}), on="clave")
TODAS["p_media"] = TODAS[["p_" + m for m in MODELOS]].mean(axis=1)
TODAS["ruta"] = INFO.loc[TODAS.clave, "ruta_armonizada"].values
grupos = [(reg, h) for reg in REGIONES for h in (1, 0)]
grupos = [(reg, h) for reg, h in grupos if ((TODAS.region == reg) & (TODAS.hallazgo == h)).any()]
N_COL = 6
fig, axs = plt.subplots(len(grupos), N_COL, figsize=(N_COL * 2.0, len(grupos) * 2.25))
axs = np.atleast_2d(axs)
for r_, (reg, h) in enumerate(grupos):
    t = TODAS[(TODAS.region == reg) & (TODAS.hallazgo == h)].sort_values("p_media", ascending=(h == 1)).head(N_COL)
    for c_ in range(N_COL):
        ax = axs[r_, c_]; ax.axis("off")
        if c_ < len(t):
            fila = t.iloc[c_]
            im = Image.open(os.path.join(CORPUS_LOCAL, fila.ruta.replace("\\", "/"))).convert("L")
            ax.imshow(im, cmap="gray")
            ax.set_title("%s\np(hallazgo)=%.2f" % (FUENTE.get(fila.dataset, fila.dataset), fila.p_media), fontsize=7.5)
    n_tot = int(((TODAS.region == reg) & (TODAS.hallazgo == h)).sum())
    axs[r_, 0].text(-0.15, 0.5, "%s\nreal: %s\n(%d casos)" % (NREG[reg], HALL[reg].lower() if h else "normal", n_tot),
                    transform=axs[r_, 0].transAxes, ha="right", va="center", fontsize=8.5)
fig.suptitle("Imágenes en las que se equivocan las seis arquitecturas (validación cruzada, umbral 0,5)", y=1.0)
fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_errores_comunes.png"), dpi=150, bbox_inches="tight"); plt.show()
TODAS[["clave", "region", "dataset", "hallazgo", "p_media"]].to_csv(os.path.join(SALIDA, "errores_de_todas.csv"), index=False)
print(TODAS.groupby(["region", "dataset", "hallazgo"]).size().to_string())
""")

md(r"""
## 7. Representaciones aprendidas (GPU)

Para cada arquitectura se extrae la salida de la red base (penúltima capa) en la **validación** (414 radiografías) con
los pesos **preentrenados** y con los del **modelo final** (semilla 42). Sobre esas representaciones se miden sondas
lineales (regresión logística, validación cruzada estratificada de 5 particiones, exactitud balanceada):

- **Hallazgo frente a normal** dentro de cada región (¿el ajuste fino vuelve linealmente separable el hallazgo?).
- **Fuente en cadera** (FracAtlas frente a PelviXNet, dentro de la misma región): huella de origen.
- **Fuente de los normales** (Zenodo, FracAtlas, PelviXNet, Cluj-Napoca), que coincide con la región.

Y un t-SNE de dos arquitecturas (una CNN y un transformer) coloreado por clase y por fuente.
""")

code(r"""
REP = None
if USAR_GPU:
    import torch
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.manifold import TSNE
    assert torch.cuda.is_available(), "Parte 7: no hay GPU (usar DIAG_GPU=0 para omitirla)"
    ent.PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
    DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "diag_validacion_512.npz"), ["unificado"],
                               ("validacion",))
    dv = DATOS["DATOS"][("unificado", "validacion")]
    VAL = INFO.loc[dv["claves"]].reset_index().rename(columns={"index": "clave"})
    VAL["y"] = dv["y"]
    print("Validacion:", len(VAL), VAL.groupby(["region", "clase_unificada"]).size().to_dict())

    @torch.no_grad()
    def embeber(modelo, arq):
        modelo.eval(); out = []
        for k in range(0, len(dv["idx"]), 16):
            x = ent.entrada(torch.from_numpy(DATOS["BASE"][dv["idx"][k:k + 16]]).to(ent.DEVICE), arq)
            with torch.autocast("cuda", dtype=torch.float16):
                z = modelo.backbone(x).float()
            out.append(z.cpu().numpy())
        return np.concatenate(out)

    def sonda(X, y):
        y = np.asarray(y)
        _, cnt = np.unique(y, return_counts=True)
        k = int(min(5, cnt.min()))
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=0.5, class_weight="balanced"))
        pr = cross_val_predict(clf, X, y, cv=StratifiedKFold(k, shuffle=True, random_state=0))
        return float(balanced_accuracy_score(y, pr))

    EMB, filas = {}, []
    for m in MODELOS:
        for estado in ("preentrenado", "ajustado"):
            mod = ent.Clasificador(m, len(CLASES)).to(ent.DEVICE)
            if estado == "ajustado":
                st = torch.load(os.path.join(PESOS_UNI, "pesos__final__%s__s42.pt" % m), map_location="cpu")
                mod.load_state_dict(st)
            X = embeber(mod, m)
            EMB[(m, estado)] = X
            fila = {"modelo": m, "estado": estado, "dim": X.shape[1]}
            for reg in REGIONES:
                s = (VAL.region == reg).values
                fila["hallazgo_" + reg] = sonda(X[s], (VAL.y[s] != 0).astype(int))
            s = VAL.dataset.isin(["fracatlas_cadera", "pelvixnet_cadera"]).values
            fila["fuente_cadera"] = sonda(X[s], VAL.dataset[s])
            s = (VAL.y == 0).values
            fila["fuente_normales"] = sonda(X[s], VAL.dataset[s])
            filas.append(fila)
            del mod; torch.cuda.empty_cache()
            print(m, estado, {k: round(v, 3) for k, v in fila.items() if isinstance(v, float)})
    REP = pd.DataFrame(filas)
    REP.to_csv(os.path.join(SALIDA, "sondas_representaciones.csv"), index=False)
    n_val = VAL.groupby(["region", "clase_unificada"]).size()
    print(n_val.to_string())
""")

code(r"""
if REP is not None:
    # mandibula: 9 normales en validacion, la sonda no es estimable; fuente de los normales = region (trivial)
    cols = ["hallazgo_rodilla", "hallazgo_cadera", "fuente_cadera"]
    tit = ["Hallazgo frente a normal — rodilla", "Hallazgo frente a normal — cadera",
           "Fuente en cadera (FracAtlas / PelviXNet)"]
    azar = [0.5, 0.5, 0.5]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 3.9), sharey=True)
    for ax, c, t, a in zip(axs, cols, tit, azar):
        for i, m in enumerate(MODELOS):
            r0 = REP[(REP.modelo == m) & (REP.estado == "preentrenado")][c].iloc[0]
            r1 = REP[(REP.modelo == m) & (REP.estado == "ajustado")][c].iloc[0]
            ax.plot([r0, r1], [i, i], color="#c9c8c2", lw=2, zorder=1)
            ax.scatter([r0], [i], s=34, facecolor="white", edgecolor=COL[m], lw=1.6, zorder=2)
            ax.scatter([r1], [i], s=40, color=COL[m], zorder=3)
        ax.axvline(a, color="#8a8984", ls=":", lw=1)
        ax.set_title(t, fontsize=9.5, loc="left"); ax.set_xlim(min(0.2, a - 0.05), 1.02)
    axs[0].set_yticks(range(len(MODELOS))); axs[0].set_yticklabels([NOMBRE[m] for m in MODELOS])
    fig.suptitle("Sondas lineales sobre la penúltima capa en validación: círculo vacío = preentrenado, lleno = ajustado; "
                 "punteada = azar", y=1.04, fontsize=10.5)
    fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_sondas.png"), dpi=170, bbox_inches="tight"); plt.show()

    ELEGIDOS = [m for m in ["efficientnet_b3", "swin_t"] if m in MODELOS]
    CL_COL = {"normal": "#2a78d6", "osteopenia": "#eda100", "osteoporosis": "#eb6834", "fractura": "#e34948", "lesion": "#1baf7a"}
    FU_MK = {"zenodo_rodilla": "o", "fracatlas_cadera": "^", "pelvixnet_cadera": "s", "cluj_mandibula": "D"}
    fig, axs = plt.subplots(len(ELEGIDOS), 2, figsize=(12, 5.6 * len(ELEGIDOS)))
    axs = np.atleast_2d(axs)
    for r_, m in enumerate(ELEGIDOS):
        for c_, estado in enumerate(("preentrenado", "ajustado")):
            Z = TSNE(2, perplexity=30, random_state=0, init="pca").fit_transform(
                StandardScaler().fit_transform(EMB[(m, estado)]))
            ax = axs[r_, c_]
            for ds, mk in FU_MK.items():
                for cl, col in CL_COL.items():
                    s = ((VAL.dataset == ds) & (VAL.clase_unificada == cl)).values
                    if s.any():
                        ax.scatter(Z[s, 0], Z[s, 1], s=16, marker=mk, color=col, alpha=0.8, lw=0,
                                   label="%s · %s" % (FUENTE[ds], cl))
            ax.set_title("%s — %s" % (NOMBRE[m], estado), loc="left"); ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
    h, l = axs[0, 1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("t-SNE de la penúltima capa en validación: color = clase, marcador = fuente", y=1.0)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); fig.savefig(os.path.join(SALIDA, "diag_tsne.png"), dpi=160, bbox_inches="tight")
    plt.show()
    with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
        print(REP.pivot(index="modelo", columns="estado", values=cols).loc[MODELOS].to_string())
""")

code(r"""
# ---------- Resumen para la bitacora ----------
res = {"prior": PRIOR.to_dict("records"), "calibracion": CAL.to_dict("records"), "dinamica": DIN.to_dict("records"),
       "acuerdo": ENS.to_dict("records"), "cadera_por_fuente": FU.to_dict("records"),
       "separacion": SEP.to_dict("records"), "representaciones": None if REP is None else REP.to_dict("records")}
json.dump(res, open(os.path.join(SALIDA, "diagnostico_resumen.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=float)
print("Guardado en", SALIDA)
""")

nb = nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"},
                                             "language_info": {"name": "python"}})
nbf.write(nb, DEST)
print("ok", len(C), "celdas")
