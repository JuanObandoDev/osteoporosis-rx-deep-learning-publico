import sys, docx
sys.stdout.reconfigure(encoding="utf-8")
d = docx.Document("Bitacora_OE2.docx")
for i in (43, 44, 46, 48, 49, 50, 60, 61, 62):
    print(i, "|", d.paragraphs[i].text, "\n")
