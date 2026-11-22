"""Bitacora OE2: reemplaza la Figura 47 por el t-SNE comparable de Swin-T (mismo mapa antes y despues del ajuste),
agrega la Figura 48 con las seis arquitecturas y renumera las figuras siguientes (48-51 -> 49-52) y sus menciones.
Las leyendas de figura son texto (sin campos SEQ). Uso: python tsne_bitacora.py <Bitacora_OE2.docx> <png_swin> <png_6>"""
import copy, re, sys
import docx
from docx.shared import Emu
from docx.oxml.ns import qn
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
RUTA, PNG1, PNG6 = sys.argv[1:4]
d = docx.Document(RUTA)
P = d.paragraphs
cap = [p for p in P if p.text.startswith("Figura 47.")]
assert len(cap) == 1
cap = cap[0]
i = [k for k, p in enumerate(P) if p._p is cap._p][0]
img, interp = P[i - 1], P[i + 1]
assert interp.text.startswith("Interpretación.") and not img.text.strip()
assert all("fldChar" not in p._p.xml for p in (img, cap, interp))
assert not re.search(r"Figuras? 5[2-9]", d.element.body.xml), "ya hay figuras 52+: revisar antes de renumerar"

# ---------- renumerar 48-51 -> 49-52 (antes de insertar la nueva Figura 48) ----------
cambios = 0
for p in d.paragraphs:
    for r in p.runs:
        nuevo = re.sub(r"(Figuras? )(4[89]|5[01])\b", lambda m: m.group(1) + str(int(m.group(2)) + 1), r.text)
        if nuevo != r.text:
            assert "fldChar" not in r._r.xml and "instrText" not in r._r.xml
            cambios += len(re.findall(r"(Figuras? )(4[89]|5[01])\b", r.text))
            r.text = nuevo
print("menciones renumeradas:", cambios)


# ---------- Figura 47: nueva imagen, pie e interpretacion ----------
def cambiar_imagen(par, png):
    blip = par._p.find(".//" + qn("a:blip"))
    parte = d.part.related_parts[blip.get(qn("r:embed"))]
    parte._blob = open(png, "rb").read()
    w, h = Image.open(png).size
    ext = par._p.find(".//" + qn("wp:extent"))
    cx = int(ext.get("cx"))
    cy = int(cx * h / w)
    ext.set("cy", str(cy))
    for e in par._p.iter(qn("a:ext")):
        if e.get("cx"):
            e.set("cx", str(cx)); e.set("cy", str(cy))
    return cx


def textos(par, partes):
    for r, t in zip(par.runs, partes):
        r.text = t
    for r in par.runs[len(partes):]:
        r._r.getparent().remove(r._r)


cx = cambiar_imagen(img, PNG1)
textos(cap, ["Figura 47. ", "t-SNE comparable de la penúltima capa en validación (414 radiografías), Swin-T: el mapa del "
             "modelo ajustado parte del mapa de la red preentrenada y se alinea con él; arriba, color por clase; abajo, por "
             "fuente; forma: región. Fuente: diagnosticoEntrenamiento."])
textos(interp, ["Interpretación. ",
    "Cada punto es una radiografía de validación, representada por la penúltima capa de Swin-T. Para que los dos paneles se "
    "puedan comparar, el t-SNE del modelo ajustado arranca desde las posiciones del t-SNE de la red preentrenada, con la "
    "misma perplejidad y semilla, y luego lo alineamos con una rotación; antes calculábamos cada t-SNE por separado y cada "
    "uno acomodaba los puntos desde cero, por eso su forma no coincidía. Con el mismo mapa, la forma general se conserva: "
    "las tres regiones quedan en los mismos lugares y el 52 % de los diez vecinos más cercanos de cada radiografía sigue "
    "siendo el mismo. Lo que cambia es lo que aprende el ajuste. En rodilla, la red preentrenada mezcla normales y "
    "osteoporosis en una franja; después del ajuste se separan en dos lados de un mismo grupo y la sonda de hallazgo pasa "
    "de 0,75 a 0,82, mientras la osteopenia sigue en un grupo aparte, el del formato de placa propio de esa clase en Zenodo. "
    "En cadera la sonda de hallazgo pasa de 0,78 a 0,93, pero el panel por fuente muestra que la división coincide con el "
    "origen: las fracturas quedan del lado de PelviXNet y los normales del lado de FracAtlas, y la fuente se sigue "
    "reconociendo casi sin error (0,98 antes y 0,97 después). En mandíbula, los nueve normales de validación quedan "
    "dispersos dentro del grupo de lesión antes y después del ajuste: el modelo no los separa."])

# ---------- Figura 48: las seis arquitecturas ----------
def copia_tras(modelo, ancla):
    el = copy.deepcopy(modelo._p)
    ancla._p.addnext(el)
    return docx.text.paragraph.Paragraph(el, ancla._parent)


p_img = copia_tras(img, interp)
for r in p_img._p.findall(qn("w:r")):
    p_img._p.remove(r)
p_img.add_run().add_picture(PNG6, width=Emu(cx))
p_cap = copia_tras(cap, p_img)
textos(p_cap, ["Figura 48. ", "t-SNE comparable por arquitectura en validación: cada par (antes y después del ajuste) "
               "comparte el mapa; color: clase; forma: región; sobre el panel de después, la proporción de vecinos "
               "conservados. Fuente: diagnosticoEntrenamiento."])
p_int = copia_tras(interp, p_cap)
textos(p_int, ["Interpretación. ",
    "En las seis arquitecturas el mapa conserva las tres regiones separadas antes y después del ajuste, y en ninguna se "
    "separan los normales de mandíbula. La proporción de vecinos conservados mide cuánto reorganiza cada red sus "
    "representaciones: Swin-T (52 %) y DenseNet121 (49 %) cambian menos, ResNet50 y EfficientNet-B3 (38 %) quedan en un punto "
    "medio, y VGG19-BN (24 %) y ResNet34-OAI (17 %) cambian más. ResNet34-OAI, preentrenada en radiografías de rodilla del "
    "OAI, parte de un mapa en el que las regiones aún se mezclan y es la que más gana con el ajuste en la sonda de hallazgo "
    "(de 0,71 a 0,88 en rodilla), coherente con la Figura 46. En todas, dentro de rodilla la osteopenia queda en un grupo "
    "propio después del ajuste, y en cadera las fracturas se concentran en un extremo del grupo de la región sin formar un "
    "grupo aparte."])

d.save(RUTA)
print("ok")
