# -*- coding: utf-8 -*-
import zipfile
import shutil
import os

DOC_PATH = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE1_Rodilla.docx"
SCRATCH = r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\a1029603-ca56-4ef9-b240-fa932f80b470\scratchpad"

TMP = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_img_swap"
if os.path.exists(TMP):
    shutil.rmtree(TMP)
os.makedirs(TMP)

with zipfile.ZipFile(DOC_PATH, "r") as zf:
    zf.extractall(TMP)

mapping = {
    "word/media/image1.png": SCRATCH + r"\chart1_precision.png",
    "word/media/image2.png": SCRATCH + r"\chart2_oportunidad.png",
    "word/media/image3.png": SCRATCH + r"\chart3_consistencia.png",
}

for rel, src in mapping.items():
    dest = os.path.join(TMP, rel.replace("/", os.sep))
    assert os.path.exists(dest), dest
    shutil.copyfile(src, dest)
    print("Replaced", rel)

# Re-zip
if os.path.exists(DOC_PATH):
    os.remove(DOC_PATH)

with zipfile.ZipFile(DOC_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(TMP):
        for name in files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, TMP).replace("\\", "/")
            zf.write(full, rel)

print("Saved", DOC_PATH)
