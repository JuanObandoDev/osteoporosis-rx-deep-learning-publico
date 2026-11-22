# Registro del analisis complementario 3 (ajuste local del umbral en la prueba externa) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "c3_recalibracion_externa.json"), encoding="utf-8"))
R = o["regiones"]
NOM = {"rodilla": "Rodilla", "mandibula": "Mandíbula"}
mi = lambda x: "%s (%s–%s)" % (coma(x[0]), coma(x[1]), coma(x[2]))

b = Bitacora("c3")
T = "Análisis complementario 3 — Ajuste local del umbral en la prueba externa (exploratorio)"
assert not b.existe(T)
b.H(T)
b.B("Propósito.", "Responder qué pasaría si un centro nuevo usara el modelo: ¿bastaría con fijar el umbral usando unas "
    "pocas radiografías propias para recuperar la especificidad que se pierde en la prueba externa (Actividad 4)? Es un "
    "análisis posterior y exploratorio: usa la prueba externa, no cambia el umbral del pipeline (fijado en el OE2) y no "
    "modifica ningún resultado principal.")
b.B("Cómo.", "Simulamos %d veces a un centro que etiqueta n radiografías de la fuente externa (muestra estratificada por "
    "clase), fija con ellas el umbral de Youden y aplica el modelo al resto. Medimos la sensibilidad, la especificidad y la "
    "exactitud balanceada siempre en las radiografías que no se usaron para fijar el umbral, y reportamos la mediana y el "
    "intervalo del 95 %% de las simulaciones. Rodilla: n de 10 a 100. Mandíbula: n de 20 a 60, con solo 5 normales en "
    "toda la fuente externa." % o["repeticiones"])
filas = [["Región", "Radiografías locales (normales)", "Sensibilidad", "Especificidad", "Exactitud balanceada",
          "Veces que mejora la exactitud bal."]]
for r in NOM:
    u = R[r]["umbral_oe2"]
    filas.append([NOM[r], "Umbral del OE2", coma(u["sensibilidad"]), coma(u["especificidad"]), coma(u["exactitud_balanceada"]), "—"])
    for n, x in R[r]["por_tamano"].items():
        filas.append(["", "%s (%d)" % (n, x["normales_locales"]), mi(x["sensibilidad"]), mi(x["especificidad"]),
                      mi(x["exactitud_balanceada"]), "%d %%" % round(100 * x["mejora_bal_prob"])])
b.tabla(filas, [1000, 1500, 1650, 1650, 1650, 1550], size=7)
b.figura("c3_recalibracion_externa.png", "Sensibilidad y especificidad en la fuente externa cuando el umbral se fija con n "
         "radiografías locales (línea continua: mediana; banda: 95 % de las simulaciones) frente al umbral del OE2 (línea "
         "discontinua).",
         "En rodilla, el umbral local cambia el reparto entre las dos métricas (la especificidad sube de 0,33 a cerca de "
         "0,6 y la sensibilidad baja de 0,85 a cerca de 0,55), pero la exactitud balanceada no mejora con ningún tamaño de "
         "muestra, y las bandas son muy anchas. En mandíbula, las bandas de especificidad van de 0 a 1 porque solo hay 5 "
         "normales: no se puede sacar una conclusión.", ancho=6.4)
rb = R["rodilla"]["por_tamano"]
b.B("Resultado.", "Rodilla: con 10 a 100 radiografías locales, la exactitud balanceada queda en %s–%s de mediana, igual "
    "que con el umbral del OE2 (%s), y supera a este solo en el %d–%d %% de las simulaciones. Mandíbula: la mejora aparente "
    "de la exactitud balanceada descansa en 1 a 3 normales locales y se evalúa con 2 a 4; no es interpretable."
    % (coma(min(x["exactitud_balanceada"][0] for x in rb.values())), coma(max(x["exactitud_balanceada"][0] for x in rb.values())),
       coma(R["rodilla"]["umbral_oe2"]["exactitud_balanceada"]),
       round(100 * min(x["mejora_bal_prob"] for x in rb.values())), round(100 * max(x["mejora_bal_prob"] for x in rb.values()))))
b.B("Qué significa.", "El problema de la prueba externa de rodilla no es de calibración sino de discriminación: con AUC "
    "0,653, ningún umbral separa bien las clases en la fuente nueva, y moverlo solo cambia qué error se comete. Por eso un "
    "ajuste barato (fijar el umbral o recalibrar las probabilidades, que no cambian el orden de los casos) no basta. Para "
    "usar el modelo en otra institución haría falta adaptarlo con radiografías locales etiquetadas (por ejemplo, ajuste "
    "fino de la última capa) y validarlo de nuevo, lo que queda como trabajo futuro.")
b.B("Limitaciones.", "Es un análisis posterior sobre la prueba externa, con 27 normales en rodilla y 5 en mandíbula; las "
    "simulaciones comparten las mismas radiografías, así que sus bandas describen la variabilidad del procedimiento y no "
    "un intervalo de confianza poblacional.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/c3_recalibracion_externa.py; resultados en "
    "resultados/oe3/c3_recalibracion_externa.json y resultados/oe3/figuras/c3_recalibracion_externa.png.")
b.guardar()
