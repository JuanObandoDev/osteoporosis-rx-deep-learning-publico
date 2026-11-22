"""Genera PlantillaJuanJosePropuesta2026_v2.docx: la propuesta ajustada a lo encontrado en la bitacora del OE2,
con control de cambios (cada parrafo modificado queda como eliminacion + insercion)."""
import copy, sys, datetime
import docx
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ORIG, DEST = sys.argv[1], sys.argv[2]
AUTOR = "Propuesta v2 (ajuste OE2)"
FECHA = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:00Z")
d = docx.Document(ORIG)
P = list(d.paragraphs)
_id = [9000]


def nid():
    _id[0] += 1
    return str(_id[0])


def marca(tag):
    e = OxmlElement(tag)
    e.set(qn("w:id"), nid())
    e.set(qn("w:author"), AUTOR)
    e.set(qn("w:date"), FECHA)
    return e


def run_nuevo(rpr, texto):
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = texto
    r.append(t)
    return r


def borrar_runs(runs):
    for r in runs:
        de = marca("w:del")
        r.addprevious(de)
        de.append(r)
        for t in r.findall(qn("w:t")):
            t.tag = qn("w:delText")


def reemplazar(i, texto, conservar_etiqueta=False):
    p = P[i]._p
    runs = p.findall(qn("w:r"))
    a_borrar = runs[1:] if conservar_etiqueta else runs
    plantilla = next((r for r in a_borrar if "".join(t.text or "" for t in r.findall(qn("w:t"))).strip()), a_borrar[0])
    rpr = plantilla.find(qn("w:rPr"))
    ultimo = a_borrar[-1]
    borrar_runs(a_borrar)
    ins = marca("w:ins")
    ins.append(run_nuevo(rpr, texto))
    ultimo.getparent().addnext(ins)


def insertar_despues(i, plantilla_j, texto):
    """Nuevo parrafo (insertado con control de cambios) despues de P[i], con el formato de P[plantilla_j]."""
    tp = P[plantilla_j]._p
    nuevo = copy.deepcopy(tp)
    for c in list(nuevo):
        if c.tag != qn("w:pPr"):
            nuevo.remove(c)
    ppr = nuevo.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        nuevo.insert(0, ppr)
    rpr_p = ppr.find(qn("w:rPr"))
    if rpr_p is None:
        rpr_p = OxmlElement("w:rPr")
        ppr.append(rpr_p)
    rpr_p.insert(0, marca("w:ins"))
    rpr = next((r.find(qn("w:rPr")) for r in tp.findall(qn("w:r")) if r.find(qn("w:rPr")) is not None), None)
    ins = marca("w:ins")
    ins.append(run_nuevo(rpr, texto))
    nuevo.append(ins)
    ancla = INSERTADOS.get(i, P[i]._p)
    ancla.addnext(nuevo)
    INSERTADOS[i] = nuevo


def eliminar_parrafo(i):
    p = P[i]._p
    borrar_runs(p.findall(qn("w:r")))
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    rpr_p = ppr.find(qn("w:rPr"))
    if rpr_p is None:
        rpr_p = OxmlElement("w:rPr")
        ppr.append(rpr_p)
    rpr_p.insert(0, marca("w:del"))


INSERTADOS = {}
TITULO = ("Comparación de modelos de Deep Learning y métodos clínicos para la detección de hallazgos radiográficos "
          "asociados a osteoporosis en rodilla, cadera y mandíbula mediante armonización de datos e Inteligencia "
          "Artificial explicable (XAI)")

# --- Titulo (portada y contraportada)
reemplazar(0, TITULO)
reemplazar(32, TITULO)

# --- Objeto o tema de investigacion
reemplazar(82, "Análisis automatizado de radiografías de rodilla, cadera y mandíbula para la detección de hallazgos "
               "asociados a osteoporosis, abordado desde la perspectiva de la Ingeniería de Sistemas mediante la aplicación "
               "de técnicas de Deep Learning, procesamiento digital de imágenes y armonización de datos.")
