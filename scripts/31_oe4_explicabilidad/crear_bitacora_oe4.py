# Crea la Bitacora OE4 con el formato de la Bitacora OE3 (plantilla de estilos y tablas, sin modificarla) y la Actividad 1.
# Uso: python crear_bitacora_oe4.py <Bitacora_OE3.docx> <Bitacora_OE4.docx>
import copy, hashlib, os, sys
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

PLANTILLA, SALIDA = sys.argv[1], sys.argv[2]
assert not os.path.exists(SALIDA), "la bitacora OE4 ya existe"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHA = hashlib.sha256(open(os.path.join(RAIZ, "documentos", "oe4", "plan_analisis_OE4.md"), "rb").read()).hexdigest()

d = docx.Document(PLANTILLA)
cuerpo = d.element.body
B = list(cuerpo.iterchildren())
par = lambda e: Paragraph(e, d)
es_p = lambda e: e.tag.endswith('}p')
estilo = lambda n: copy.deepcopy([e for e in B if es_p(e) and par(e).style.name == n][0])
TITULO, SUBT = copy.deepcopy(B[0]), copy.deepcopy(B[1])
H1, H2, NORMAL = estilo("Heading 1"), estilo("Heading 2"), copy.deepcopy(B[3])
VI = copy.deepcopy([e for e in B if es_p(e) and par(e).style.name == "List Bullet" and len(par(e).runs) >= 2 and par(e).runs[0].bold][0])
TABLAS = {}
for e in B:
    if e.tag.endswith('}tbl'):
        TABLAS.setdefault(len(Table(e, d).columns), copy.deepcopy(e))
for e in B:
    if not e.tag.endswith('}sectPr'):
        cuerpo.remove(e)


def poner(p, t):
    rs = p.runs
    if not rs:
        p.add_run(t)
        return
    rs[0].text = t
    for r in rs[1:]:
        r._r.getparent().remove(r._r)


def nuevo(plantilla, t):
    e = copy.deepcopy(plantilla)
    poner(par(e), t)
    return e


def vineta(et, t):
    e = copy.deepcopy(VI)
    rs = par(e).runs
    rs[0].text, rs[1].text = et + " ", t
    for r in rs[2:]:
        r._r.getparent().remove(r._r)
    return e


def tabla(filas):
    e = copy.deepcopy(TABLAS[len(filas[0])])
    trs = e.xpath('./w:tr')
    for tr in trs[2:]:
        e.remove(tr)
    for _ in range(len(filas) - 2):
        e.append(copy.deepcopy(trs[1]))
    for fila, datos in zip(Table(e, d).rows, filas):
        for c, t in zip(fila.cells, datos):
            for p in c.paragraphs[1:]:
                p._p.getparent().remove(p._p)
            poner(c.paragraphs[0], t)
    return e


