"""Agrega la Actividad 6 a Bitacora_OE2.docx (mismo formato que la Actividad 5, con figuras)."""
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
assert not any(p.text.startswith("Actividad 6") for p in d.paragraphs), "La Actividad 6 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 11, N_FIG


def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)


def Pn(text):
    d.add_paragraph(text, style="Normal")


def fill(cell, text, w, head=False):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
    if head:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9D9D9")
        tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text)
    r.font.size = Pt(9.5)
    if head:
        r.bold = True


def tabla(cols, rows, W):
    t = d.add_table(rows=1 + len(rows), cols=len(cols))
    t.style = d.tables[0].style
    t.alignment = 1
    for j, c in enumerate(cols):
        fill(t.rows[0].cells[j], c, W[j], True)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            fill(t.rows[i + 1].cells[j], v, W[j])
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


COLS = ["Geometría + intensidad", "Huella de origen (DenseNet / OAI)", "Atajo sin imagen",
        "Distancia de intensidad", "¿Admisible?"]
W = [2500, 2200, 1200, 1250, 2200]

H("Actividad 6 — Selección y evaluación de métodos de armonización", 2)
B("Propósito. ", "Elegir, para cada región, la cadena de preprocesado (geometría e intensidad) que más reduzca la huella "
  "de origen entre sus tres datasets sin perder la señal diagnóstica ni los controles positivos.")
B("Procedimiento. ", "Se preparó el notebook evaluacionArmonizacion, que se corre una vez por región con GPU. Usa solo las "
  "imágenes conservadas en la Actividad 5, con una muestra de 1 500 pacientes de Kaggle (3 000 rodillas) y, en DENTEX, las "
  "678 panorámicas con diagnósticos más una muestra del resto hasta 1 200. Cada imagen se reduce una vez (lado mayor de 1 024 "
  "píxeles, sin deformar) y sobre ella se aplica cada combinación. Los embeddings salen de los mismos dos modelos de las "
  "actividades anteriores: DenseNet121-XRay y ResNet34-OAI con su preprocesado nativo a 512 píxeles.")
B("Geometría. ", "G0, redimensionar a un cuadrado deformando (lo usado hasta ahora); G1, rellenar hasta un cuadrado sin "
  "deformar; G2, recortar al contenido (quitar bordes y rellenos de giro) y rellenar; G3, recorte a la región de interés con "
  "reglas simples, sin modelo: en rodilla, separar las placas bilaterales y quedarse con una rodilla, enderezar con el eje "
  "óseo y recortar alrededor de la interlínea articular; en mandíbula, recortar la zona dental central de la panorámica; en "
  "cadera, igual que G2, porque ubicar la articulación en placas que abarcan partes distintas del cuerpo necesitaría un "
  "detector. En rodilla se probó además G4, una región de interés adaptativa que no vuelve a recortar las imágenes que ya son "
  "un recorte de la articulación (ancho del hueso / alto de la imagen ≥ 0,40; en las placas completas de Mendeley llega como "
  "máximo a 0,38). La decisión se toma mirando la imagen, sin el dataset ni la etiqueta.")
B("Intensidad. ", "I0, reescala lineal por imagen; I1, z-score con la media y el desvío de cada fuente; I2, ecualización de "
  "histograma; I3, CLAHE; I4, Nyul-Udupa. Las estadísticas de I1 e I4 se calculan solo sobre el contenido (sin fondo ni "
  "relleno), con 100 imágenes por dataset y sin etiquetas. En I4, la escala estándar es una sola por región: el promedio de "
  "los landmarks de las tres fuentes, con el mismo peso cada una.")
B("Diseño. ", "Primero las geometrías con I0; luego las intensidades sobre la mejor geometría y sobre G0, para comparar con "
  "la Actividad 3.")
