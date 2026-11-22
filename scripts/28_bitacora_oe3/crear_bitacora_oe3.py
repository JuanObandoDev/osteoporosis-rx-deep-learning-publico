# Crea la Bitacora OE3 con el formato de la Bitacora OE2 (se usa como plantilla de estilos y tablas, sin modificarla).
# Registra la Actividad 1 (plan de analisis) y el inicio de la Actividad 2 (predicciones de prueba, sin metricas).
# Uso: python crear_bitacora_oe3.py <Bitacora_OE2.docx> <Bitacora_OE3.docx>
import copy, json, os, sys
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

PLANTILLA, SALIDA = sys.argv[1], sys.argv[2]
assert not os.path.exists(SALIDA), "la bitacora OE3 ya existe"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
META = json.load(open(os.path.join(RAIZ, "resultados", "oe3", "predicciones_prueba.json"), encoding="utf-8"))
C0 = json.load(open(os.path.join(RAIZ, "scripts", "26_capa0", "capa0.json"), encoding="utf-8"))

d = docx.Document(PLANTILLA)
cuerpo = d.element.body
B = list(cuerpo.iterchildren())
par = lambda e: Paragraph(e, d)
es_p = lambda e: e.tag.endswith('}p')
estilo = lambda nombre: copy.deepcopy([e for e in B if es_p(e) and par(e).style.name == nombre][0])
TITULO, SUBT = copy.deepcopy(B[0]), copy.deepcopy(B[1])
H1, H2 = estilo("Heading 1"), estilo("Heading 2")
NORMAL = copy.deepcopy([e for e in B if es_p(e) and par(e).style.name == "Normal" and par(e).text.startswith("Componer")][0])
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


