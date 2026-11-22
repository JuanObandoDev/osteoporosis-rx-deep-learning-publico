# -*- coding: utf-8 -*-
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_live\word\document.xml"

with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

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
    ["Consistencia", "Etiquetas contradictorias para la misma radiografía",
     "233, 22 y 658 grupos por hash en los tres datasets de rodilla auditados (evidencia técnica, OE2)", "Sustentado"],
    ["Consistencia", "Etiquetado sin trazabilidad al estándar densitométrico",
     "Ninguno de los tres datasets de rodilla incluye T-score ni el criterio de etiquetado (evidencia técnica, OE2)", "Sustentado"],
    ["Consistencia", "Variabilidad inter/intraobservador en la lectura clínica",
     "Kappa inter-observador 0.347-0.691; kappa intra-observador promedio 0.54 [C1][C2]", "Sustentado"],
    ["Consistencia", "Variabilidad de adquisición mayor que la señal clínica en imágenes",
     "NMI con brillo 0.277 frente a 0.008 con la clase, en el dataset Zenodo (evidencia técnica, OE2)", "Sustentado"],
    ["Consistencia", "Carga laboral y fatiga del personal radiológico",
     "Error retrospectivo ~30%, error en tiempo real 3-5%, 84% de errores de percepción, menor exactitud al final del "
     "turno [C10][C11]; 0.40 radiólogos por 10 000 hab. en Colombia (2022), mínima en Chocó, Córdoba, Sucre, Cauca y "
     "Vaupés [C12]", "Sustentado"],
    ["Precisión", "Desempeño diagnóstico distinto según el método clínico empleado",
     "Sensibilidad/especificidad 92.8%/81.2% en QCT vs. DXA [C3]; 0.81/0.87 en Deep Learning sobre radiografía simple [C4]", "Sustentado"],
    ["Precisión", "Señal diagnóstica débil en la apariencia radiográfica general (rodilla)",
     "Sonda lineal de 0.36 a 0.44 de exactitud balanceada, frente a 0.33 del azar (evidencia técnica, OE2)", "Parcial"],
    ["Precisión", "Alternativas de tamizaje radiográfico en entornos de bajos recursos (CTI, CCR)",
     "Sensibilidad y especificidad aceptables como método auxiliar cuando no hay acceso a DXA [C8]", "Sustentado"],
    ["Oportunidad", "Baja disponibilidad de DXA, el estándar de oro",
     "Guía clínica colombiana prevé FRAX como alternativa ante la falta de DXA [C7]; densidad nacional de "
     "especialistas en radiología de 0.40 por 10 000 hab., mínima en departamentos periféricos (Nariño no nombrado "
     "explícitamente en el listado más crítico) [C12]", "Parcial"],
    ["Oportunidad", "Barreras organizacionales que retrasan la solicitud del estudio",
     "No adherencia del paciente (63%), preocupación por el costo (56%), restricciones de tiempo en consulta (51%), "
     "baja prioridad clínica (45%) [C9]", "Sustentado"],
    ["Oportunidad", "Subdiagnóstico por retraso o ausencia de síntomas tempranos",
     "Solo 26.9% de pacientes con fractura por fragilidad recibe diagnóstico dentro de 6 meses [C5]; fracturas "
     "vertebrales frecuentemente inadvertidas [C6]; prevalencia registrada nacional equivalente a una quinta parte "
     "de lo proyectado por la IOF, con Nariño fuera de los departamentos de mayor prevalencia ajustada [C13]", "Sustentado"],
    ["Oportunidad", "Radiografías sin densitometría vinculada, lo que impide el tamizaje oportunista",
     "9 786 imágenes de 4 130 pacientes sin datos de densidad ósea, dataset Kaggle de rodilla (evidencia técnica, OE2)", "Parcial"],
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
        "Estado: Avanzada. Matriz consolidada para la región de rodilla con evidencia técnica (OE2) y documental "
        "(actividad 2). Queda pendiente ampliarla con las demás regiones anatómicas y, para dos filas marcadas como "
        "Parcial, con la resolución de las incidencias I1/I2 del corpus armonizado de rodilla."
    )
    + heading2("Desarrollo / qué se hizo")
    + bullet(
        "Origen de esta matriz.",
        "La fase de auditoría y armonización de datasets de radiografía de rodilla (05-16/09/2026), que corresponde "
        "formalmente al OE2, produjo evidencia empírica reutilizable para el OE1. Esa evidencia se combinó con la "
        "revisión documental de las actividades 1 y 2 para construir la matriz. El detalle técnico completo de la "
        "fase de datos (auditorías individuales, clustering, armonización, incidencias abiertas) se trasladó a "
        "Bitacora_OE2_Rodilla_auditoria_datasets.docx y no se repite en este documento."
    )
    + bullet(
        "Matriz actual.",
        "Se muestra a continuación. Con el cierre de la actividad 2, las tres dimensiones (consistencia, precisión, "
        "oportunidad) quedan sustentadas con al menos una fuente documental o empírica; solo dos filas de precisión/"
        "oportunidad permanecen en 'Parcial' porque dependen de evidencia técnica de rodilla aún no cerrada en el OE2, "
        "no de un vacío documental."
    )
    + table_xml
    + '<w:p/>'
    + bullet(
        "Pendiente.",
        "Incorporar hallazgos de las demás regiones anatómicas cuando estén disponibles; actualizar las dos filas "
        "'Parcial' cuando se resuelvan las incidencias I1/I2 registradas en Bitacora_OE2_Rodilla_auditoria_datasets.docx; "
        "levantar cifras hiperlocales de Nariño/Pasto si en algún momento se vuelven necesarias para la discusión."
    )
)

start_marker = xml.find("Actividad 3")
end_marker = xml.find("Actividad 4")
p_start = xml.rfind("<w:p", 0, start_marker)
p_end = xml.find("<w:p", end_marker)

old_block = xml[p_start:p_end]
assert "Actividad 3" in old_block and "Pendiente." in old_block

new_xml = xml[:p_start] + new_segment + xml[p_end:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_xml)

print("Replaced", len(old_block), "chars with", len(new_segment), "chars")
