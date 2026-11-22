# OE3, Actividad 2: evaluacion de cada capa en la prueba interna (sin GPU, con las predicciones de scripts/27).
# Salidas: resultados/oe3/a2_capas.json y resultados/oe3/figuras/a2_*.png
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403

FIG = os.path.join(SALIDA, "figuras")
os.makedirs(FIG, exist_ok=True)
D = datos()
I = D[D["particion"] == "prueba"].reset_index(drop=True)
REG4 = ["rodilla", "cadera", "mandibula", "otra"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula", "otra": "Otra región"}
out = {"n_prueba": len(I)}

# ---------- Capa 1: anomalia (positivo) frente a valida ----------
y1 = (I["etiqueta_capa1"] == "anomalia").astype(int).values
m1, f1, _ = evaluar(y1, I["p_capa1_anomalia"], I["grupo_particion"], UMBRAL["capa 1"])
det = I["p_capa1_anomalia"] >= UMBRAL["capa 1"]
out["capa1"] = {"global": f1, "conteos": m1,
                "por_region": {r: {"anomalias": prop_ic(det[(I.region_pipeline == r) & (y1 == 1)],
                                                         I.grupo_particion[(I.region_pipeline == r) & (y1 == 1)]),
                                   "validas_aceptadas": prop_ic(~det[(I.region_pipeline == r) & (y1 == 0)],
                                                                I.grupo_particion[(I.region_pipeline == r) & (y1 == 0)])}
                               for r in REG4},
                "por_tipo": {t: prop_ic(det[I.tipo_anomalia == t], I.grupo_particion[I.tipo_anomalia == t])
                             for t in sorted(I.tipo_anomalia.dropna().unique())},
                "no_detectadas": I.loc[(y1 == 1) & ~det, ["clave", "tipo_anomalia", "region_pipeline",
                                                          "p_capa1_anomalia"]].to_dict("records")}

# ---------- Capa 2: region entre las radiografias validas ----------
V = I[I["etiqueta_capa1"] == "valida"].reset_index(drop=True)
P2 = V[["p_capa2_" + r for r in REG4]].values
pred2 = np.array(REG4)[P2.argmax(1)]
ok2 = pred2 == V["etiqueta_capa2"].values
mc2 = pd.crosstab(V["etiqueta_capa2"], pred2).reindex(index=REG4, columns=REG4, fill_value=0)
out["capa2"] = {"exactitud": prop_ic(ok2, V["grupo_particion"]),
                "exactitud_balanceada": float(np.mean([ok2[V.etiqueta_capa2 == r].mean() for r in REG4])),
                "sensibilidad_por_region": {r: prop_ic(ok2[V.etiqueta_capa2 == r], V.grupo_particion[V.etiqueta_capa2 == r])
                                            for r in REG4},
                "confusion": mc2.to_dict()}

# ---------- Capa 3: hallazgo frente a normal con la region real ----------
out["capa3"] = {}
curvas = {}
for r in REGIONES3:
    S = V[(V["etiqueta_capa2"] == r) & V["hallazgo_capa3"].notna()]
    y, s, g = S["hallazgo_capa3"].astype(int).values, S["p_capa3_region_real"].values, S["grupo_particion"].values
    assert np.isfinite(s).all()
    res = {}
    for nombre, u in (("youden", UMBRAL[r]), ("0_5", 0.5)):
        m, f, R = evaluar(y, s, g, u)
        R.to_csv(os.path.join(SALIDA, "replicas_a2_capa3_%s_%s.csv" % (r, nombre)), index=False)
        res[nombre] = {"umbral": u, "conteos": m, "metricas": f}
    out["capa3"][r] = res
    curvas[r] = (y, s)

guardar("a2_capas.json", out)

# ---------- Figuras ----------
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans"})
# Figura A: matrices de confusion de la capa 3 (Youden)
fig, ax = plt.subplots(1, 3, figsize=(10, 3.2))
for a, r in zip(ax, REGIONES3):
    c = out["capa3"][r]["youden"]["conteos"]
    M = np.array([[c["tn"], c["fp"]], [c["fn"], c["tp"]]])
    a.imshow(M, cmap="Blues")
    for i in range(2):
        for j in range(2):
            a.text(j, i, str(M[i, j]), ha="center", va="center", color="white" if M[i, j] > M.max() / 2 else "black",
                   fontsize=12)
    a.set_xticks([0, 1], ["Normal", "Hallazgo"]); a.set_yticks([0, 1], ["Normal", "Hallazgo"])
    a.set_xlabel("Predicción"); a.set_ylabel("Etiqueta")
    a.set_title("%s (umbral %s)" % (NOM[r], coma(UMBRAL[r], 4)))
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a2_confusion_capa3.png"), dpi=200); plt.close(fig)

# Figura B: ROC y precision-sensibilidad de la capa 3 con los puntos de Youden y 0,5
fig, ax = plt.subplots(2, 3, figsize=(10, 6.2))
for k, r in enumerate(REGIONES3):
    y, s = curvas[r]
    fpr, tpr, _ = roc_curve(y, s)
    pr, rc, _ = precision_recall_curve(y, s)
    a = ax[0, k]
    a.plot(fpr, tpr, color="#1f5f8b"); a.plot([0, 1], [0, 1], ":", color="grey")
    for nombre, mk, lab in (("youden", "o", "Youden"), ("0_5", "s", "0,5")):
        c = out["capa3"][r][nombre]["conteos"]
        a.plot(1 - c["tn"] / (c["tn"] + c["fp"]), c["tp"] / (c["tp"] + c["fn"]), mk, label=lab, ms=7, mfc="none", mew=1.6)
    a.set_title("%s: AUC-ROC %s" % (NOM[r], coma(out["capa3"][r]["youden"]["metricas"]["auc_roc"]["valor"])))
    a.set_xlabel("1 − especificidad"); a.set_ylabel("Sensibilidad"); a.legend(loc="lower right", fontsize=8)
    a = ax[1, k]
    a.plot(rc, pr, color="#8b3a1f"); a.axhline(y.mean(), ls=":", color="grey")
    a.set_title("%s: AUC-PR %s" % (NOM[r], coma(out["capa3"][r]["youden"]["metricas"]["auc_pr"]["valor"])))
    a.set_xlabel("Sensibilidad"); a.set_ylabel("Precisión"); a.set_ylim(0, 1.02)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a2_roc_pr_capa3.png"), dpi=200); plt.close(fig)

# Figura C: matriz de confusion de la capa 2 (proporcion por fila)
fig, a = plt.subplots(figsize=(4.6, 3.8))
Mn = mc2.values / mc2.values.sum(1, keepdims=True)
a.imshow(Mn, cmap="Blues", vmin=0, vmax=1)
for i in range(4):
    for j in range(4):
        a.text(j, i, "%d" % mc2.values[i, j], ha="center", va="center", color="white" if Mn[i, j] > 0.5 else "black")
a.set_xticks(range(4), [NOM[r] for r in REG4], rotation=30, ha="right"); a.set_yticks(range(4), [NOM[r] for r in REG4])
a.set_xlabel("Región predicha"); a.set_ylabel("Región real")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a2_confusion_capa2.png"), dpi=200); plt.close(fig)

# Resumen en consola
print("Capa 1: sens %s | esp %s" % (con_ic(f1["sensibilidad"]), con_ic(f1["especificidad"])))
print("Capa 2: exactitud %s" % con_ic(out["capa2"]["exactitud"]))
for r in REGIONES3:
    for nombre in ("youden", "0_5"):
        f = out["capa3"][r][nombre]["metricas"]
        print("Capa 3 %-9s %-6s sens %s esp %s ba %s mcc %s auc %s" % (r, nombre, con_ic(f["sensibilidad"]),
              con_ic(f["especificidad"]), coma(f["exactitud_balanceada"]["valor"]), coma(f["mcc"]["valor"]),
              coma(f["auc_roc"]["valor"])))
