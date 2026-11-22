# -*- coding: utf-8 -*-
import re

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_live\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

pattern = re.compile(r'<w:p w14:paraId="[0-9A-F]+" w14:textId="[0-9A-F]+" w:rsidR="[0-9A-F]+" w:rsidRDefault="00000000">(?=<w:p><w:pPr>)')
matches = list(pattern.finditer(xml))
print("Found", len(matches), "dangling open tags")
for m in matches:
    print(" ->", m.group(0))

new_xml = pattern.sub("", xml)

with open(DOC, "w", encoding="utf-8") as f:
    f.write(new_xml)

print("New length:", len(new_xml))
