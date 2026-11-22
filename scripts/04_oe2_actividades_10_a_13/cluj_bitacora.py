"""Bitacora OE2: (a) actualizacion al final de la Actividad 11; (b) seccion del dataset complementario de mandibula y del
corpus v2, al final del documento."""
import sys, os, json, shutil, copy, docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
IMGDIR = "clujimg"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_cluj.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Dataset complementario de mandíbula") for p in d.paragraphs), "ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 33, N_FIG
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


# ---------------------------------------------------------------- (a) Actividad 11: actualizacion
P = d.paragraphs
i12 = next(i for i, p in enumerate(P) if p.text.startswith("Actividad 12"))
ancla = P[max(j for j in range(i12) if P[j].text.strip())]
plantilla = next(p for p in reversed(P[:i12]) if p.style.name == "List Bullet")
nuevo = copy.deepcopy(plantilla._p)
for ch in list(nuevo):
    if ch.tag != qn("w:pPr"):
        nuevo.remove(ch)
ancla._p.addnext(nuevo)
pn = docx.text.paragraph.Paragraph(nuevo, P[i12]._parent)
r = pn.add_run("Actualización. ")
r.bold = True
pn.add_run("En la segunda iteración de la Actividad 13 se adopta, además, un modelo unificado por arquitectura: una sola red que "
           "aprende rodilla, cadera y mandíbula juntas, con las clases normal, osteopenia, osteoporosis, fractura y lesión. "
           "Permite evaluar cada arquitectura con una sola matriz de confusión sobre el corpus armonizado completo y comparar las "
           "arquitecturas entre sí en las mismas condiciones. Los modelos por tarea de la primera iteración se conservan como "
           "referencia; en esta actividad el modelo general con varias cabezas (E3) rindió peor en las tareas chicas, por lo que "
           "el unificado se evalúa con desglose por región.")

# ---------------------------------------------------------------- (b) Dataset complementario y corpus v2
M = pd.read_csv(r"G:/Mi unidad/tesis_complemento/cluj/manifiesto_cluj.csv", dtype=str)
S = pd.read_csv(r"G:/Mi unidad/tesis_complemento/cluj/sondas_cluj.csv")
C2 = pd.read_csv(r"G:/Mi unidad/tesis_corpus/v2/corpus_v2.csv", dtype=str)
V2 = json.load(open(r"G:/Mi unidad/tesis_corpus/v2/version_v2.json", encoding="utf-8"))
K = C2[C2["dataset"] == "cluj_mandibula"]


def sv(sonda, combo, modelo):
    u = S[(S.sonda == sonda) & (S.combo == combo) & (S.modelo.str.startswith(modelo))].iloc[0]
    return "%s [%s; %s]" % (c(u.exactitud), c(u.ic_inf, 2), c(u.ic_sup, 2))


H("Dataset complementario de mandíbula y corpus v2", 2)
B("Propósito. ", "Incorporar en mandíbula las clases normal y lesión, del mismo origen, para que la región entre al modelo unificado "
  "con un hallazgo óseo y casos normales. En la búsqueda de datasets complementarios no se encontraron panorámicas públicas "
  "100 % sanas; el dataset de Cluj-Napoca permite definir ambas clases dentro de la misma fuente, lo que evita que el modelo "
  "las distinga por la procedencia.")
B("Dataset. ", "Panorámicas de adultos del Departamento de Cirugía Maxilofacial y Radiología de la Universidad de Medicina y Farmacia "
  "Iuliu Hațieganu de Cluj-Napoca, Rumania (Zenodo 15487430; CC BY 4.0 con acuerdo de uso solo no comercial): 1 808 imágenes "
  "(1 375 de entrenamiento, 153 de validación y 100 de prueba según el dataset, más 180 de otras clínicas como validación "
  "externa), con anotaciones por caja de 14 hallazgos revisadas por tres investigadores calibrados.")
