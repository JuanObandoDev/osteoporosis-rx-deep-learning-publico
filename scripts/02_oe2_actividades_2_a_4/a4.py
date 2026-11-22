"""Agrega la Actividad 4 a Bitacora_OE2.docx y actualiza la referencia pendiente de la Actividad 2."""
import sys, shutil, docx
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
shutil.copy(F, sys.argv[1])
d = docx.Document(F)
P = d.paragraphs

# --- Actividad 2: la sospecha Zenodo-Mendeley ya esta confirmada ---
viejo = "los mismos conteos de Mendeley fxjm8fb6mw; queda por verificar si son las mismas imágenes."
nuevo = "los mismos conteos de Mendeley fxjm8fb6mw; son las mismas imágenes (ver la Actividad 4)."
hechos = 0
for r in P[48].runs:
    if viejo in r.text:
        r.text = r.text.replace(viejo, nuevo); hechos += 1
assert hechos == 1, "no se encontro la frase de la Actividad 2"


def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead); r.bold = True
    p.add_run(text)


def Pn(text):
    d.add_paragraph(text, style="Normal")


H("Actividad 4 — Síntesis comparativa entre datasets y regiones", 2)
B("Propósito. ", "Reunir en una sola comparación los resultados de las actividades 2 y 3 de los nueve datasets y completar "
  "dos comparaciones entre datasets que faltaban: la huella de origen en rodilla y la búsqueda de imágenes repetidas entre "
  "datasets de una misma región.")
B("Procedimiento. ", "Se preparó el notebook sintesisComparativaDatasets, que no necesita GPU ni imágenes: lee de Google Drive "
  "los índices auditados, la tabla comparativa de las auditorías, las tablas de sondas y los embeddings de los análisis "
  "exploratorios. La huella de origen en rodilla se midió con la misma sonda lineal que en cadera y mandíbula, agrupando por "
  "paciente en Kaggle y sin auto_test. Las imágenes repetidas entre datasets se buscaron por similitud de embeddings "
  "(DenseNet121-XRay, sin armonizar); el único caso sospechoso, Zenodo frente a Mendeley fxjm8fb6mw, se confirmó comparando "
  "los píxeles con el mismo método de la Actividad 2 (correlación de al menos 0,97 a 224×224, con las 8 rotaciones y espejos) "
  "y revisando los pares a simple vista.")

H("Síntesis por dataset", 3)
Pn("Resultados sin armonizar. Señal: la mejor sonda de la etiqueta. Sin mirar la lesión: la mejor de las sondas que adivinan la "
   "etiqueta sin la imagen (atajo, procedencia o contenido). Huella: lo que mejor delata la imagen sobre su adquisición dentro "
   "del dataset. Entre paréntesis, el azar.")
cols = ["Dataset", "Etiqueta", "Radiografías distintas", "Señal", "Sin mirar la lesión", "Huella dentro del dataset"]
rows = [
    ["Rodilla — Zenodo 20053147", "Osteoporosis (3 clases)", "3 394", "0,666 (0,33)", "0,478 (0,33)", "Partición: 0,530 (0,33)"],
    ["Rodilla — Mendeley fxjm8fb6mw", "Osteoporosis (3 clases)", "215", "0,391 (0,33), igual al azar", "0,360 (0,33)", "Tamaño: 1,000 (0,33)"],
    ["Rodilla — Kaggle KL", "Grado KL (5 clases)", "8 260 rodillas de 4 130 pacientes", "0,357 (0,20)", "0,270 (0,20)", "Partición: 0,487 (0,33)"],
    ["Cadera — FracAtlas", "Fractura (2 clases)", "332", "0,747 (0,50)", "0,752 (0,50)", "Tamaño: 0,864 (0,33)"],
    ["Cadera — Mendeley zm6bxzhmfz", "Sin etiqueta", "140", "—", "—", "Tamaño: 0,444 (0,33)"],
    ["Cadera — PelviXNet", "Fractura (3 clases)", "150", "0,500 (0,33)", "0,420 (0,33)", "No medible"],
    ["Mandíbula — Mendeley hxt48yk462", "Sin etiqueta", "115", "—", "—", "No medible"],
    ["Mandíbula — Mendeley 73n3kz2k4k", "Sin etiqueta", "149", "—", "—", "Parte del dataset: 1,000 (0,50)"],
    ["Mandíbula — DENTEX", "Diagnósticos dentales", "2 716", "Caries: 0,587 (0,50)", "0,570 (0,50)", "Partición: 0,284 (0,20)"],
]
W = [2050, 1450, 1500, 1450, 1350, 1850]
t = d.add_table(rows=1 + len(rows), cols=len(cols))
t.style = d.tables[0].style
t.alignment = 1


