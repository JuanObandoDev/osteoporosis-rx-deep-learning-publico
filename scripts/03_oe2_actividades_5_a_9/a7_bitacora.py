"""Agrega la Actividad 7 a Bitacora_OE2.docx."""
import sys, os, shutil, docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
IMG = sys.argv[1]
shutil.copy(F, sys.argv[2])
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 7") for p in d.paragraphs), "La Actividad 7 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 18, N_FIG


def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)


def Pn(text):
    d.add_paragraph(text, style="Normal")


def fill(cell, text, w, head=False, bold=False):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
    if head:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9D9D9")
        tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text)
    r.font.size = Pt(9.5)
    if head or bold:
        r.bold = True


def tabla(cols, rows, W, negrita_ultima=False):
    t = d.add_table(rows=1 + len(rows), cols=len(cols))
    t.style = d.tables[0].style
    t.alignment = 1
    for j, c in enumerate(cols):
        fill(t.rows[0].cells[j], c, W[j], True)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            fill(t.rows[i + 1].cells[j], v, W[j], bold=negrita_ultima and i == len(rows) - 1)
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(W[j]))
    trPr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)


num = [N_FIG]


def figura(archivo, pie, ancho=6.2):
    num[0] += 1
    pi = d.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.keep_with_next = True
    pi.paragraph_format.space_before = Pt(8)
    pi.add_run().add_picture(os.path.join(IMG, archivo), width=Inches(ancho))
    pc = d.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(10)
    r1 = pc.add_run("Figura %d. " % num[0]); r1.bold = True; r1.font.size = Pt(9)
    r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)


H("Actividad 7 — Corpus armonizado, sin fuga entre particiones y balanceado", 2)
B("Propósito. ", "Dejar listo el corpus de la Fase 3: cada imagen conservada en la Actividad 5, armonizada con la cadena "
  "elegida en la Actividad 6 para su región, con su tarea, su etiqueta, su partición y su peso de muestreo.")
B("Procedimiento. ", "Se preparó el notebook corpusArmonizado, que no necesita GPU y reutiliza las funciones de lectura y "
  "armonización de la Actividad 6. Antes de empezar verifica que la cadena de cada región coincida con la seleccionada en la "
  "Actividad 6.")
B("Tareas. ", "Osteoporosis de rodilla (Zenodo y Mendeley fxjm8fb6mw); grado KL de rodilla, como control (Kaggle); fractura "
  "en FracAtlas y fractura en PelviXNet, por separado porque sus clases son distintas; diagnóstico dental, multietiqueta (las "
  "678 panorámicas de DENTEX con diagnósticos), y sin etiqueta (Mendeley zm6bxzhmfz, hxt48yk462, 73n3kz2k4k y el resto de "
  "DENTEX), como material para preentrenamiento.")
B("Particiones. ", "70 % entrenamiento, 15 % validación y 15 % prueba, repartiendo grupos de partición de la Actividad 5 "
  "(nunca imágenes sueltas) y estratificando por etiqueta y fuente dentro de cada tarea. Kaggle conserva sus particiones "
  "originales, que ya están separadas por paciente. Mendeley fxjm8fb6mw completo es la prueba externa de osteoporosis: como "
  "la huella de origen es de 0,95 o más, una prueba con la misma fuente que el entrenamiento sería optimista. Las imágenes "
  "sin etiqueta van solo a entrenamiento y validación, salvo que su grupo ya tenga partición: una panorámica de DENTEX sin "
  "diagnóstico que es casi-duplicado de una con diagnóstico que quedó en prueba también va a prueba, porque en entrenamiento "
  "habría fuga.")
B("Balanceo. ", "No se elimina ninguna imagen. En entrenamiento cada imagen lleva un peso para que, dentro de cada tarea, "
  "cada clase pese lo mismo y, dentro de cada clase, cada fuente también. Validación y prueba conservan su distribución "
  "natural. En el diagnóstico dental (multietiqueta) y en las imágenes sin etiqueta el peso es 1; el desbalance de cada "
  "diagnóstico se compensará en la Fase 3 con un peso por etiqueta. El aumento de datos queda para la Actividad 8.")
B("Armonización sin fuga. ", "El z-score por fuente de mandíbula usa la media y el desvío de cada dataset calculados solo "
  "con sus imágenes de entrenamiento. Los parámetros quedan en parametros_armonizacion.json para aplicar exactamente lo mismo "
  "a validación, prueba e imágenes nuevas.")