B("Criterios. ", "Con las mismas sondas lineales de las actividades anteriores, validación cruzada agrupada por grupo de "
  "partición e IC95: la huella de origen entre los tres datasets (criterio principal; menor es mejor); el atajo sin imagen, "
  "recalculado sobre la imagen ya preprocesada (brillo, contraste, percentiles, fracción de relleno y proporción); la señal de "
  "cada dataset con etiqueta y los controles positivos (grado KL en Kaggle; material metálico y otra región en FracAtlas; "
  "diente impactado en DENTEX); la distancia de Wasserstein media entre las distribuciones de intensidad de las fuentes (en "
  "niveles de gris, 0 a 255), y la revisión visual de mosaicos.")
B("Regla de selección. ", "Fijada antes de correr: se elige la combinación con menor huella media (promedio de los dos "
  "modelos) entre las que no bajan ninguna señal ni control más de 0,02 respecto de G0 + I0, salvo que el IC95 de la nueva aún "
  "alcance el valor de G0 + I0. Si dos combinaciones quedan a menos de 0,005, gana la más simple.")

# ---------- Rodilla ----------
H("Resultados — Rodilla", 3)
B("Imágenes. ", "4 562: Zenodo 1 410, Mendeley 152 y Kaggle 3 000 rodillas de 1 500 pacientes. Sin armonizar, la señal de "
  "Zenodo es 0,80 (0,67 en la Actividad 3): sin las copias de Mendeley ni los conflictos, la clase se adivina mejor, "
  "probablemente todavía por el tipo de placa.")
B("Intensidad. ", "La ecualización y Nyul común igualan casi por completo las intensidades de las fuentes (distancia de 33,6 a "
  "2,0 y 2,8), pero la huella de origen no baja (0,991 y 0,998). CLAHE baja el grado KL de Kaggle.")
B("Región de interés. ", "Es lo único que reduce la huella: con DenseNet pasa de 0,984 a 0,875 (G3) y el atajo sin imagen de "
  "0,779 a 0,643, porque las placas completas de Mendeley quedan recortadas en la articulación, como los recortes de Kaggle. "
  "Pero baja la señal de Zenodo (0,80 a 0,76) y el grado KL de Kaggle con ResNet34-OAI (0,632 a 0,588), porque también "
  "recorta otra vez imágenes que ya eran un recorte. G4 reconoce como recorte el 91 % de Kaggle, el 33 % de Zenodo y ninguna "
  "placa de Mendeley. En su primera versión separaba como bilaterales algunos recortes por la escotadura intercondílea; "
  "corregido eso, mantiene la reducción (0,880) pero el grado KL aún baja de 0,632 a 0,600, fuera del margen.")
B("Elegida. ", "G0 + I0, sin armonizar: ninguna combinación admisible reduce la huella.")
tabla(COLS, [
    ["G0 + I0 (base, elegida)", "0,992 (0,984 / 1,000)", "0,779", "33,6", "Sí"],
    ["G1 + I0", "0,994 (0,991 / 0,997)", "0,877", "33,6", "Sí"],
    ["G2 + I0", "0,992 (0,986 / 0,997)", "0,875", "33,1", "Sí"],
    ["G3 + I0", "0,931 (0,875 / 0,986)", "0,643", "23,0", "No: señal de Zenodo y grado KL"],
    ["G4 + I0", "0,933 (0,880 / 0,986)", "0,665", "23,4", "No: señal de Zenodo y grado KL"],
    ["G0 + I1", "0,992 (0,985 / 0,999)", "0,863", "5,6", "Sí"],
    ["G0 + I2", "0,991 (0,985 / 0,997)", "0,755", "2,0", "Sí"],
    ["G0 + I3", "0,999 (0,999 / 0,999)", "0,811", "31,4", "No: grado KL"],
    ["G0 + I4", "0,998 (0,996 / 0,999)", "0,726", "2,8", "Sí"],
], W)
figura("rodg4b_1.png", "Rodilla: lo que entra al modelo con cada geometría (intensidad I0). G3 y G4 llevan las placas "
       "completas de Mendeley a un recorte de la articulación; G4 deja intactos los recortes de Kaggle. Fuente: "
       "evaluacionArmonizacion.", 6.0)
