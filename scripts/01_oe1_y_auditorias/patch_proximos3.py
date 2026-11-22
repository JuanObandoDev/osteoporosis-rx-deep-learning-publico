# -*- coding: utf-8 -*-
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_w2\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

def plain_bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>'
    )

start_anchor = "Iniciar la redacci\u00f3n del apartado formal"
end_anchor = "Programar la validaci\u00f3n con el asesor H\u00e9ctor Andr\u00e9s Mora Paz (actividad 5)"

s_idx = xml.find(start_anchor)
e_idx = xml.find(end_anchor)
assert s_idx != -1 and e_idx != -1

p_start = xml.rfind('<w:p ', 0, s_idx)
p_end = xml.find('</w:p>', e_idx) + len('</w:p>')

old_block = xml[p_start:p_end]
assert "actividad 4" in old_block and "actividad 5" in old_block

replacement = plain_bullet(
    "Programar la validación con el asesor Héctor Andrés Mora Paz sobre el apartado redactado en la actividad 4 "
    "(paso de aprobación, no una actividad de caracterización)."
)

new_xml = xml[:p_start] + replacement + xml[p_end:]
with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_xml)

print("Replaced", len(old_block), "->", len(replacement))

import xml.dom.minidom as md
md.parseString(new_xml.encode("utf-8"))
print("parsed OK")
