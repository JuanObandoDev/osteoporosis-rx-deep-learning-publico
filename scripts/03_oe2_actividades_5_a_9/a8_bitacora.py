"""Agrega la Actividad 8 a Bitacora_OE2.docx."""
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
assert not any(p.text.startswith("Actividad 8") for p in d.paragraphs), "La Actividad 8 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 20, N_FIG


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


H("Actividad 8 — Aumento de datos controlado", 2)
B("Propósito. ", "Definir las variaciones que la Fase 3 aplicará a las imágenes de entrenamiento para que los modelos no "
  "memoricen detalles de cada placa, sin repetir lo encontrado en Zenodo, donde la aumentación era distinta para cada clase y "
  "delataba la etiqueta.")
B("Procedimiento. ", "Se preparó el notebook aumentoDatos, que lee el corpus v1 de la Actividad 7 y usa los mismos dos "
  "modelos y sondas de las actividades anteriores. La función de aumento se define una sola vez y se guarda como aumento.py "
  "junto al corpus, de modo que la Fase 3 aplique exactamente lo evaluado.")
B("Criterios del aumento. ", "La misma política para todas las clases y fuentes de una región; solo en entrenamiento y al "
  "vuelo, sin guardar copias (la Actividad 5 eliminó copias justamente para evitarlas); variaciones anatómicamente "
  "plausibles, sobre la imagen ya armonizada y con intensidades suaves para no deshacer la Actividad 6. Las zonas vacías que "
  "dejan los giros se rellenan con negro, igual en todas las clases.")
B("Políticas comparadas. ", "Suave: giro de ±5° (±3° en mandíbula), escala y desplazamiento de ±5 %, espejo horizontal "
  "con probabilidad 0,5, brillo y contraste de ±5 % y gamma de 0,95 a 1,05. Moderada: giro de ±10° (±5° en mandíbula), "
  "escala y desplazamiento de ±10 %, el mismo espejo, brillo y contraste de ±10 % y gamma de 0,9 a 1,1. Sin espejo vertical "
  "ni deformaciones elásticas.")
B("Evaluación. ", "Con una muestra del entrenamiento de cada región (rodilla 1 500: Zenodo 750 y Kaggle 750; cadera 441; "
  "mandíbula 1 500) se compararon tres condiciones: sin aumento, suave y moderada. Cada imagen recibe siempre la misma "
  "variación (semilla fija). Las sondas de señal y de los controles positivos se entrenaron con imágenes originales y se "
  "evaluaron con las aumentadas; la huella de origen se midió con las imágenes aumentadas.")
B("Regla de selección. ", "Fijada antes de correr: una política cumple si no baja ninguna señal ni control más de 0,02 "
  "respecto de sin aumento (salvo que su IC95 aún alcance ese valor) y no sube la huella más de 0,02 (con la misma "
  "salvedad). Se avanza de la suave a la moderada y se elige la última que cumple sin saltar ninguna; si la suave no cumple, "
  "la región queda sin aumento.")