E = [
    nuevo(TITULO, "BITÁCORA DE INVESTIGACIÓN"),
    nuevo(SUBT, "Objetivo Específico 4 — Explicabilidad de los modelos y coherencia clínica de sus regiones de atención"),
    nuevo(H1, "Objetivo específico"),
    nuevo(NORMAL, "Incorporar técnicas de inteligencia artificial explicable (XAI) para analizar la interpretabilidad de las "
                  "predicciones y determinar la coherencia clínica de las regiones de atención identificadas por los modelos."),
    nuevo(NORMAL, "Estado del objetivo específico: en curso (inicio: 26 de diciembre de 2026)."),
    nuevo(H1, "Fase 5 — Despliegue"),
    nuevo(NORMAL, "El objetivo corresponde a la fase de despliegue de CRISP-DM, entendida como el análisis de explicabilidad. "
                  "Parte de los tres modelos de hallazgos fijados en el objetivo específico 2 y evaluados en el objetivo "
                  "específico 3. No cambiamos los modelos, los umbrales ni las semillas: analizamos qué zonas de la "
                  "radiografía influyen en su salida."),
    nuevo(H2, "Actividad 1 — Plan de análisis"),
    vineta("Propósito.", "Fijar por escrito, antes de generar los mapas de este objetivo, qué técnicas usamos, cómo las "
           "medimos y cómo decidimos. Así un mapa que se vea bien o mal no puede cambiar el análisis."),
    vineta("Qué conocemos de antemano.", "Los resultados del objetivo específico 3 y mapas preliminares de Grad-CAM de rodilla "
           "y cadera que ya vimos en la interfaz, algunos de radiografías de prueba; en cadera ya observamos calor fuera del "
           "hueso. De mandíbula no hemos visto ningún mapa. Las tres regiones tienen desenlace principal, pero solo el de "
           "mandíbula lo fijamos sin haber visto mapas; en rodilla y cadera lo declaramos como limitación."),
    vineta("Técnicas.", "Usamos las tres que contempla la propuesta: Grad-CAM como principal, y Grad-CAM++ y LIME como "
           "complemento. Calculamos siempre el mapa de la clase hallazgo, sea cual sea la predicción, para que todos los "
           "mapas respondan a la misma pregunta:"),
    tabla([["Técnica", "Papel", "Cómo explica", "Configuración"],
           ["Grad-CAM", "Principal", "Pondera las activaciones de la última capa con sus gradientes", "Diferencia entre los logits de hallazgo y normal"],
           ["Grad-CAM++", "Complementaria", "Igual, pero con pesos por posición", "Misma capa y misma salida"],
           ["LIME", "Complementaria", "Tapa partes de la imagen y ajusta un modelo lineal a los cambios", "1 000 muestras por imagen; segmentos y relleno elegidos con validación"]]),
    vineta("Qué podemos medir en cada región.", "Los datos no permiten lo mismo en las tres:"),
    tabla([["Región", "Radiografías de prueba", "Lesiones anotadas", "Zona de interés"],
           ["Rodilla", "Interna 182; externa 150", "Ninguna: la baja masa ósea es difusa", "Articulación, marcada por nosotros"],
           ["Cadera", "Interna 54", "Solo 4 fracturas (FracAtlas)", "Articulación, marcada por nosotros"],
           ["Mandíbula", "Interna 123; externa 112", "Visibles en 112 de 113 internas y en 107 de 107 externas", "Lesión anotada en el dataset"]]),
    vineta("Desenlace principal.", "Lo medimos en las tres regiones, en la prueba interna y sobre las radiografías con hallazgo: "
           "la proporción de la activación de Grad-CAM que cae dentro de la zona de interés. Son 107 de rodilla (34 con "
           "osteopenia y 73 con osteoporosis), 20 de cadera y 112 de mandíbula. La comparamos con dos referencias: el área de "
           "la zona, que es lo esperable por azar, y el mapa de otra radiografía, que controla que el modelo mire siempre el "
           "mismo lugar."),
    vineta("La evidencia no es igual.", "En mandíbula medimos contra la lesión. En rodilla y cadera medimos contra una zona "
           "anatómica: que el calor caiga en la articulación es necesario para que el mapa sea plausible, pero no demuestra "
           "que el modelo reconozca la baja masa ósea o la fractura. En rodilla, además, muchas placas de Zenodo son recortes "
           "donde la articulación ocupa gran parte de la imagen, así que superar al azar es más difícil."),
    vineta("Decisión.", "Decidimos por región, sin un veredicto único. Decimos que la activación se concentra en la zona más que "
           "el azar solo si supera las dos referencias; si supera una sola, es no concluyente. Como son tres decisiones, "
           "usamos intervalos del 98,3 % (Bonferroni) y reportamos también los del 95 %. Con 20 fracturas, lo más probable en "
           "cadera es un resultado no concluyente."),
    vineta("Pruebas de cordura.", "Van antes de interpretar. Aleatorizamos los pesos del modelo desde la salida hasta la "
           "entrada: si el mapa casi no cambia, no depende de lo que el modelo aprendió. Una técnica pasa si, con todos los "
           "pesos aleatorizados, la correlación de Spearman mediana con el mapa original queda por debajo de 0,5 en valor "
           "absoluto, con el límite superior de su IC95. La que no pasa se reporta, pero no se interpreta."),
    vineta("Análisis secundarios y exploratorios.", "Rodilla por separado en osteopenia y osteoporosis; localización en la "
           "prueba externa y con las otras técnicas; calor fuera del hueso por fuente y entre aciertos y errores, para seguir "
           "el atajo de cadera del objetivo específico 3; cambio de la predicción al tapar la zona más activa; estabilidad de "
           "LIME; y acuerdo entre las tres técnicas."),
    vineta("Zonas anatómicas.", "Cadera y rodilla no tienen el hueso delimitado. Marcamos el hueso y la articulación en sus 386 "
           "radiografías de prueba, antes de generar los mapas y sin ver etiquetas ni predicciones, con asistencia de "
           "inteligencia artificial. Como no las revisa un especialista, lo declaramos como limitación: son zonas "
           "aproximadas, no una segmentación clínica."),
    vineta("Revisión de una muestra.", "Antes de generar los mapas revisamos 30 radiografías con las zonas dibujadas, 15 de "
           "rodilla y 15 de cadera, y calificamos cada una como bien, ajustar o mal. Corregimos lo señalado; con más de dos "
           "«mal» en una región, revisamos todo su marcado. Esto controla errores evidentes y no reemplaza a un especialista."),
    vineta("Plausibilidad clínica (pendiente).", "Preparamos una muestra de 30 radiografías por región para que uno o varios "
           "especialistas califiquen los mapas de 1 a 5, sin saber si el modelo acertó. Queda pendiente mientras conseguimos "
           "especialistas; una región sin lector queda sin calificar y lo declaramos."),
    vineta("Alcance.", "Un mapa muestra qué zonas influyen en la salida, no el razonamiento ni la causa. Que el calor caiga en "
           "el hueso no prueba que el modelo mida la densidad ósea."),
    vineta("Archivos.", "documentos/oe4/plan_analisis_OE4.md (SHA-256 %s…), con sus parámetros en plan_analisis_OE4.json, y "
           "documentos/oe4/actividades_OE4.md." % SHA[:16]),
]
sect = cuerpo.xpath('./w:sectPr')[0]
for e in E:
    sect.addprevious(e)
d.core_properties.title = "Bitácora OE4"
xml = d.element.xml
for rid, rel in list(d.part.rels.items()):
    if "image" in rel.reltype and rid not in xml:
        d.part.drop_rel(rid)
d.save(SALIDA)
print("ok", len(E), SHA[:16])
