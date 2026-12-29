"""OE4, Actividad 2: muestra de 30 radiografias con las zonas dibujadas para la revision del investigador (enmienda 1)."""
import csv, os, random
from PIL import Image, ImageDraw, ImageFont
import a2_marcado as m

FUENTES = [("R", "zenodo", 8), ("R", "mendeley", 7), ("C", "fracatlas", 8), ("C", "pelvixnet", 7)]
SAL = "documentos/oe4/revision_zonas"
os.makedirs(SAL, exist_ok=True)
por = {}
for r in csv.DictReader(open(os.path.join(m.BASE, "clave_ciega.csv"), encoding="utf8")):
    por.setdefault((r["codigo"][0], r["dataset"].lower()), []).append(r["codigo"])   # solo region y fuente
rng = random.Random(2026)
sel = []
for g, f, n in FUENTES:
    k = [x for x in por if x[0] == g and f in x[1]]
    assert len(k) == 1, (f, list(por))
    sel += rng.sample(sorted(por[k[0]]), n)
marcas = m.leer_marcas()
with open(os.path.join(SAL, "lista_revision.csv"), "w", newline="", encoding="utf8") as f:
    w = csv.writer(f); w.writerow(["numero", "codigo", "calificacion", "comentario"])
    w.writerows([i, c, "", ""] for i, c in enumerate(sel, 1))
L = 620
for hoja, ini in enumerate(range(0, 30, 6), 1):
    out = Image.new("RGB", (3 * L + 40, 2 * (L + 50) + 20), "white")
    d = ImageDraw.Draw(out)
    for j, c in enumerate(sel[ini:ini + 6]):
        im = m.vista(c, L); im = m.dibujar(im, m.zonas(marcas[c], im.size, c[0]))
        x, y = 10 + (j % 3) * (L + 10), 10 + (j // 3) * (L + 50)
        d.text((x, y), f"{ini + j + 1}   ({'rodilla' if c[0] == 'R' else 'cadera'}, {c})", fill="black",
               font=ImageFont.truetype("arialbd.ttf", 28))
        out.paste(im, (x, y + 40))
    out.save(os.path.join(SAL, f"revision_{hoja}.png"))
