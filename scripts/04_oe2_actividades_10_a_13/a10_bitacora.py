"""Agrega la Fase 3 y la Actividad 10 a Bitacora_OE2.docx."""
import sys, os, re, json, shutil, docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_A10.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 10") for p in d.paragraphs), "La Actividad 10 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 24, N_FIG

# ---------- datos ----------
nb = json.load(open("cribadoModelos.ipynb", encoding="utf-8"))
src = next("".join(c["source"]) for c in nb["cells"] if "".join(c["source"]).startswith("# ---------- Catalogo"))
ns = {}
exec(src[src.index("_C = ["):src.index("CATALOGO = ")], ns)
CAT = {r[0]: r for r in ns["_C"]}
T = pd.read_csv(os.path.join(SP, "a10_detalle.csv")).set_index(["clave", "objetivo"])
RES = {r[0]: r for r in json.load(open(os.path.join(SP, "a10_resumen.json")))}
ORDEN = list(RES)                     # ya ordenado por osteoporosis
DENT = ["DENTEX: caries", "DENTEX: caries profunda", "DENTEX: lesion periapical", "DENTEX: diente retenido"]


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def ex(clave, obj):
    return T.loc[(clave, obj), "exactitud"]


ACENTOS = {"historica": "histórica", "panoramicas": "panorámicas", "multirregion": "multirregión", "mas": "más",
           "mandibula": "mandíbula", "Radiografias": "Radiografías", "radiografias": "radiografías",
           "radiografia": "radiografía", "protesis": "prótesis", "Unico": "Único", "musculoesqueletica": "musculoesquelética",
           "medicos": "médicos", "medico": "médico", "torax": "tórax", "resolucion": "resolución", "cuanto": "cuánto",
           "util": "útil", "relacion": "relación", "Version": "Versión", "Diseno": "Diseño", "busqueda": "búsqueda",
           "sistematica": "sistemática", "ecografia": "ecografía", "radiologico": "radiológico", "aisla": "aísla",
           "jerarquico": "jerárquico", "imagenes": "imágenes", "radiologia": "radiología", "biomedicas": "biomédicas",
           "biomedico": "biomédico", "clasica": "clásica"}


def acentuar(s):
    return re.sub(r"\b(%s)\b" % "|".join(ACENTOS), lambda m: ACENTOS[m.group(1)], s)


# ---------- utilidades de formato (las mismas de las actividades anteriores) ----------
def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead)
    r.bold = True
    p.add_run(text)


def Pn(text):
    d.add_paragraph(text, style="Normal")


def fill(cell, text, w, head=False, bold=False, size=9.5):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
    if head:
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "D9D9D9")
        tcPr.append(shd)
    r = cell.paragraphs[0].add_run(text)
    r.font.size = Pt(size)
    if head or bold:
        r.bold = True


def tabla(cols, rows, W, size=9.5, negritas=()):
    t = d.add_table(rows=1 + len(rows), cols=len(cols))
    t.style = d.tables[0].style
    t.alignment = 1
    for j, col in enumerate(cols):
        fill(t.rows[0].cells[j], col, W[j], True, size=size)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            fill(t.rows[i + 1].cells[j], v, W[j], bold=i in negritas, size=size)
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
    pi.add_run().add_picture(os.path.join(SP, "a10img", archivo), width=Inches(ancho))
    pc = d.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(10)
    r1 = pc.add_run("Figura %d. " % num[0]); r1.bold = True; r1.font.size = Pt(9)
    r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)


SELECCION = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "resnet34_oai", "swin_t"]

# ---------- texto ----------
H("Fase 3 — Modelado", 1)
H("Actividad 10 — Selección de modelos genéricos de aprendizaje profundo", 2)
B("Propósito. ", "Elegir, entre modelos de aprendizaje profundo ya publicados, los que se ajustarán en las actividades "
  "siguientes, con el mismo cuidado que la selección de datasets de la Actividad 1: un catálogo amplio, un filtro documental, "
  "una prueba empírica sobre el corpus v1 y una tabla de modelos seleccionados y descartados, cada uno con su razón.")
B("Criterio general. ", "No se crea ninguna arquitectura: solo se reutilizan modelos publicados, respaldados por un artículo "
  "o una biblioteca de referencia (torchvision, timm, torchxrayvision, Hugging Face del autor) y con pesos oficiales "
  "descargables. En la Fase 3 solo se reemplaza la última capa (la cabeza de clasificación) para ajustarla a las clases de "
  "cada tarea; la arquitectura y el preentrenamiento son los publicados.")
