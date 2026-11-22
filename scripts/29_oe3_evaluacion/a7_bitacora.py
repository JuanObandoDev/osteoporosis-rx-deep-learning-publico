# Registro de la Actividad 7 (lineas base) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma, con_ic
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a7_lineas_base.json"), encoding="utf-8"))
a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"]
a4 = json.load(open(os.path.join(SALIDA, "a4_externa.json"), encoding="utf-8"))["capa3"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
MOD = {"atajo|logistica": "Atajo, regresión logística", "atajo|random_forest": "Atajo, random forest",
       "textura|logistica": "Textura, regresión logística", "textura|random_forest": "Textura, random forest"}
p_txt = lambda p: "<0,001" if p < 0.001 else coma(p, 3)

b = Bitacora("a7")
assert not b.existe("Actividad 7 — Líneas base")
b.H("Actividad 7 — Líneas base")
b.B("Propósito.", "Saber cuánto aporta el aprendizaje profundo frente a métodos simples y, sobre todo, si una regla que no ve "
    "el hueso (tamaño, brillo y contraste) puede separar las clases. Si puede, el modelo podría estar usando un atajo.")
b.B("Cómo.", "Para la capa 3 de cada región entrenamos dos tipos de variables con dos clasificadores (decisión del grupo: "
    "regresión logística y random forest). Control del atajo: lado de la imagen almacenada, alto y ancho del contenido, "
    "relación de aspecto, brillo y contraste (6 variables). Textura: GLCM (contraste, disimilitud, homogeneidad, energía, "
    "correlación y segundo momento angular, a distancias 1, 2 y 4) y LBP uniforme (P = 8, R = 1 y P = 16, R = 2), sobre "
    "la imagen de entrada de la capa 3 reducida a 256 × 256 (46 variables). Entrenamos solo con entrenamiento y elegimos el "
    "hiperparámetro y el umbral de Youden con la validación. Comparamos el AUC-ROC con el de la capa 3 sobre las mismas "
    "radiografías de prueba con la prueba de DeLong pareada.")
for r in NOM:
    f = a2[r]["youden"]["metricas"]
    filas = [["Modelo", "Sensibilidad", "Especificidad", "Exactitud bal.", "AUC-ROC", "DeLong frente a capa 3"],
             ["Capa 3 (pipeline)", con_ic(f["sensibilidad"]), con_ic(f["especificidad"]), con_ic(f["exactitud_balanceada"]),
              con_ic(f["auc_roc"]), "—"]]
    for k, et in MOD.items():
        x = o["%s|%s" % (r, k)]
        m = x["prueba"]["metricas"]
        dl = x["delong_frente_a_capa3"]
        filas.append([et, con_ic(m["sensibilidad"]), con_ic(m["especificidad"]), con_ic(m["exactitud_balanceada"]),
                      con_ic(m["auc_roc"]), "%s (p %s)" % (coma(dl["diferencia_auc"]), p_txt(dl["p_bilateral"]))])
    b.B("%s, prueba interna." % NOM[r], "La última columna es la diferencia de AUC-ROC (capa 3 menos línea base) y su valor p.")
    b.tabla(filas, [2000, 1450, 1450, 1450, 1450, 1200], size=7)
ext = []
for r in ("rodilla", "mandibula"):
    ext.append([NOM[r], coma(a4[r]["youden"]["metricas"]["auc_roc"]["valor"])] +
               [coma(o["%s|%s" % (r, k)]["prueba_externa"]["metricas"]["auc_roc"]["valor"]) for k in MOD])
b.B("Prueba externa.", "AUC-ROC de la capa 3 y de las líneas base en la prueba externa:")
b.tabla([["Región", "Capa 3"] + list(MOD.values())] + ext, [1300, 1100, 1650, 1650, 1650, 1650], size=8)
b.B("Lectura: cadera.", "Las seis variables que no ven el hueso alcanzan un AUC-ROC de %s con regresión logística, y su "
    "diferencia con la capa 3 (%s) no es significativa (p %s). En cadera, el tamaño y la exposición de la placa ya separan "
    "casi tanto como el modelo profundo. Junto con la especificidad baja en PelviXNet (Actividad 4) y la fragilidad ante el "
    "ruido (Actividad 6), es la evidencia más fuerte de que el modelo de cadera aprovecha diferencias entre fuentes "
    "(PelviXNet tiene más fracturas que FracAtlas)." % (
        coma(o["cadera|atajo|logistica"]["prueba"]["metricas"]["auc_roc"]["valor"]),
        coma(o["cadera|atajo|logistica"]["delong_frente_a_capa3"]["diferencia_auc"]),
        p_txt(o["cadera|atajo|logistica"]["delong_frente_a_capa3"]["p_bilateral"])))
b.B("Lectura: rodilla.", "El control del atajo queda lejos (AUC-ROC 0,632 y 0,695), así que en la prueba interna el modelo "
    "no depende solo del tamaño o el brillo. Pero la textura con random forest iguala a la capa 3 (AUC-ROC %s frente a 0,907; "
    "p %s). En la prueba externa ambos caen (Swin-T %s; textura con random forest %s): lo que se aprende en Zenodo, sea con "
    "red profunda o con textura, no se traslada a Mendeley." % (
        coma(o["rodilla|textura|random_forest"]["prueba"]["metricas"]["auc_roc"]["valor"]),
        p_txt(o["rodilla|textura|random_forest"]["delong_frente_a_capa3"]["p_bilateral"]),
        coma(a4["rodilla"]["youden"]["metricas"]["auc_roc"]["valor"]),
        coma(o["rodilla|textura|random_forest"]["prueba_externa"]["metricas"]["auc_roc"]["valor"])))
b.B("Lectura: mandíbula.", "Ninguna línea base supera un AUC-ROC de 0,64, y la capa 3 llega a 0,715. Con 10 normales, las "
    "diferencias no son significativas, salvo frente al control del atajo con regresión logística. El problema de mandíbula "
    "es de datos (pocas normales), no de método.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a7_lineas_base.py; resultados en resultados/oe3/a7_lineas_base.json, "
    "a7_caracteristicas.csv y a7_puntajes_prueba.csv.")
b.guardar()
