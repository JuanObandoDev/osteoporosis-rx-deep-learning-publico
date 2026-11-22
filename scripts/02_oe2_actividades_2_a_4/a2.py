import sys, docx
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding='utf-8')
F = "Bitacora_OE2.docx"
d = docx.Document(F)

def H(text, lvl): d.add_paragraph(text, style=f"Heading {lvl}")
def P(text): d.add_paragraph(text, style="Normal")
def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead); r.bold = True
    p.add_run(text)

H("Actividad 2 — Auditoría técnica de cada dataset", 2)
B("Propósito. ", "Revisar el estado real de cada dataset antes de armonizarlo o analizarlo. La auditoría solo detecta y reporta: no modifica, corrige ni descarta imágenes.")
B("Procedimiento. ", "Se preparó un notebook por dataset (nueve en total: auditoriaDatasetRodilla1-3, auditoriaDatasetCadera1-3 y auditoriaDatasetMandibula1-3), ejecutados en Google Colab sin GPU. Cada notebook descarga el dataset, lo indexa registrando la partición de origen de cada imagen (train, test, val o la subdivisión propia del dataset) y genera un índice auditado, con una fila por imagen (clase, partición, formato, tamaño, estadísticas de intensidad y huellas), que se guarda en Google Drive junto con una tabla comparativa común a los nueve datasets.")
B("Criterios revisados. ", "(1) Duplicados: hash promedio de 8×8, exacto y canónico (el mínimo sobre las 8 rotaciones y espejos, para detectar copias rotadas o espejadas). (2) Confirmación de duplicados por correlación de píxeles: las imágenes que comparten hash se comparan en miniaturas de 64×64; con correlación de al menos 0,97 se consideran duplicado confirmado, y entre 0,92 y 0,97, casi-duplicado (no se fusionan). (3) Duplicados que cruzan clases, es decir, la misma radiografía con dos etiquetas (conflicto de etiqueta). (4) Duplicados que cruzan particiones (fuga de datos). (5) Formato y resolución: modo de color, profundidad de bits, tamaños y archivos ilegibles. (6) Intensidad: brillo medio y contraste por clase. (7) Anotaciones propias de cada dataset (marcas, máscaras, segmentaciones y diagnósticos).")

H("Resumen de resultados", 3)
P("Las imágenes únicas se contaron por hash canónico o, donde se aplicó, por correlación de píxeles. El hash es una cota superior de los duplicados: en los datasets donde se aplicaron ambos métodos, el hash contó igual o más duplicados que la correlación.")

cols = ["Dataset", "Imágenes", "Únicas (método)", "Grupos que cruzan clases", "Grupos que cruzan particiones", "Tamaños distintos (más común, alto × ancho)", "Formato"]
rows = [
    ["Rodilla — Zenodo 20053147", "5 400", "2 756 (hash)", "233", "528", "1 (224×224)", "Imagen 8 bits"],
    ["Rodilla — Mendeley fxjm8fb6mw", "239", "154 (hash)", "22", "Sin partición", "12 (1994×2430)", "Imagen 8 bits"],
    ["Rodilla — Kaggle KL", "9 786", "4 098 (hash)", "658", "620", "1 (224×224)", "Imagen 8 bits"],
    ["Cadera — FracAtlas (hip == 1)", "337 (+1 dañada)", "325 (hash)", "0", "1", "4 (454×373)", "Gris y RGB, 8 bits"],
    ["Cadera — Mendeley zm6bxzhmfz", "140", "140 (correlación)", "Sin etiqueta", "Sin partición", "8 (512×327)", "NIfTI, coma flotante"],
    ["Cadera — PelviXNet", "150", "149 (hash)", "0", "Sin partición", "43 (2308×2688)", "RGB, 8 bits"],
    ["Mandíbula — Mendeley hxt48yk462", "116", "115 (correlación)", "Sin etiqueta", "Sin partición", "96 (1100×2900)", "Gris, 8 bits"],
    ["Mandíbula — Mendeley 73n3kz2k4k", "275", "152 (correlación)", "Sin etiqueta", "110 (entre partes)", "3 (1309×2888)", "RGB, 8 bits"],
    ["Mandíbula — DENTEX", "3 653", "2 716 (correlación)", "Sin etiqueta", "633 (entre subconjuntos)", "365 (1504×2872)", "RGB, 8 bits"],
]
W = [1900, 950, 1250, 1050, 1250, 1750, 1500]
t = d.add_table(rows=1 + len(rows), cols=len(cols))
t.style = d.tables[0].style
t.alignment = 1

