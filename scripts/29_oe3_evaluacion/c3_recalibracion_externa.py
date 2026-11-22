# Analisis complementario 3 (exploratorio, posterior): ajuste local del umbral con pocas radiografias de la fuente
# externa. Simula a un centro nuevo que etiqueta n radiografias propias, fija con ellas el umbral de Youden y aplica el
# modelo al resto. Se evalua siempre en radiografias que no se usaron para fijar el umbral. No cambia el pipeline: el
# umbral del pipeline sigue siendo el fijado en el OE2.
import json, os, sys
import numpy as np
from sklearn.metrics import roc_curve
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, UMBRAL, datos

REPETICIONES, SEMILLA = 1000, 2026
TAMANOS = {"rodilla": [10, 20, 40, 60, 80, 100], "mandibula": [20, 40, 60]}
MIN_NORMALES = {"rodilla": 2, "mandibula": 1}      # en la muestra local y en la de evaluacion
NOM = {"rodilla": "Rodilla", "mandibula": "Mandíbula"}

D = datos()
E = D[(D.particion == "prueba_externa") & (D.etiqueta_capa1 == "valida")]


def metricas(y, p, u):
    pred = p >= u
    return pred[y == 1].mean(), (~pred[y == 0]).mean()


def youden(y, p):
    fpr, tpr, u = roc_curve(y, p)
    return min(float(u[np.argmax(tpr - fpr)]), 1.0)   # roc_curve pone inf en el primer umbral


res = {"repeticiones": REPETICIONES, "semilla": SEMILLA, "regiones": {}}
rng = np.random.default_rng(SEMILLA)
for r in NOM:
    S = E[(E.etiqueta_capa2 == r) & E.hallazgo_capa3.notna()]
    y, p = S.hallazgo_capa3.astype(int).values, S.p_capa3_region_real.values
    sens0, esp0 = metricas(y, p, UMBRAL[r])
    pos, neg = np.where(y == 1)[0], np.where(y == 0)[0]
    out = {"n": int(len(y)), "hallazgos": int(len(pos)), "normales": int(len(neg)),
           "umbral_oe2": {"umbral": UMBRAL[r], "sensibilidad": sens0, "especificidad": esp0,
                          "exactitud_balanceada": (sens0 + esp0) / 2}, "por_tamano": {}}
    for n in TAMANOS[r]:
        nn = max(MIN_NORMALES[r], int(round(n * len(neg) / len(y))))     # muestra estratificada
        if nn > len(neg) - MIN_NORMALES[r]:
            continue
        filas = []
        for _ in range(REPETICIONES):
            loc = np.concatenate([rng.choice(pos, n - nn, replace=False), rng.choice(neg, nn, replace=False)])
            resto = np.setdiff1d(np.arange(len(y)), loc)
            u = youden(y[loc], p[loc])
            filas.append((u, *metricas(y[resto], p[resto], u)))
        f = np.array(filas)
        bal = (f[:, 1] + f[:, 2]) / 2
        q = lambda v: [float(np.median(v)), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
        out["por_tamano"][str(n)] = {"normales_locales": nn, "umbral": q(f[:, 0]), "sensibilidad": q(f[:, 1]),
                                     "especificidad": q(f[:, 2]), "exactitud_balanceada": q(bal),
                                     "mejora_bal_prob": float((bal > (sens0 + esp0) / 2).mean())}
    res["regiones"][r] = out
json.dump(res, open(os.path.join(SALIDA, "c3_recalibracion_externa.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Figura: sensibilidad y especificidad en la fuente externa segun cuantas radiografias locales se usan para el umbral
fig, ejes = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [2, 1.1]})
for ax, r in zip(ejes, NOM):
    o = res["regiones"][r]
    ns = [int(k) for k in o["por_tamano"]]
    for met, color, mk in (("sensibilidad", "#1747c9", "o"), ("especificidad", "#9c4505", "s")):
        med = [o["por_tamano"][str(n)][met][0] for n in ns]
        lo = [o["por_tamano"][str(n)][met][1] for n in ns]
        hi = [o["por_tamano"][str(n)][met][2] for n in ns]
        ax.plot(ns, med, marker=mk, color=color, label=met.capitalize() + " (umbral local)")
        ax.fill_between(ns, lo, hi, color=color, alpha=.15)
        ax.axhline(o["umbral_oe2"][met], color=color, ls="--", lw=1.2, label=met.capitalize() + " (umbral del OE2)")
    ax.set_title("%s externa (%d hallazgos, %d normales)" % (NOM[r], o["hallazgos"], o["normales"]), fontsize=11)
    ax.set_xlabel("Radiografías locales para fijar el umbral", fontsize=10)
    ax.set_ylim(-0.02, 1.02)
    ax.grid(alpha=.3)
ejes[0].set_ylabel("Valor en las radiografías restantes", fontsize=10)
h, l = ejes[0].get_legend_handles_labels()
fig.legend(h, l, fontsize=9, loc="lower center", ncol=4, frameon=False)
fig.tight_layout(rect=(0, 0.09, 1, 1))
fig.savefig(os.path.join(SALIDA, "figuras", "c3_recalibracion_externa.png"), dpi=200)
print(json.dumps(res, ensure_ascii=False, indent=1))
