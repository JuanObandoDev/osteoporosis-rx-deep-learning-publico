# -*- coding: utf-8 -*-
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_work\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

def plain_bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>'
    )

start_anchor = "Actualizar las dos filas 'Parcial'"
end_anchor = "Incorporar a la matriz los hall"

s_idx = xml.find(start_anchor)
e_idx = xml.find(end_anchor)
assert s_idx != -1 and e_idx != -1

p_start = xml.rfind('<w:p ', 0, s_idx)
p_end = xml.find('</w:p>', e_idx) + len('</w:p>')

old_block = xml[p_start:p_end]
assert "Parcial" in old_block and "regiones anat" in old_block

replacement = plain_bullet(
    "Si en el futuro el OE2 u otro objetivo específico produce evidencia empírica relevante para el OE1, evaluar de "
    "forma explícita y fechada si corresponde ampliar esta matriz con ella, dejando registrado el motivo del cruce."
)

new_xml = xml[:p_start] + replacement + xml[p_end:]
with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_xml)

print("Replaced", len(old_block), "->", len(replacement))

import xml.dom.minidom as md
md.parseString(new_xml.encode("utf-8"))
print("parsed OK")
