# OE3, Actividad 8: no inferioridad frente a los especialistas de la literatura (plan, seccion 3), con la capa 3 sola
# (desenlace primario) y con el pipeline de punta a punta. Holm entre cadera y mandibula; rodilla fuera de Holm (referencia C28, enmienda 1).
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403

FIG = os.path.join(SALIDA, "figuras")
NI = PLAN["no_inferioridad"]
a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"]
a3 = json.load(open(os.path.join(SALIDA, "a3_punta_a_punta.json"), encoding="utf-8"))["regiones"]
MET = {"sensibilidad": "sens", "especificidad": "esp"}
out = {"capa3": {}, "punta_a_punta": {}, "secundarias": {}, "holm": {}}

for r in REGIONES3:
    ref = NI["referencias"][r]["principal"]
    R = pd.read_csv(os.path.join(SALIDA, "replicas_a2_capa3_%s_youden.csv" % r))
    c = a2[r]["youden"]["conteos"]
    res = {}
    for met, k in MET.items():
        f = a2[r]["youden"]["metricas"][met]
        ni = no_inferioridad(f, R[met], ref[k])
        # Complemento (no cambia el plan): intervalo de Wilson cuando el remuestreo da un intervalo de ancho cero
        kk, nn = (c["tp"], c["tp"] + c["fn"]) if met == "sensibilidad" else (c["tn"], c["tn"] + c["fp"])
        w = wilson(kk, nn)
        lim = ref[k] - MARGEN
        ni["wilson"] = {"ic_inf": w[0], "ic_sup": w[1],
                        "veredicto": "no inferior" if w[0] > lim else ("inferior" if w[1] < lim else "no concluyente")}
        res[met] = {**f, **ni}
    v = [res[m]["veredicto"] for m in MET]
    res["region"] = "no inferior" if all(x == "no inferior" for x in v) else ("inferior" if "inferior" in v else "no concluyente")
    vw = [res[m]["wilson"]["veredicto"] for m in MET]
    res["region_wilson"] = "no inferior" if all(x == "no inferior" for x in vw) else ("inferior" if "inferior" in vw else "no concluyente")
    res["p_region"] = max(res[m]["p_unilateral"] for m in MET)
    out["capa3"][r] = res
    # Punta a punta (IC por remuestreo de grupos o Wilson, de la Actividad 3)
    pp = {}
    for met, k in MET.items():
        f = a3[r][met]
        lim = ref[k] - MARGEN
        pp[met] = {**f, "referencia": ref[k], "limite": lim,
                   "veredicto": "no inferior" if f["ic_inf"] > lim else ("inferior" if f["ic_sup"] < lim else "no concluyente")}
    out["punta_a_punta"][r] = pp
    # Referencias secundarias (descriptivo)
    out["secundarias"][r] = []
    for s in NI["referencias"][r]["secundarias"]:
        fila = {"fuente": s["fuente"]}
        for met, k in MET.items():
            if s.get(k) is None:
                continue
            f = a2[r]["youden"]["metricas"][met]
            lim = s[k] - MARGEN
            fila[met] = {"referencia": s[k], "veredicto": "no inferior" if f["ic_inf"] > lim else ("inferior" if f["ic_sup"] < lim else "no concluyente")}
        out["secundarias"][r].append(fila)

ps = [out["capa3"][r]["p_region"] for r in NI["holm"]]
aj = holm(ps)
for r, p, q in zip(NI["holm"], ps, aj):
    out["holm"][r] = {"p_region": p, "p_holm": float(q), "rechaza_h0": bool(q < NI["alfa_unilateral"])}
guardar("a8_literatura.json", out)

# Figura: IC95 del modelo frente a la referencia y al limite de no inferioridad
NOM = {"rodilla": "Rodilla (C28)", "cadera": "Cadera (C18)", "mandibula": "Mandíbula (C21)"}
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
for a, (met, k) in zip(ax, MET.items()):
    for j, r in enumerate(REGIONES3):
        for d, (fuente, col, lab) in enumerate(((out["capa3"][r][met], "#1f5f8b", "Capa 3 sola"),
                                               (out["punta_a_punta"][r][met], "#c47a2c", "Punta a punta"))):
            yy = j + (d - 0.5) * 0.3
            a.errorbar(fuente["valor"], yy, xerr=[[fuente["valor"] - fuente["ic_inf"]], [fuente["ic_sup"] - fuente["valor"]]],
                       fmt="o", color=col, capsize=3, label=lab if j == 0 else None)
        ref = NI["referencias"][r]["principal"][k]
        a.plot([ref, ref], [j - 0.4, j + 0.4], color="black", lw=1.5, label="Referencia" if j == 0 else None)
        a.plot([ref - MARGEN] * 2, [j - 0.4, j + 0.4], "--", color="red", lw=1.2, label="Referencia − 0,05" if j == 0 else None)
    a.set_title(met.capitalize()); a.set_xlim(-0.02, 1.02)
ax[0].set_yticks(range(3), [NOM[r] for r in REGIONES3]); ax[0].invert_yaxis()
ax[1].legend(fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a8_no_inferioridad.png"), dpi=200); plt.close(fig)

for r in REGIONES3:
    x = out["capa3"][r]
    print(r, {m: (con_ic(x[m]), x[m]["referencia"], x[m]["veredicto"], round(x[m]["p_unilateral"], 4), x[m]["wilson"]["veredicto"])
              for m in MET}, x["region"], x["region_wilson"])
    print("  pap", {m: (con_ic(out["punta_a_punta"][r][m]), out["punta_a_punta"][r][m]["veredicto"]) for m in MET})
    print("  sec", out["secundarias"][r])
print(out["holm"])