def fill(cell, text, w, head=False):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
    if head:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9D9D9"); tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text); r.font.size = Pt(9.5)
    if head:
        r.bold = True


for j, c in enumerate(cols):
    fill(t.rows[0].cells[j], c, W[j], True)
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        fill(t.rows[i + 1].cells[j], v, W[j])
for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
    gc.set(qn("w:w"), str(W[j]))
trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)

H("Comparación entre datasets", 3)
B("Huella de origen por región. ", "En las tres regiones una sonda lineal adivina de cuál de los tres datasets viene cada "
  "imagen: rodilla 0,999 con ResNet34-OAI y 0,912 con DenseNet121-XRay; cadera 0,989 y 0,976; mandíbula 0,987 y 0,990 (azar "
  "0,333 en todos los casos). Sin mirar la imagen, solo con su tamaño, forma e intensidad, el origen se adivina con 0,991 en "
  "rodilla, 0,988 en cadera y 0,945 en mandíbula; solo con la intensidad, con 0,754, 0,922 y 0,887. En rodilla la huella mezcla "
  "equipo, recorte y procesamiento, porque Zenodo y Kaggle vienen recortadas a 224×224 y Mendeley son placas completas.")
B("Imágenes repetidas entre datasets. ", "Las 239 imágenes de Mendeley fxjm8fb6mw están dentro de Zenodo 20053147: todas tienen "
  "una gemela con correlación de píxeles de 0,999 a 1,000, y los pares se ven idénticos, con las mismas marcas. En 12 de ellas "
  "la gemela de Zenodo tiene otra clase. Los archivos de Mendeley usan la convención de nombre corta (por ejemplo N1.JPEG), y "
  "1 163 de los 5 400 archivos de Zenodo (21 %) se parecen a alguna imagen de Mendeley con correlación de al menos 0,97 en "
  "miniatura, es decir, son copias o versiones aumentadas. Entre los demás pares de datasets no aparece ninguna imagen "
  "repetida: la similitud máxima queda por debajo de la que tienen las imágenes de cada dataset entre sí.")
B("Rodilla. ", "Es la única región con etiqueta de osteoporosis, en dos datasets que no son independientes. La señal de Zenodo "
  "está mezclada con la vista, la aumentación y la procedencia, y en Mendeley no se detecta. Kaggle funciona como control: "
  "la señal del grado Kellgren-Lawrence se detecta, aunque el método la subestima.")
B("Cadera. ", "Las etiquetas son de fractura. En FracAtlas se adivinan sin mirar la lesión casi tan bien como con la imagen; "
  "PelviXNet tiene una señal modesta pero sin atajos de procedencia, y Mendeley zm6bxzhmfz es una fuente homogénea y sin "
  "etiqueta.")
B("Mandíbula. ", "Solo DENTEX tiene etiqueta (diagnósticos dentales) y su señal no supera a lo que se adivina sin la imagen. "
  "Mendeley 73n3kz2k4k muestra la huella de equipo más clara del proyecto: sus dos partes se separan por completo.")

H("Observaciones", 3)
B("Independencia de las fuentes. ", "Zenodo 20053147 contiene a Mendeley fxjm8fb6mw, con algunas etiquetas cambiadas. Los dos "
  "datasets de rodilla con etiqueta de osteoporosis no son fuentes independientes.")
B("Huella de origen. ", "En las tres regiones la fuente de cada imagen se adivina casi siempre, y en buena parte sin mirar la "
  "imagen, solo con su tamaño, forma e intensidad.")
B("Etiquetas. ", "Solo rodilla tiene etiqueta de osteoporosis; en cadera y mandíbula las etiquetas son de fractura o de "
  "diagnóstico dental, y en ningún caso la señal se puede separar de los factores de confusión.")
d.save(F)
print("Actividad 4 agregada: parrafos", len(d.paragraphs), "| tablas", len(d.tables))
