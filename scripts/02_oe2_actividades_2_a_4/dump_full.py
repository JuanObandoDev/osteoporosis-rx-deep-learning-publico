import sys, docx
sys.stdout.reconfigure(encoding="utf-8")
d = docx.Document("Bitacora_OE2.docx")
for i, p in enumerate(d.paragraphs):
    if i >= 41:
        print(i, "|", p.style.name, "|", p.text)
t = d.tables[3]
for r in t.rows:
    print(" || ".join(c.text for c in r.cells))
print("tablas:", len(d.tables), "parrafos:", len(d.paragraphs))
