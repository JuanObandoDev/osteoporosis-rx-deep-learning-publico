"""Agrega la Actividad 11 a Bitacora_OE2.docx."""
import sys, os, shutil, docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
IMGDIR = "a11img"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_A11.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 11") for p in d.paragraphs), "La Actividad 11 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 26, N_FIG
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())

R = pd.read_csv(r"G:/Mi unidad/tesis_modelos/a11/a11_resultados.csv").set_index(["tarea", "backbone", "estrategia"])
DEC = pd.read_csv(r"G:/Mi unidad/tesis_modelos/a11/a11_decision.csv").set_index("estrategia")


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def celda(t, e):
    return " / ".join(c(R.loc[(t, a, e), "exactitud"]) for a in ("resnet50", "efficientnet_b3"))


def dif(e, r):
    x = DEC.loc[e]
    return "%s [%s; %s]" % (("+" if x[r + "_dif"] >= 0 else "") + c(x[r + "_dif"]), c(x[r + "_ic_inf"]), c(x[r + "_ic_sup"]))


H("Actividad 11 — Modelos por región o un modelo general multirregión", 2)
B("Propósito. ", "Decidir cómo se organizan los modelos que se ajustarán: un modelo por tarea, uno por región o uno general "
  "para las tres regiones. Cada región tiene tareas distintas (osteoporosis y grado KL en rodilla, fractura en cadera, "
  "diagnóstico dental en mandíbula) y solo rodilla tiene etiqueta de osteoporosis, por lo que no es obvio si compartir un "
  "modelo entre tareas y regiones ayuda o perjudica.")
B("Estrategias comparadas. ", "E1, por tarea: un modelo para cada una de las cinco tareas. E2, por región: rodilla "
  "(osteoporosis y KL), cadera (FracAtlas y PelviXNet) y mandíbula (DENTEX), con una cabeza por tarea. E3, general "
  "multirregión: un solo modelo con las cinco cabezas. E4, general con ajuste por región: E3 y después cinco épocas de "
  "ajuste por región con la tasa de aprendizaje reducida a 0,3; es el preentrenamiento multirregión con ajuste por región "
  "previsto al cerrar la Fase 2.")
B("Procedimiento. ", "Experimento piloto con el notebook estrategiaModelos y dos de los modelos seleccionados en la "
  "Actividad 10: ResNet50 (el primero en osteoporosis) y EfficientNet-B3 (la mayor señal media entre regiones). Lo que se "
  "decide es la estrategia, que después se aplica a los seis modelos. Se corrió en la GPU local (RTX 3050 de 6 GB) en unas "
  "3,5 horas.")
B("Protocolo piloto. ", "Igual para todas las estrategias: imagen armonizada en un cuadrado de 512 píxeles con relleno; "
  "AdamW (backbone 1e-4, cabezas 1e-3, decaimiento 1e-4) con calentamiento y coseno; 15 épocas; precisión mixta; lotes de "
  "8 imágenes de una sola tarea; muestreo con los pesos de muestreo del corpus y aumento según la política de la Actividad 8 "
  "(rodilla sin aumento). En cada época cada tarea aporta las mismas imágenes en todas las estrategias (KL, 1 500 por "
  "época, para que no domine). Se reporta la última época, sin elegir la mejor. La Actividad 12 definirá el protocolo "
  "definitivo.")
B("Evaluación. ", "Solo en validación; la prueba y la prueba externa no se usan. Exactitud balanceada con IC95 por "
  "bootstrap de grupos (1 000 remuestreos) y AUC; en DENTEX, el promedio de los cuatro diagnósticos.")
B("Regla de decisión. ", "Fijada antes de correr. Criterio principal: osteoporosis en validación, promediando los dos "
  "modelos. Una estrategia supera a E2 si la diferencia es mayor que 0,02 y su IC95 pareado no alcanza a E2. E3 o E4 también "
  "se eligen si mejoran cadera o mandíbula en más de 0,05 (con IC95 que no alcanza a E2) sin bajar la osteoporosis más de "
  "0,02. Si ninguna cumple, se elige E2, la más simple; si varias cumplen, la de mayor diferencia en osteoporosis.")

H("Resultados", 3)
Pn("Exactitud balanceada en validación (ResNet50 / EfficientNet-B3):")
TAR = [("osteoporosis", "Osteoporosis (212)"), ("kl", "Grado KL (826)"), ("fracatlas", "Fractura FracAtlas (52)"),
       ("pelvixnet", "PelviXNet (24)"), ("dental", "DENTEX, promedio (103)")]
