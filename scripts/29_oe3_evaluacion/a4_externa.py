# OE3, Actividad 4: prueba externa (por capa y de punta a punta), diferencia interna-externa con IC95 y subgrupos.
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403
from punta_a_punta import evaluar_pap

FIG = os.path.join(SALIDA, "figuras")
D = datos()
E = D[D["particion"] == "prueba_externa"].reset_index(drop=True)
I = D[D["particion"] == "prueba"].reset_index(drop=True)
out = {"n": len(E)}

# Capa 1
y1 = (E["etiqueta_capa1"] == "anomalia").astype(int)
det = E["p_capa1_anomalia"] >= UMBRAL["capa 1"]
out["capa1"] = {"anomalias_detectadas": prop_ic(det[y1 == 1], E.grupo_particion[y1 == 1]),
                "validas_aceptadas": prop_ic(~det[y1 == 0], E.grupo_particion[y1 == 0]),
                "anomalias": E.loc[y1 == 1, ["clave", "tipo_anomalia", "p_capa1_anomalia"]].to_dict("records")}
# Capa 2
V = E[E["etiqueta_capa1"] == "valida"]
REG4 = ["rodilla", "cadera", "mandibula", "otra"]
pred2 = np.array(REG4)[V[["p_capa2_" + r for r in REG4]].values.argmax(1)]
ok2 = pred2 == V["etiqueta_capa2"].values
out["capa2"] = {"exactitud": prop_ic(ok2, V.grupo_particion),
                "por_region": {r: prop_ic(ok2[V.etiqueta_capa2 == r], V.grupo_particion[V.etiqueta_capa2 == r])
                               for r in ("rodilla", "mandibula")},
                "confusion": pd.crosstab(V["etiqueta_capa2"], pred2).to_dict()}

# Capa 3 (region real, Youden y 0,5) y diferencia frente a la prueba interna
out["capa3"], out["diferencia"] = {}, {}
for r in ("rodilla", "mandibula"):
    res = {}
    for nombre, u in (("youden", UMBRAL[r]), ("0_5", 0.5)):
        S = V[(V.etiqueta_capa2 == r) & V.hallazgo_capa3.notna()]
        m, f, R = evaluar(S.hallazgo_capa3.astype(int), S.p_capa3_region_real, S.grupo_particion, u)
        R.to_csv(os.path.join(SALIDA, "replicas_a4_capa3_%s_%s.csv" % (r, nombre)), index=False)
        res[nombre] = {"umbral": u, "conteos": m, "metricas": f}
        if nombre == "youden":
            Ri = pd.read_csv(os.path.join(SALIDA, "replicas_a2_capa3_%s_youden.csv" % r))
            dif = {}
            for k in ("sensibilidad", "especificidad", "exactitud_balanceada", "auc_roc"):
                fi = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"][r]["youden"]["metricas"][k]["valor"]
                dd = (R[k] - Ri[k]).dropna()
                dif[k] = {"interna": fi, "externa": f[k]["valor"], "diferencia": f[k]["valor"] - fi,
                          "ic_inf": float(np.percentile(dd, 2.5)), "ic_sup": float(np.percentile(dd, 97.5))}
            out["diferencia"][r] = dif
    out["capa3"][r] = res

# Punta a punta en la prueba externa
out["punta_a_punta"], _ = evaluar_pap(E)

# Subgrupos (prueba interna): cadera por fuente y anomalias por fuente
Vi = I[I["etiqueta_capa1"] == "valida"]
out["cadera_por_fuente"] = {}
for ds, g in Vi[(Vi.etiqueta_capa2 == "cadera") & Vi.hallazgo_capa3.notna()].groupby("dataset"):
    y, s = g.hallazgo_capa3.astype(int), g.p_capa3_region_real
    out["cadera_por_fuente"][ds] = {"youden": binarias(y, s, UMBRAL["cadera"]), "0_5": binarias(y, s, 0.5),
                                    "sens_wilson": wilson(int(((s >= UMBRAL["cadera"]) & (y == 1)).sum()), int(y.sum())),
                                    "esp_wilson": wilson(int(((s < UMBRAL["cadera"]) & (y == 0)).sum()), int((y == 0).sum()))}
A = D[D["etiqueta_capa1"] == "anomalia"]
out["anomalias_por_fuente"] = {ds: {"detectadas": int((g.p_capa1_anomalia >= 0.5).sum()), "n": len(g),
                                    "particion": g.particion.iloc[0]} for ds, g in A.groupby("dataset")}
guardar("a4_externa.json", out)

# Figura: interna frente a externa (capa 3, Youden)
NOM = {"rodilla": "Rodilla", "mandibula": "Mandíbula"}
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"]
for a, r in zip(ax, ("rodilla", "mandibula")):
    mets = ["sensibilidad", "especificidad", "exactitud_balanceada", "auc_roc"]
    for k, (fuente, col, lab) in enumerate(((a2[r]["youden"]["metricas"], "#1f5f8b", "Prueba interna"),
                                           (out["capa3"][r]["youden"]["metricas"], "#7a4f9a", "Prueba externa"))):
        x = np.arange(4) + (k - 0.5) * 0.36
        v = np.array([fuente[m]["valor"] for m in mets])
        lo = np.clip(v - np.array([fuente[m]["ic_inf"] for m in mets]), 0, None)
        hi = np.clip(np.array([fuente[m]["ic_sup"] for m in mets]) - v, 0, None)
        a.bar(x, v, 0.34, color=col, label=lab)
        a.errorbar(x, v, yerr=[lo, hi], fmt="none", ecolor="black", capsize=3, lw=1)
    a.set_xticks(range(4), ["Sensib.", "Especif.", "Exact. bal.", "AUC-ROC"]); a.set_title(NOM[r]); a.set_ylim(0, 1.05)
ax[0].legend(loc="lower left", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a4_interna_vs_externa.png"), dpi=200); plt.close(fig)

print("capa1", con_ic(out["capa1"]["anomalias_detectadas"]), con_ic(out["capa1"]["validas_aceptadas"]), out["capa1"]["anomalias"])
print("capa2", con_ic(out["capa2"]["exactitud"]), {r: (v["k"], v["n"]) for r, v in out["capa2"]["por_region"].items()}, out["capa2"]["confusion"])
for r in out["capa3"]:
    for n, x in out["capa3"][r].items():
        f = x["metricas"]
        print(r, n, {k: x["conteos"][k] for k in ("tp", "fn", "tn", "fp")}, "sens", con_ic(f["sensibilidad"]), f["sensibilidad"]["metodo"],
              "esp", con_ic(f["especificidad"]), f["especificidad"]["metodo"], "ba", con_ic(f["exactitud_balanceada"]), "auc", con_ic(f["auc_roc"]))
    print(" dif", {k: (round(v["diferencia"], 3), round(v["ic_inf"], 3), round(v["ic_sup"], 3)) for k, v in out["diferencia"][r].items()})
p = out["punta_a_punta"]
print("pap", p["destinos"]); print({r: (con_ic(v["sensibilidad"]), con_ic(v["especificidad"]), v["sin_resultado_detalle"]) for r, v in p["regiones"].items()})
print("cadera fuente", {d: ({k: v["youden"][k] for k in ("tp", "fn", "tn", "fp")}, {k: v["0_5"][k] for k in ("tp", "fn", "tn", "fp")}) for d, v in out["cadera_por_fuente"].items()})
print("anomalias", out["anomalias_por_fuente"])
