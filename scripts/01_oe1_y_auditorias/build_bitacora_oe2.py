# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

OUT = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE2.docx"

doc = Document()
for s in doc.sections:
    s.page_width = Cm(21.59)
    s.page_height = Cm(27.94)
    s.left_margin = s.right_margin = Cm(2.2)
    s.top_margin = s.bottom_margin = Cm(2.5)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)


def add_hyperlink(paragraph, url, text):
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1F5FAD")
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rpr.append(color)
    rpr.append(u)
    run.append(rpr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    run.append(t)
    hl.append(run)
    paragraph._p.append(hl)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def bullet(lead, rest=None):
    p = doc.add_paragraph(style="List Bullet")
    if rest is None:
        p.add_run(lead)
    else:
        p.add_run(lead + " ").bold = True
        p.add_run(rest)
    return p


WIDTHS = [Cm(3.2), Cm(2.3), Cm(6.2), Cm(3.0), Cm(2.4)]


def dataset_table(rows):
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Dataset", "Repositorio", "Contenido y etiquetas", "Acceso / licencia", "Enlace"]
    for i, h in enumerate(headers):
        c = table.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        shade(c, "D9D9D9")
    for name, repo, content, access, url in rows:
        cells = table.add_row().cells
        for i, val in enumerate([name, repo, content, access]):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(val)
            run.font.size = Pt(9.5)
        cells[4].text = ""
        add_hyperlink(cells[4].paragraphs[0], url, "Abrir repositorio")
    for row in table.rows:
        for i, w in enumerate(WIDTHS):
            row.cells[i].width = w
    doc.add_paragraph()


# ------------------------------------------------------------------
# Encabezado
# ------------------------------------------------------------------
t = doc.add_heading("BITÁCORA DE INVESTIGACIÓN", level=0)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Objetivo Específico 2 — Composición de modelos de aprendizaje profundo con armonización de datos")
r.italic = True
r.font.size = Pt(12)

doc.add_heading("Objetivo específico", level=1)
doc.add_paragraph(
    "Componer un conjunto de modelos de aprendizaje profundo para el análisis automatizado de imágenes "
    "radiográficas con proceso de armonización de datos para la estandarización de características visuales."
)

# ------------------------------------------------------------------
# Fase 1 - Actividad 1
# ------------------------------------------------------------------
doc.add_heading("Fase 1 — Comprensión de los datos", level=1)
doc.add_heading("Actividad 1 — Identificación y selección de datasets públicos por zona anatómica", level=2)

bullet(
    "Alcance.",
    "El estudio se limita a tres zonas anatómicas: rodilla, cadera y mandíbula. Para cada zona se buscaron tres "
    "datasets públicos, con el fin de disponer de fuentes heterogéneas (distintos equipos, instituciones y "
    "protocolos de adquisición) sobre las cuales aplicar más adelante el proceso de armonización. Ampliar a más "
    "zonas anatómicas se descartó para no aumentar la complejidad del proyecto."
)
bullet(
    "Criterios de inclusión.",
    "(1) Solo imágenes radiográficas convencionales 2D (se excluyen tomografía, resonancia, densitometría DXA y "
    "otras modalidades); (2) población adulta; (3) acceso público o con registro gratuito; (4) imágenes de la zona "
    "anatómica identificables sin ambigüedad; (5) preferencia por datasets con etiqueta de osteoporosis, "
    "osteopenia o densidad mineral ósea, y en su ausencia, datasets con otra etiqueta clínica documentada."
)
bullet(
    "Estrategia de búsqueda.",
    "Se consultaron Zenodo, Mendeley Data, Kaggle, figshare y sitios institucionales, además de las secciones de "
    "disponibilidad de datos de artículos científicos recientes. Términos empleados (en inglés): \"knee / hip / "
    "dental panoramic X-ray osteoporosis dataset\", \"hip radiograph bone mineral density\", \"proximal femur "
    "radiograph DXA\", \"mandibular cortical index dataset\", \"panoramic radiographs mandible segmentation\"."
)

doc.add_heading("Resultados — Rodilla", level=3)
doc.add_paragraph("Los tres datasets de rodilla ya habían sido identificados por el investigador:")
dataset_table([
    ("Multi-Class Knee Osteoporosis X-ray Dataset", "Zenodo (registro 20053147)",
     "Radiografías de rodilla en tres clases: normal, osteopenia y osteoporosis.",
     "Descarga libre", "https://zenodo.org/records/20053147"),
    ("Knee X-ray Osteoporosis Database", "Mendeley Data (fxjm8fb6mw)",
     "Radiografías de rodilla en clases normal, osteopenia y osteoporosis. La ficha del repositorio menciona "
     "T-score por ultrasonido cuantitativo y factores clínicos (por verificar en los archivos).",
     "Descarga libre", "https://data.mendeley.com/datasets/fxjm8fb6mw/2"),
    ("Knee Osteoarthritis Dataset with Severity Grading", "Kaggle",
     "Radiografías de rodilla etiquetadas por grado Kellgren-Lawrence 0-4 (artrosis, no densidad ósea).",
     "Requiere cuenta Kaggle",
     "https://www.kaggle.com/datasets/shashwatwork/knee-osteoarthritis-dataset-with-severity"),
])

doc.add_heading("Resultados — Cadera", level=3)
dataset_table([
    ("FracAtlas", "figshare",
     "4 083 radiografías musculoesqueléticas de adultos, de las cuales 338 son de cadera. Etiquetas de fractura "
     "para clasificación, localización y segmentación.",
     "Descarga libre, sin registro", "https://figshare.com/articles/dataset/The_dataset/22363012"),
    ("X-ray images of the hip joints", "Mendeley Data (zm6bxzhmfz)",
     "Radiografías de articulación de cadera tomadas en atención clínica de rutina, orientadas a segmentación. "
     "La ficha no declara el número de imágenes y su descripción menciona miembros inferiores (por verificar).",
     "Descarga libre, CC BY 4.0", "https://data.mendeley.com/datasets/zm6bxzhmfz/1"),
    ("Pelvic X-ray images for PelviXNet model", "figshare (17185814)",
     "150 radiografías anteroposteriores (AP) de pelvis de adultos atendidos por trauma, en las que se observan "
     "ambas caderas. Corresponden al estudio de lectores del modelo PelviXNet (Nature Communications, 2021). "
     "Contiene únicamente radiografías de pelvis y cadera.",
     "Descarga libre",
     "https://figshare.com/articles/dataset/Pelvic_X-ray_images_for_PelviXNet_model/17185814"),
])

doc.add_heading("Resultados — Mandíbula", level=3)
dataset_table([
    ("Panoramic Dental X-rays With Segmented Mandibles", "Mendeley Data (hxt48yk462)",
     "116 radiografías panorámicas de pacientes desde sanos hasta edéntulos totales, con segmentación manual de "
     "la mandíbula realizada por dos odontólogos.",
     "Descarga libre, CC BY-NC 3.0", "https://data.mendeley.com/datasets/hxt48yk462/2"),
    ("Panoramic Dental Xray Dataset", "Mendeley Data (73n3kz2k4k)",
     "221 radiografías panorámicas en tres partes, tomadas con dos equipos distintos (Orthoralix 9200 y Dentio III). "
     "Anotaciones de segmentación y clasificación de dientes; una parte sin anotar.",
     "Descarga libre, CC BY 4.0", "https://data.mendeley.com/datasets/73n3kz2k4k/3"),
    ("DENTEX – Dental Enumeration and Diagnosis on Panoramic X-rays", "Zenodo (registro 7812323)",
     "Radiografías panorámicas de tres instituciones con equipos y protocolos distintos: 2 332 etiquetadas "
     "(cuadrantes, numeración dental y diagnóstico de caries, lesiones periapicales y dientes impactados) y 1 571 "
     "sin etiquetar. Pacientes de 12 años en adelante.",
     "Descarga libre, CC BY 4.0", "https://zenodo.org/records/7812323"),
])

doc.add_heading("Candidatos descartados", level=3)
bullet("Código del estudio de cadera en población siria (Zenodo 21519894):",
       "contiene solo el notebook del estudio; las imágenes no se publican.")
bullet("A dataset of DDH x-ray images (Mendeley jf3pv98m9g):",
       "radiografías de cadera de lactantes para displasia del desarrollo; población fuera del alcance.")
bullet("Dataset de tamizaje de osteoporosis por atenuación electromagnética (Zenodo 14259374):",
       "no son imágenes radiográficas.")
bullet("Datasets de cadera con DXA pareada de estudios publicados (p. ej. Scientific Reports, 2021):",
       "no son públicos; el acceso es solo por solicitud a los autores.")
bullet("Children's dental panoramic radiographs dataset (figshare):",
       "población pediátrica.")
bullet("Bone Fracture Multi-Region X-ray Data (Kaggle):",
       "sus 10 580 radiografías están organizadas por partición y por clase de fractura, no por región anatómica. "
       "Extraer las de cadera exigiría un paso adicional de clasificación automática por región con verificación "
       "manual, lo que añade complejidad al proceso.")
bullet("LERA – Lower Extremity Radiographs (Stanford AIMI):",
       "al intentar acceder, el dataset no cargó. Además contiene varias zonas anatómicas (pie, rodilla, tobillo y "
       "cadera), por lo que presenta el mismo problema de extracción que Bone Fracture Multi-Region. Se reemplazó "
       "por Pelvic X-ray images for PelviXNet model.")
bullet("Clinical benchmark dataset — pelvic tilt (Scientific Data, 2024; figshare):",
       "sus 115 radiografías de pelvis son de proyección lateral. En esa vista el fémur proximal queda superpuesto y "
       "se aprecia peor que en la proyección anteroposterior (AP), que es la de los demás datasets de cadera. Por la "
       "posición del paciente y la vista de la radiografía se prefiere la AP.")
bullet("hipJSW (Zenodo 21773519):",
       "contiene solo el software de medición del espacio articular de la cadera; no incluye imágenes.")
bullet("MTDDH – Multitasking DDH (Scientific Data, 2025):",
       "radiografías de pelvis para displasia del desarrollo de la cadera, condición que se diagnostica en población "
       "pediátrica.")
bullet("UNIFESP X-Ray Body Part Classification (Kaggle):",
       "contiene muy pocas radiografías de cadera y pelvis; se deja como respaldo.")
bullet("Tufts Dental Database (sitio institucional de Tufts University):",
       "sus términos permiten el uso para investigación no comercial, pero imponen restricciones incompatibles "
       "con el proyecto: (1) el investigador no puede dar acceso a la base a colegas ni asociados, lo que impide que "
       "el asesor revise o reproduzca el trabajo; (2) no se permite reproducir la base ni guardarla en otros medios "
       "de almacenamiento, en conflicto con el flujo de trabajo en Google Colab y Google Drive; (3) se prohíbe su "
       "redistribución, por lo que el corpus armonizado derivado no podría compartirse para verificar resultados; "
       "(4) el acceso depende de la aprobación de un formulario y el investigador asume responsabilidad legal "
       "personal por el uso. Además, no aporta etiquetas de osteoporosis que los demás datasets no tengan. Se "
       "reemplazó por DENTEX, de acceso libre con licencia CC BY 4.0.")

doc.add_heading("Observación", level=3)
doc.add_paragraph(
    "Solo los datasets de rodilla traen etiqueta de osteoporosis. En cadera y mandíbula no se encontró ningún "
    "dataset público con etiqueta de osteoporosis, osteopenia o densidad mineral ósea: los seleccionados tienen "
    "etiquetas de fractura, de segmentación o de hallazgos dentales. Los datasets de cadera y mandíbula con DXA "
    "pareada que reporta la literatura solo están disponibles por solicitud a sus autores. Esta limitación debe "
    "considerarse en las actividades siguientes."
)

doc.add_heading("Enlaces de acceso para revisión manual", level=3)
links = [
    ("Rodilla — Zenodo 20053147", "https://zenodo.org/records/20053147"),
    ("Rodilla — Mendeley fxjm8fb6mw", "https://data.mendeley.com/datasets/fxjm8fb6mw/2"),
    ("Rodilla — Kaggle KL", "https://www.kaggle.com/datasets/shashwatwork/knee-osteoarthritis-dataset-with-severity"),
    ("Cadera — FracAtlas (figshare)", "https://figshare.com/articles/dataset/The_dataset/22363012"),
    ("Cadera — Mendeley zm6bxzhmfz", "https://data.mendeley.com/datasets/zm6bxzhmfz/1"),
    ("Cadera — Pelvic X-ray images for PelviXNet (figshare)", "https://figshare.com/articles/dataset/Pelvic_X-ray_images_for_PelviXNet_model/17185814"),
    ("Mandíbula — Mendeley hxt48yk462", "https://data.mendeley.com/datasets/hxt48yk462/2"),
    ("Mandíbula — Mendeley 73n3kz2k4k", "https://data.mendeley.com/datasets/73n3kz2k4k/3"),
    ("Mandíbula — DENTEX (Zenodo 7812323)", "https://zenodo.org/records/7812323"),
]
for label, url in links:
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(label + ": ")
    add_hyperlink(p, url, url)

for z in doc.settings.element.findall(qn("w:zoom")):
    z.set(qn("w:percent"), "100")

doc.save(OUT)
print("Saved", OUT)
