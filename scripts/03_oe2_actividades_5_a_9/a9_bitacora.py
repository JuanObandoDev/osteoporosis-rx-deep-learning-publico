"""Agrega la Actividad 9 a Bitacora_OE2.docx."""
import sys, os, shutil, docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
IMG = sys.argv[1]
shutil.copy(F, sys.argv[2])
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 9") for p in d.paragraphs), "La Actividad 9 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 24, N_FIG


def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)


def Pn(text):
    d.add_paragraph(text, style="Normal")


def fill(cell, text, w, head=False, bold=False):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
    if head:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9D9D9")
        tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text)
    r.font.size = Pt(9.5)
    if head or bold:
        r.bold = True


def tabla(cols, rows, W, negrita_ultima=False):
    t = d.add_table(rows=1 + len(rows), cols=len(cols))
    t.style = d.tables[0].style
    t.alignment = 1
    for j, c in enumerate(cols):
        fill(t.rows[0].cells[j], c, W[j], True)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            fill(t.rows[i + 1].cells[j], v, W[j], bold=negrita_ultima and i == len(rows) - 1)
    for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(W[j]))
    trPr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)


num = [N_FIG]


def figura(archivo, pie, ancho=6.2):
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


H("Actividad 9 — Documentación y versionado del corpus", 2)
B("Propósito. ", "Que el corpus v1 se pueda entender, verificar y reproducir: qué contiene, de dónde viene cada imagen y "
  "con qué licencia, qué decisiones se tomaron y con qué limitaciones, cómo comprobar que los archivos son los de la versión "
  "v1, y que cualquier cambio futuro genere una versión nueva en lugar de modificar la anterior.")
B("Procedimiento. ", "Se preparó el notebook documentacionCorpus, que no necesita GPU. Lee la carpeta tesis_corpus/v1 de "
  "Google Drive, calcula las sumas de verificación, arma la ficha de versión y la ficha del corpus con las cifras del propio "
  "corpus y prueba la función de carga. La ficha, la versión, el registro de cambios y la función de carga también quedan en "
  "la carpeta corpus_v1 del repositorio, versionados con git; las imágenes y los zips no.")
B("Licencias. ", "Se consultaron en las API de Zenodo, figshare, Mendeley Data y Kaggle. Ocho datasets tienen licencia "
  "CC BY 4.0; Mendeley hxt48yk462 tiene CC BY-NC 3.0, que solo permite uso no comercial. El dataset de Kaggle declara como "
  "origen el de Chen (2018, Mendeley Data 56rmx5bjcr), construido con datos del estudio OAI.")

H("Resultados", 3)
Pn("Archivos de la versión v1 (carpeta tesis_corpus/v1):")
tabla(["Archivo", "Contenido"], [
    ["corpus_v1.csv", "Una fila por imagen: dataset, región, ruta original y armonizada, tarea, etiqueta, grupo de partición, "
                      "partición y peso de muestreo"],
    ["corpus_rodilla.zip, corpus_cadera.zip, corpus_mandibula.zip", "13 424 imágenes PNG de 8 bits, lado mayor 1 024 píxeles "
                                                                    "(728 MB)"],
    ["parametros_armonizacion.json", "Cadena de cada región y estadísticas del z-score de mandíbula (solo entrenamiento)"],
    ["politica_aumento.json y aumento.py", "Política de aumento de cada región y la función que la aplica"],
    ["cargar_corpus.py", "Carga el corpus para la Fase 3 verificando las sumas SHA-256 y que ningún grupo de partición esté en "
                         "dos particiones"],
    ["checksums_v1.csv", "SHA-256 de los 16 archivos de datos y de cada una de las 13 424 imágenes"],
    ["version_v1.json", "Versión, fecha, semilla, notebooks y commits que la generaron, parámetros clave, conteos y SHA-256 de "
                        "las entradas y de checksums_v1.csv"],
    ["LEEME_corpus_v1.md", "Ficha del corpus (esquema Datasheets for Datasets): motivación, composición, origen y licencias, "
                           "preparación, usos previstos y no previstos, limitaciones y mantenimiento"],
    ["CHANGELOG.md", "Registro de versiones"],
], [3400, 5900])
B("Verificación. ", "Las sumas de los 16 archivos y de las 13 424 imágenes coinciden; al alterar un byte de una copia de "
  "politica_aumento.json, la verificación lo detecta. La función de carga devuelve las particiones de osteoporosis "
  "(entrenamiento 986, validación 212, prueba 212 y prueba externa 152).")
B("Regla de versionado. ", "La carpeta v1 no se modifica. Cualquier cambio en los datos, las particiones, la armonización o "
  "el aumento crea tesis_corpus/v2 con su propia ficha, sus sumas y una entrada en el registro de cambios.")
Pn("Origen y licencia de los datasets:")
tabla(["Región — dataset", "DOI", "Licencia"], [
    ["Rodilla — Zenodo 20053147", "10.5281/zenodo.20053147", "CC BY 4.0"],
    ["Rodilla — Mendeley fxjm8fb6mw", "10.17632/fxjm8fb6mw.2", "CC BY 4.0"],
    ["Rodilla — Kaggle KL", "origen: 10.17632/56rmx5bjcr.1 (OAI)", "CC BY 4.0"],
    ["Cadera — FracAtlas", "10.6084/m9.figshare.22363012", "CC BY 4.0"],
    ["Cadera — Mendeley zm6bxzhmfz", "10.17632/zm6bxzhmfz.1", "CC BY 4.0"],
    ["Cadera — PelviXNet", "10.34747/f06m-m978", "CC BY 4.0"],
    ["Mandíbula — Mendeley hxt48yk462", "10.17632/hxt48yk462.2", "CC BY-NC 3.0"],
    ["Mandíbula — Mendeley 73n3kz2k4k", "10.17632/73n3kz2k4k.3", "CC BY 4.0"],
    ["Mandíbula — DENTEX", "10.5281/zenodo.7812323", "CC BY 4.0"],
], [3600, 3700, 2000])

H("Observaciones", 3)
B("Uso no comercial. ", "Por la licencia de Mendeley hxt48yk462, el corpus se usa solo con fines de investigación no "
  "comercial, y quien lo use debe citar los datasets de origen.")
B("Limitaciones documentadas. ", "La ficha reúne las limitaciones encontradas en las actividades anteriores: la etiqueta de "
  "osteoporosis viene en la práctica de una sola fuente; la huella de origen es de 0,95 o más; en cadera viene de la parte "
  "del cuerpo que abarca la placa; en Zenodo la clase va con el tipo de placa; rodilla queda sin aumento hasta la Actividad "
  "12; las pruebas de FracAtlas y PelviXNet son chicas; la caries está muy desbalanceada en DENTEX, y ningún dataset trae "
  "datos clínicos.")
B("Fase 2 completa. ", "Con esta actividad queda listo el corpus que usará la Fase 3: deduplicado, armonizado por región, "
  "particionado sin fuga, con pesos y política de aumento, documentado y verificable.")
d.save(F)
print("Actividad 9 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
