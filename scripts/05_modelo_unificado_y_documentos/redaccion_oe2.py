"""Bitacora OE2: redaccion formal del objetivo en prosa, con figuras clave repetidas."""
import sys, os, io, shutil
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = os.path.dirname(os.path.abspath(__file__))
assert not os.path.exists("~$" + F[2:]), "abierta en Word"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_redaccion.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Redacción formal del objetivo específico 2") for p in d.paragraphs)
pies = [p for p in d.paragraphs if p.text.startswith("Figura ") and ". " in p.text[:12]]
assert len(pies) == 42
num = [42]


def blob(n):
    sh = d.inline_shapes[n - 1]
    rid = sh._inline.graphic.graphicData.pic.blipFill.blip.embed
    return d.part.related_parts[rid].blob


def figura(n_orig, pie, ancho_max=6.2, alto_max=7.4):
    num[0] += 1
    b = blob(n_orig)
    w, h = Image.open(io.BytesIO(b)).size
    ancho = min(ancho_max, alto_max * w / h)
    pi = d.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.keep_with_next = True
    pi.paragraph_format.space_before = Pt(8)
    pi.add_run().add_picture(io.BytesIO(b), width=Inches(ancho))
    pc = d.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(10)
    r1 = pc.add_run("Figura %d. " % num[0]); r1.bold = True; r1.font.size = Pt(9)
    r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)
    return num[0]


def Pn(t):
    p = d.add_paragraph(t, style="Normal")
    p.paragraph_format.space_after = Pt(8)


d.add_paragraph("Redacción formal del objetivo específico 2", style="Heading 1")
Pn("Para componer el conjunto de modelos de aprendizaje profundo que detecta hallazgos radiográficos asociados a osteoporosis frente "
   "a casos normales en rodilla, cadera y mandíbula, seguimos tres fases de CRISP-DM: comprensión de los datos, preparación de los datos "
   "y modelado. En cada fase fijamos las reglas de decisión antes de mirar los resultados y reservamos la prueba y la prueba externa "
   "para la evaluación del objetivo específico 3.")
Pn("En la comprensión de los datos seleccionamos nueve datasets públicos, tres por región: Zenodo 20053147, Mendeley fxjm8fb6mw y "
   "Kaggle en rodilla; FracAtlas, Mendeley zm6bxzhmfz y PelviXNet en cadera, y Mendeley hxt48yk462, Mendeley 73n3kz2k4k y DENTEX en "
   "mandíbula. Antes de usarlos auditamos cada uno, y la auditoría muestra que no siempre son lo que declaran: Zenodo contiene todas las "
   "radiografías de Mendeley, giradas, ampliadas y a veces con otra clase; 73n3kz2k4k repite sus propias placas entre partes, y Kaggle "
   "reúne las dos rodillas de cada paciente. Solo la rodilla trae etiqueta de osteoporosis; en cadera y mandíbula las etiquetas "
   "disponibles son de fractura y de diagnósticos dentales.")
f1 = figura(5, "Exactitud balanceada (IC95) de la mejor sonda de la etiqueta y de la mejor sonda que la adivina sin mirar la lesión, "
            "sin armonizar (repetida de la Figura 5). Fuente: figurasBitacoraOE2.", alto_max=5.0)
Pn("Con modelos preentrenados congelados y sondas lineales medimos si la etiqueta se lee en la imagen o si se adivina sin mirar la "
   "lesión. Como muestra la Figura %d, solo Zenodo y Kaggle tienen una señal propia por encima del atajo. En Zenodo, además, la clase "
   "va con el tipo de placa (la osteopenia es casi siempre una placa de las dos rodillas), de modo que esa señal no se puede atribuir a "
   "la densidad ósea. La huella de adquisición es todavía más fuerte: en las tres regiones la fuente de cada imagen se adivina en el "
   "98–99 %% de los casos (Figura %d), lo que convierte a la procedencia en el principal riesgo de atajo cuando juntamos datasets." % (f1, f1 + 1))
figura(7, "Embeddings de DenseNet121-XRay sin armonizar, proyectados con t-SNE y coloreados por dataset (repetida de la Figura 7). "
       "Fuente: figurasBitacoraOE2.", alto_max=3.5)