B("Imágenes. ", "PNG de 8 bits con lado mayor de 1 024 píxeles, sin deformar (en mandíbula, recortadas a la región de "
  "interés y rellenadas a cuadrado). Se guardan en Google Drive como un zip por región (tesis_corpus/v1), junto con "
  "corpus_v1.csv, que registra para cada imagen su ruta original y armonizada, tarea, etiqueta, grupo, partición y peso.")

H("Resultados", 3)
Pn("Imágenes por tarea y partición:")
tabla(["Tarea — dataset", "Entrenamiento", "Validación", "Prueba", "Prueba externa", "Total"], [
    ["Osteoporosis — Zenodo", "986", "212", "212", "—", "1 410"],
    ["Osteoporosis — Mendeley fxjm8fb6mw", "—", "—", "—", "152", "152"],
    ["Grado KL — Kaggle", "5 778", "826", "1 656", "—", "8 260"],
    ["Fractura — FracAtlas", "222", "52", "58", "—", "332"],
    ["Fractura — PelviXNet", "102", "24", "24", "—", "150"],
    ["Diagnóstico dental — DENTEX", "473", "103", "102", "—", "678"],
    ["Sin etiqueta — DENTEX", "1 732", "303", "3", "—", "2 038"],
    ["Sin etiqueta — Mendeley zm6bxzhmfz", "117", "23", "—", "—", "140"],
    ["Sin etiqueta — Mendeley 73n3kz2k4k", "127", "22", "—", "—", "149"],
    ["Sin etiqueta — Mendeley hxt48yk462", "98", "17", "—", "—", "115"],
    ["Total", "9 635", "1 582", "2 055", "152", "13 424"],
], [3200, 1250, 1100, 1000, 1250, 1000], negrita_ultima=True)
B("Verificaciones. ", "Ningún grupo de partición quedó en dos particiones; Mendeley fxjm8fb6mw está completo en la prueba "
  "externa; Kaggle conserva sus particiones; las 3 imágenes sin etiqueta que quedaron en prueba pertenecen al grupo de una "
  "imagen etiquetada de prueba; solo las imágenes de entrenamiento llevan peso, y todas tienen su archivo armonizado.")
B("Osteoporosis. ", "Entrenamiento: normal 436, osteopenia 158 y osteoporosis 392; con los pesos, cada clase suma lo mismo "
  "(328,7). Validación y prueba interna: 94, 34 y 84 cada una. Prueba externa: normal 28, osteopenia 86 y osteoporosis 38.")
B("Fractura y grado KL. ", "FracAtlas tiene 60 placas con fractura (40 en entrenamiento, 12 en validación y 8 en prueba). "
  "Las particiones de Kaggle quedan en 70 / 10 / 20, las del dataset original.")
B("Diagnóstico dental. ", "Todas las panorámicas con diagnósticos tienen al menos uno; la caries aparece en 623 de 678, así "
  "que solo 55 (8 %) no la tienen.")
B("Armonización. ", "Media y desvío de entrenamiento para el z-score de mandíbula: Mendeley hxt48yk462 116,1 y 44,2; "
  "Mendeley 73n3kz2k4k 104,3 y 41,3; DENTEX 111,6 y 45,0.")
B("Tamaño. ", "731 MB en total: rodilla 271 MB (9 822 imágenes), cadera 93 MB (622) y mandíbula 367 MB (2 980).")
figura("a7_1.png", "Corpus v1: imágenes por partición y etiqueta en cada tarea. Fuente: corpusArmonizado.", 6.5)
figura("a7_2.png", "Corpus v1: muestra de imágenes armonizadas de cada dataset, con su partición. Fuente: corpusArmonizado.", 3.2)

H("Observaciones", 3)
B("Prueba externa. ", "Mendeley fxjm8fb6mw tiene otro formato de placa y otra mezcla de clases (57 % osteopenia, frente a "
  "16 % en la prueba interna), así que mide cuánto generaliza un modelo a otra fuente; es esperable que dé valores más bajos "
  "que la prueba interna.")
B("Una sola fuente por tarea en entrenamiento. ", "Con Mendeley fuera, cada tarea con etiqueta se entrena con un solo "
  "dataset, de modo que el peso por fuente no actúa todavía y el peso queda en un balanceo por clase. El mecanismo queda listo "
  "por si se agregan fuentes. La huella de origen (0,95 o más) sigue presente y se debe controlar en la evaluación (OE3).")
B("Tamaños chicos. ", "La prueba de FracAtlas tiene 8 fracturas y la de PelviXNet 8 por clase: sus métricas tendrán "
  "intervalos de confianza amplios.")
d.save(F)
print("Actividad 7 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
