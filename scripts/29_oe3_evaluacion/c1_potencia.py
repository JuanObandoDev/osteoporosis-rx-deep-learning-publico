# Analisis complementario 1: tamano de muestra y potencia para la hipotesis de no inferioridad (margen 0,05).
# No usa la prueba para nada mas que los conteos (cuantas normales y hallazgos hay); no cambia ningun veredicto.
import json, os, sys
import numpy as np
from scipy.stats import norm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA

MARGEN, ALFA, POTENCIA = 0.05, 0.025, 0.80     # alfa unilateral del plan (IC95 bilateral)
ZA, ZB = norm.ppf(1 - ALFA), norm.ppf(POTENCIA)
DISCORDANCIA = (0.10, 0.20)                   # fraccion de placas en que lector y modelo discrepan (supuesto)
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}

a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))
a8 = json.load(open(os.path.join(SALIDA, "a8_literatura.json"), encoding="utf-8"))


def n_frente_a_valor(p, ref):
    """Casos (de la clase) para que el limite inferior del IC95 supere ref - margen con probabilidad POTENCIA,
    si la proporcion verdadera del modelo es p. Aproximacion normal de una proporcion frente a un valor fijo."""
    lim = ref - MARGEN
    if p <= lim:
        return float("inf")
    return ((ZA * np.sqrt(lim * (1 - lim)) + ZB * np.sqrt(p * (1 - p))) / (p - lim)) ** 2


def potencia_frente_a_valor(p, ref, n):
    lim = ref - MARGEN
    if p <= lim or n == 0:
        return 0.0
    return float(norm.cdf(((p - lim) * np.sqrt(n) - ZA * np.sqrt(lim * (1 - lim))) / np.sqrt(p * (1 - p))))


def n_pareado(psi):
    """McNemar de no inferioridad con diferencia verdadera 0 (Nam 1997, aproximacion): casos de la clase."""
    return (ZA + ZB) ** 2 * psi / MARGEN ** 2


res = {"margen": MARGEN, "alfa_unilateral": ALFA, "potencia": POTENCIA, "regiones": {}}
for r in NOM:
    c = a2["capa3"][r]["youden"]["conteos"]
    clases = {"sensibilidad": c["tp"] + c["fn"], "especificidad": c["tn"] + c["fp"]}
    res["regiones"][r] = {}
    for m, n_actual in clases.items():
        x = a8["capa3"][r][m]
        ref, obs = x["referencia"], x["valor"]
        d = {"n_actual": int(n_actual), "referencia": ref, "observado": round(obs, 4),
             "semiancho_ic95_actual": round(1.96 * np.sqrt(obs * (1 - obs) / n_actual), 3) if 0 < obs < 1 else None,
             "n_si_igual_a_referencia": int(np.ceil(n_frente_a_valor(ref, ref))),
             "potencia_actual_si_igual": round(potencia_frente_a_valor(ref, ref, n_actual), 3),
             "n_pareado": {str(p): int(np.ceil(n_pareado(p))) for p in DISCORDANCIA}}
        no = n_frente_a_valor(obs, ref)
        d["n_si_igual_a_observado"] = None if np.isinf(no) else int(np.ceil(no))
        res["regiones"][r][m] = d
json.dump(res, open(os.path.join(SALIDA, "c1_potencia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Figura: casos disponibles frente a casos necesarios (escala logaritmica)
fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, m, titulo in zip(ejes, ("sensibilidad", "especificidad"), ("Sensibilidad (casos con hallazgo)", "Especificidad (casos normales)")):
    y = np.arange(len(NOM))
    act = [res["regiones"][r][m]["n_actual"] for r in NOM]
    ref = [res["regiones"][r][m]["n_si_igual_a_referencia"] for r in NOM]
    par = [res["regiones"][r][m]["n_pareado"]["0.1"] for r in NOM]
    ax.barh(y + 0.27, act, 0.26, color="#1747c9", label="Disponibles en la prueba interna")
    ax.barh(y, par, 0.26, color="#7aa6e8", label="Necesarios, lector pareado (10 % discordancia)")
    ax.barh(y - 0.27, ref, 0.26, color="#9c4505", label="Necesarios, frente a la literatura")
    for k in range(len(NOM)):
        for v, dy in ((act[k], 0.27), (par[k], 0), (ref[k], -0.27)):
            ax.text(v * 1.08, k + dy, str(v), va="center", fontsize=9)
    ax.set_xscale("log"); ax.set_xlim(5, 3000)
    ax.set_yticks(y, [NOM[r] for r in NOM], fontsize=11)
    ax.set_title(titulo, fontsize=12)
    ax.set_xlabel("Número de radiografías (escala logarítmica)", fontsize=10)
    ax.grid(axis="x", alpha=.3)
h, l = ejes[0].get_legend_handles_labels()
fig.legend(h, l, fontsize=10, loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(os.path.join(SALIDA, "figuras", "c1_potencia.png"), dpi=200)
print(json.dumps(res, ensure_ascii=False, indent=1))
