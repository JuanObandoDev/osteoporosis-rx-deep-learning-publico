import zipfile
import os

SRC_DIR = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_w2"
OUT = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE1_Rodilla.docx"

EXCLUDE = {"word/document.xml.bak"}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SRC_DIR):
        for name in files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, SRC_DIR).replace("\\", "/")
            if rel in EXCLUDE:
                continue
            zf.write(full, rel)

print("Wrote", OUT)