def fill(cell, text, w, head=False):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement('w:tcW'); tcW.set(qn('w:w'), str(w)); tcW.set(qn('w:type'), 'dxa'); tcPr.append(tcW)
    if head:
        shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), 'D9D9D9'); tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text); r.font.size = Pt(9.5)
    if head: r.bold = True

for j, c in enumerate(cols): fill(t.rows[0].cells[j], c, W[j], True)
for i, row in enumerate(rows):
    for j, v in enumerate(row): fill(t.rows[i + 1].cells[j], v, W[j])
for j, gc in enumerate(t._tbl.tblGrid.findall(qn('w:gridCol'))): gc.set(qn('w:w'), str(W[j]))
trPr = t.rows[0]._tr.get_or_add_trPr(); h = OxmlElement('w:tblHeader'); h.set(qn('w:val'), 'true'); trPr.append(h)

H("Resultados — Rodilla", 3)
B("Zenodo 20053147. ", "5 400 imágenes, todas de 224×224 y exactamente 1 800 por clase, un balance que sugiere aumentación artificial. Por hash quedan 2 756 imágenes distintas: el 64 % de las imágenes pertenece a algún grupo de copias, incluidas copias rotadas o espejadas. 233 grupos de copias mezclan clases distintas y 528 cruzan particiones.")
B("Mendeley fxjm8fb6mw. ", "239 imágenes sin partición y desbalanceadas (36 normal, 154 osteopenia y 49 osteoporosis). Por hash quedan 154 distintas y 22 grupos de copias mezclan clases. Tiene 12 tamaños distintos, de 1024×1024 a 2660×2180 píxeles, en orientación vertical y horizontal.")
B("Kaggle (grado Kellgren-Lawrence). ", "9 786 imágenes de 224×224 en cuatro particiones (train, val, test y auto_test), con fuerte desbalance (3 857 de grado 0 frente a 295 de grado 4). Por hash quedan 4 098 distintas; 658 grupos mezclan grados y 620 cruzan particiones. En este dataset el hash sobrecuenta, porque los recortes estandarizados de rodilla se parecen mucho entre sí. Su brillo medio (cerca de 155 en escala de 0 a 255) es muy distinto al de los otros dos datasets de rodilla (entre 55 y 64).")

H("Resultados — Cadera", 3)
B("FracAtlas (subconjunto hip == 1). ", "338 imágenes marcadas como cadera; una (IMG0004177.jpg) está dañada y no se pudo leer, por lo que se auditaron 337: 63 con fractura y 274 sin fractura. Solo las fracturadas traen partición (51 train, 10 valid y 2 test). Hay 22 imágenes en grupos de copias por hash; ninguno mezcla clases y uno cruza particiones. El formato es mixto: 103 imágenes en gris y 234 en RGB con los tres canales iguales (sin marcas de color). Tiene 4 tamaños: casi todas miden 454×373 o su versión girada, y 23 miden 2880×2304. Según las marcas del propio dataset, el 46,9 % de las placas muestra otra región además de la cadera, 21 tienen material metálico y 27 no son frontales; solo 175 son de cadera sola en vista frontal.")
B("Mendeley zm6bxzhmfz. ", "140 radiografías en formato NIfTI, cada una con su máscara de segmentación (valores 0, 1 y 2), todas emparejadas y del mismo tamaño que su imagen. No tiene etiqueta diagnóstica ni partición. El hash marcó un 28,6 % de duplicados, pero la correlación de píxeles no confirmó ninguno (hay 11 casi-duplicados). Tiene 8 tamaños, todos de 512 píxeles de alto y entre 307 y 374 de ancho. El espaciado del píxel es el valor por defecto de NIfTI (1,0 × 1,0 con unidades desconocidas), así que no se conoce el tamaño físico real. Los arreglos ya vienen en orientación anatómica y se usan sin transponer.")
B("PelviXNet. ", "150 placas anteroposteriores de pelvis, 50 por clase (fractura de cadera, fractura de pelvis y normal), sin partición; la clase se toma del prefijo del nombre del archivo. Un par de imágenes comparte hash, sin confirmar por correlación. Tiene 43 tamaños distintos (el más común, 2308×2688) y está en RGB con los tres canales iguales. Cada placa muestra ambas caderas, por lo que la unidad de análisis es la placa.")