f3 = lambda x: ("%.3f" % x).replace(".", ",")
sha = META["sha256_plan"]
E = [
    nuevo(TITULO, "BITÁCORA DE INVESTIGACIÓN"),
    nuevo(SUBT, "Objetivo Específico 3 — Validación de los modelos con métricas de desempeño y contraste con especialistas"),
    nuevo(H1, "Objetivo específico"),
    nuevo(NORMAL, "Aplicar un protocolo experimental de validación utilizando métricas de desempeño generales y para datos "
                  "desbalanceados (exactitud, exactitud balanceada, sensibilidad, especificidad, F1-score, AUC-ROC, AUC-PR y "
                  "MCC) para medir el rendimiento de los modelos y contrastar sus predicciones con la interpretación de uno o "
                  "varios especialistas."),
    nuevo(NORMAL, "Estado del objetivo específico: en curso (inicio: 12 de noviembre de 2026)."),
    nuevo(H1, "Fase 4 — Evaluación"),
    nuevo(NORMAL, "El objetivo corresponde a la fase de evaluación de CRISP-DM. Parte del pipeline formado en el objetivo "
                  "específico 2 (bitácora OE2, «Pipeline formado» y «Capa 0») y lo evalúa en la prueba interna y la prueba "
                  "externa del corpus v3, que no se usaron para entrenar, elegir modelos ni fijar umbrales. La lectura de "
                  "especialistas propios queda en pausa mientras no haya un lector disponible; la comparación con "
                  "especialistas se hace con los valores publicados que recopilamos en el objetivo específico 1."),

    nuevo(H2, "Actividad 1 — Plan de análisis estadístico (preregistro)"),
    vineta("Propósito.", "Fijar por escrito, antes de calcular cualquier métrica de prueba, qué evaluamos, con qué datos, "
           "qué desenlaces miden la hipótesis y cómo decidimos. Así ningún resultado de la prueba puede cambiar el análisis."),
    vineta("Qué evaluamos.", "El pipeline tal como quedó fijado en el objetivo específico 2, sin cambios:"),
    tabla([["Posición", "Tarea", "Modelo", "Semilla", "Decisión"],
           ["Capa 0", "¿Parece una radiografía?", "Color, uniformidad y distancia con las características de la capa 2", "44",
            "Distancia %s; color 5 %%; desviación 8" % f3(C0["limite_distancia"])],
           ["Capa 1", "Válida o anomalía", "EfficientNet-B3", "44", "Umbral 0,5"],
           ["Capa 2", "Rodilla, cadera, mandíbula u otra", "ResNet34-OAI", "44", "Clase más probable"],
           ["Capa 3, rodilla", "Baja masa ósea frente a normal", "Swin-T", "44", "Youden 0,6160"],
           ["Capa 3, cadera", "Fractura frente a normal", "EfficientNet-B3", "43", "Youden 0,1019"],
           ["Capa 3, mandíbula", "Lesión ósea frente a normal", "EfficientNet-B3", "43", "Youden 0,9968"]]),
    vineta("Datos de prueba.", "Las particiones de prueba y prueba externa del corpus v3. La unidad de análisis es la "
           "radiografía, y los IC95 se remuestrean por grupo de partición, para no tratar como independientes las placas "
           "del mismo grupo:"),
    tabla([["Conjunto", "Capa 1 (válidas / anomalías)", "Capa 2", "Capa 3: normal / hallazgo"],
           ["Prueba interna", "627 / 47 (665 grupos)", "Rodilla 225, cadera 54, mandíbula 123, otra 225",
            "Rodilla 75 / 107; cadera 34 / 20 (FracAtlas 26 / 4, PelviXNet 8 / 16); mandíbula 10 / 113"],
           ["Prueba externa", "262 / 2", "Rodilla 150, mandíbula 112",
            "Rodilla (Mendeley) 27 / 123; mandíbula (otras clínicas de Cluj-Napoca) 5 / 107"]]),
    vineta("Tamaño como limitación.", "Con 34 normales de cadera, 20 fracturas y 10 normales de mandíbula, los IC95 de esas "
           "regiones serán anchos. Lo declaramos antes de ver resultados: en cadera y mandíbula el resultado más probable "
           "de la prueba de no inferioridad es «no concluyente»."),
    vineta("Desenlace primario.", "La sensibilidad y la especificidad de la capa 3 de cada región en la prueba interna, "
           "con el umbral de Youden y aplicando el modelo de la región real. Es lo comparable con un especialista que lee "
           "una radiografía de una región ya conocida."),
    vineta("Hipótesis de no inferioridad.", "Para cada métrica, con la referencia publicada R y un margen de 0,05, decidimos "
           "con el IC95 por remuestreo: no inferior si su límite inferior supera R − 0,05; inferior si su límite superior "
           "queda por debajo; no concluyente en los demás casos. Una región es no inferior solo si lo es en sensibilidad y "
           "en especificidad. Entre cadera y mandíbula aplicamos la corrección de Holm; rodilla es descriptiva, porque no "
           "hay estudios de especialistas en radiografía de rodilla."),
    tabla([["Región", "Referencia principal", "Sensibilidad", "Especificidad", "Referencias secundarias"],
           ["Cadera", "C18, radiólogos y ortopedistas", "0,993", "0,877", "C18, médicos de primer contacto (0,956 / 0,822)"],
           ["Mandíbula", "C21, odontólogos", "0,92", "0,63", "C22, cirujanos maxilofaciales (solo sensibilidad, 0,51)"],
           ["Rodilla", "C25, columna, radiografía convencional", "0,86", "0,36", "C25, radiografía digital (0,72 / 0,47)"]]),
    vineta("Desenlaces secundarios.", "Las demás métricas de la capa 3 (exactitud, exactitud balanceada, F1 macro, MCC, "
           "AUC-ROC y AUC-PR) y el efecto de usar 0,5 en vez de Youden; cada capa por separado; el pipeline de punta a "
           "punta; la prueba externa; subgrupos descriptivos (cadera por fuente y anomalías por tipo); las otras "
           "arquitecturas, con sus probabilidades de TORRE y solo descriptivas; calibración, con una recalibración ajustada "
           "solo con validación; robustez ante cambios de contraste, brillo, ruido y rotación; y las líneas base."),
    vineta("Punta a punta.", "Cada radiografía termina en uno de cinco destinos. Una anomalía acierta si no llega a la capa "
           "3; una radiografía de otra región acierta si termina como región no disponible. Una radiografía válida de "
           "rodilla, cadera o mandíbula que se rechaza o se envía a otra región cuenta como falso negativo si tiene hallazgo "
           "y como falso positivo si es normal: es el criterio conservador."),
    vineta("Procedimientos.", "Remuestreo de 2 000 réplicas por grupo, semilla 2026, intervalos por percentiles; Wilson "
           "cuando una clase tiene menos de 10 radiografías. Las imágenes ilegibles se cuentan y se reportan; no excluimos "
           "ninguna después de ver resultados. Reportamos según CLAIM 2024, TRIPOD+AI y STARD 2015."),
    vineta("Versionado.", "El plan está en documentos/oe3/plan_analisis_OE3.md y sus parámetros en plan_analisis_OE3.json. "
           "Lo versionamos en git antes de generar las predicciones de prueba (commit %s; SHA-256 del documento %s…)." % (
               META["commit_plan"][:7], sha["plan_analisis_OE3.md"][:16])),

    nuevo(H2, "Actividad 2 — Evaluación de cada capa en la prueba interna"),
    vineta("Predicciones de prueba.", "Con el plan ya versionado, generamos una sola vez las predicciones de las %d "
           "radiografías de prueba (%d de la prueba interna y %d de la externa) con el módulo src/pipeline en la RTX 3050, "
           "el mismo equipo y código que usa la interfaz. Para cada radiografía guardamos el motivo de la capa 0, la "
           "probabilidad de anomalía, las probabilidades de región, la región predicha, la probabilidad de la capa 3 con la "
           "región real y el destino final. Tardó %s minutos." % (
               META["n"], META["por_particion"]["prueba"], META["por_particion"]["prueba_externa"],
               str(META["minutos"]).replace(".", ","))),
    vineta("Por qué en este equipo.", "En la verificación del módulo con la validación, EfficientNet-B3 cambió 3 de 1 618 "
           "decisiones entre TORRE y la RTX 3050 por diferencias numéricas del hardware. Por eso las probabilidades de "
           "prueba de TORRE no se usan para el análisis principal: lo evaluado y lo que muestra la interfaz salen del mismo "
           "equipo."),
    vineta("Sin métricas todavía.", "El script no cruza las predicciones con las etiquetas ni calcula métricas. El archivo "
           "registra el commit y el hash del plan, el commit del código, la GPU y la versión de PyTorch "
           "(resultados/oe3/predicciones_prueba.csv y .json; script scripts/27_predicciones_prueba)."),
    vineta("Capa 0 en la prueba.", "La revisión de color no se aplica, porque las imágenes del corpus ya están en gris; en "
           "las radiografías originales de validación no rechazó ninguna. Las revisiones de uniformidad y distancia sí."),
    vineta("Pendiente.", "Calcular los desenlaces en el orden del plan, empezando por el primario."),
]
sect = cuerpo.xpath('./w:sectPr')[0]
for e in E:
    sect.addprevious(e)
d.core_properties.title = "Bitácora OE3"
# Las imagenes de la plantilla quedan como partes sin usar: se quitan sus relaciones para no copiarlas
xml = d.element.xml
for rid, rel in list(d.part.rels.items()):
    if "image" in rel.reltype and rid not in xml:
        d.part.drop_rel(rid)
d.save(SALIDA)
print("ok", len(E))
