# Figura y registro de la Actividad 3 (pipeline de punta a punta) en la Bitacora OE3.
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma, con_ic
from bitacora_oe3 import Bitacora, FIG

o = json.load(open(os.path.join(SALIDA, "a3_punta_a_punta.json"), encoding="utf-8"))
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
R = list(NOM)

plt.rcParams.update({"font.size": 9})
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for a, met in zip(ax, ("sensibilidad", "especificidad")):
    for k, (fuente, col, lab) in enumerate(((o["capa3_sola"], "#1f5f8b", "Capa 3 sola"),
                                           ({r: o["regiones"][r] for r in R}, "#c47a2c", "Punta a punta"))):
        x = np.arange(3) + (k - 0.5) * 0.36
        v = np.array([fuente[r][met]["valor"] for r in R])
        lo = v - np.array([fuente[r][met]["ic_inf"] for r in R])
        hi = np.array([fuente[r][met]["ic_sup"] for r in R]) - v
        a.bar(x, v, 0.34, color=col, label=lab)
        a.errorbar(x, v, yerr=[lo, hi], fmt="none", ecolor="black", capsize=3, lw=1)
    a.set_xticks(range(3), [NOM[r] for r in R]); a.set_title(met.capitalize()); a.set_ylim(0, 1.05)
ax[0].legend(loc="lower left", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a3_sola_vs_punta.png"), dpi=200); plt.close(fig)

b = Bitacora("a3")
assert not b.existe("Actividad 3 — Validación del pipeline de punta a punta")
b.H("Actividad 3 — Validación del pipeline de punta a punta")
b.B("Propósito.", "Medir el pipeline como lo usaría una persona: cada radiografía pasa por las capas 0 a 3 en orden y "
    "termina en un destino. Así sabemos cuánto se pierde por los errores de las capas previas frente a la capa 3 sola.")
b.B("Cómo.", "Usamos las predicciones de prueba de la Actividad 2 y la regla de errores del plan: una anomalía acierta si se "
    "detiene en la capa 0 o la 1; una radiografía de otra región acierta si termina como región no disponible; una "
    "radiografía válida de rodilla, cadera o mandíbula solo acierta si llega a su región y la capa 3 acierta. Si se rechaza "
    "o va a otra región, cuenta como falso negativo cuando tiene hallazgo y como falso positivo cuando es normal.")
d = o["destinos"]
fila = lambda et: [str(d[c].get(et, 0)) for c in ("no_radiografia", "anomalia", "region_no_disponible",
                                                     "resultado:rodilla", "resultado:cadera", "resultado:mandibula")]
b.tabla([["Etiqueta real", "No radiografía", "Anomalía", "Región no disponible", "Resultado rodilla", "Resultado cadera",
          "Resultado mandíbula"]] + [[n, *fila(e)] for e, n in (("anomalia", "Anomalía (47)"), ("rodilla", "Rodilla (225)"),
                                                                  ("cadera", "Cadera (54)"), ("mandibula", "Mandíbula (123)"),
                                                                  ("otra", "Otra región (225)"))],
        [1800, 1150, 1150, 1300, 1200, 1200, 1200], size=8)
b.B("Destinos.", "La capa 0 detiene 4 radiografías reales (2 anomalías y 2 de rodilla, por estar lejos de lo visto en "
    "entrenamiento). Se detienen %s de las anomalías; las 3 que llegan a la capa 3 son de cadera y reciben un resultado de "
    "cadera. De las radiografías de otra región, %s terminan como región no disponible; una se rechaza como anomalía y 2 "
    "reciben un resultado de rodilla." % (con_ic(o["anomalias_detenidas"]), con_ic(o["otra_region_rechazada"])))
filas = [["Región", "Sensibilidad, capa 3 sola", "Sensibilidad, punta a punta", "Especificidad, capa 3 sola",
          "Especificidad, punta a punta", "Sin resultado"]]
for r in R:
    s, p = o["capa3_sola"][r], o["regiones"][r]
    filas.append([NOM[r], con_ic(s["sensibilidad"]), con_ic(p["sensibilidad"]), con_ic(s["especificidad"]),
                  con_ic(p["especificidad"]), "%d/%d" % (p["sin_resultado"]["k"], p["sin_resultado"]["n"])])
b.tabla(filas, [1200, 1600, 1600, 1600, 1600, 1400], size=8)
b.figura("a3_sola_vs_punta.png", "Sensibilidad y especificidad de la capa 3 sola (región real) y del pipeline de punta a "
         "punta en la prueba interna, con IC95.",
         "Cadera y mandíbula no pierden nada en el pipeline completo, porque las capas 0 a 2 no se equivocan con sus "
         "radiografías válidas. Rodilla pierde 0,038 de sensibilidad y 0,080 de especificidad. Se debe a las 12 placas de "
         "rodilla que se quedan sin resultado: 10 que la capa 2 envía a otra región y 2 que la capa 0 rechaza. Por la "
         "regla conservadora, cada una cuenta como error.", ancho=5.8)
t = o["tiempos"]
b.B("Tiempo por radiografía.", "Medimos el pipeline completo (lectura, preprocesamiento y capas 0 a 3) sobre 100 "
    "radiografías de la prueba interna elegidas al azar. En la RTX 3050 la mediana es de %d ms (percentil 95: %d ms). En "
    "CPU con 8 hilos es de %d ms (percentil 95: %d ms). En ambos casos responde en menos de un segundo." % (
        t["gpu"]["mediana_ms"], t["gpu"]["p95_ms"], t["cpu"]["mediana_ms"], t["cpu"]["p95_ms"]))
b.B("Observación.", "Las tres anomalías de cadera que llegan a la capa 3 muestran el riesgo principal del pipeline: una "
    "radiografía fuera de los criterios del estudio puede recibir un resultado. Las tres son de FracAtlas; dos tienen "
    "etiqueta dudosa en la revisión de anomalías.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/punta_a_punta.py (regla), a3_punta_a_punta.py y a3_tiempos.py; resultados en "
    "resultados/oe3/a3_punta_a_punta.json, a3_destinos_prueba.csv y a3_tiempos.json.")
b.guardar()
