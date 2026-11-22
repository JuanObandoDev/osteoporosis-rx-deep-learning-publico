import sys, docx
sys.stdout.reconfigure(encoding='utf-8')
d=docx.Document("Bitacora_OE2.docx")
for i,p in enumerate(d.paragraphs):
    print(i, repr(p.style.name), [ (r.text, r.bold) for r in p.runs] if len(p.runs)<4 else p.text)
print("tables",len(d.tables), "inline shapes", len(d.inline_shapes))
for t in d.tables:
    for r in t.rows: print(" | ".join(c.text for c in r.cells))
s=d.sections[0]; print(s.page_width, s.left_margin)