H("Resultados — Mandíbula", 3)
B("Mendeley hxt48yk462. ", "116 panorámicas en gris de 8 bits, cada una con las segmentaciones de los dos odontólogos. Hay un par duplicado confirmado (2.png y 32.png), así que quedan 115 únicas. El acuerdo entre anotadores es alto (Dice medio 0,985; mínimo 0,953) y 20 segmentaciones son idénticas píxel a píxel. En la imagen 109.png las segmentaciones miden 1 320 píxeles de alto y la imagen 1 310, por lo que se excluyó de la comparación. Tiene 96 tamaños distintos y la mandíbula ocupa en promedio el 49 % de la imagen.")
B("Mendeley 73n3kz2k4k. ", "El paquete contiene 275 archivos, pero solo 152 radiografías distintas confirmadas por correlación, frente a las 221 que declara la ficha. Secondpart.rar contiene 60 copias reescaladas a 512×1024 de imágenes de la parte suelta, repartidas en train, valid y test; secondpanoramicdataset.rar y thirdpartpanoramicdataset.rar son copias uno del otro. En total, 110 grupos confirmados cruzan partes o particiones. 85 imágenes tienen anotación de dientes.")
B("DENTEX. ", "3 653 archivos en cinco subconjuntos (quadrant, quadrant_enumeration, quadrant-enumeration-disease, unlabelled y validation) que corresponden a 2 716 radiografías distintas confirmadas: la misma panorámica aparece en varios subconjuntos con distinto nivel de anotación. 633 grupos cruzan subconjuntos, 18 de ellos con el de validación. Diagnósticos presentes: caries (623 imágenes), caries profunda (321), dientes impactados (254) y lesión periapical (116). Tiene 365 tamaños distintos, con un mínimo anómalo de 65×97 píxeles que debe revisarse, y una imagen con canales de color distintos.")

H("Observaciones", 3)
B("Método de duplicados. ", "Los datasets de rodilla, FracAtlas y PelviXNet se auditaron solo por hash, por lo que sus cifras de duplicados son una cota superior. La confirmación por correlación de píxeles se aplicó en Mendeley zm6bxzhmfz y en los tres datasets de mandíbula.")
B("Metadatos clínicos. ", "Ningún índice auditado incluye identificador de paciente ni datos clínicos (edad, sexo o T-score). Por eso la fuga entre particiones solo puede detectarse por similitud de imagen, no por paciente. Queda por verificar si Mendeley fxjm8fb6mw trae en sus archivos el T-score que menciona su ficha.")
B("Heterogeneidad entre fuentes. ", "Los datasets difieren en tamaño (de 224×224 a más de 2 000 píxeles por lado), formato (JPG o PNG en gris o RGB, NIfTI en coma flotante) y brillo medio. Son diferencias propias de la adquisición y del preprocesamiento de cada fuente.")
B("Alcance. ", "La auditoría no elimina ni corrige imágenes. Las decisiones sobre duplicados, conflictos de etiqueta e imágenes marcadas se toman en la fase de preparación de los datos.")

d.save(F)
print("ok")