figura("rodg4b_2.png", "Rodilla: métodos de intensidad sobre G0. Las intensidades de las tres fuentes se igualan, pero la "
       "huella de origen no cambia. Fuente: evaluacionArmonizacion.", 6.0)
figura("rodg4b_3.png", "Rodilla: exactitud de la sonda de origen (IC95) por combinación; menor es menos huella y la línea "
       "punteada es el azar. Fuente: evaluacionArmonizacion.", 5.8)

# ---------- Cadera ----------
H("Resultados — Cadera", 3)
B("Imágenes. ", "622: FracAtlas 332, Mendeley zm6bxzhmfz 140 y PelviXNet 150.")
B("Geometría. ", "Las placas casi no tienen bordes que recortar: G1 y G2 quedan iguales a G0 (huella 0,988 a 0,991). G3 es "
  "igual a G2 en esta región.")
B("Intensidad. ", "La ecualización y Nyul común igualan las intensidades (distancia de 78,9 a 1,5 y 1,8) sin bajar la huella "
  "(0,980 y 0,983), y además bajan un control positivo: la detección de material metálico en FracAtlas con DenseNet pasa de "
  "0,865 a 0,68–0,72, porque al ecualizar el metal deja de ser lo más brillante de la placa.")
B("Elegida. ", "G0 + I0, sin armonizar.")
tabla(COLS, [
    ["G0 + I0 (base, elegida)", "0,989 (0,985 / 0,993)", "0,965", "78,9", "Sí"],
    ["G1 + I0", "0,991 (0,989 / 0,992)", "0,975", "78,9", "Sí"],
    ["G2 + I0 (= G3)", "0,988 (0,987 / 0,989)", "0,974", "78,8", "Sí"],
    ["G0 + I1", "0,987 (0,982 / 0,993)", "0,982", "15,1", "Sí"],
    ["G0 + I2", "0,980 (0,975 / 0,985)", "0,878", "1,5", "No: material metálico"],
    ["G0 + I3", "0,989 (0,985 / 0,993)", "0,970", "58,1", "No: material metálico"],
    ["G0 + I4", "0,983 (0,978 / 0,988)", "0,893", "1,8", "No: material metálico"],
], W)
figura("cad_1.png", "Cadera: lo que entra al modelo con cada geometría. La diferencia entre fuentes está en la parte del "
       "cuerpo que abarca la placa: acercamiento al fémur proximal (Mendeley), pelvis completa (PelviXNet) o ambas (FracAtlas). "
       "Fuente: evaluacionArmonizacion.", 6.0)
figura("cad_3.png", "Cadera: exactitud de la sonda de origen (IC95) por combinación. Fuente: evaluacionArmonizacion.", 5.8)

# ---------- Mandibula ----------
H("Resultados — Mandíbula", 3)
B("Imágenes. ", "1 464: DENTEX 1 200 (678 con diagnósticos), Mendeley 73n3kz2k4k 149 y Mendeley hxt48yk462 115.")
B("Región de interés. ", "Recortar la zona dental central deja fuera las ramas, la columna y los rótulos de los bordes, y "
  "las tres fuentes quedan con un encuadre parecido: la huella baja de 0,991 a 0,951 y el atajo sin imagen de 0,939 a 0,765, "
  "sin bajar la señal ni el control.")
B("Intensidad. ", "Sobre la región de interés, el z-score por fuente baja la huella a 0,946 y el atajo sin imagen a 0,690, "
  "con la distancia de intensidad de 12,9 a 1,7. Sobre G0, el z-score y CLAHE bajan la señal de caries.")
B("Elegida. ", "G3 + I1 (región de interés y z-score por fuente). La ecualización queda a menos de 0,005 (0,945) y, por la "
  "regla de empate, gana la más simple. La señal de caries es débil y desbalanceada (623 con caries frente a 55 sin), así que "
  "el control que más pesa en esta región es el diente impactado, que se mantiene.")