reemplazar(83, "El estudio examina cómo los modelos de aprendizaje profundo pueden distinguir, en cada región, los casos "
               "normales de aquellos con hallazgos radiográficos que indican que la persona tiene o puede llegar a tener "
               "osteoporosis: baja masa ósea (osteopenia u osteoporosis) en rodilla, fracturas en cadera y hallazgos en "
               "radiografías panorámicas de mandíbula, y cómo su desempeño se compara con la interpretación de especialistas. "
               "Este enfoque se integra con la problemática sanitaria relacionada con la detección oportuna de una enfermedad "
               "de alto impacto en salud pública.")

# --- Planteamiento: escasez de datos publicos etiquetados
insertar_despues(96, 96, "A esta limitación se suma la escasez de radiografías públicas con etiquetas de osteoporosis. En la "
                 "revisión de repositorios públicos realizada en esta investigación, solo las radiografías de rodilla cuentan "
                 "con etiquetas de osteoporosis y osteopenia; en cadera y mandíbula los datos disponibles registran hallazgos "
                 "asociados, como las fracturas por fragilidad o las alteraciones observadas en radiografías panorámicas, y no "
                 "la densidad mineral ósea. Por ello, el análisis se orienta a la detección de hallazgos radiográficos que "
                 "constituyen indicios de osteoporosis en cada región.")

# --- Formulacion y objetivos
reemplazar(100, "¿En qué medida un conjunto de modelos de Deep Learning, entrenados sobre radiografías de rodilla, cadera y "
                "mandíbula previamente armonizadas, puede detectar hallazgos radiográficos asociados a osteoporosis frente a "
                "casos normales, y cómo se compara su desempeño con la interpretación de especialistas, considerando métricas "
                "de clasificación para datos balanceados y desbalanceados, capacidad de generalización e interpretabilidad?")
reemplazar(104, "Comparar el desempeño de un conjunto de modelos de Deep Learning frente a la interpretación clínica de "
                "especialistas en la detección de hallazgos radiográficos asociados a osteoporosis en radiografías de rodilla, "
                "cadera y mandíbula, incorporando procesos de armonización de datos y técnicas de inteligencia artificial "
                "explicable (XAI), con el fin de evaluar su potencial como herramienta de apoyo para la detección temprana.")
reemplazar(108, "Componer un conjunto de modelos de aprendizaje profundo para la detección automatizada de hallazgos "
                "radiográficos asociados a osteoporosis frente a casos normales en radiografías de rodilla, cadera y mandíbula, "
                "con proceso de armonización de datos para la estandarización de características visuales.")
reemplazar(109, "Aplicar un protocolo experimental de validación utilizando métricas de desempeño generales y para datos "
                "desbalanceados (exactitud, exactitud balanceada, sensibilidad, especificidad, F1-score, AUC-ROC, AUC-PR y MCC) "
                "para medir el rendimiento de los modelos y contrastar sus predicciones con la interpretación de uno o varios "
                "especialistas.")

# --- Delimitacion
reemplazar(137, "El proyecto se centra en el área de la inteligencia artificial aplicada al análisis de imágenes médicas, "
                "específicamente en la comparación entre modelos de Deep Learning y la interpretación clínica para la detección "
                "de hallazgos radiográficos asociados a osteoporosis. A partir de la revisión de los datasets públicos "
                "disponibles, el estudio se delimita a tres zonas anatómicas: rodilla, cadera y mandíbula. En rodilla se "
                "distingue entre casos normales y casos con baja masa ósea (osteopenia u osteoporosis); en cadera, entre casos "
                "normales y casos con fractura, consecuencia característica de la fragilidad ósea; y en mandíbula, donde no se "
                "encontraron datos públicos con etiquetas de osteoporosis ni casos normales confirmados, el análisis tiene "
                "carácter exploratorio y se basa en los hallazgos registrados en radiografías panorámicas. El desequilibrio "
                "entre clases y entre zonas se aborda con particiones estratificadas, muestreo ponderado durante el "
                "entrenamiento, aumento controlado de datos (traslación, rotación, ajuste de contraste, escalado) sin generación "
                "de datos sintéticos, y métricas adecuadas para datos desbalanceados. Las limitaciones de los datos, como la "
                "procedencia de las etiquetas o el sesgo asociado a la fuente de las imágenes, se documentan y se consideran en "
                "la interpretación de los resultados.")

