# Registro de la Actividad 6 (robustez y reproducibilidad) en la Bitacora OE3.
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a6_robustez.json"), encoding="utf-8"))
P, S, PL = o["perturbaciones"], o["semillas"], o["pliegues"]
COL = [("base_0", "Original"), ("contraste_-0.2", "Contr. −20 %"), ("contraste_0.2", "Contr. +20 %"), ("brillo_-0.2", "Brillo −20 %"),
       ("brillo_0.2", "Brillo +20 %"), ("ruido_5", "Ruido σ 5"), ("ruido_10", "Ruido σ 10"), ("rotacion_-5", "Rot. −5°"),
       ("rotacion_5", "Rot. +5°")]
FIL = [("capa0_rechazadas_reales", "Capa 0: reales rechazadas (de 674)", 0), ("capa1_sens", "Capa 1: sensibilidad", 3),
       ("capa1_esp", "Capa 1: especificidad", 3), ("capa2_exactitud", "Capa 2: exactitud", 3),
       ("rodilla_pap_sens", "Rodilla, punta a punta: sens.", 3), ("rodilla_pap_esp", "Rodilla, punta a punta: esp.", 3),
       ("cadera_pap_sens", "Cadera, punta a punta: sens.", 3), ("cadera_pap_esp", "Cadera, punta a punta: esp.", 3),
       ("mandibula_pap_sens", "Mandíbula, punta a punta: sens.", 3), ("mandibula_pap_esp", "Mandíbula, punta a punta: esp.", 3),
       ("rodilla_auc", "Rodilla: AUC-ROC capa 3", 3), ("cadera_auc", "Cadera: AUC-ROC capa 3", 3), ("mandibula_auc", "Mandíbula: AUC-ROC capa 3", 3)]
fmt = lambda v, k: str(int(v)) if k == 0 else coma(v, 3)[1:] if v < 1 else coma(v, 3)[:4]

b = Bitacora("a6")
assert not b.existe("Actividad 6 — Robustez y reproducibilidad")
b.H("Actividad 6 — Robustez y reproducibilidad")
b.B("Propósito.", "Medir cuánto cambian las decisiones del pipeline ante variaciones de adquisición que pueden ocurrir en la "
    "práctica, y cuánto dependen los resultados de la semilla y del pliegue de entrenamiento.")
b.B("Perturbaciones.", "Sobre las imágenes armonizadas de la prueba interna aplicamos los niveles del plan: contraste ±20 %% "
    "(alrededor de la media), brillo ±20 %% (factor multiplicativo), ruido gaussiano σ 5 y 10 en escala 0–255 y rotación "
    "±5°. Pasamos cada versión por las capas 0 a 3 en la RTX 3050 y aplicamos la regla de punta a punta. La versión sin "
    "perturbar reproduce las predicciones de la Actividad 2 (diferencia máxima de probabilidad de %s)." % (
        ("%.5f" % o["control"]["max_dif_p1"]).replace(".", ",")))
b.tabla([["Medida"] + [c for _, c in COL]] + [[et] + [fmt(P[n][k], d) for n, _ in COL] for k, et, d in FIL],
        [2000] + [780] * 9, size=7)
b.P("En la tabla, los decimales se escriben sin el cero inicial (,936 = 0,936).")
b.figura("a6_robustez.png", "Cambio de sensibilidad y especificidad de punta a punta en la prueba interna con cada "
         "perturbación, frente a la imagen original.",
         "Contraste, brillo y rotación mueven el resultado poco en cadera y mandíbula, y hasta 0,14 en rodilla: con brillo "
         "+20 % la sensibilidad de rodilla baja de 0,897 a 0,757. El ruido es el punto débil. Con σ 5, un ruido casi "
         "invisible, la especificidad de cadera cae de 0,794 a 0,088: el modelo marca fractura en casi todas las caderas "
         "normales. La sensibilidad de mandíbula cae de 0,796 a 0,345. Con σ 10 la capa 0 rechaza 242 de 674 radiografías "
         "reales, y la capa 1 detecta solo el 62 % de las anomalías. Los modelos de cadera y mandíbula dependen de la "
         "textura fina de la imagen; puede ser parte del atajo por fuente que vimos en las actividades 4 y 7.", ancho=6.4)
