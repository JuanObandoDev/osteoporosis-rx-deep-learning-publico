"""Inserta las 11 figuras en Bitacora_OE2.docx (con pie 'Figura N.') y aplica las correcciones de A3 y A4."""
import sys, os, shutil, copy
import docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
IMG = sys.argv[1]
shutil.copy(F, sys.argv[2])

# franja + justo bajo el umbral en una sola imagen
a, b = Image.open(os.path.join(IMG, "PROT_4.png")).convert("RGB"), Image.open(os.path.join(IMG, "PROT_5.png")).convert("RGB")
w = max(a.width, b.width)
c = Image.new("RGB", (w, a.height + b.height), "white")
c.paste(a, (0, 0)); c.paste(b, (0, a.height))
c.save(os.path.join(IMG, "PROT_45.png"))

d = docx.Document(F)
assert len(d.inline_shapes) == 0, "La bitacora ya tiene imagenes"


def parrafo(inicio, despues_de=None):
    """Parrafo cuyo texto empieza por `inicio` (si `despues_de`, el primero tras ese encabezado)."""
    ps = d.paragraphs
    k0 = 0
    if despues_de:
        k0 = next(i for i, p in enumerate(ps) if p.text.startswith(despues_de))
    hits = [p for p in ps[k0:] if p.text.startswith(inicio)]
    assert hits, inicio
    return hits[0]


# ---------- correcciones de texto ----------
p68 = parrafo("Zenodo 20053147. La etiqueta se lee")
viejo = ("pero la revisión visual muestra que la osteopenia es casi siempre una placa frontal vertical y la normal y la "
         "osteoporosis, placas inclinadas u horizontales, de modo que la señal no se puede atribuir a la densidad ósea. Parte de "
         "esas placas son vistas laterales y parte son vistas frontales giradas por la aumentación, como se comprobó en la "
         "Actividad 5.")
nuevo = ("pero la revisión visual muestra que la osteopenia es casi siempre una placa frontal de las dos rodillas, girada por la "
         "aumentación, y la normal y la osteoporosis son placas de una sola rodilla, en buena parte laterales u oblicuas, de modo "
         "que la señal no se puede atribuir a la densidad ósea.")
n = 0
for r in p68.runs:
    if viejo in r.text:
        r.text = r.text.replace(viejo, nuevo); n += 1
assert n == 1, "correccion A3"
n = 0
for t in d.tables:
    for row in t.rows:
        if row.cells[0].text.strip() == "Mandíbula — DENTEX" and len(row.cells) == 6 and row.cells[4].text == "0,570 (0,50)":
            row.cells[4].paragraphs[0].runs[0].text = "0,560 (0,50)"; n += 1
assert n == 1, "correccion A4"

# ---------- figuras ----------
num = [0]


def figura(ancla_elem, archivo, pie, ancho=6.2):
    num[0] += 1
    pi = d.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.keep_with_next = True
    pi.paragraph_format.space_before = Pt(8)
    pi.add_run().add_picture(os.path.join(IMG, archivo), width=Inches(ancho))
    pc = d.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(10)
    r1 = pc.add_run("Figura %d. " % num[0]); r1.bold = True; r1.font.size = Pt(9)
    r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)
    ancla_elem.addnext(pi._p)
    pi._p.addnext(pc._p)
    return pc._p


def tras(inicio, despues_de=None):
    return parrafo(inicio, despues_de)._p


tabla_sintesis = next(t for t in d.tables if t.rows[0].cells[0].text == "Dataset" and t.rows[0].cells[3].text == "Señal")

# Actividad 2
figura(tras("Zenodo 20053147. 5 400 imágenes"), "F1_1.png",
       "Una radiografía de Mendeley fxjm8fb6mw y siete de sus copias en Zenodo 20053147 (el grupo reúne 42 archivos): giradas, "
       "recortadas y etiquetadas como normal, osteopenia u osteoporosis. Grupo reunido por el protocolo de la Actividad 5. "
       "Fuente: figurasBitacoraOE2.")
figura(tras("Mendeley 73n3kz2k4k. El paquete"), "M2_1.png",
       "Muestra de las partes de Mendeley 73n3kz2k4k: arriba, la parte 1 y su exportación de Roboflow (Secondpart); abajo, las "
       "partes 2 y 3, que repiten las mismas placas. Fuente: auditoriaDatasetMandibula2.", 6.4)
# Actividad 3
figura(tras("Zenodo 20053147. La etiqueta se lee"), "F3_1.png",
       "Zenodo 20053147: radiografías al azar de cada clase (una por radiografía distinta). La osteopenia son placas de las dos "
       "rodillas giradas; la normal y la osteoporosis, placas de una sola rodilla. Fuente: figurasBitacoraOE2.", 5.8)
figura(tras("Mendeley fxjm8fb6mw. La etiqueta no se lee"), "F4_1.png",
       "Mendeley fxjm8fb6mw: ejemplos de los tres tamaños originales más comunes; cada tamaño corresponde a un formato de placa "
       "distinto. Fuente: figurasBitacoraOE2.", 5.6)
figura(tras("Señal y confusión."), "F2_1.png",
       "Exactitud balanceada (IC95) de la mejor sonda de la etiqueta y de la mejor sonda que la adivina sin mirar la lesión, sin "
       "armonizar; la línea punteada marca el azar. Fuente: figurasBitacoraOE2.", 5.8)
# Actividad 4
figura(tabla_sintesis._tbl, "SINT_1.png",
       "Síntesis sin armonizar: ganancia sobre el azar de cada sonda y dataset (0 = azar, 1 = perfecto). Fuente: "
       "sintesisComparativaDatasets.", 5.8)
figura(tras("Huella de origen por región."), "F5_1.png",
       "Embeddings de DenseNet121-XRay sin armonizar, proyectados con t-SNE y coloreados por dataset, con la exactitud de la "
       "sonda de origen de cada región. Fuente: figurasBitacoraOE2.", 6.5)
# Actividad 5
p_giro = tras("Copias con giro arbitrario y zoom.")
fin = figura(p_giro, "F6_1.png",
             "Similitud de cada radiografía de Zenodo o Mendeley con sus mejores candidatos, frente al modelo nulo (radiografías "
             "distintas de Mendeley); la línea marca el umbral de copia. Fuente: figurasBitacoraOE2.", 5.8)
figura(fin, "PROT_45.png",
       "Revisión visual del umbral: arriba, pares entre 0,977 y 0,985, que también son copias; abajo, pares justo por debajo "
       "del umbral, que son radiografías distintas. Fuente: protocoloDeduplicacion.", 6.4)
figura(tras("Zenodo contiene todas las radiografías de Mendeley."), "PROT_1.png",
       "Copias de Mendeley fxjm8fb6mw en Zenodo 20053147 encontradas con giro arbitrario y zoom; r es la correlación tras "
       "alinear. Fuente: protocoloDeduplicacion.", 6.4)
figura(tras("Conflictos de etiqueta. 112"), "PROT_2.png",
       "Copias de una misma radiografía con etiquetas distintas; estos grupos se excluyen completos. Fuente: "
       "protocoloDeduplicacion.", 6.4)

d.save(F)
print("Figuras insertadas:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