B("Procedimiento. ", "Cuatro pasos: (1) catálogo de candidatos por clave (CNN clásicas, ResNet, DenseNet, CNN eficientes y "
  "modernas, preentrenamiento radiológico, transformers, autosupervisados, fundacionales médicos y modelos secuenciales); "
  "(2) filtro documental en las fuentes oficiales: pesos públicos, licencia, artículo, preentrenamiento y costo en una GPU "
  "T4; (3) cribado empírico de los que pasan, con el notebook cribadoModelos; (4) selección con una regla explícita.")
B("Cribado empírico. ", "Cada modelo, congelado, convierte cada imagen en un vector y una sonda lineal (regresión logística) "
  "predice cada tarea con validación cruzada agrupada por grupo de partición (5 particiones) sobre entrenamiento y "
  "validación del corpus v1; la prueba y la prueba externa no se usan. Muestra: 4 578 imágenes (osteoporosis de Zenodo "
  "1 198; KL de Kaggle 2 000, pacientes completos; FracAtlas 274; PelviXNet 126; DENTEX con diagnósticos 576; y las "
  "imágenes sin etiqueta de cadera y mandíbula para la huella). Entrada: la imagen armonizada en un cuadrado de 512 píxeles "
  "con relleno negro, sin deformarla; los transformers que solo admiten su resolución nativa usan 224 o 518. Cada modelo "
  "recibe la normalización de su preentrenamiento.")
B("Medidas. ", "Exactitud balanceada con IC95 (bootstrap por grupos) y AUC por tarea; huella de origen (exactitud al "
  "adivinar el dataset dentro de cada región); costo en la T4 de Colab: parámetros, GFLOPs, imágenes por segundo y memoria y "
  "tiempo de un paso de entrenamiento con precisión mixta y lotes de 8 imágenes.")

H("Catálogo de candidatos", 3)
Pn("Modelos que pasaron el filtro documental (28; 8 con preentrenamiento médico o de dominio) y la razón de su inclusión:")
filas = []
for k, r in CAT.items():
    nombre = r[1] + (" (%d px)" % r[8] if r[8] != 512 else "")
    filas.append([nombre, acentuar(r[2]), acentuar(r[3]), acentuar(r[9])])
tabla(["Modelo", "Familia", "Preentrenamiento", "Razón de inclusión"], filas, [1900, 1300, 2100, 4000], size=8.5)
Pn("Los pesos ImageNet de torchvision están sujetos a los términos de ImageNet (uso de investigación); torchxrayvision, "
   "DINOv2 y DeiT tienen licencia Apache-2.0; RadImageNet, RAD-DINO y BiomedCLIP, MIT (los dos últimos, solo investigación); "
   "los pesos del ResNet34-OAI, CC BY 4.0. Todas son compatibles con el uso no comercial del corpus.")

H("Candidatos descartados", 3)
tabla(["Modelo", "Razón del descarte"], [
    ["RNN / LSTM", "Procesan secuencias (texto, series de tiempo); cada caso es una radiografía estática, sin dimensión temporal."],
    ["CNN-LSTM", "Solo aporta con secuencias de imágenes (video, cortes, seguimiento); no es el caso."],
    ["CNN propia desde cero", "No se crean arquitecturas; solo se reutilizan modelos publicados y validados."],
    ["DenseNet169-MURA (Stanford)", "No hay pesos oficiales publicados, solo réplicas de terceros sin respaldo."],
    ["PelviXNet (Cheng et al., 2021)", "No se encontraron pesos ni código públicos."],
    ["XRay-DINO / RayDINO (Meta)", "Pesos por solicitud, licencia no comercial FAIR y ViT-L de 300 M de parámetros: no es viable en la T4."],
    ["DINOv2 ViT-L / ViT-g", "300 M y 1 100 M de parámetros: no son viables en la T4 a 518 píxeles."],
    ["MedSAM (encoder)", "Preentrenado para segmentación, con entrada fija de 1 024 píxeles y unas 20 veces el costo de una ResNet50: "
                         "inviable de ajustar en la T4."],
    ["ViT con pesos SWAG (torchvision)", "Licencia CC BY-NC y modelos muy pesados; ya está ViT-B/16 con ImageNet estándar."],
], [2700, 6600])

H("Resultados", 3)
Pn("Exactitud balanceada de la sonda lineal por tarea (entre paréntesis, el azar) y costo de entrenamiento en la T4, ordenado "
   "por osteoporosis. DENTEX: promedio de caries, caries profunda, lesión periapical y diente retenido.")
