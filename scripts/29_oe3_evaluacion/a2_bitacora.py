# Anota en la Bitacora OE3 los resultados de la Actividad 2 (evaluacion de cada capa en la prueba interna).
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, UMBRAL, coma, con_ic, wilson
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula", "otra": "Otra región"}
TIPO = {"artroplastia": "Prótesis (artroplastia)", "osteosintesis": "Osteosíntesis", "metal": "Otro metal",
        "pediatrico": "No adulto", "dudoso": "Dudosa"}
kn = lambda x: "%d/%d" % (x["k"], x["n"])

b = Bitacora("a2")
assert not b.existe("Capa 1 en la prueba interna."), "la Actividad 2 ya esta anotada"
assert b.quitar("Pendiente. Calcular los desenlaces")
c1, c2, c3 = o["capa1"], o["capa2"], o["capa3"]
g = c1["global"]

b.B("Capa 1 en la prueba interna.", "Medimos si la capa 1 separa las %d anomalías de las %d radiografías válidas con el "
    "umbral 0,5. Detecta %d de las anomalías: sensibilidad %s, con IC95 por remuestreo agrupado. Solo rechaza por error "
    "una radiografía válida: especificidad %s. Las tres anomalías que no detecta son de cadera, de FracAtlas: dos "
    "marcadas como dudosas en el etiquetado y una con material metálico pequeño." % (
        c1["conteos"]["positivos"], c1["conteos"]["n"] - c1["conteos"]["positivos"], c1["conteos"]["tp"],
        con_ic(g["sensibilidad"]), con_ic(g["especificidad"])))
b.tabla([["Grupo", "Anomalías detectadas", "Válidas aceptadas"]] +
        [[NOM[r], kn(v["anomalias"]), kn(v["validas_aceptadas"])] for r, v in c1["por_region"].items()] +
        [["Por tipo: " + TIPO[t], kn(v), "—"] for t, v in c1["por_tipo"].items()], [3600, 2700, 2700])

b.B("Capa 2 en la prueba interna.", "Entre las %d radiografías válidas, la capa 2 acierta la región en %s (exactitud; "
    "exactitud balanceada %s). Cadera y mandíbula no tienen errores. Los errores son 11 radiografías de rodilla que "
    "envía a otra región y 2 de otra región que envía a rodilla." % (
        c2["exactitud"]["n"], con_ic(c2["exactitud"]), coma(c2["exactitud_balanceada"])))
b.tabla([["Región real", "Aciertos", "Sensibilidad (IC95)"]] +
        [[NOM[r], kn(v), con_ic(v)] for r, v in c2["sensibilidad_por_region"].items()], [3000, 2400, 3600])
b.figura("a2_confusion_capa2.png", "Matriz de confusión de la capa 2 en la prueba interna (radiografías válidas; el color "
         "es la proporción por fila).",
         "Casi todos los errores de región son radiografías de rodilla que se envían a otra región: 11 de 225 (4,9 %). En el "
         "pipeline esas placas se quedan sin resultado (región no disponible); en cambio, solo 2 de las 225 placas de otra "
         "región reciben un resultado de rodilla. La Actividad 3 mide el efecto en el pipeline completo.", ancho=3.6)

filas = [["Región y umbral", "Sensibilidad", "Especificidad", "Exactitud bal.", "F1 macro", "MCC", "AUC-ROC", "AUC-PR"]]
for r in ("rodilla", "cadera", "mandibula"):
    for nombre, et in (("youden", "Youden %s" % coma(UMBRAL[r], 4)), ("0_5", "0,5")):
        f = c3[r][nombre]["metricas"]
        filas.append(["%s, %s" % (NOM[r], et), con_ic(f["sensibilidad"]), con_ic(f["especificidad"]),
                      con_ic(f["exactitud_balanceada"]), coma(f["f1_macro"]["valor"]), coma(f["mcc"]["valor"]),
                      con_ic(f["auc_roc"]) if nombre == "youden" else "igual", coma(f["auc_pr"]["valor"]) if nombre == "youden" else "igual"])
cc = lambda r, n: c3[r][n]["conteos"]
b.B("Capa 3 en la prueba interna (desenlace primario).", "Aplicamos a cada radiografía válida el modelo de hallazgos de su "
    "región real, con el umbral de Youden fijado en el OE2, y como análisis secundario con 0,5. Los IC95 son por remuestreo "
    "de grupos de partición (2 000 réplicas, semilla 2026); el de AUC-ROC es de DeLong. Rodilla: %d normales y %d con baja "
    "masa ósea; cadera: %d y %d fracturas; mandíbula: %d y %d lesiones." % (
        cc("rodilla", "youden")["n"] - cc("rodilla", "youden")["positivos"], cc("rodilla", "youden")["positivos"],
        cc("cadera", "youden")["n"] - cc("cadera", "youden")["positivos"], cc("cadera", "youden")["positivos"],
        cc("mandibula", "youden")["n"] - cc("mandibula", "youden")["positivos"], cc("mandibula", "youden")["positivos"]))
b.tabla(filas, [1500, 1300, 1300, 1300, 800, 800, 1200, 800], size=8)
b.figura("a2_roc_pr_capa3.png", "Curvas ROC (arriba) y de precisión-sensibilidad (abajo) de la capa 3 en la prueba interna, "
         "con el punto del umbral de Youden y el de 0,5. La línea punteada inferior es la prevalencia de hallazgo.",
         "Rodilla y cadera separan bien hallazgo y normal (AUC-ROC 0,907 y 0,968). En rodilla los dos umbrales quedan casi en "
         "el mismo punto. En cadera Youden detecta las 20 fracturas a cambio de 7 falsos positivos, y 0,5 deja escapar 2 "
         "fracturas con 4 falsos positivos. Mandíbula discrimina poco (AUC-ROC 0,715): su AUC-PR alta solo refleja que el "
         "92 % de las placas tiene lesión. Con 0,5 la mandíbula marca hallazgo en todas las normales; Youden recupera la "
         "mitad de ellas, pero pierde 23 lesiones.")

lo, hi = wilson(20, 20)
b.B("Intervalo degenerado en cadera.", "La sensibilidad de cadera con Youden es 20/20 y el remuestreo da un IC95 de 1,000 a "
    "1,000: cuando no hay ningún error, ninguna réplica puede tener uno. Ese intervalo subestima la incertidumbre. Como "
    "complemento, sin cambiar el análisis del plan, reportamos también el intervalo de Wilson (%s–%s); lo usamos en la "
    "Actividad 8 para no declarar no inferioridad solo por este efecto. Lo mismo ocurre con la especificidad de mandíbula a "
    "0,5 (0/10)." % (coma(lo), coma(hi)))
b.B("Efecto de Youden.", "En rodilla el cambio es mínimo (sensibilidad −0,028, especificidad +0,013). En cadera Youden "
    "sube la sensibilidad (+0,100) y baja la especificidad (−0,088). En mandíbula es el único umbral que hace útil al modelo: "
    "con 0,5 la exactitud balanceada es 0,491, igual que el azar. Aun así, con Youden la especificidad de mandíbula (5 de 10 "
    "normales) es muy incierta.")
b.B("Archivos.", "Script scripts/29_oe3_evaluacion/a2_evaluacion_capas.py; resultados en resultados/oe3/a2_capas.json, "
    "réplicas en resultados/oe3/replicas_a2_*.csv y figuras en resultados/oe3/figuras.")
b.guardar()
