# -*- coding: utf-8 -*-
import re
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_current\word\document.xml"

with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

def bullet(lead, rest):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">' + escape(lead) + ' </w:t></w:r>'
        '<w:r><w:t xml:space="preserve">' + escape(rest) + '</w:t></w:r></w:p>'
    )

def heading2(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Ttulo2"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>'
    )

desarrollo_bullets = [
    ("Carga laboral y fatiga del personal radiológico.",
     "La escasez de radiólogos frente al volumen de estudios genera sobrecarga: se reportan tasas de error "
     "retrospectivo cercanas al 30% y de error en tiempo real de 3-5%, con hasta un 84% de los errores clasificados "
     "como errores de percepción (el hallazgo simplemente no se detecta). La fatiga acumulada durante el turno reduce "
     "la exactitud de detección en las lecturas tardías frente a las tempranas [C10][C11]. Este factor afecta tanto "
     "la consistencia (un mismo profesional rinde distinto según el momento del turno) como la precisión diagnóstica."),
    ("Disponibilidad de DXA en el contexto colombiano.",
     "La guía de práctica clínica multidisciplinaria para osteoporosis en Colombia recomienda tamizaje con DXA en "
     "mujeres ≥65 años y hombres ≥70 años, y contempla el uso de FRAX como alternativa cuando no se dispone de DXA. "
     "Que una guía nacional deba prever explícitamente una alternativa ante la falta de DXA es evidencia directa, y "
     "específica al contexto colombiano, de la brecha de disponibilidad ya señalada en el planteamiento del problema "
     "de la propuesta [C7]."),
    ("Barreras organizacionales reportadas por los médicos.",
     "Una encuesta nacional sobre tamización de osteoporosis identificó como barreras más frecuentes la no "
     "adherencia del paciente (63%), la preocupación del médico por el costo del estudio (56%), las restricciones "
     "de tiempo en la consulta (51%) y la baja prioridad clínica asignada al tamizaje (45%). Estas barreras afectan "
     "directamente la oportunidad diagnóstica, al retrasar la solicitud del estudio incluso cuando el acceso técnico "
     "a DXA existe [C9]."),
    ("Alternativas de tamizaje en entornos de bajos recursos.",
     "En ausencia de DXA, índices calculados sobre radiografía convencional como el Cortical Thickness Index (CTI) "
     "y el Calcar-Canal Ratio (CCR) han mostrado sensibilidad y especificidad aceptables como método auxiliar de "
     "tamizaje. Esta evidencia refuerza la pertinencia de explotar la radiografía convencional mediante Deep Learning "
     "como alternativa complementaria en regiones con acceso restringido a DXA, como Nariño y Pasto [C8]."),
    ("Factores ya consolidados desde la actividad 1.",
     "Para no duplicar desarrollo, se listan aquí solo a modo de inventario: variabilidad inter/intraobservador en "
     "la interpretación visual [C1][C2]; naturaleza asintomática de las fracturas vertebrales, que retrasa la "
     "consulta [C5][C6]; y diferencias de desempeño según el método clínico empleado (radiografía simple vs. DXA vs. "
     "QCT) [C3][C4]."),
]

limitacion_bullet = (
    "Limitación reconocida.",
    "No se encontraron en la literatura académica revisada datos cuantitativos específicos para Nariño o Pasto "
    "(equipos DXA instalados, tiempos de espera locales para densitometría). Ante ese vacío, la guía de práctica "
    "clínica colombiana [C7] se usa como la evidencia disponible de mayor cercanía al contexto nacional; una "
    "búsqueda de cifras regionales queda pendiente para una eventual actividad de campo, fuera del alcance "
    "documental de esta actividad."
)

fuentes = [
    "[C7] Guía de práctica clínica multidisciplinaria para la osteoporosis en Colombia: recomendaciones basadas en la evidencia y adaptadas al contexto nacional — Revista Colombiana de Reumatología (Elsevier). https://www.elsevier.es/es-revista-revista-colombiana-reumatologia-374-articulo-guia-practica-clinica-multidisciplinaria-osteoporosis-S0121812325009338",
    "[C8] Radiographic Indices for Osteoporosis Screening Using CTI and CCR in Resource-Limited Settings: A Literature Review — MDPI (Diagnostics). https://www.mdpi.com/2075-4418/16/18/2914",
    "[C9] Physician-Reported Barriers to Osteoporosis Screening: A Nationwide Survey — ScienceDirect. https://www.sciencedirect.com/science/article/abs/pii/S1530891X23004032",
    "[C10] Actionable strategies to minimize diagnostic errors in radiology — PMC. https://pmc.ncbi.nlm.nih.gov/articles/PMC12592099/",
    "[C11] Work overload and diagnostic errors in radiology — ResearchGate. https://www.researchgate.net/publication/373063688_Work_overload_and_diagnostic_errors_in_radiology",
]

new_xml_parts = []
for lead, rest in desarrollo_bullets:
    new_xml_parts.append(bullet(lead, rest))
new_xml_parts.append(bullet(*limitacion_bullet))
new_xml_parts.append(heading2("Fuentes consultadas en esta actividad"))
for f in fuentes:
    new_xml_parts.append(bullet_plain := (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(f) + '</w:t></w:r></w:p>'
    ))

new_xml = "".join(new_xml_parts)

# Locate old block: from the paragraph starting "Hallazgos iniciales." bullet
# to just before the "Actividad 3" heading paragraph.
old_start_anchor = '<w:p w14:paraId="3F1031B3"'
old_end_anchor = '<w:p w14:paraId="6DBF361A"'

start = xml.find(old_start_anchor)
end = xml.find(old_end_anchor)
assert start != -1 and end != -1, (start, end)

old_block = xml[start:end]
assert "Pendiente." in old_block and "Hallazgos iniciales" in old_block

new_full_xml = xml[:start] + new_xml + xml[end:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_full_xml)

print("Replaced", len(old_block), "chars with", len(new_xml), "chars")