Pn("En la preparación de los datos aplicamos un protocolo de deduplicación con giro arbitrario y zoom, que deja una sola imagen por "
   "radiografía y excluye completos los 112 grupos con etiquetas contradictorias; el corpus con etiqueta de osteoporosis queda en 1 562 "
   "radiografías. Evaluamos cinco geometrías y cinco métodos de intensidad por región con una regla fijada de antemano: solo el recorte "
   "a la zona dental reduce la huella sin perder señal (mandíbula, G3 + I1), mientras que en rodilla y cadera ninguna armonización "
   "admisible la reduce, por lo que dejamos G0 + I0 y declaramos la huella de encuadre como limitación. Construimos el corpus v1 "
   "(13 424 imágenes) con particiones 70 / 15 / 15 sin fuga, pesos de muestreo por clase y fuente y Mendeley fxjm8fb6mw como prueba "
   "externa; definimos un aumento al vuelo igual para todas las clases de una región (rodilla sin aumento, cadera suave y mandíbula "
   "moderada) y documentamos el corpus con sumas de verificación y una ficha de versión.")
Pn("Al ajustar el enfoque del estudio a lo que permiten los datos, detectar hallazgos asociados a osteoporosis frente a casos normales "
   "en cada región, incorporamos en mandíbula el dataset de Cluj-Napoca, que permite definir dentro de una misma fuente los casos "
   "normales y la lesión ósea (periodontitis apical o reabsorción ósea). Le aplicamos las mismas actividades de auditoría, análisis, "
   "deduplicación y armonización, y construimos el corpus v2 (14 377 imágenes) con una clase unificada de cinco valores: normal, "
   "osteopenia, osteoporosis, fractura y lesión.")
Pn("En el modelado seleccionamos seis arquitecturas publicadas a partir de un catálogo amplio, un filtro documental (28 candidatos lo "
   "pasan) y un cribado empírico: ResNet50, DenseNet121, VGG19-BN, EfficientNet-B3, Swin-T y ResNet34-OAI. El cribado muestra que el "
   "preentrenamiento general iguala o supera al médico, salvo en el dominio propio del ResNet34-OAI (el grado KL de rodilla). Después "
   "comparamos formas de organizar los modelos y fijamos, con la validación y reglas previas, el protocolo de entrenamiento de cada "
   "arquitectura (tasa de aprendizaje y número de épocas).")
f3 = num[0] + 1
Pn("Entrenamos primero un modelo por tarea (primera iteración) y después un modelo unificado por arquitectura, que aprende las tres "
   "regiones juntas y que evaluamos con validación cruzada de cinco pliegues. Las seis arquitecturas quedan muy parejas: la exactitud "
   "balanceada de cinco clases va de 0,843 a 0,881, con diferencias del mismo orden que la variación entre pliegues (Figura %d). El "
   "modelo casi no confunde regiones; en rodilla y cadera la detección de hallazgo frente a normal alcanza un AUC de 0,90 a 0,94, y en "
   "mandíbula, con solo 52 casos normales, el AUC baja a 0,75–0,80 (Figura %d). Las curvas de pérdida muestran sobreajuste (pérdida de "
   "entrenamiento casi nula frente a cerca de 0,5 en validación), sin que la validación empeore." % (f3, f3 + 1))
figura(36, "Validación cruzada del modelo unificado: exactitud balanceada, F1 macro y MCC de cinco clases y exactitud balanceada por "
       "región (repetida de la Figura 36). Fuente: resultadosUnificado.", alto_max=6.6)
figura(40, "Curvas ROC por región del modelo unificado; el círculo marca el umbral 0,5 y la estrella el umbral adoptado (repetida de la "
       "Figura 40). Fuente: umbralUnificado.", alto_max=5.4)
Pn("Con la misma validación cruzada ajustamos el umbral de decisión por región: solo en mandíbula el umbral de Youden mejora la "
   "exactitud balanceada en más de 0,02, y con él la especificidad pasa de 0,10–0,29 a 0,73–0,83. Así, el objetivo específico 2 entrega "
   "al objetivo específico 3 los pesos de los 18 modelos finales (seis arquitecturas con tres semillas), sus probabilidades de "
   "validación, prueba y prueba externa todavía sin evaluar y los umbrales por región; y al objetivo específico 4, los mismos pesos para "
   "el análisis de explicabilidad.")
Pn("Las limitaciones que trasladamos a la evaluación son tres: la etiqueta de rodilla proviene en la práctica de una sola fuente y se "
   "asocia al tipo de placa; la huella de origen sigue siendo de 0,95 o más en las tres regiones, y la mandíbula cuenta con pocos casos "
   "normales. Por eso la evaluación del objetivo específico 3 incluye la prueba externa de rodilla y de mandíbula, y la explicabilidad "
   "del objetivo específico 4 debe mostrar si los modelos atienden a hallazgos óseos o a rasgos de la adquisición.")
d.save(F)
print("Redacción agregada | figuras hasta", num[0])
