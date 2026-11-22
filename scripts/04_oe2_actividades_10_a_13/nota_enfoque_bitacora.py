"""Agrega a Bitacora_OE2.docx la nota del ajuste de enfoque (revision del avance) y los datasets complementarios evaluados."""
import sys, os, shutil, docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
IMGDIR = "a12img"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_nota_enfoque.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Ajuste del enfoque") for p in d.paragraphs), "La nota ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())

H("Ajuste del enfoque del estudio", 2)
Pn("Nota para tener en cuenta en las actividades siguientes. Registra las decisiones tomadas el 14 de octubre de 2026 al "
   "revisar el avance, y la búsqueda de datasets complementarios que se hizo a partir de ellas. No modifica lo "
   "hecho en las actividades 1 a 12.")
B("Motivo. ", "Lo encontrado en las fases 1 y 2: solo los datasets públicos de rodilla traen etiqueta de osteoporosis; en cadera "
  "y mandíbula los datos disponibles registran hallazgos asociados (fracturas, diagnósticos dentales) y no la densidad mineral "
  "ósea (actividades 1, 3 y 4). Con estos datos, la hipótesis de la propuesta (Deep Learning frente a métodos tradicionales en la "
  "detección de osteoporosis \"en las diferentes zonas anatómicas\") solo era evaluable en rodilla.")
B("Decisión. ", "Ajustar la propuesta a lo encontrado: los modelos detectan, en cada región, hallazgos radiográficos "
  "que indican que la persona tiene o puede llegar a tener osteoporosis, en forma binaria frente a los casos normales.")
tabla(["Región", "Tarea binaria", "Hallazgo considerado indicio", "Datos (corpus v1)"], [
    ["Rodilla", "Normal frente a baja masa ósea", "Osteopenia u osteoporosis", "Zenodo y Mendeley: 652 normales y 910 con baja masa ósea"],
    ["Cadera", "Normal frente a fractura", "Fractura de cadera o pelvis, consecuencia típica de la fragilidad ósea",
     "FracAtlas (60 fracturas, 272 sin fractura) y PelviXNet (100 fracturas, 50 normales), por separado"],
    ["Mandíbula", "Exploratoria", "Hallazgos registrados en panorámicas (DENTEX)",
     "Sin etiquetas de osteoporosis ni panorámicas sanas confirmadas"],
], [1300, 2200, 2700, 3100], size=9)
B("Mandíbula. ", "Sin acceso a un odontólogo o radiólogo que clasifique la cortical mandibular, la región queda como parte "
  "exploratoria con la limitación declarada (opción elegida por el investigador).")
B("Comparador clínico (OE3). ", "La interpretación de uno o varios especialistas sobre las imágenes de prueba, contrastada con las "
  "predicciones de los modelos. Puede hacerse más adelante (por ejemplo, en enero), porque las predicciones de prueba quedan "
  "guardadas; el análisis de textura y dimensión fractal con clasificadores clásicos queda como línea base tradicional opcional.")
B("Métricas. ", "Generales (exactitud, AUC-ROC) y adecuadas para datos desbalanceados (exactitud balanceada, sensibilidad, "
  "especificidad, F1-score, AUC-PR y MCC), con IC95 por bootstrap de grupos.")
B("Balance del corpus. ", "El corpus v1 está desbalanceado por región (rodilla 73 %, mandíbula 22 %, cadera 5 % de las imágenes) y, "
  "dentro de algunas tareas, por clase (FracAtlas 18 % de fracturas). Como se entrena un modelo por tarea, el desbalance entre "
  "regiones no afecta el entrenamiento; el de clases se maneja con el muestreo ponderado por clase y fuente y con las métricas "
  "anteriores, sin descartar imágenes. Se mantiene el corpus v1, sin una versión balanceada.")
B("Propuesta. ", "Se preparó PlantillaJuanJosePropuesta2026_v2.docx, con control de cambios, para su revisión: título, "
  "objeto, planteamiento, formulación, objetivo general, OE2, OE3, delimitación, métricas, definición operativa de las variables, "
  "hipótesis, población y muestra. El OE1 no cambia.")