# --- Metricas de evaluacion
t262 = P[262].text.replace("Este conjunto incluye métricas como accuracy, sensibilidad, especificidad, F1‑score, AUC‑ROC y MCC.",
                           "Este conjunto incluye métricas generales, como la exactitud (accuracy) y el AUC‑ROC, y métricas "
                           "adecuadas para datos desbalanceados, como la exactitud balanceada, la sensibilidad, la especificidad, "
                           "el F1‑score, el AUC‑PR y el MCC.")
assert t262 != P[262].text
reemplazar(262, t262)
insertar_despues(266, 264, "Exactitud balanceada")
insertar_despues(266, 265, "Corresponde al promedio de la sensibilidad obtenida en cada clase; en un problema binario, al "
                 "promedio entre la proporción de casos positivos y la proporción de casos negativos clasificados "
                 "correctamente. A diferencia de la exactitud, no se ve favorecida por la clase mayoritaria: un modelo que "
                 "siempre predice la clase más frecuente obtiene un valor de 0,5 en un problema binario, cualquiera que sea la "
                 "proporción de cada clase. Por ello resulta adecuada para comparar modelos y regiones con distinta prevalencia "
                 "de hallazgos.")
insertar_despues(284, 282, "AUC-PR")
insertar_despues(284, 283, "Es el área bajo la curva de precisión y sensibilidad (precision-recall), que relaciona la proporción "
                 "de predicciones positivas correctas con la proporción de casos positivos detectados en todos los umbrales de "
                 "decisión. A diferencia del AUC‑ROC, su valor de referencia depende de la prevalencia de la clase positiva, lo "
                 "que la hace más informativa cuando los casos positivos son minoritarios, como ocurre con las fracturas en las "
                 "radiografías de cadera.")

# --- Definicion operativa de las variables
reemplazar(330, "Se evaluará implementando diferentes arquitecturas de Deep Learning publicadas y validadas, reutilizadas "
                "mediante aprendizaje por transferencia para la interpretación de imágenes médicas. Entre ellas se incluyen las "
                "Convolutional Neural Networks (CNN), ampliamente utilizadas para la extracción de características en imágenes "
                "radiológicas y consideradas el estándar en tareas de clasificación médica [76], como VGG y EfficientNet; "
                "arquitecturas avanzadas como ResNet y DenseNet, que permiten entrenar redes profundas con mayor estabilidad y "
                "reducen los problemas de degradación del gradiente, lo que mejora el rendimiento en imágenes de múltiples "
                "regiones anatómicas [77]; y arquitecturas basadas en Transformers, como Swin Transformer. Los modelos se "
                "seleccionan mediante un proceso documentado de catálogo, filtro y evaluación empírica sobre los datos del estudio.",
           conservar_etiqueta=True)
eliminar_parrafo(331)      # U-Net (segmentacion): no forma parte del estudio
reemplazar(333, "Se medirá ajustando hiperparámetros clave, como la tasa de aprendizaje y el número de épocas, mediante "
                "experimentos controlados sobre el conjunto de validación, ampliamente utilizados en modelos de Deep Learning "
                "para imágenes médicas [71]. El optimizador, el tamaño de lote y el esquema de entrenamiento se mantienen "
                "iguales para todos los modelos, de modo que la comparación entre arquitecturas sea equitativa; las decisiones "
                "se toman con reglas definidas antes de cada experimento y los conjuntos de prueba no se utilizan para ajustar "
                "los modelos [72].", conservar_etiqueta=True)
reemplazar(335, "Se medirá mediante la organización estructurada de las radiografías en conjuntos de entrenamiento, "
                "validación y prueba, sin que una misma radiografía o paciente aparezca en más de un conjunto, y estratificados "
                "por clase y fuente. Las etiquetas se expresan como un problema binario por región: normal frente a baja masa "
                "ósea (osteopenia u osteoporosis) en rodilla, normal frente a fractura en cadera y hallazgos radiográficos en "
                "mandíbula, siguiendo lineamientos utilizados en estudios recientes de análisis de imágenes médicas con Deep "
                "Learning [73].", conservar_etiqueta=True)