filas, neg = [], []
for i, k in enumerate(ORDEN):
    r = RES[k]
    o = T.loc[(k, "osteoporosis (3 clases)")]
    filas.append([CAT[k][1] + (" *" if CAT[k][4] == "medico" else ""),
                  "%s [%s–%s]" % (c(o["exactitud"]), c(o["ic_inf"], 2), c(o["ic_sup"], 2)),
                  c(ex(k, "KL 0-4 (control positivo)")), c(ex(k, "fractura FracAtlas")), c(ex(k, "PelviXNet (3 clases)")),
                  c(sum(ex(k, x) for x in DENT) / 4), c(float(r[12]), 1), c(float(r[15]), 1)])
    if k in SELECCION:
        neg.append(i)
tabla(["Modelo", "Osteoporosis (0,33) [IC95]", "KL (0,20)", "FracAtlas (0,50)", "PelviXNet (0,33)", "DENTEX (0,50)",
       "GFLOPs", "Memoria de entrenamiento (GB)"], filas, [2100, 1650, 800, 950, 950, 950, 850, 1050], size=8, negritas=neg)
Pn("* Preentrenamiento médico o de dominio. En negrita, los modelos seleccionados.")
B("Rodilla. ", "Todos los modelos separan las tres clases de osteoporosis muy por encima del azar (0,722 a 0,835), y los "
  "mejores no se distinguen entre sí: ResNet50 0,835 [0,81–0,86], Swin-T 0,827, DINOv2 ViT-S/14 0,824 y EfficientNet-B3 "
  "0,819, con IC95 solapados. En el control positivo (grado KL de Kaggle) el ResNet34-OAI, el único preentrenado con "
  "radiografías de rodilla, queda muy por encima de los demás: 0,598 frente a 0,322–0,467.")
B("Cadera. ", "EfficientNet-B3 es el mejor en fractura de FracAtlas (0,888); en PelviXNet, con 126 imágenes, los IC95 son "
  "amplios y ningún modelo se separa con claridad (0,421 a 0,651).")
B("Mandíbula. ", "Los diagnósticos dentales quedan cerca del azar (promedio 0,53 a 0,60); solo el diente retenido tiene señal "
  "clara (hasta 0,765 con DINOv2 ViT-S/14).")
B("Preentrenamiento médico. ", "Con la misma arquitectura, el preentrenamiento médico no superó con claridad al general: en "
  "osteoporosis, KL, fractura de FracAtlas y diente retenido, RadImageNet (TC, RM y ecografía) y los modelos de rayos X de "
  "tórax (torchxrayvision, RAD-DINO) quedan iguales o por debajo de su par de ImageNet o DINOv2 (Figura %d); las pocas "
  "diferencias a favor, como caries con ResNet50-XRV (0,578 frente a 0,523), tienen IC95 solapados. BiomedCLIP, sin par "
  "general, es el mejor en caries (0,624) pero queda en la mitad baja en osteoporosis (0,777). La excepción clara es el "
  "ResNet34-OAI en el grado KL, que es su propio dominio." % (N_FIG + 2))
B("Huella de origen. ", "Es de 0,999–1,000 en rodilla, 0,97–1,00 en cadera y 0,93–0,99 en mandíbula en todos los modelos: "
  "cualquier modelo reconoce de qué dataset viene la imagen, y la huella no sirve para elegir entre ellos.")
B("Costo. ", "Los 28 modelos caben en la T4 con lotes de 8 imágenes. La memoria de un paso de entrenamiento va de 0,4 GB "
  "(AlexNet) a 6,2 GB (RAD-DINO); los seis seleccionados necesitan entre 1,0 y 4,1 GB, por lo que también caben en la GPU "
  "local de 6 GB.")
figura("a10_1.png", "Ganancia sobre el azar de la sonda lineal por modelo y tarea: 0 es azar y 1 es perfecto; * "
       "preentrenamiento médico. Fuente: cribadoModelos.", 6.3)
figura("cribado_preentrenamiento.png", "Exactitud balanceada (IC95) de arquitecturas con preentrenamiento general y médico. "
       "Fuente: cribadoModelos.", 6.5)

H("Modelos seleccionados", 3)
Pn("Regla de selección, en orden: (a) el mejor en osteoporosis de cada familia que nombran la propuesta (CNN, ResNet, DenseNet) "
   "y el plan de la actividad (VGG); (b) el de mayor señal media entre las tres regiones; (c) el mejor con preentrenamiento "
   "médico según el control positivo; (d) el mejor transformer, para contrastar con las CNN. Todos deben caber en la T4.")
