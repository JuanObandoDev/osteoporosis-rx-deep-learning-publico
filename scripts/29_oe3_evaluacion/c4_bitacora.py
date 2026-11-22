# Registro del analisis complementario 4 (no inferioridad con la validacion cruzada) y del estudio futuro propuesto.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma, con_ic
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "c4_validacion_cruzada.json"), encoding="utf-8"))
a8 = json.load(open(os.path.join(SALIDA, "a8_literatura.json"), encoding="utf-8"))
pot = json.load(open(os.path.join(SALIDA, "c1_potencia.json"), encoding="utf-8"))["regiones"]
R = o["regiones"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
ARQ = {"swin_t": "Swin-T", "efficientnet_b3": "EfficientNet-B3"}

b = Bitacora("c4")
T = "Análisis complementario 4 — No inferioridad con la validación cruzada del OE2 (secundario)"
assert not b.existe(T)
b.H(T)
b.B("Propósito.", "La prueba interna no tiene tamaño para demostrar no inferioridad (análisis complementario 1). Como "
    "evidencia de apoyo, repetimos la comparación de la Actividad 8 con las predicciones fuera de pliegue de la "
    "validación cruzada de 5 pliegues del OE2, que cubren casi todo el corpus que no es de prueba. No reemplaza al "
    "resultado principal, que sigue siendo el de la prueba interna.")
b.B("Cómo.", "Usamos la arquitectura elegida en cada región (rodilla %s, cadera %s, mandíbula %s): cada radiografía de "
    "entrenamiento y validación tiene la predicción del modelo del pliegue que no la vio. No reentrenamos nada y no "
    "tocamos la prueba (lo verifica el script). Aplicamos la misma regla de no inferioridad, con IC95 por remuestreo "
    "agrupado, con dos umbrales: el de Youden del OE2 y 0,5."
    % tuple(ARQ[o["arquitecturas"][r]] for r in NOM))
b.B("Dos cautelas.", "(1) El umbral de Youden se fijó en el OE2 con estas mismas predicciones fuera de pliegue, así que "
    "con Youden el resultado es optimista; con 0,5 no hay ese sesgo, pero tampoco es el umbral del pipeline. (2) No es el "
    "modelo final: son cinco modelos, uno por pliegue, entrenados con algo menos de datos.")
filas = [["Región (n: hallazgos / normales)", "Conjunto y umbral", "Sensibilidad (IC95)", "Especificidad (IC95)",
          "AUC-ROC (IC95)", "Veredicto"]]
for r in NOM:
    x = R[r]
    t = a8["capa3"][r]
    filas.append(["%s (%d / %d)" % (NOM[r], x["hallazgos"], x["normales"]), "Prueba interna, Youden (A8)",
                  con_ic(t["sensibilidad"]), con_ic(t["especificidad"]), "—", t["region"]])
    for nm, et in (("youden", "Validación cruzada, Youden"), ("0_5", "Validación cruzada, 0,5")):
        m = x[nm]["metricas"]
        filas.append(["", et, con_ic(m["sensibilidad"]), con_ic(m["especificidad"]), con_ic(m["auc_roc"]), x[nm]["region"]])
b.tabla(filas, [1700, 1900, 1500, 1500, 1400, 1000], size=7)
b.figura("c4_validacion_cruzada.png", "Sensibilidad y especificidad (IC95) en la prueba interna y en la validación cruzada "
         "del OE2 (con Youden y con 0,5), frente a los especialistas de la literatura y el límite de no inferioridad.",
         "Con cientos de radiografías los intervalos se estrechan mucho. Rodilla queda claramente por encima del límite "
         "en las dos métricas con ambos umbrales. En cadera la especificidad pasa a ser no inferior, pero la sensibilidad "
         "no alcanza la de los especialistas (0,993). En mandíbula, el umbral de Youden logra una especificidad no "
         "inferior a costa de una sensibilidad inferior, y con 0,5 ocurre lo contrario: el modelo no consigue las dos a "
         "la vez.", ancho=6.4)
b.B("Resultado.", "Rodilla: no inferior en sensibilidad y especificidad con los dos umbrales (frente a una referencia de "
    "columna, así que sigue siendo descriptivo). Cadera: especificidad no inferior (%s con Youden) y sensibilidad no "
    "concluyente con Youden (%s) e inferior con 0,5; la región queda no concluyente. Mandíbula: inferior con los dos "
    "umbrales, por la sensibilidad con Youden y por la especificidad con 0,5."
    % (coma(R["cadera"]["youden"]["metricas"]["especificidad"]["valor"]), coma(R["cadera"]["youden"]["metricas"]["sensibilidad"]["valor"])))
b.B("Qué agrega.", "Con más casos, la incertidumbre deja de ser el problema principal y aparecen los límites reales del "
    "modelo: en cadera la sensibilidad de los especialistas (0,993) es muy alta para el margen de 0,05, y en mandíbula el "
    "modelo no separa bien las clases (AUC %s), así que ningún umbral logra las dos métricas a la vez. En rodilla el "
    "resultado de la prueba interna se confirma con intervalos mucho más estrechos. La especificidad de cadera en la "
    "validación cruzada (%s) es mayor que en la prueba (%s). La diferencia viene sobre todo de las 8 normales de PelviXNet "
    "de la prueba, donde el modelo acierta solo 2; en las 26 de FracAtlas acierta 25 (Actividad 4)."
    % (coma(R["mandibula"]["0_5"]["metricas"]["auc_roc"]["valor"]), coma(R["cadera"]["youden"]["metricas"]["especificidad"]["valor"]),
       coma(a8["capa3"]["cadera"]["especificidad"]["valor"])))

b.H("Limitación de tamaño de muestra y estudio futuro propuesto")
b.B("Limitación.", "La hipótesis de no inferioridad no puede demostrarse ni rechazarse con la prueba interna en cadera y "
    "mandíbula por falta de potencia (análisis complementario 1): la prueba tiene %d normales de cadera y %d de mandíbula, y "
    "harían falta del orden de %d por clase con un lector propio. No es posible ampliar la prueba: usar radiografías de "
    "entrenamiento obligaría a reentrenar y abrir una prueba nueva, y la búsqueda de datos complementarios no encontró "
    "repositorios con licencia y con normales de la misma fuente. Los conjuntos sin licencia explícita no se pueden usar, "
    "porque sin licencia los derechos quedan reservados por el autor; solo serían utilizables con un permiso escrito."
    % (pot["cadera"]["especificidad"]["n_actual"], pot["mandibula"]["especificidad"]["n_actual"],
       pot["rodilla"]["especificidad"]["n_pareado"]["0.1"]))
b.B("Estudio futuro.", "Proponemos un estudio de lectura pareada con radiografías propias de una institución de la región "
    "(por ejemplo, de Pasto): (1) aval del comité de ética y convenio con la institución; (2) radiografías de adultos de "
    "rodilla, cadera y panorámicas, con el estándar de referencia que corresponda a cada región (densitometría cuando "
    "exista, diagnóstico de fractura confirmado o diagnóstico odontológico); (3) al menos unas %d radiografías por clase "
    "y región, para una discordancia entre modelo y lector del 10 %% (unas %d si es del 20 %%); (4) dos o más especialistas "
    "por región, leyendo a ciegas, con el análisis de Obuchowski-Rockette; (5) el pipeline congelado tal como queda en esta "
    "tesis, con ajuste local del umbral o del modelo solo en una partición separada. Ese estudio sería además la "
    "validación externa que falta en cadera."
    % (pot["rodilla"]["especificidad"]["n_pareado"]["0.1"], pot["rodilla"]["especificidad"]["n_pareado"]["0.2"]))
b.B("Archivos.", "scripts/29_oe3_evaluacion/c4_validacion_cruzada.py; resultados en resultados/oe3/c4_validacion_cruzada.json "
    "y resultados/oe3/figuras/c4_validacion_cruzada.png; predicciones fuera de pliegue en "
    "tesis_modelos/pipeline/capa3/<región>/cv.")
b.guardar()
