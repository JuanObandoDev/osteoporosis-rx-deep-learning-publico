# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT_PATH = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE1_Rodilla.docx"

doc = Document()

# Base font
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(11)

def set_cell_shading(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)

def add_table(headers, rows, widths_cm=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for p in hdr_cells[i].paragraphs:
            for r in p.runs:
                r.bold = True
        set_cell_shading(hdr_cells[i], "D9D9D9")
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    if widths_cm:
        for row in table.rows:
            for i, w in enumerate(widths_cm):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return table

# ---------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------
title = doc.add_heading("BITÁCORA DE INVESTIGACIÓN", level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Objetivo Específico 1 — Caracterización de las limitaciones actuales en la interpretación clínica de radiografías óseas")
r.italic = True
r.font.size = Pt(12)

add_table(
    ["Campo", "Registro"],
    [
        ["Proyecto", "Comparación de modelos de Deep Learning y métodos clínicos para la detección temprana de osteoporosis en radiografías mediante armonización de datos e Inteligencia Artificial explicable (XAI)"],
        ["Investigador(es)", "Juan Jose Obando Patiño"],
        ["Asesor", "Héctor Andrés Mora Paz"],
        ["Última actualización", "22 de septiembre de 2026"],
        ["Alcance de este documento", "Registro exclusivo del avance del Objetivo Específico 1 (OE1). El trabajo técnico de auditoría y armonización de datasets de rodilla, que corresponde al OE2, se trasladó a Bitacora_OE2_Rodilla_auditoria_datasets.docx"],
    ],
    widths_cm=[4, 12],
)

doc.add_heading("Objetivo específico completo", level=1)
p = doc.add_paragraph()
r = p.add_run("Caracterizar las limitaciones actuales en la interpretación clínica de radiografías óseas para el diagnóstico de osteoporosis, identificando factores que afectan la precisión, la oportunidad y la consistencia diagnóstica.")
r.italic = True

doc.add_paragraph(
    "Nota de alcance: este objetivo es transversal a las regiones anatómicas del estudio y no depende de un dataset "
    "en particular. Su desarrollo combina revisión documental (literatura clínica) con evidencia empírica aportada "
    "por las fases técnicas de los demás objetivos específicos (p. ej., la auditoría de datasets del OE2), la cual se "
    "referencia aquí como insumo, no como actividad propia del OE1."
)

doc.add_heading("Estado general del objetivo", level=1)
add_table(
    ["Actividad", "Estado"],
    [
        ["1. Delimitar las dimensiones de análisis (precisión, oportunidad, consistencia)", "Completada"],
        ["2. Revisión documental de limitaciones clínicas y factores humanos/organizacionales", "En curso"],
        ["3. Síntesis de factores en una matriz dimensión × factor", "Parcial"],
        ["4. Redacción formal del apartado de caracterización", "Pendiente"],
        ["5. Validación con el asesor", "Pendiente"],
    ],
    widths_cm=[12, 4],
)

# ---------------------------------------------------------------
# Actividad 1
# ---------------------------------------------------------------
doc.add_heading("Actividad 1 — Delimitar las dimensiones de análisis (precisión, oportunidad, consistencia diagnóstica)", level=1)
doc.add_paragraph("Estado: Completada (22/09/2026).")

doc.add_heading("Desarrollo / qué se hizo", level=2)

bullets_a1 = [
    ("Precisión diagnóstica.",
     "Se definió operativamente como la capacidad de un método o de un profesional para clasificar correctamente "
     "los casos positivos y negativos de osteoporosis, medida mediante sensibilidad, especificidad, valor predictivo "
     "positivo/negativo y razones de verosimilitud (y, en modelos de IA, adicionalmente accuracy, F1-score y AUC-ROC). "
     "Evidencia de respaldo: la QCT frente a DXA reporta sensibilidad/especificidad de 92.8%/81.2% [C3]; una revisión "
     "sistemática de modelos de Deep Learning sobre radiografía simple reporta sensibilidad y especificidad agrupadas "
     "de 0.81 y 0.87 [C4], lo que confirma que la precisión varía de forma importante según el método."),
    ("Oportunidad diagnóstica.",
     "Se definió operativamente como el tiempo transcurrido entre la aparición del riesgo clínico (o de un evento como "
     "una fractura por fragilidad) y la obtención de un diagnóstico confirmado de osteoporosis, incluyendo los casos de "
     "subdiagnóstico por ausencia de síntomas tempranos. Evidencia de respaldo: solo el 26.9% de los pacientes con "
     "fractura por fragilidad recibe diagnóstico de osteoporosis u osteopenia dentro de los primeros 6 meses tras la "
     "fractura [C5]; las fracturas vertebrales, las más frecuentes, suelen pasar inadvertidas por su naturaleza "
     "asintomática [C6]."),
    ("Consistencia diagnóstica.",
     "Se definió operativamente como el grado de acuerdo inter-observador (entre distintos profesionales) e "
     "intra-observador (el mismo profesional en momentos distintos) al interpretar la misma radiografía, medido "
     "típicamente con el coeficiente kappa. Evidencia de respaldo: estudios de variabilidad inter-observador en la "
     "detección de osteopenia por radiografía reportan kappa entre 0.347 y 0.691 según el par de observadores [C1]; "
     "el kappa intra-observador promedio fue de 0.54, y bajó a 0.38–0.47 en repeticiones [C2]."),
]

for lead, text in bullets_a1:
    p = doc.add_paragraph(style="List Bullet")
    run = p.add_run(lead + " ")
    run.bold = True
    p.add_run(text)

p = doc.add_paragraph(style="List Bullet")
run = p.add_run("Resultado de la actividad. ")
run.bold = True
p.add_run(
    "Las tres dimensiones quedan definidas de forma operativa, con al menos dos fuentes específicas al problema "
    "clínico (no de modelos de IA) por dimensión, y conectadas explícitamente con el planteamiento del problema ya "
    "redactado en la propuesta de investigación."
)

doc.add_heading("Fuentes consultadas en esta actividad", level=2)
fuentes = [
    "[C1] Interobserver variation in the detection of osteopenia by radiography and comparison with DXA of the lumbar spine — Skeletal Radiology (Springer). https://link.springer.com/article/10.1007/BF00197459",
    "[C2] Observer variation in the detection of osteopenia — OSTI ETDEWEB. https://www.osti.gov/etdeweb/biblio/6867680",
    "[C3] Comparison of Quantitative Computed Tomography and Dual X-Ray Absorptiometry: Osteoporosis Detection Rates in Diabetic Patients — PMC. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9007574/",
    "[C4] Diagnostic Accuracy of Deep Learning for the Prediction of Osteoporosis Using Plain X-rays: A Systematic Review and Meta-Analysis — PMC. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10814351/",
    "[C5] Underdiagnosis and under-treatment of osteoporosis following fragility fracture — PubMed. https://pubmed.ncbi.nlm.nih.gov/17879856/",
    "[C6] Underdiagnosis of osteoporotic vertebral fractures in patients with fragility fractures — PMC. https://pmc.ncbi.nlm.nih.gov/articles/PMC5119708/",
]
for f in fuentes:
    doc.add_paragraph(f, style="List Bullet")

doc.add_paragraph(
    "Pendiente de trazabilidad: estas fuentes están citadas con marcadores provisionales [C1]-[C6]; falta asignarles "
    "el número definitivo dentro de la bibliografía numerada de la propuesta (formato IEEE) antes de trasladar este "
    "contenido al capítulo de desarrollo."
)

# ---------------------------------------------------------------
# Actividad 2
# ---------------------------------------------------------------
doc.add_heading("Actividad 2 — Revisión documental de limitaciones clínicas y factores humanos/organizacionales", level=1)
doc.add_paragraph("Estado: En curso (iniciada el 22/09/2026).")

doc.add_heading("Desarrollo / qué se hizo", level=2)

bullets_a2 = [
    ("Hallazgos iniciales.",
     "La búsqueda documental de la actividad 1 ya aportó evidencia directamente utilizable para esta actividad, "
     "por tratarse del mismo cuerpo de literatura clínica: variabilidad inter e intra-observador en la lectura de "
     "radiografías [C1][C2], subdiagnóstico de fracturas por fragilidad y de fracturas vertebrales [C5][C6], y "
     "diferencias de sensibilidad/especificidad entre radiografía convencional, DXA y QCT [C3][C4]."),
    ("Factores identificados hasta ahora.",
     "(a) variabilidad inter/intraobservador en la interpretación visual; (b) baja disponibilidad de DXA como "
     "estándar de oro, ya documentada en el planteamiento del problema de la propuesta; (c) naturaleza asintomática "
     "de las fracturas vertebrales, que retrasa la consulta y el diagnóstico; (d) diferencias de desempeño según el "
     "método clínico empleado (radiografía simple vs. DXA vs. QCT)."),
    ("Pendiente.",
     "Ampliar la búsqueda a factores organizacionales específicos del contexto local: disponibilidad de equipos DXA "
     "en Nariño y Pasto, tiempos de espera para densitometría, carga de trabajo y formación del personal radiológico "
     "en regiones intermedias. Consolidar todos los factores en una lista formal con cita completa y clasificación "
     "por dimensión (insumo directo para la actividad 3)."),
]

for lead, text in bullets_a2:
    p = doc.add_paragraph(style="List Bullet")
    run = p.add_run(lead + " ")
    run.bold = True
    p.add_run(text)

# ---------------------------------------------------------------
# Actividad 3
# ---------------------------------------------------------------
doc.add_heading("Actividad 3 — Síntesis de factores en una matriz dimensión × factor", level=1)
doc.add_paragraph("Estado: Parcial.")

doc.add_heading("Desarrollo / qué se hizo", level=2)

p = doc.add_paragraph(style="List Bullet")
run = p.add_run("Origen de esta matriz. ")
run.bold = True
p.add_run(
    "La fase de auditoría y armonización de datasets de radiografía de rodilla (05-16/09/2026), que corresponde "
    "formalmente al OE2, produjo evidencia empírica reutilizable para el OE1. Esa evidencia se sintetizó aquí como "
    "factores que afectan la precisión y la consistencia diagnóstica; el detalle técnico completo de esa fase "
    "(auditorías individuales, clustering, armonización, incidencias abiertas) se trasladó a "
    "Bitacora_OE2_Rodilla_auditoria_datasets.docx y no se repite en este documento."
)

p = doc.add_paragraph(style="List Bullet")
run = p.add_run("Matriz actual. ")
run.bold = True
p.add_run("Se muestra a continuación. Las filas de 'Interpretación clínica' y parte de 'Oportunidad' dependen del cierre de la actividad 2.")

add_table(
    ["Dimensión", "Factor", "Evidencia", "Estado"],
    [
        ["Consistencia", "Etiquetas contradictorias para la misma radiografía",
         "233, 22 y 658 grupos por hash en los tres datasets de rodilla auditados (evidencia técnica, OE2)", "Sustentado"],
        ["Consistencia", "Etiquetado sin trazabilidad al estándar densitométrico",
         "Ninguno de los tres datasets de rodilla incluye T-score ni el criterio de etiquetado (evidencia técnica, OE2)", "Sustentado"],
        ["Consistencia", "Variabilidad inter/intraobservador en la lectura clínica",
         "Kappa inter-observador 0.347-0.691; kappa intra-observador promedio 0.54 [C1][C2]", "Sustentado"],
        ["Consistencia", "Variabilidad de adquisición mayor que la señal clínica en imágenes",
         "NMI con brillo 0.277 frente a 0.008 con la clase, en el dataset Zenodo (evidencia técnica, OE2)", "Sustentado"],
        ["Precisión", "Desempeño diagnóstico distinto según el método clínico empleado",
         "Sensibilidad/especificidad 92.8%/81.2% en QCT vs. DXA [C3]; 0.81/0.87 en Deep Learning sobre radiografía simple [C4]", "Sustentado"],
        ["Precisión", "Señal diagnóstica débil en la apariencia radiográfica general (rodilla)",
         "Sonda lineal de 0.36 a 0.44 de exactitud balanceada, frente a 0.33 del azar (evidencia técnica, OE2)", "Parcial"],
        ["Oportunidad", "Baja disponibilidad de DXA, el estándar de oro",
         "Documentado en el planteamiento del problema de la propuesta; pendiente de ampliar con fuentes específicas de la región", "Parcial"],
        ["Oportunidad", "Subdiagnóstico por retraso o ausencia de síntomas tempranos",
         "Solo 26.9% de pacientes con fractura por fragilidad recibe diagnóstico dentro de 6 meses [C5]; fracturas vertebrales frecuentemente inadvertidas [C6]", "Sustentado"],
        ["Oportunidad", "Radiografías sin densitometría vinculada, lo que impide el tamizaje oportunista",
         "9 786 imágenes de 4 130 pacientes sin datos de densidad ósea, dataset Kaggle de rodilla (evidencia técnica, OE2)", "Parcial"],
    ],
    widths_cm=[3, 5.5, 6.5, 2],
)

p = doc.add_paragraph(style="List Bullet")
run = p.add_run("Pendiente. ")
run.bold = True
p.add_run(
    "Cerrar la actividad 2 para completar las filas de 'Interpretación clínica' y terminar de sustentar 'Oportunidad'; "
    "incorporar hallazgos de las demás regiones anatómicas cuando estén disponibles."
)

# ---------------------------------------------------------------
# Actividad 4
# ---------------------------------------------------------------
doc.add_heading("Actividad 4 — Redacción formal del apartado de caracterización del OE1", level=1)
doc.add_paragraph("Estado: Pendiente. No iniciada; depende del cierre de las actividades 2 y 3.")
doc.add_heading("Desarrollo / qué se hizo", level=2)
doc.add_paragraph(
    "Sin avance registrado todavía. Cuando se inicie, este apartado debe integrar la narrativa de las actividades "
    "1-3 en el capítulo de desarrollo del documento de tesis, citando las fuentes con su numeración definitiva.",
    style="List Bullet",
)

# ---------------------------------------------------------------
# Actividad 5
# ---------------------------------------------------------------
doc.add_heading("Actividad 5 — Validación con el asesor", level=1)
doc.add_paragraph("Estado: Pendiente. Depende del cierre de la actividad 4.")
doc.add_heading("Desarrollo / qué se hizo", level=2)
doc.add_paragraph(
    "Sin avance registrado todavía. Se programará una revisión con Héctor Andrés Mora Paz una vez exista una "
    "versión redactada del apartado de caracterización.",
    style="List Bullet",
)

# ---------------------------------------------------------------
# Próximos pasos
# ---------------------------------------------------------------
doc.add_heading("Próximos pasos", level=1)
proximos = [
    "Ampliar la revisión documental de la actividad 2 con factores organizacionales locales (Nariño, Pasto).",
    "Asignar numeración bibliográfica definitiva a las fuentes [C1]-[C6] dentro de la propuesta.",
    "Completar las filas pendientes de la matriz de la actividad 3 con los hallazgos de la actividad 2.",
    "Iniciar la redacción del apartado formal (actividad 4) una vez la matriz esté completa.",
    "Registrar en Bitacora_OE2_Rodilla_auditoria_datasets.docx el avance técnico correspondiente al OE2, sin mezclarlo con este documento.",
]
for item in proximos:
    doc.add_paragraph(item, style="List Bullet")

doc.save(OUT_PATH)
print("OK:", OUT_PATH)