H("Resultados", 3)
Pn("Exactitud balanceada de las sondas en cada condición (DenseNet121-XRay / ResNet34-OAI):")
tabla(["Región — sonda", "Sin aumento", "Suave", "Moderada"], [
    ["Rodilla — osteoporosis (señal)", "0,753 / 0,768", "0,726 / 0,750", "0,639 / 0,745"],
    ["Rodilla — grado KL (control)", "0,315 / 0,582", "0,221 / 0,592", "0,226 / 0,560"],
    ["Rodilla — huella de origen", "1,000 / 1,000", "0,999 / 0,997", "0,997 / 0,997"],
    ["Cadera — fractura FracAtlas (señal)", "0,665 / 0,716", "0,763 / 0,737", "0,727 / 0,736"],
    ["Cadera — fractura PelviXNet (señal)", "0,471 / 0,451", "0,471 / 0,520", "0,422 / 0,422"],
    ["Cadera — material metálico (control)", "0,848 / 0,762", "0,826 / 0,836", "0,785 / 0,794"],
    ["Cadera — otra región (control)", "0,840 / 0,919", "0,839 / 0,915", "0,780 / 0,916"],
    ["Cadera — huella de origen", "0,982 / 0,992", "0,986 / 0,979", "0,974 / 0,985"],
    ["Mandíbula — caries (señal)", "0,483 / 0,503", "0,495 / 0,464", "0,491 / 0,507"],
    ["Mandíbula — diente impactado (control)", "0,570 / 0,640", "0,577 / 0,650", "0,543 / 0,598"],
    ["Mandíbula — huella de origen", "0,950 / 0,942", "0,911 / 0,936", "0,871 / 0,897"],
], [3600, 1900, 1900, 1900])
B("Rodilla. ", "Sin aumento. Con la política suave el grado KL de Kaggle baja con DenseNet121-XRay de 0,315 a 0,221; con "
  "ResNet34-OAI no baja (0,582 a 0,592) y la osteoporosis apenas cambia (0,768 a 0,750). La caída es igual con la suave que "
  "con la moderada, lo que apunta al espejo izquierda-derecha, la única transformación que no es pequeña en la política "
  "suave: el modelo de tórax no reconoce igual una rodilla espejada, mientras que el de rodilla se entrenó con ambos lados.")
B("Cadera. ", "Política suave: señales y controles se mantienen dentro de su IC95 (las subidas son variación de una "
  "muestra chica). La moderada baja la detección de otra región en FracAtlas con DenseNet121-XRay (0,840 a 0,780).")
B("Mandíbula. ", "Política moderada: las dos cumplen. El diente impactado con ResNet34-OAI baja de 0,640 a 0,598, pero su "
  "IC95 todavía alcanza el valor sin aumento. Además, el aumento reduce algo la huella de origen (0,950 a 0,871 con "
  "DenseNet121-XRay).")
tabla(["Región", "Política elegida", "Motivo"], [
    ["Rodilla", "Sin aumento", "La suave baja el grado KL con DenseNet121-XRay (0,315 → 0,221)"],
    ["Cadera", "Suave", "La moderada baja la detección de otra región en FracAtlas"],
    ["Mandíbula", "Moderada", "Ambas cumplen; la moderada además reduce la huella de origen"],
], [1500, 2000, 5800])
figura("a8_1.png", "Rodilla: imagen original y variaciones con las políticas suave y moderada. Fuente: aumentoDatos.", 6.4)
figura("a8_2.png", "Cadera: imagen original y variaciones con las políticas suave y moderada. Fuente: aumentoDatos.", 6.4)
figura("a8_3.png", "Mandíbula: imagen original y variaciones con las políticas suave y moderada. Fuente: aumentoDatos.", 6.4)
figura("a8_4.png", "Exactitud de las sondas (IC95) sin aumento y con cada política: las de señal y controles, entrenadas "
       "con imágenes originales y evaluadas con aumentadas; la de huella, con imágenes aumentadas. Fuente: aumentoDatos.", 6.5)

H("Observaciones", 3)
B("Salidas. ", "politica_aumento.json (la política de cada región con sus parámetros) y aumento.py quedan junto al corpus "
  "v1; la Fase 3 los importa tal cual.")
B("Alcance de la prueba. ", "La evaluación usa modelos congelados: mide si su representación ya es invariante a cada "
  "transformación, no si un modelo entrenado con aumento aprende igual de bien. Es una prueba conservadora, sobre todo con el "
  "espejo, que un modelo ajustado aprende a reconocer.")
B("Rodilla en la Fase 3. ", "Como rodilla entrena con 986 imágenes de Zenodo, sin aumento hay más riesgo de sobreajuste. "
  "Queda para la Actividad 12 (protocolo de entrenamiento) comparar sobre la validación entrenar con y sin aumento, por "
  "ejemplo con la política suave sin espejo; ahí la evaluación es con modelos ajustados.")
d.save(F)
print("Actividad 8 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