tabla(["Tarea (imágenes de validación)", "E1 por tarea", "E2 por región", "E3 general", "E4 general + ajuste"],
      [[n] + [celda(t, e) for e in ("E1", "E2", "E3", "E4")] for t, n in TAR], [2700, 1650, 1650, 1650, 1650], size=9)
Pn("Diferencia frente a E2 (promedio de los dos modelos) con su IC95 pareado:")
tabla(["Estrategia", "Osteoporosis", "Cadera", "Mandíbula", "¿Cumple la regla?"], [
    ["E1 por tarea", dif("E1", "osteoporosis"), dif("E1", "cadera"), "0,000 (mismo modelo que E2)", "Sí: mejora la osteoporosis"],
    ["E3 general", dif("E3", "osteoporosis"), dif("E3", "cadera"), dif("E3", "mandibula"), "No"],
    ["E4 general + ajuste", dif("E4", "osteoporosis"), dif("E4", "cadera"), dif("E4", "mandibula"), "Sí: mejora la osteoporosis"],
], [1900, 1900, 1900, 1900, 1700], size=9)
B("Estrategia elegida: E1, un modelo por tarea. ", "Es la de mayor mejora en osteoporosis frente a E2 (+0,078; IC95 "
  "0,038 a 0,117): 0,850 con ResNet50 y 0,845 con EfficientNet-B3. E4 también cumple la regla, pero con menos mejora "
  "(+0,040).")
B("Osteoporosis con y sin KL. ", "E1 y E2 solo se diferencian en que E2 entrena la osteoporosis junto al grado KL. Con KL la "
  "osteoporosis baja y se vuelve inestable: oscila entre 0,63 y 0,83 de una época a otra, mientras que sola se mantiene "
  "entre 0,82 y 0,86 desde la octava época (Figura %d). El grado KL, con seis veces más imágenes, compite con la osteoporosis en "
  "lugar de ayudarla, y también rinde más solo (0,690 / 0,693 frente a 0,607 / 0,624)." % (N_FIG + 2))
B("Modelo general. ", "E3 es la peor estrategia: baja cadera en 0,21 y mandíbula en 0,09 frente a E2, y con ResNet50 "
  "PelviXNet queda en el azar (0,333). Un solo modelo para todas las regiones perjudica a las tareas con pocas imágenes. El "
  "ajuste por región de E4 recupera cadera, pero no mandíbula ni el grado KL.")
B("Cadera. ", "Con 52 y 24 imágenes de validación, los IC95 de FracAtlas y PelviXNet son muy amplios y las estrategias no se "
  "distinguen; los resultados cambian de orden entre los dos modelos.")
figura("a11_estrategias.png", "Exactitud balanceada en validación (IC95) por tarea y estrategia, con ResNet50 y "
       "EfficientNet-B3. Fuente: estrategiaModelos.", 6.5)
figura("a11_curvas_osteoporosis.png", "Exactitud balanceada de osteoporosis en validación por época y estrategia; E4 continúa "
       "después de las 15 épocas de E3. Fuente: estrategiaModelos.", 6.5)

H("Observaciones", 3)
B("Consecuencia para la Fase 3. ", "Se entrenará un modelo por tarea y por modelo seleccionado. La osteoporosis, tarea "
  "central de la tesis, se ajusta sola, sin el grado KL ni las otras regiones. El preentrenamiento multirregión con ajuste "
  "por región previsto al cerrar la Fase 2 no mejoró a entrenar cada tarea por separado, por lo que no se usa. La "
  "Actividad 12 define qué tareas y modelos se entrenan con el tiempo disponible.")
B("Alcance del piloto. ", "Es una comparación con un protocolo fijo, dos modelos y una sola semilla; las validaciones de "
  "cadera son muy chicas. La conclusión principal (osteoporosis sola frente a junto al grado KL) se repite en los dos "
  "modelos y su IC95 no incluye el cero.")
B("Señal de osteoporosis. ", "Ajustada, la osteoporosis llega a 0,85, casi lo mismo que la sonda sobre el modelo congelado de "
  "la Actividad 10 (0,835). Con el atajo del tipo de placa de Zenodo, la validez de esta señal se juzgará con la prueba "
  "externa, la evaluación por tipo de placa y la explicabilidad.")
B("Estabilidad numérica. ", "En la primera corrida, EfficientNet-B3 produjo predicciones no numéricas en mandíbula por un "
  "desborde de la precisión mixta (fp16). Se agregó una protección: un paso con valores no finitos se omite y se restauran "
  "las estadísticas de BatchNorm, y una predicción no finita se repite en precisión simple. En la corrida final no se "
  "omitió ningún paso; ResNet50 no la necesitó.")
d.save(F)
print("Actividad 11 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