tabla(["Modelo", "Criterio", "Razón"], [
    ["ResNet50", "(a) ResNet", "Primero en osteoporosis (0,835; AUC 0,935)."],
    ["DenseNet121", "(a) DenseNet", "Osteoporosis 0,810, mejor DenseNet en mandíbula (DENTEX 0,592) y la más liviana (7 M de "
                                    "parámetros); DenseNet169 no se diferencia en rodilla (0,818)."],
    ["VGG19-BN", "(a) VGG", "Mejor VGG en osteoporosis (0,773 frente a 0,756 de VGG16-BN) y en cadera (FracAtlas 0,835); "
                           "referencia clásica muy usada en la literatura de osteoporosis en rodilla."],
    ["EfficientNet-B3", "(b) Mayor señal media", "Mayor ganancia media entre regiones (0,484), la mejor en cadera (FracAtlas "
                                                  "0,888) y cuarta en osteoporosis (0,819), con 11 M de parámetros."],
    ["ResNet34-OAI", "(c) Preentrenamiento médico", "Único preentrenado con radiografías de rodilla; muy superior en el grado "
                                                    "KL (0,598). Permite comparar preentrenamiento médico y general."],
    ["Swin-T", "(d) Transformer", "Segundo en osteoporosis (0,827), el mejor transformer; acepta entradas de 512 píxeles."],
], [1700, 2000, 5600])

H("Modelos descartados en la selección", 3)
tabla(["Modelo", "Razón del descarte"], [
    ["ResNet18, ResNet101", "Sin diferencia significativa con ResNet50 en rodilla (0,803 y 0,795)."],
    ["DenseNet169", "Sin diferencia con DenseNet121 (0,818 frente a 0,810) y casi el doble de parámetros."],
    ["VGG16-BN", "Por debajo de VGG19-BN en osteoporosis (0,756) y en cadera."],
    ["DINOv2 ViT-S/14 y ViT-B/14, ConvNeXt-T, RegNetY-3.2GF, EfficientNet-B0", "Resultados similares a los seleccionados, con "
     "IC95 solapados; no aportan una familia o un criterio nuevo."],
    ["ViT-B/16, DeiT-S", "Por debajo de Swin-T en osteoporosis (0,803 y 0,797)."],
    ["RadImageNet (3), DenseNet121-XRV, ResNet50-XRV, RAD-DINO", "No superaron con claridad a su par con preentrenamiento "
     "general en ninguna tarea."],
    ["BiomedCLIP", "Mejor en caries (0,624), pero en la mitad baja en osteoporosis (0,777), la tarea principal; la mandíbula "
     "queda representada por DenseNet121."],
    ["MobileNetV3-L, AlexNet, InceptionV3, EfficientNetV2-S", "Menor señal en osteoporosis (0,745 a 0,802)."],
], [3500, 5800])

H("Observaciones", 3)
B("Alcance del cribado. ", "Las sondas miden qué tan útil es la representación de cada modelo sin ajustarlo. Un modelo "
  "ajustado puede cambiar el orden, y en rodilla las diferencias entre los mejores son pequeñas. La regla de selección se "
  "fijó con los resultados del cribado a la vista: combina desempeño con cobertura de familias y no prueba que un modelo sea "
  "superior. Esa comparación corresponde a las actividades 13 y 14 y a la validación formal del OE3.")
B("Señal de osteoporosis. ", "Modelos preentrenados con fotografías, que no saben nada de hueso, separan las clases de "
  "osteoporosis de Zenodo con 0,80 o más. Es coherente con lo encontrado en la Actividad 3: en Zenodo la clase va con el tipo "
  "de placa (osteopenia en placas bilaterales giradas). Esta señal no demuestra que los modelos midan densidad ósea; por eso "
  "en la Fase 3 se mantienen la prueba externa, la evaluación por tipo de placa y la explicabilidad.")
B("Preentrenamiento médico. ", "Que los modelos de tórax, TC, RM y ecografía no superen a ImageNet sugiere que lo que importa "
  "es la cercanía del dominio y no que la imagen sea médica: la única ventaja clara es la del ResNet34-OAI en su propia tarea "
  "(grado KL de rodilla).")
B("Ejecución. ", "El cribado se corrió en Colab con una GPU T4. Los embeddings, costos, tablas y figuras quedan en "
  "tesis_modelos/cribado de Google Drive, y los pesos descargados (ResNet34-OAI y RadImageNet), en tesis_modelos/pesos.")
d.save(F)
print("Actividad 10 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
