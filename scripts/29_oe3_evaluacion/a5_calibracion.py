# OE3, Actividad 5: calibracion (curvas de confiabilidad, Brier, ECE con 10 tramos), estabilidad del umbral de Youden
# (validacion frente a prueba) y recalibracion de Platt ajustada solo con validacion (analisis secundario).
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403

FIG = os.path.join(SALIDA, "figuras")
TRAMOS = PLAN["secundario"]["calibracion"]["tramos"]
D = datos()
I = D[D.particion == "prueba"]
Va = pd.read_csv(os.path.join(SALIDA, "a5_probabilidades_validacion.csv"))
logit = lambda p: np.log(np.clip(p, 1e-7, 1 - 1e-7) / (1 - np.clip(p, 1e-7, 1 - 1e-7)))


def ece(y, p, k=TRAMOS):
    t = np.minimum((p * k).astype(int), k - 1)
    return float(sum(abs(y[t == b].mean() - p[t == b].mean()) * (t == b).mean() for b in range(k) if (t == b).any()))


def curva(y, p, k=TRAMOS):
    t = np.minimum((p * k).astype(int), k - 1)
    return [(p[t == b].mean(), y[t == b].mean(), int((t == b).sum())) for b in range(k) if (t == b).any()]


def conjunto(T, pos):
    if pos == "capa1":
        return (T.etiqueta_capa1 == "anomalia").astype(int).values, T.p_capa1_anomalia.values, UMBRAL["capa 1"]
    S = T[(T.etiqueta_capa2 == pos) & T.hallazgo_capa3.notna()]
    return S.hallazgo_capa3.astype(int).values, S.p_capa3_region_real.values, UMBRAL[pos]


out, curvas = {}, {}
for pos in ("capa1", "rodilla", "cadera", "mandibula"):
    yv, pv, u = conjunto(Va, pos)
    yt, pt, _ = conjunto(I, pos)
    platt = LogisticRegression(C=1e6).fit(logit(pv)[:, None], yv)
    pc = platt.predict_proba(logit(pt)[:, None])[:, 1]
    mv, mt, mc = binarias(yv, pv, u), binarias(yt, pt, u), binarias(yt, pc, 0.5)
    out[pos] = {"umbral": u, "validacion": {k: mv[k] for k in ("n", "positivos", "sensibilidad", "especificidad")},
                "prueba": {k: mt[k] for k in ("n", "positivos", "sensibilidad", "especificidad")},
                "brier": float(np.mean((pt - yt) ** 2)), "ece": ece(yt, pt),
                "brier_platt": float(np.mean((pc - yt) ** 2)), "ece_platt": ece(yt, pc),
                "platt": {"a": float(platt.coef_[0, 0]), "b": float(platt.intercept_[0]),
                          "umbral_equivalente": float(1 / (1 + np.exp(-(platt.coef_[0, 0] * logit(np.array([u]))[0] + platt.intercept_[0]))))},
                "platt_0_5_prueba": {k: mc[k] for k in ("sensibilidad", "especificidad", "exactitud_balanceada", "tp", "fn", "tn", "fp")},
                "fraccion_cerca_del_umbral": float(np.mean(np.abs(pt - u) < 0.02)) if pos != "capa1" else None}
    curvas[pos] = (curva(yt, pt), curva(yt, pc))
guardar("a5_calibracion.json", out)

NOM = {"capa1": "Capa 1 (anomalía)", "rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
fig, ax = plt.subplots(1, 4, figsize=(12, 3.3))
for a, pos in zip(ax, NOM):
    a.plot([0, 1], [0, 1], ":", color="grey")
    for (c, col, lab) in ((curvas[pos][0], "#1f5f8b", "Original"), (curvas[pos][1], "#c47a2c", "Platt (validación)")):
        x, y, n = zip(*c)
        a.plot(x, y, "o-", color=col, label=lab, ms=3)
    a.set_title("%s\nBrier %s → %s" % (NOM[pos], coma(out[pos]["brier"]), coma(out[pos]["brier_platt"])), fontsize=9)
    a.set_xlabel("Probabilidad predicha"); a.set_xlim(0, 1); a.set_ylim(0, 1.02)
ax[0].set_ylabel("Fracción observada"); ax[0].legend(fontsize=7, loc="upper left")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a5_calibracion.png"), dpi=200); plt.close(fig)
for pos, v in out.items():
    print(pos, "val", {k: round(x, 3) for k, x in v["validacion"].items()}, "prueba", {k: round(x, 3) for k, x in v["prueba"].items()},
          "brier %.3f->%.3f ece %.3f->%.3f" % (v["brier"], v["brier_platt"], v["ece"], v["ece_platt"]),
          "platt0.5", {k: round(x, 3) for k, x in v["platt_0_5_prueba"].items()}, "u_eq %.4f" % v["platt"]["umbral_equivalente"],
          v["fraccion_cerca_del_umbral"])