B("Etiquetas. ", "Lesión: periodontitis apical o reabsorción ósea, dos hallazgos de pérdida de hueso. Normal: sin ningún hallazgo "
  "patológico, sin dispositivos quirúrgicos ni ortodónticos y sin implantes; puede tener obturaciones, coronas o endodoncias. "
  "Se excluyen las demás panorámicas (caries u otros hallazgos sin lesión ósea, dispositivos, implantes). Ninguna panorámica "
  "del dataset está libre de anotaciones, y en una revisión visual las que solo tenían tratamientos incluían bocas sin dientes "
  "rehabilitadas con implantes y placas de osteosíntesis; por eso la definición de normal excluye dispositivos e implantes.")
B("Procedimiento. ", "Notebook complementoMandibulaCluj, con los mismos métodos aplicados a los demás datasets: auditoría técnica y "
  "duplicados internos (Actividad 2), análisis exploratorio con los dos modelos congelados y sondas lineales (Actividad 3), "
  "deduplicación contra el corpus v1 (Actividad 5) y la cadena de armonización de mandíbula (Actividad 6). Después, el notebook "
  "corpusV2 construyó la versión v2 del corpus.")

H("Resultados", 3)
tabla(["Paso", "Resultado"], [
    ["Auditoría técnica", "1 808 imágenes legibles (JPG en color con contenido gris; 2 386 a 2 884 × 1 177 a 1 536 píxeles)."],
    ["Duplicados internos", "228 pares de copias casi idénticas (correlación ≥ 0,97) en 205 grupos; 42 grupos están repartidos entre "
                            "las particiones originales del dataset y 8 tienen copias con etiquetas distintas (se excluyen completos)."],
    ["Señal normal vs. lesión", "DenseNet121-XRay %s y ResNet34-OAI %s sin armonizar; %s y %s armonizada." % (
        sv("senal: normal vs lesion", "G0I0", "Dense"), sv("senal: normal vs lesion", "G0I0", "ResNet34"),
        sv("senal: normal vs lesion", "G3I1", "Dense"), sv("senal: normal vs lesion", "G3I1", "ResNet34"))],
    ["Atajo sin imagen", "Brillo, contraste y proporción predicen la etiqueta con %s sin armonizar y %s armonizada." % (
        sv("atajo sin imagen: normal vs lesion", "G0I0", "media"), sv("atajo sin imagen: normal vs lesion", "G3I1", "media"))],
    ["Huella de origen (4 fuentes de mandíbula)", "DenseNet121-XRay %s sin armonizar y %s armonizada (con las 3 fuentes del corpus v1, "
                                                  "%s y %s, como en la Actividad 6)." % (
        sv("huella de origen (4 fuentes)", "G0I0", "Dense"), sv("huella de origen (4 fuentes)", "G3I1", "Dense"),
        sv("huella de origen (3 fuentes, referencia A6)", "G0I0", "Dense"), sv("huella de origen (3 fuentes, referencia A6)", "G3I1", "Dense"))],
    ["Duplicados con el corpus v1", "Ninguno (similitud máxima 0,966)."],
    ["Armonización", "ROI dental y z-score de Cluj ajustado con el entrenamiento de v2 (media %s, desvío %s)." % (
        c(V2["zscore_cluj"][0], 2), c(V2["zscore_cluj"][1], 2))],
], [2600, 6700], size=9)
dec = M["decision"].copy()
dec[(M["decision"] == "conservar") & (M["etiqueta"] == "normal") & M["clases"].fillna("").str.contains("Implant")] = "excluir (normal con implantes)"
cuenta = dec.value_counts()
Pn("Selección final: de las 1 808 panorámicas se conservan %d (%d con lesión y %d normales); se excluyen %d por etiqueta, %d copias "
   "internas, %d de grupos con etiquetas distintas y %d normales con implantes." % (
       len(K), (K.etiqueta == "lesion").sum(), (K.etiqueta == "normal").sum(), cuenta.get("excluir (etiqueta)", 0),
       cuenta.get("excluir (copia interna)", 0), cuenta.get("excluir (copias con etiquetas distintas)", 0),
       cuenta.get("excluir (normal con implantes)", 0)))
