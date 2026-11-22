# -*- coding: utf-8 -*-
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_live\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

def plain_bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>'
    )

start_anchor = 'Ampliar la revisi\u00f3n documental de la actividad 2'
end_anchor = 'Registrar en Bitacora_OE2_Rodilla_auditoria_datasets.docx el avance t\u00e9cnico correspondiente al OE2, sin mezclarlo con este documento.'

s_idx = xml.find(start_anchor)
e_idx = xml.find(end_anchor)
assert s_idx != -1 and e_idx != -1

p_start = xml.rfind("<w:p", 0, s_idx)
p_end = xml.find("</w:p>", e_idx) + len("</w:p>")

old_block = xml[p_start:p_end]

nuevos = [
    "Asignar numeración bibliográfica definitiva a las fuentes [C1]-[C13] dentro de la propuesta (formato IEEE).",
    "Iniciar la redacción del apartado formal de caracterización (actividad 4), integrando las actividades 1, 2 y 3.",
    "Programar la validación con el asesor Héctor Andrés Mora Paz (actividad 5) una vez exista una versión redactada.",
    "Actualizar las dos filas 'Parcial' de la matriz de la actividad 3 cuando se resuelvan las incidencias I1/I2 del corpus armonizado de rodilla (ver Bitacora_OE2_Rodilla_auditoria_datasets.docx).",
    "Incorporar a la matriz los hallazgos de las demás regiones anatómicas cuando estén disponibles.",
    "Registrar en Bitacora_OE2_Rodilla_auditoria_datasets.docx el avance técnico correspondiente al OE2, sin mezclarlo con este documento.",
]

new_block = "".join(plain_bullet(t) for t in nuevos)

xml = xml[:p_start] + new_block + xml[p_end:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(xml)

print("Replaced proximos pasos:", len(old_block), "->", len(new_block))
