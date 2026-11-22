# Registro de la Actividad 8 (comparacion con los especialistas de la literatura) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma, con_ic
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a8_literatura.json"), encoding="utf-8"))
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
REF = {"rodilla": "C25 (columna, convencional)", "cadera": "C18 (radiólogos y ortopedistas)", "mandibula": "C21 (odontólogos)"}
MET = ("sensibilidad", "especificidad")

b = Bitacora("a8")
assert not b.existe("Actividad 8 — Comparación con los especialistas de la literatura")
b.H("Actividad 8 — Comparación con los especialistas de la literatura")
b.B("Propósito.", "Contrastar la hipótesis del plan: que la sensibilidad y la especificidad del modelo de cada región no son "
    "inferiores, con un margen de 0,05, a las de los especialistas publicados que recopilamos en el OE1. Es la comparación "
    "con especialistas mientras la lectura propia (actividades 9 y 10) está en pausa.")
b.B("Cómo.", "Aplicamos la regla fijada en el plan al IC95 por remuestreo de la Actividad 2: no inferior si el límite "
    "inferior supera la referencia menos 0,05; inferior si el límite superior queda por debajo; no concluyente en los "
    "demás casos. Una región es no inferior solo si lo es en las dos métricas. Cadera y mandíbula llevan la corrección de "
    "Holm; rodilla es descriptiva. Hacemos lo mismo con el pipeline de punta a punta (Actividad 3).")
filas = [["Región y referencia", "Métrica", "Referencia (límite)", "Capa 3 (IC95)", "Veredicto capa 3", "Punta a punta (IC95)",
          "Veredicto punta a punta"]]
for r in NOM:
    for m in MET:
        x, p = o["capa3"][r][m], o["punta_a_punta"][r][m]
        filas.append(["%s, %s" % (NOM[r], REF[r]) if m == "sensibilidad" else "", m.capitalize(),
                      "%s (%s)" % (coma(x["referencia"]), coma(x["limite"])), con_ic(x), x["veredicto"], con_ic(p), p["veredicto"]])
b.tabla(filas, [1700, 1100, 1200, 1400, 1100, 1400, 1100], size=7)
h = o["holm"]
b.B("Resultado por región.", "Rodilla: no inferior en las dos métricas frente a C25, como comparación descriptiva. Cadera: "
    "no concluyente; la especificidad (0,794) queda por debajo de la de los especialistas (0,877) y su IC95 incluye el "
    "límite 0,827. Mandíbula: inferior en sensibilidad (0,796 frente a 0,92; el límite superior del IC95, 0,8696, queda "
    "apenas por debajo del límite 0,87, así que el veredicto es frágil) y no concluyente en especificidad. Con Holm, ninguna de las dos regiones con prueba formal rechaza la hipótesis "
    "nula de inferioridad (p ajustado %s en cadera y %s en mandíbula)." % (coma(h["cadera"]["p_holm"]), coma(h["mandibula"]["p_holm"])))
b.B("Sensibilidad de cadera.", "Según el plan, la sensibilidad de cadera (20/20) es no inferior, porque el remuestreo da un "
    "IC95 de 1,000 a 1,000. Con el intervalo de Wilson (%s–%s), que no se reduce a cero, el veredicto es no concluyente. Lo "
    "reportamos como no concluyente en la conclusión, porque 20 fracturas no bastan para afirmar no inferioridad frente a "
    "una sensibilidad de 0,993. El veredicto de la región no cambia: es no concluyente de todos modos por la "
    "especificidad." % (coma(o["capa3"]["cadera"]["sensibilidad"]["wilson"]["ic_inf"]), coma(o["capa3"]["cadera"]["sensibilidad"]["wilson"]["ic_sup"])))
b.figura("a8_no_inferioridad.png", "Sensibilidad y especificidad (IC95) de la capa 3 sola y del pipeline de punta a punta "
         "frente a la referencia de especialistas de cada región (línea negra) y el límite de no inferioridad (línea roja "
         "discontinua).",
         "Solo rodilla supera el límite en las dos métricas, y su referencia es de otra región anatómica (columna), con una "
         "especificidad de los lectores muy baja (0,36). En cadera la sensibilidad está al nivel de los especialistas, pero "
         "la especificidad no alcanza a demostrarse. En mandíbula el modelo queda por debajo de los odontólogos en "
         "sensibilidad. El pipeline completo solo modifica rodilla, y no cambia ningún veredicto.", ancho=6.2)
sec = o["secundarias"]
b.B("Referencias secundarias.", "Frente a los médicos de primer contacto de C18 (0,956 / 0,822), cadera es no inferior en "
    "sensibilidad y no concluyente en especificidad. Frente a C22 (cirujanos maxilofaciales, lesión periapical, "
    "sensibilidad 0,51), la sensibilidad de mandíbula es no inferior. Frente a la radiografía digital de C25 (0,72 / "
    "0,47), rodilla es no inferior en ambas.")
b.B("Diferencias entre estudios.", "Las comparaciones son con valores publicados, no con lectores que vieran nuestras "
    "radiografías: cambian la población, el estándar de referencia, la prevalencia y el tipo de placa. Rodilla se compara con "
    "lectores de radiografía de columna frente a densitometría (C25), porque no hay estudios de especialistas en radiografía "
    "de rodilla; nuestra etiqueta de rodilla viene del conjunto Zenodo, no de una densitometría propia. Cadera: C18 usa "
    "radiografía AP de pelvis con otra mezcla de fracturas. Mandíbula: C21 evalúa pérdida ósea periodontal, mientras "
    "nuestra etiqueta junta periodontitis apical y reabsorción. Por eso F1 y MCC no se comparan, y los veredictos "
    "describen el modelo en nuestros datos, no una equivalencia clínica.")
b.B("Conclusión de las actividades 2 a 8.", "Rodilla y cadera discriminan bien en la prueba interna, pero la evidencia "
    "sugiere que parte de su desempeño viene de rasgos propios de cada fuente: rodilla cae en la prueba externa, y en "
    "cadera las variables que no ven el hueso casi igualan al modelo y el ruido leve destruye la especificidad. Mandíbula no "
    "alcanza a los especialistas y tiene muy pocas normales para medirla; es coherente con mostrarla como región en "
    "evaluación en la interfaz. Las capas 1 y 2 funcionan bien dentro y fuera de la institución.")
b.B("Pendiente.", "(1) Actividades 9 y 10, "
    "lectura de especialistas propios, en pausa sin respuesta de David. (2) Actividad 11, tabla comparativa final y listas "
    "CLAIM 2024, TRIPOD+AI y STARD 2015.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a8_literatura.py; resultados en resultados/oe3/a8_literatura.json.")
b.guardar()
