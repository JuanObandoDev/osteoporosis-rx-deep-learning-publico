# Registro del analisis complementario 1 (tamano de muestra y potencia) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "c1_potencia.json"), encoding="utf-8"))
R = o["regiones"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}

b = Bitacora("c1")
T = "Análisis complementario 1 — Tamaño de muestra y potencia"
assert not b.existe(T)
b.H(T)
b.B("Propósito.", "Medir si la prueba interna tiene suficientes radiografías para contrastar la hipótesis de no "
    "inferioridad con margen de 0,05, y cuántas harían falta. Es un análisis complementario: usa solo los conteos de la "
    "prueba (cuántas normales y cuántos hallazgos hay por región), no cambia ningún veredicto de la Actividad 8 y sirve "
    "para planear las actividades 9 y 10 y estudios futuros.")
b.B("Cómo.", "Usamos la regla del plan: alfa unilateral de 0,025 (IC95) y potencia de 0,80. Calculamos, para cada región "
    "y métrica, el número de radiografías de la clase correspondiente (hallazgos para la sensibilidad, normales para la "
    "especificidad) que se necesitan en dos diseños. Frente a la literatura: una proporción contra el valor publicado, "
    "suponiendo que el modelo es igual al especialista (aproximación normal). Con un lector propio sobre las mismas "
    "placas: McNemar de no inferioridad con diferencia verdadera cero (aproximación de Nam, 1997), suponiendo que modelo "
    "y lector discrepan en el 10 % o el 20 % de las placas; este diseño no depende de la región, solo de la discordancia. "
    "También calculamos la potencia que tiene hoy la prueba si el modelo fuera igual al especialista.")
filas = [["Región", "Métrica", "Disponibles", "Semiancho IC95 actual", "Necesarios frente a la literatura",
          "Potencia actual", "Necesarios con lector (10 % / 20 %)"]]
for r in NOM:
    for m in ("sensibilidad", "especificidad"):
        x = R[r][m]
        filas.append([NOM[r] if m == "sensibilidad" else "", m.capitalize(), x["n_actual"],
                      "±" + coma(x["semiancho_ic95_actual"]) if x["semiancho_ic95_actual"] else "—",
                      x["n_si_igual_a_referencia"], coma(x["potencia_actual_si_igual"]),
                      "%d / %d" % (x["n_pareado"]["0.1"], x["n_pareado"]["0.2"])])
b.tabla(filas, [1100, 1200, 1000, 1300, 1500, 1100, 1800], size=8)
b.figura("c1_potencia.png", "Radiografías disponibles en la prueba interna frente a las necesarias para demostrar no "
         "inferioridad con margen de 0,05 y potencia de 0,80, por región y métrica (escala logarítmica).",
         "En todas las regiones y métricas la prueba interna tiene menos radiografías de las necesarias. La distancia es "
         "mayor en la especificidad de mandíbula (10 normales frente a 314 con lector o 755 frente a la literatura) y de "
         "cadera (34 frente a 314 o 415). Por eso los veredictos «no concluyente» de la Actividad 8 son lo esperable con "
         "este tamaño de muestra y no una falla del modelo ni del análisis.", ancho=6.4)
b.B("Resultado.", "Con la prueba actual, la potencia para demostrar no inferioridad si el modelo fuera igual al "
    "especialista va de %s a %s: en el mejor caso, una de cada tres veces. El único veredicto «no inferior» con una "
    "referencia formal (rodilla) se obtiene porque el modelo supera con amplitud a la referencia de columna "
    "(especificidad 0,787 frente a 0,36), no porque la prueba tenga potencia para detectar diferencias de 0,05."
    % (coma(min(R[r][m]["potencia_actual_si_igual"] for r in NOM for m in R[r])),
       coma(max(R[r][m]["potencia_actual_si_igual"] for r in NOM for m in R[r]))))
b.B("Cadera y mandíbula.", "En la especificidad de cadera (0,794 frente a 0,877) y en la sensibilidad de mandíbula "
    "(0,796 frente a 0,92) el valor observado del modelo queda por debajo del límite de no inferioridad. Si esos valores "
    "fueran los verdaderos, ningún tamaño de muestra permitiría demostrar no inferioridad: más radiografías solo "
    "estrecharían el intervalo alrededor de un valor inferior. En cambio, la especificidad de mandíbula (5 de 10) es tan "
    "imprecisa (±0,31) que todavía es compatible con valores por encima y por debajo de la referencia.")
b.B("Implicación para la lectura de especialistas.", "Con un lector propio sobre las mismas placas, el diseño pareado "
    "necesita unas 314 radiografías de cada clase si discrepan en el 10 %, y 628 si discrepan en el 20 %. La prueba "
    "interna completa no alcanza en ninguna región; con la muestra disponible, la lectura de las actividades 9 y 10 "
    "serviría para estimar las diferencias con su IC95 y analizar los casos en que discrepan, no para demostrar no "
    "inferioridad. Donde más aporta es en rodilla, que no tiene referencia de especialistas en la literatura.")
b.B("Limitaciones.", "La aproximación normal es optimista con proporciones cercanas a 1 (sensibilidad de cadera, "
    "referencia 0,993), y la discordancia entre lector y modelo es un supuesto, porque todavía no hay lector. Los números "
    "deben leerse como orden de magnitud: cientos de radiografías por clase, frente a decenas disponibles.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/c1_potencia.py; resultados en resultados/oe3/c1_potencia.json y "
    "resultados/oe3/figuras/c1_potencia.png.")
b.guardar()
