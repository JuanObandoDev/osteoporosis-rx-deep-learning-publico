# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import copy

DOC_PATH = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE1_Rodilla.docx"
SCRATCH = r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\a1029603-ca56-4ef9-b240-fa932f80b470\scratchpad"

doc = Document(DOC_PATH)

MUTED_RGB = RGBColor(0x52, 0x51, 0x4e)

def find_paragraph_ending_with(doc, needle):
    for p in doc.paragraphs:
        if p.text.strip().endswith(needle):
            return p
    return None

def insert_figure_after(anchor_paragraph, image_path, caption, width_in=6.0):
    # Insert a picture paragraph and a caption paragraph, right after anchor_paragraph.
    pic_p = doc.add_paragraph()
    pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = pic_p.add_run()
    run.add_picture(image_path, width=Inches(width_in))
    anchor_paragraph._p.addnext(pic_p._p)

    cap_p = doc.add_paragraph()
    cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap_run = cap_p.add_run(caption)
    cap_run.italic = True
    cap_run.font.size = Pt(9.5)
    cap_run.font.color.rgb = MUTED_RGB
    pic_p._p.addnext(cap_p._p)

    return cap_p

# ------------------------------------------------------------------
# Chart 1 - Precision
# ------------------------------------------------------------------
anchor1 = find_paragraph_ending_with(
    doc, "explotar la radiografía convencional mediante Deep Learning como alternativa complementaria."
)
assert anchor1 is not None, "anchor1 not found"
insert_figure_after(
    anchor1,
    SCRATCH + r"\chart1_precision.png",
    "Figura 1. Sensibilidad y especificidad por método diagnóstico. Fuente: elaboración propia a partir de [C3][C4]."
)

# ------------------------------------------------------------------
# Chart 2 - Oportunidad
# ------------------------------------------------------------------
anchor2 = find_paragraph_ending_with(
    doc, "y la baja prioridad clínica asignada al tamizaje (45%) [C9]."
)
assert anchor2 is not None, "anchor2 not found"
insert_figure_after(
    anchor2,
    SCRATCH + r"\chart2_oportunidad.png",
    "Figura 2. Barreras organizacionales reportadas por los médicos para el tamizaje de osteoporosis. Fuente: elaboración propia a partir de [C9]."
)

# ------------------------------------------------------------------
# Chart 3 - Consistencia
# ------------------------------------------------------------------
anchor3 = find_paragraph_ending_with(
    doc, "con las menores densidades en departamentos periféricos como Chocó, Córdoba, Sucre, Cauca y Vaupés [C12]."
)
assert anchor3 is not None, "anchor3 not found"
insert_figure_after(
    anchor3,
    SCRATCH + r"\chart3_consistencia.png",
    "Figura 3. Coeficiente kappa inter- e intra-observador en la detección de osteopenia por radiografía, con las bandas de interpretación de Landis y Koch. Fuente: elaboración propia a partir de [C1][C2]."
)

doc.save(DOC_PATH)
print("Saved with 3 figures inserted.")
