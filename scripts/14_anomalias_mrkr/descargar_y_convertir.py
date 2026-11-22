"""Descarga los DICOM de la seleccion de MRKR (aws cli, perfil emory-mrkr), los convierte a PNG de 8 bits (ventana
min-max, MONOCHROME1 invertido, lado mayor 1024) y arma hojas de revision de 5x4 con el indice de cada placa.
Uso: python descargar_y_convertir.py <seleccion.csv> <carpeta_mrkr> <python_awscli>"""
import os, subprocess, sys
import numpy as np, pandas as pd, pydicom
from PIL import Image, ImageDraw

SEL, BASE, AWS_PY = sys.argv[1:4]
sel = pd.read_csv(SEL)
DCM, PNG, HOJAS = (os.path.join(BASE, c) for c in ("dicom", "png", "hojas"))
for c in (DCM, PNG, HOJAS):
    os.makedirs(c, exist_ok=True)

for i, r in sel.iterrows():
    dest = os.path.join(DCM, r.SOPInstanceUID_anon + ".dcm")
    if not os.path.exists(dest):
        subprocess.run([AWS_PY, "-m", "awscli", "s3", "cp", "s3://emory-mrkr-dataset/images/" + r.dicom_path, dest,
                        "--profile", "emory-mrkr", "--only-show-errors"], check=True)
    png = os.path.join(PNG, r.SOPInstanceUID_anon + ".png")
    if not os.path.exists(png):
        ds = pydicom.dcmread(dest)
        a = ds.pixel_array.astype(np.float32)
        a = (a - a.min()) / max(a.max() - a.min(), 1) * 255
        if ds.get("PhotometricInterpretation") == "MONOCHROME1":
            a = 255 - a
        im = Image.fromarray(a.astype(np.uint8))
        im.thumbnail((1024, 1024))
        im.save(png)
    if i % 50 == 0:
        print(i, flush=True)

# hojas de revision por grupo
for g, x in sel.reset_index().groupby("grupo"):
    for h in range(0, len(x), 20):
        hoja = Image.new("L", (5 * 260, 4 * 280), 255)
        dib = ImageDraw.Draw(hoja)
        for k, (_, r) in enumerate(x.iloc[h:h + 20].iterrows()):
            im = Image.open(os.path.join(PNG, r.SOPInstanceUID_anon + ".png"))
            im.thumbnail((250, 250))
            cx, cy = (k % 5) * 260 + 5, (k // 5) * 280 + 25
            hoja.paste(im, (cx, cy))
            dib.text((cx, cy - 18), "#%d %s %s" % (r["index"], r.laterality, r.arthroplasty), fill=0)
        hoja.save(os.path.join(HOJAS, "%s_%02d.png" % (g, h // 20)))
print("ok")