b.B("Semillas.", "Con la misma arquitectura de cada posición, las otras dos semillas entrenadas en el OE2 dan en la prueba "
    "interna (capa 3 con la región real y el umbral de Youden; sin capa 0 ni punta a punta, porque la referencia de la "
    "capa 0 corresponde a la capa 2 con semilla 44):")
pos = [("capa1_sens", "Capa 1: sensibilidad"), ("capa2_exactitud", "Capa 2: exactitud"), ("rodilla_sens", "Rodilla: sens."),
       ("rodilla_esp", "Rodilla: esp."), ("rodilla_auc", "Rodilla: AUC-ROC"), ("cadera_sens", "Cadera: sens."),
       ("cadera_esp", "Cadera: esp."), ("cadera_auc", "Cadera: AUC-ROC"), ("mandibula_sens", "Mandíbula: sens."),
       ("mandibula_esp", "Mandíbula: esp."), ("mandibula_auc", "Mandíbula: AUC-ROC")]
b.tabla([["Medida", "Semilla 42", "Semilla 43", "Semilla 44", "Rango"]] +
        [[et] + [coma(S[s][k]) for s in ("42", "43", "44")] + [coma(max(S[s][k] for s in S) - min(S[s][k] for s in S))]
         for k, et in pos], [2600, 1600, 1600, 1600, 1600], size=8)
b.B("Lectura de las semillas.", "La semilla elegida en el OE2 es 44 para capa 1, capa 2 y rodilla, y 43 para cadera y "
    "mandíbula. Las capas 1 y 2 casi no cambian con la semilla. En la capa 3 el rango llega a 0,13 en la sensibilidad de "
    "mandíbula y a 0,09 en su AUC-ROC. En la prueba, la semilla 44 de mandíbula tiene mejor AUC-ROC (0,803) que la elegida "
    "(0,715). No la cambiamos: la semilla se eligió con la validación, y cambiarla ahora sería ajustar el modelo a la prueba.")
filas = [["Posición", "Sensibilidad (mín.–máx.)", "Especificidad (mín.–máx.)", "AUC-ROC (mín.–máx.)"]]
rg = lambda L, k: "%s–%s" % (coma(min(x[k] for x in L)), coma(max(x[k] for x in L)))
for k, et in (("capa1", "Capa 1"), ("rodilla", "Rodilla"), ("cadera", "Cadera"), ("mandibula", "Mandíbula")):
    filas.append([et, rg(PL[k], "sensibilidad"), rg(PL[k], "especificidad"), rg(PL[k], "auc")])
filas.append(["Capa 2 (exactitud)", rg(PL["capa2"], "exactitud"), "—", "—"])
b.B("Pliegues.", "En la validación cruzada del OE2 (TORRE, cinco pliegues, mismo umbral de la tabla de configuración), la "
    "variación entre pliegues fue:")
b.tabla(filas, [2200, 2300, 2300, 2200], size=8)
b.B("Lectura de los pliegues.", "La sensibilidad de cadera va de 0,667 a 1,000 entre pliegues: con unas 15 fracturas por "
    "pliegue, una o dos placas mueven mucho la métrica. Los valores de la prueba quedan dentro de los rangos de los "
    "pliegues, salvo la especificidad de mandíbula (0,500 frente a 0,600–0,818) y la de cadera (0,794 frente a "
    "0,848–0,978).")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a6_probabilidades.py (GPU) y a6_robustez.py; probabilidades en "
    "resultados/oe3/a6/ y resultados en resultados/oe3/a6_robustez.json.")
b.guardar()