tab = pd.crosstab(K["etiqueta"], K["particion"]).reindex(columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0)
tabla(["Etiqueta", "Entrenamiento", "Validación", "Prueba", "Prueba externa (otras clínicas)", "Total"],
      [[e.capitalize().replace("Lesion", "Lesión")] + ["%d" % v for v in tab.loc[e]] + ["%d" % tab.loc[e].sum()] for e in tab.index],
      [1700, 1500, 1400, 1300, 2000, 1000], size=9)
figura("cluj_mosaico.png", "Cluj-Napoca: panorámicas normales y con lesión, originales y armonizadas (ROI dental y z-score). "
       "Fuente: complementoMandibulaCluj.", 6.3)
figura("cluj_sondas.png", "Cluj-Napoca: exactitud balanceada (IC95) de las sondas de señal, de atajo y de huella de origen, sin "
       "armonizar y armonizada. Fuente: complementoMandibulaCluj.", 6.0)

U = C2[C2["clase_unificada"].fillna("") != ""]
Pn("Corpus v2: el corpus v1 sin cambios más las panorámicas de Cluj-Napoca (%s imágenes en total), con una columna nueva, "
   "clase_unificada, para el modelo unificado:" % format(len(C2), ",").replace(",", " "))
ct = pd.crosstab([U["region"], U["clase_unificada"]], U["particion"]).reindex(columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0)
NOMR = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
NOMC = {"normal": "Normal", "osteopenia": "Osteopenia", "osteoporosis": "Osteoporosis", "fractura": "Fractura", "lesion": "Lesión"}
filas = []
for reg in ("rodilla", "cadera", "mandibula"):
    for cl in ct.loc[reg].index:
        filas.append([NOMR[reg], NOMC[cl]] + ["%d" % v for v in ct.loc[(reg, cl)]])
tabla(["Región", "Clase unificada", "Entrenamiento", "Validación", "Prueba", "Prueba externa"], filas,
      [1500, 1900, 1600, 1400, 1300, 1600], size=9)
B("Decisiones. ", "Las particiones originales de Cluj no se usan porque tienen copias repartidas entre ellas; se reparticionó 70 / 15 "
  "/ 15 por grupo, estratificado por etiqueta, y las panorámicas de otras clínicas forman la prueba externa de mandíbula, como "
  "Mendeley en rodilla. El corpus v2 se mantiene desbalanceado: no se descartan imágenes ni se guardan copias aumentadas; el "
  "desbalance se maneja con muestreo balanceado por clase y, dentro de cada clase, por fuente, con el aumento al vuelo de la "
  "Actividad 8 (igual para todas las clases de una región) y con métricas para datos desbalanceados. La carpeta v1 no se modifica; "
  "v2 tiene sus propias sumas SHA-256, ficha y registro de cambios.")

H("Observaciones", 3)
B("Pocos casos normales. ", "Solo 67 panorámicas normales de pacientes distintos, frente a 886 con lesión. El muestreo ponderado "
  "equilibra lo que ve el modelo en cada época, pero no agrega pacientes; es una limitación que solo se resuelve con más datos.")
B("Definición de normal. ", "Normal significa sin hallazgos patológicos ni dispositivos o implantes, no una boca intacta: puede "
  "tener obturaciones, coronas o endodoncias.")
B("Señal y atajo. ", "Con modelos congelados, la señal de lesión es débil y del mismo orden que el atajo de brillo y contraste; las "
  "lesiones periapicales y la reabsorción ósea son pequeñas dentro de una panorámica completa. La evaluación del modelo ajustado "
  "debe considerar este atajo.")
B("Misma fuente. ", "Normal y lesión vienen del mismo dataset, de modo que la huella de origen no ayuda a distinguirlas; agregar "
  "normales de otra fuente habría creado ese atajo.")
d.save(F)
print("Listo | figuras:", num[0])