reemplazar(343, "El desempeño de los modelos se medirá utilizando indicadores estandarizados de clasificación: métricas "
                "generales, como la exactitud, y métricas adecuadas para datos desbalanceados, como la exactitud balanceada, la "
                "sensibilidad, la especificidad, el F1-score y el coeficiente de correlación de Matthews (MCC), ampliamente "
                "empleados en estudios de aprendizaje profundo aplicados a imágenes médicas para evaluar la capacidad del "
                "sistema de identificar correctamente casos positivos y negativos [78]. Cada métrica se reporta con su "
                "intervalo de confianza del 95 %.", conservar_etiqueta=True)
reemplazar(344, "Adicionalmente, se emplearán el área bajo la curva ROC (AUC-ROC) y el área bajo la curva de precisión y "
                "sensibilidad (AUC-PR) como métricas complementarias, debido a su capacidad para cuantificar la discriminación "
                "del modelo en escenarios con clases desbalanceadas, lo cual es especialmente relevante en la detección de "
                "hallazgos asociados a osteoporosis en diferentes zonas anatómicas [80].")

# --- Hipotesis
MET = "exactitud balanceada, sensibilidad, especificidad, F1-score, AUC-ROC y AUC-PR"
FIN = ("para la detección de hallazgos radiográficos asociados a osteoporosis en las zonas anatómicas evaluadas "
       "(rodilla, cadera y mandíbula).")
reemplazar(357, "Los modelos de Deep Learning presentan valores superiores de %s en comparación con la interpretación de "
                "especialistas %s" % (MET, FIN))
reemplazar(360, "Los modelos de Deep Learning no presentan valores superiores de %s en comparación con la interpretación de "
                "especialistas %s" % (MET, FIN))
reemplazar(363, "Los modelos de Deep Learning presentan diferencias significativas en %s respecto a la interpretación de "
                "especialistas %s" % (MET, FIN))

# --- Poblacion y muestra
reemplazar(384, "La población de esta investigación está constituida por todas las radiografías de rodilla, cadera y mandíbula "
                "disponibles en los repositorios públicos seleccionados, siempre que cumplan con las características técnicas "
                "necesarias para su análisis mediante modelos de Deep Learning. Esta población incluye casos normales y casos "
                "con hallazgos radiográficos asociados a osteoporosis, lo que permite entrenar modelos capaces de diferenciar "
                "entre ambos grupos [95].")
reemplazar(385, "Las zonas anatómicas se definieron a partir de la revisión de los datasets públicos disponibles: rodilla, con "
                "etiquetas de normalidad, osteopenia y osteoporosis; cadera, con etiquetas de fractura y normalidad; y "
                "mandíbula, con radiografías panorámicas y hallazgos registrados. La definición de esta población se basa en "
                "criterios de calidad de imagen, formato, resolución, licencia y pertinencia clínica, siguiendo lineamientos "
                "recientes sobre el uso de repositorios radiográficos en investigaciones de inteligencia artificial aplicada a "
                "la salud [96]. Esta delimitación asegura que los datos empleados sean adecuados para los objetivos del estudio "
                "y permitan una evaluación comparativa válida entre los modelos analizados.")
t387 = P[387].text.replace("necesarios para el análisis de osteoporosis mediante", "necesarios para el análisis de hallazgos "
                           "asociados a osteoporosis mediante")
assert t387 != P[387].text, P[387].text[:200]
reemplazar(387, t387)
reemplazar(388, "La muestra incluye radiografías normales y radiografías con hallazgos asociados a osteoporosis en cada región. "
                "Dado que la proporción entre ambas clases no es igual en todas las regiones, el desbalance se aborda mediante "
                "particiones estratificadas, muestreo ponderado durante el entrenamiento y métricas adecuadas para datos "
                "desbalanceados, siguiendo recomendaciones recientes para estudios de IA aplicada a radiología [98].")

d.save(DEST)
print("guardado", DEST)
