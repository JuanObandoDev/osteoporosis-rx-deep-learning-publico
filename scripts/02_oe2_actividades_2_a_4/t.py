import sys, docx
sys.stdout.reconfigure(encoding='utf-8')
d=docx.Document("Bitacora_OE2.docx")
t=d.tables[0]
print(t.style.name if t.style else None)
print(t._tbl.xml[:2500])
print(t.rows[1].cells[0]._tc.xml[:1500])
b=d.element.body
print([c.tag.split('}')[1] for c in b][-6:])
