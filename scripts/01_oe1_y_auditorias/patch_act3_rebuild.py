# -*- coding: utf-8 -*-
import re
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_work\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

P_TAG = re.compile(r'<w:p(?![A-Za-z])')

def find_p_start_before(xml, pos):
    last = None
    for m in P_TAG.finditer(xml, 0, pos):
        last = m
    assert last is not None
    return last.start()

def heading1(text):
    return ('<w:p><w:pPr><w:pStyle w:val="Ttulo1"/></w:pPr>'
            '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>')

def heading2(text):
    return ('<w:p><w:pPr><w:pStyle w:val="Ttulo2"/></w:pPr>'
            '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>')

def plain_p(text):
    return ('<w:p><w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>')

def bullet(lead, rest):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">' + escape(lead) + ' </w:t></w:r>'
        '<w:r><w:t xml:space="preserve">' + escape(rest) + '</w:t></w:r></w:p>'
    )

def cell(text, header=False, w="1701"):
    shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9D9D9"/>' if header else ''
    run = '<w:rPr><w:b/></w:rPr>' if header else ''
    return (
        '<w:tc><w:tcPr><w:tcW w:w="' + w + '" w:type="dxa"/>' + shd + '</w:tcPr>'
        '<w:p><w:r>' + run + '<w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p></w:tc>'
    )

WIDTHS = ["1701", "3118", "3685", "1134"]

def row(cells_text, header=False):
    tcs = "".join(cell(t, header=header, w=w) for t, w in zip(cells_text, WIDTHS))
    return '<w:tr><w:trPr><w:jc w:val="center"/></w:trPr>' + tcs + '</w:tr>'

header_row = row(["Dimensión", "Factor", "Evidencia", "Estado"], header=True)

data_rows = [
    ["Consistencia", "Variabilidad inter/intraobservador en la lectura clínica",
     "Kappa inter-observador 0.347-0.691; kappa intra-observador promedio 0.54 [C1][C2]", "Sustentado"],
    ["Consistencia", "Carga laboral y fatiga del personal radiológico",
     "Error retrospectivo ~30%, error en tiempo real 3-5%, 84% de errores de percepción, menor exactitud al final del "
     "turno [C10][C11]; 0.40 radiólogos por 10 000 hab. en Colombia (2022), mínima en Chocó, Córdoba, Sucre, Cauca y "
     "Vaupés [C12]", "Sustentado"],
    ["Precisión", "Desempeño diagnóstico distinto según el método clínico empleado",
     "Sensibilidad/especificidad 92.8%/81.2% en QCT vs. DXA [C3]; 0.81/0.87 en Deep Learning sobre radiografía simple [C4]", "Sustentado"],
    ["Precisión", "Alternativas de tamizaje radiográfico en entornos de bajos recursos (CTI, CCR)",
     "Sensibilidad y especificidad aceptables como método auxiliar cuando no hay acceso a DXA [C8]", "Sustentado"],
    ["Oportunidad", "Baja disponibilidad de DXA, el estándar de oro",
     "Guía clínica colombiana prevé FRAX como alternativa ante la falta de DXA [C7]; densidad nacional de "
     "especialistas en radiología de 0.40 por 10 000 hab., mínima en departamentos periféricos [C12]", "Sustentado"],
    ["Oportunidad", "Barreras organizacionales que retrasan la solicitud del estudio",
     "No adherencia del paciente (63%), preocupación por el costo (56%), restricciones de tiempo en consulta (51%), "
     "baja prioridad clínica (45%) [C9]", "Sustentado"],
    ["Oportunidad", "Subdiagnóstico por retraso o ausencia de síntomas tempranos",
     "Solo 26.9% de pacientes con fractura por fragilidad recibe diagnóstico dentro de 6 meses [C5]; fracturas "
     "vertebrales frecuentemente inadvertidas [C6]; prevalencia registrada nacional equivalente a una quinta parte "
     "de lo proyectado por la IOF, con Nariño fuera de los departamentos de mayor prevalencia ajustada [C13]", "Sustentado"],
]

table_xml = (
    '<w:tbl><w:tblPr><w:tblStyle w:val="Tablaconcuadrcula"/><w:tblW w:w="0" w:type="auto"/>'
    '<w:jc w:val="center"/>'
    '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
    '</w:tblPr><w:tblGrid><w:gridCol w:w="1579"/><w:gridCol w:w="2777"/><w:gridCol w:w="3271"/><w:gridCol w:w="1229"/></w:tblGrid>'
    + header_row
    + "".join(row(r) for r in data_rows)
    + '</w:tbl>'
)

new_segment = (
    heading1("Actividad 3 — Síntesis de factores en una matriz dimensión × factor")
    + plain_p(
        "Estado: Completada, en el alcance de la revisión documental. Esta matriz sintetiza únicamente lo producido "
        "en las actividades 1 y 2 del OE1; no incorpora evidencia empírica de otros objetivos específicos, para que "
        "el avance de este documento se sostenga solo en lo que el propio OE1 ha hecho hasta ahora."
    )
    + heading2("Desarrollo / qué se hizo")
    + bullet(
        "Origen de esta matriz.",
        "Se tomaron las tres dimensiones definidas en la actividad 1 (precisión, oportunidad, consistencia) y los "
        "factores clínicos y organizacionales identificados en la actividad 2, y se cruzaron en una tabla única de "
        "dimensión × factor × evidencia. No se usó evidencia de la fase de auditoría de datasets de rodilla (esa "
        "evidencia pertenece al OE2 y queda registrada aparte, en Bitacora_OE2_Rodilla_auditoria_datasets.docx, para "
        "no mezclar el avance de un objetivo con el de otro)."
    )
    + bullet(
        "Matriz actual.",
        "Cada fila corresponde a un factor con evidencia documental propia (fuentes [C1] a [C13], ya citadas en las "
        "actividades 1 y 2). Las tres dimensiones quedan cubiertas con al menos dos factores sustentados cada una."
    )
    + table_xml
    + '<w:p/>'
    + bullet(
        "Pendiente.",
        "Esta matriz es exclusivamente documental. Cuando el OE2 (u otro objetivo específico) produzca evidencia "
        "empírica relevante para el OE1, se evaluará si corresponde añadirla aquí como una ampliación explícita y "
        "fechada, y no se dará por hecho de antemano."
    )
)

pos_a3_text = xml.find("Actividad 3")
pos_a4_text = xml.find("Actividad 4")
assert pos_a3_text != -1 and pos_a4_text != -1

start = find_p_start_before(xml, pos_a3_text + 1)
end = find_p_start_before(xml, pos_a4_text + 1)

old_block = xml[start:end]
assert "Actividad 3" in old_block and "Actividad 4" not in old_block

new_xml = xml[:start] + new_segment + xml[end:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_xml)

print("Replaced", len(old_block), "chars with", len(new_segment), "chars")

import xml.dom.minidom as md
md.parseString(new_xml.encode("utf-8"))
print("parsed OK")