H("Datasets complementarios evaluados", 3)
Pn("Búsqueda con los criterios de la Actividad 1 (radiografía convencional 2D, población adulta, acceso público sin aprobación, "
   "licencia compatible, procedencia clara y etiquetas útiles para la tarea binaria), para conseguir casos normales y hallazgos "
   "asociados a osteoporosis, sobre todo en mandíbula y cadera. Ninguno se incorporó:")
tabla(["Región", "Dataset", "Razón por la que no se incorpora"], [
    ["Rodilla", "Datasets de osteoporosis en Kaggle y Zenodo (por ejemplo, el multiclase de 1 947 imágenes)",
     "Reúnen las mismas radiografías de Mendeley y Zenodo ya incluidas; no son fuentes nuevas"],
    ["Rodilla", "Emory Knee Radiograph (MRKR)", "No trae etiquetas de densidad ósea ni de osteoporosis"],
    ["Cadera", "BTXRD (normales de pelvis)", "Dataset de tumores óseos, de otra fuente y con licencia sin verificar; agregar solo "
                                             "normales de otra fuente haría que el modelo aprenda la fuente"],
    ["Cadera", "Bone Fracture Multi-Region (Kaggle)", "Procedencia desconocida, sin etiqueta de región e incluye imágenes aumentadas"],
    ["Cadera", "PENGWIN 2024, HFValid", "Tomografía computarizada o radiografías reconstruidas, no radiografía convencional"],
    ["Cadera", "Estudios con radiografía de cadera y DXA (2021, 2025)", "Datos no públicos"],
    ["Mandíbula", "BoneLoss-PAN769 (PhysioNet)", "Exige cuenta acreditada, capacitación y aprobación de un proyecto; además no "
                                                  "etiqueta la pérdida ósea, solo la geometría para medirla"],
    ["Mandíbula", "MOPG-7 (Mendeley)", "Retirado por el autor"],
    ["Mandíbula", "Dental OPG XRAY (Mendeley)", "Fotografías de radiografías tomadas con celular y recortes por diente"],
    ["Mandíbula", "Tufts Dental Database", "Restricciones de uso incompatibles (ya descartado en la Actividad 1)"],
    ["Mandíbula", "Panorámicas infantiles (Scientific Data, 2023)", "Población infantil, fuera de la delimitación"],
    ["Mandíbula", "Estudios con panorámicas y DXA o índice cortical mandibular", "Datos no públicos"],
], [1300, 3300, 4700], size=8.5)

H("Observaciones", 3)
B("Corpus. ", "Al no incorporarse datos nuevos, no hace falta repetir las actividades 1 a 6 ni construir un corpus v2: las tareas "
  "binarias se derivan del corpus v1 agrupando sus etiquetas (en rodilla, osteopenia y osteoporosis como baja masa ósea; en "
  "PelviXNet, fractura de cadera y de pelvis como fractura).")
B("Actividades ya realizadas. ", "La selección de modelos (A10), la estrategia de un modelo por tarea (A11) y el protocolo de "
  "entrenamiento (A12) se mantienen: se evaluaron sobre la osteoporosis de rodilla y las tareas de cadera y mandíbula del mismo "
  "corpus. El entrenamiento definitivo (A13) usa las tareas binarias.")
B("Por tener en cuenta. ", "Las limitaciones de los datos siguen vigentes y deben considerarse al interpretar los resultados: la "
  "etiqueta de rodilla viene en la práctica de una sola fuente y se asocia al tipo de placa; la huella de origen es alta en las "
  "tres regiones; la mandíbula no tiene casos normales confirmados. Si más adelante se obtienen datos con DXA o una clasificación "
  "de la cortical mandibular, podrán incorporarse en una versión nueva del corpus.")
d.save(F)
print("Nota agregada | figuras:", N_FIG)