tabla(COLS, [
    ["G0 + I0 (base)", "0,991 (0,992 / 0,989)", "0,939", "12,9", "Sí"],
    ["G1 + I0", "0,993 (0,992 / 0,994)", "0,940", "12,9", "Sí"],
    ["G2 + I0", "0,989 (0,985 / 0,993)", "0,913", "12,8", "Sí"],
    ["G3 + I0", "0,951 (0,951 / 0,951)", "0,765", "8,2", "Sí"],
    ["G3 + I1 (elegida)", "0,946 (0,944 / 0,949)", "0,690", "1,7", "Sí"],
    ["G3 + I2", "0,945 (0,930 / 0,960)", "0,652", "0,1", "Sí"],
    ["G3 + I3", "0,955 (0,958 / 0,952)", "0,769", "7,0", "Sí"],
    ["G3 + I4", "0,955 (0,947 / 0,964)", "0,595", "0,4", "Sí"],
    ["G0 + I1", "0,994 (0,999 / 0,989)", "0,930", "3,5", "No: señal de caries"],
    ["G0 + I2", "0,990 (0,993 / 0,986)", "0,909", "0,2", "Sí"],
    ["G0 + I3", "0,988 (0,991 / 0,985)", "0,939", "8,8", "No: señal de caries"],
    ["G0 + I4", "0,988 (0,990 / 0,987)", "0,821", "0,5", "Sí"],
], W)
figura("man_1.png", "Mandíbula: lo que entra al modelo con cada geometría. G3 recorta la zona dental central y deja las tres "
       "fuentes con un encuadre parecido. Fuente: evaluacionArmonizacion.", 6.0)
figura("man_3.png", "Mandíbula: exactitud de la sonda de origen (IC95) por combinación; en negrita, la elegida. Fuente: "
       "evaluacionArmonizacion.", 5.8)

# ---------- Sintesis ----------
H("Síntesis por región", 3)
tabla(["Región", "Armonización elegida", "Huella de origen (base → elegida)", "Atajo sin imagen (base → elegida)"], [
    ["Rodilla", "G0 + I0 (sin armonizar)", "0,992", "0,779"],
    ["Cadera", "G0 + I0 (sin armonizar)", "0,989", "0,965"],
    ["Mandíbula", "G3 + I1 (región de interés y z-score por fuente)", "0,991 → 0,946", "0,939 → 0,690"],
], [1300, 3600, 2200, 2200])

H("Observaciones", 3)
B("Corrección de Nyul-Udupa. ", "En la Actividad 3 cada dataset ajustó sus propios landmarks, de modo que cada fuente iba a "
  "una escala estándar distinta y la huella subía (hasta 1,000 en cadera y mandíbula). Con una escala común por región la "
  "huella ya no sube de forma apreciable, pero tampoco baja.")
B("La huella no está en la intensidad. ", "En las tres regiones, la ecualización y Nyul igualan casi por completo las "
  "intensidades de las fuentes y la sonda sigue adivinando el origen con 0,98 a 1,00.")
B("La huella es del encuadre anatómico. ", "Lo único que la reduce es igualar qué parte del cuerpo y con qué escala muestra "
  "la imagen: en mandíbula funcionó; en rodilla la reduce (0,98 a 0,88 con DenseNet), pero con reglas simples cuesta algo de "
  "señal válida (grado KL −0,03). Parte de lo que baja en Zenodo podría ser señal espuria del tipo de placa, que la regla no "
  "distingue. Un localizador de la articulación más fiable queda como opción.")
B("Limitación en cadera. ", "La huella de origen viene de la parte del cuerpo que abarca la placa (fémur proximal de un "
  "lado, pelvis completa o ambas). No se puede reducir sin ubicar la articulación de la cadera, y con reglas simples no sería "
  "fiable; la región queda sin armonizar.")
B("Huella residual. ", "Aun en el mejor caso, la fuente de cada imagen se adivina con 0,95 o más (azar 0,333): un modelo "
  "entrenado con este corpus podrá reconocer de qué dataset viene cada imagen.")
d.save(F)
print("Actividad 6 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
