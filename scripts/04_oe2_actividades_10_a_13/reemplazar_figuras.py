"""Reemplaza en Bitacora_OE2.docx las figuras con muchos paneles por sus versiones legibles (tesis_figuras_legibles)."""
import sys, os, re, shutil, struct, docx
from docx.oxml.ns import qn
sys.stdout.reconfigure(encoding="utf-8")
F = r"C:\Users\Ryzen 7\Downloads\INVEST\Bitacora_OE2.docx"
SP = sys.argv[1]
DIR = r"G:\Mi unidad\tesis_figuras_legibles"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_figuras_legibles.docx"))
EMU = 914400
ANCHO_MAX, ALTO_MAX = 6.5, 8.6     # pulgadas utiles de la pagina
d = docx.Document(F)
P = d.paragraphs
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
hechas = []
for f in sorted(os.listdir(DIR)):
    n = int(re.findall(r"\d+", f)[0])
    i = next(k for k, p in enumerate(P) if p.text.startswith("Figura %d." % n))
    pic = P[i - 1]._p
    blip = pic.find(".//" + A + "blip")
    assert blip is not None, n
    parte = d.part.related_parts[blip.get(R + "embed")]
    b = open(os.path.join(DIR, f), "rb").read()
    w, h = struct.unpack(">II", b[16:24])
    parte._blob = b
    asp = w / h
    ancho = ANCHO_MAX
    alto = ancho / asp
    if alto > ALTO_MAX:
        alto, ancho = ALTO_MAX, ALTO_MAX * asp
    cx, cy = str(int(ancho * EMU)), str(int(alto * EMU))
    for e in pic.iter(WP + "extent"):
        e.set("cx", cx)
        e.set("cy", cy)
    for e in pic.iter(A + "ext"):
        if e.get("cx") is not None:
            e.set("cx", cx)
            e.set("cy", cy)
    # pie: indicar la version ampliada
    for r in P[i].runs:
        m = re.search(r"Fuente: ([^.]+)\.", r.text)
        if m and "figurasLegibles" not in r.text:
            r.text = r.text.replace(m.group(0), "Fuente: %s (versión ampliada en figurasLegibles)." % m.group(1))
    hechas.append((n, round(ancho, 2), round(alto, 2)))
d.save(F)
print("Reemplazadas:", hechas)
