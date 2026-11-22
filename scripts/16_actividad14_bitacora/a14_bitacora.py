"""Bitacora OE2: agrega la Actividad 14 (ensamble del pipeline de tres capas) con las fuentes nuevas para las capas 1 y 2
(Emory MRKR y FracAtlas original pasadas por A1-A6), antes de la redaccion formal. Renumera las Figuras 49-52 de la
redaccion formal a 52-55. Las leyendas son texto (sin campos SEQ).
Uso: python a14_bitacora.py <Bitacora_OE2.docx> <carpeta_a1a6> <carpeta_respaldo>"""
import os, re, sys, json, shutil
import docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

sys.stdout.reconfigure(encoding="utf-8")
F, A16, RESP = sys.argv[1:4]
shutil.copy(F, os.path.join(RESP, "Bitacora_OE2_respaldo_antes_A14.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 13 — tercera") for p in d.paragraphs), "ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 52, N_FIG
SP, IMGDIR = A16, "figuras"
exec(open(os.path.join(os.path.dirname(__file__), "..", "05_modelo_unificado_y_documentos", "a11_utils.py"),
          encoding="utf-8").read())
num[0] = 48  # las figuras nuevas van antes de la redaccion formal: 49-51


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def n(x):
    return format(int(x), ",").replace(",", " ")


def I(text):
    p = d.add_paragraph(style="Normal")
    r = p.add_run("Interpretación. ")
    r.bold = True
    p.add_run(text)


# ---------- renumerar 49-52 -> 52-55 en la redaccion formal (antes de insertar) ----------
cambios = 0
for p in d.paragraphs:
    for r in p.runs:
        nuevo = re.sub(r"(Figuras? )(49|5[0-2])\b", lambda m: m.group(1) + str(int(m.group(2)) + 3), r.text)
        if nuevo != r.text:
            assert "fldChar" not in r._r.xml and "instrText" not in r._r.xml
            cambios += 1
            r.text = nuevo
print("runs renumerados:", cambios)

# ---------- datos ----------
S = pd.read_csv(os.path.join(A16, "a3_sondas.csv"))
A6 = pd.read_csv(os.path.join(A16, "a6_conversion_dicom.csv"))
M = pd.read_csv(os.path.join(A16, "a5_manifiesto_fuentes_nuevas.csv"))
AU = pd.read_csv(os.path.join(A16, "a2_auditoria.csv"))
DI = pd.read_csv(os.path.join(A16, "a2_duplicados_internos.csv"))
CR = pd.read_csv(os.path.join(A16, "a4_duplicados_entre_fuentes.csv"))
R = json.load(open(os.path.join(A16, "resumen_a1a6.json"), encoding="utf-8"))
K = M[M.decision == "conservar"]
assert len(M) == 1842 and len(K) == 1779 and CR.copia.sum() == 0


def sv(sonda, modelo):
    u = S[(S.sonda.str.startswith(sonda)) & (S.modelo == modelo)].iloc[0]
    return "%s [%s; %s]" % (c(u.exactitud_bal), c(u.ic_inf, 2), c(u.ic_sup, 2))


def kk(ds, reg=None, an=None):
    x = K[K.dataset == ds]
    if reg is not None:
        x = x[x.region_capa2 == reg]
    if an is not None:
        x = x[x.anomalia == an]
    return len(x)


mrkr = AU[AU.dataset == "mrkr_rodilla"]
fa = AU[AU.dataset != "mrkr_rodilla"]
bits = mrkr.bits.value_counts()
trunc = fa.groupby("dataset").truncada.sum()
dup_conf = DI[DI.r128 >= 0.977]
excl = M[M.decision == "excluir"].dataset.value_counts()
i6 = A6.set_index(["variante", "modelo"])

# ---------- seccion (se escribe al final y luego se mueve antes de la redaccion formal) ----------
marca = len(d.element.body) - 1  # el ultimo elemento es sectPr

H("Actividad 13 — tercera iteración: formación del pipeline", 2)
B("Propósito. ", "Organizar los modelos en un flujo de tres capas que se aplica a cada radiografía: la capa 1 decide si la "
  "imagen cumple los criterios del estudio o es una anomalía; la capa 2 identifica la región (rodilla, cadera, mandíbula u "
  "otra región), y la capa 3 aplica el modelo de hallazgos de esa región. El modelo unificado de la Actividad 13 solo vio "
  "radiografías válidas de las tres regiones; en uso real puede llegar cualquier placa, y sin las dos primeras capas el "
  "modelo de hallazgos daría una respuesta también para imágenes que no corresponden al estudio.")
B("Anomalía. ", "Llamamos anomalía a la radiografía que no cumple los criterios del estudio: esqueleto o dentición "
  "inmaduros (pediátrica), signos en el límite de la adultez (dudosa) o material de osteosíntesis o prótesis en la región "
  "evaluada. Los implantes dentales no son anomalía. Usamos los criterios escritos de la revisión de la población que "
  "hicimos imagen por imagen sobre las 2 997 radiografías del modelo unificado (corpus/v3/criterios_revision_v3.md): las "
  "358 marcadas dejan de excluirse y pasan a ser anomalías, salvo las placas que no muestran la región evaluada (por "
  "ejemplo, diáfisis de tibia sin rodilla), que pasan a la clase otra región de la capa 2.")
B("Datos que faltaban. ", "Con el corpus disponible, la anomalía casi no existe en rodilla (2 placas con metal) y la "
  "otra región solo tiene placas de Zenodo sin rodilla, de la misma fuente que las rodillas. Una capa entrenada así "
  "aprendería la fuente y no la anomalía ni la región. Por eso sumamos dos fuentes: Emory MRKR, con rodillas adultas con "
  "y sin prótesis de una misma fuente, y el FracAtlas original completo, con placas de mano, hombro y pierna.")
B("Procedimiento. ", "La actividad tiene cuatro pasos: (1) pasar las fuentes nuevas por las Actividades 1 a 6; (2) armar "
  "el corpus con las etiquetas de cada capa; (3) entrenar las capas 1 y 2 con las arquitecturas y el protocolo de las "
  "Actividades 10 a 12, y (4) encadenar las tres capas. En esta entrada registramos el paso 1.")

H("Fuentes nuevas para las capas 1 y 2", 3)
B("Emory MRKR. ", "Radiografías de rodilla del Emory HITI Lab (acceso controlado: registro y aprobación del uso; CC BY-SA), "
  "en DICOM, solo de adultos (edad mínima 19 años), con metadatos de lateralidad, proyección y artroplastia; la "
  "artroplastia la infiere un modelo, por eso la revisamos a mano. Seleccionamos placas frontales no invertidas, una por "
  "paciente y con semilla fija: 130 con artroplastia visible en el lado de la placa (mitad bilaterales y mitad de una "
  "rodilla) y 300 de pacientes sin artroplastia en ningún estudio.")
B("Revisión visual de MRKR. ", "Excluimos 6 placas (laterales u oblicuas, solo componente rotuliano o placa casi negra) "
  "y conservamos 110 artroplastias (55 bilaterales y 55 de una rodilla, semilla fija); las 15 restantes quedan de "
  "reserva. Entre las placas sin artroplastia encontramos 6 con osteosíntesis (placa o clavo) y 9 con tornillos o grapas "
  "aislados; las 15 son anomalía, con el mismo criterio de metal que en cadera. Quedan 125 anomalías y 284 válidas. No "
  "incluimos rodillas pediátricas: MRKR no tiene menores de 19 años.")
B("FracAtlas original. ", "El dataset completo (Figshare, CC BY 4.0; 4 083 placas con región y marca de material), del "
  "que el corpus solo usaba la cadera. Para la otra región tomamos todas las placas de mano y de hombro sin región mixta "
  "(1 281 y 101). La pierna incluye rodillas, así que revisamos a mano sus 54 placas con material: 24 son rodillas con "
  "osteosíntesis (anomalía de rodilla), 27 son de otra región (anomalía de otra región) y excluimos 3 dudosas.")
B("Procedimiento. ", "Notebook fuentesNuevasA1A6, con los mismos métodos y umbrales de las Actividades 1 a 6: fichas de "
  "cada fuente (A1); auditoría técnica y duplicados internos por correlación en las 8 orientaciones, confirmados con "
  "correlación ≥ 0,977 (A2); sondas lineales sobre DenseNet121-XRay y ResNet34-OAI congelados, con validación cruzada "
  "agrupada por paciente o grupo de copias e IC95 por remuestreo de grupos (A3); comparación con el corpus y búsqueda de "
  "copias entre fuentes por embeddings, confirmadas píxel a píxel (A4); deduplicación y conflictos de etiqueta (A5), y "
  "conversión de DICOM a 8 bits con la regla de la Actividad 6 (A6). Auditamos todas las placas de mano y hombro, porque "
  "la capa 2 las usa.")

H("Resultados", 3)
tabla(["Paso", "Resultado"], [
    ["A1 — Fichas", "MRKR: DICOM de adultos, una fuente con rodillas con y sin prótesis. FracAtlas: JPG, etiquetas de región "
                    "y de material del propio dataset. Ambas fichas en a1_fichas.csv."],
    ["A2 — Auditoría técnica", "MRKR: DICOM de %d, %d o %d bits (%d, %d y %d placas), MONOCHROME2, mediana de %s píxeles de "
                               "lado, 11 fabricantes (sobre todo Carestream y GE). FracAtlas: JPG de 8 bits de 373 × 454 "
                               "píxeles; %d JPG vienen truncados en el original (%d de mano y %d de hombro), se leen completos "
                               "y quedan marcados." % (12, 14, 16, bits.get(12, 0), bits.get(14, 0), bits.get(16, 0),
                                                       n(mrkr.ancho.median()), trunc.sum(), trunc.get("fracatlas_mano", 0),
                                                       trunc.get("fracatlas_hombro", 0))],
    ["A2 — Duplicados internos", "%d pares confirmados (%d de mano y %d de pierna); ninguno en MRKR ni en hombro." % (
        len(dup_conf), (dup_conf.dataset == "fracatlas_mano").sum(), (dup_conf.dataset == "fracatlas_pierna").sum())],
    ["A4 — Copias entre fuentes", "%s pares candidatos por embeddings con el corpus y entre fuentes nuevas; correlación "
                                  "máxima %s, por debajo de 0,977: ninguna copia." % (n(len(CR)), c(CR.r128.max(), 2))],
    ["A5 — Deduplicación", "De %s placas conservamos %s; excluimos %d copias (%d de mano y %d de pierna). Sin copias del "
                           "corpus y sin grupos con etiquetas distintas. En MRKR el grupo de partición es el paciente." % (
        n(len(M)), n(len(K)), len(M) - len(K), excl.get("fracatlas_mano", 0), excl.get("fracatlas_pierna", 0))],
    ["A6 — Conversión de DICOM", "Se mantiene mín-máx (I0), como en el resto del corpus (Figura 51)."],
], [2400, 6900], size=9)

Pn("Placas conservadas por fuente y clase de cada capa:")
tabla(["Fuente", "Región (capa 2)", "Válidas", "Anomalías (capa 1)", "Tipo de anomalía"], [
    ["Emory MRKR", "Rodilla", n(kk("mrkr_rodilla", an=0)), n(kk("mrkr_rodilla", an=1)),
     "110 artroplastias, 6 osteosíntesis, 9 tornillos o grapas"],
    ["FracAtlas, pierna", "Rodilla", "0", n(kk("fracatlas_pierna", "rodilla", 1)), "Osteosíntesis"],
    ["FracAtlas, pierna", "Otra región", "0", n(kk("fracatlas_pierna", "otra", 1)), "Osteosíntesis (tobillo, pie, diáfisis)"],
    ["FracAtlas, mano", "Otra región", n(kk("fracatlas_mano", an=0)), n(kk("fracatlas_mano", an=1)), "Material metálico"],
    ["FracAtlas, hombro", "Otra región", n(kk("fracatlas_hombro", an=0)), n(kk("fracatlas_hombro", an=1)), "—"],
    ["Total", "", n((K.anomalia == 0).sum()), n((K.anomalia == 1).sum()), ""],
], [1900, 1500, 1100, 1500, 3300], size=9, negritas=(5,))
Pn("Con las anomalías del corpus (cadera 107: FracAtlas 47 pediátricas, 21 dudosas y 23 con metal, y PelviXNet 16 con "
   "metal; mandíbula 55: Cluj-Napoca 54 con osteosíntesis y 1 dudosa; rodilla 2 de Mendeley con metal), la capa 1 cuenta "
   "con %d anomalías de rodilla, 107 de cadera, 55 de mandíbula y %d de otra región." % (
       2 + len(K[(K.region_capa2 == "rodilla") & (K.anomalia == 1)]), len(K[(K.region_capa2 == "otra") & (K.anomalia == 1)])))

figura("a2_tecnica.png", "Fuentes nuevas: tamaño original, brillo tras mín-máx y fracción de fondo negro por fuente. "
       "Fuente: fuentesNuevasA1A6.", 6.3)
I("Perfil técnico de las fuentes nuevas antes de armonizar. MRKR trae placas de 1 000 a 3 500 píxeles de lado y, en "
  "muchas, una franja de fondo negro (colimación o borde del detector); FracAtlas trae placas pequeñas y uniformes, con "
  "un brillo que cambia con la región (el hombro es más claro). La armonización G0+I0 lleva todas a 1 024 píxeles y 8 "
  "bits, pero las diferencias de encuadre y de fondo permanecen y son una vía por la que un modelo puede reconocer la "
  "fuente.")

Pn("Sondas lineales sobre los modelos congelados (exactitud balanceada e IC95):")
tabla(["Sonda", "Qué mide", "DenseNet121-XRay", "ResNet34-OAI"], [
    ["Anomalía dentro de MRKR", "Señal de la capa 1 sin efecto de fuente", sv("C1-señal", "xrv"), sv("C1-señal", "oai")],
    ["MRKR frente a rodillas válidas del corpus (3 fuentes)", "Huella de fuente en rodilla", sv("C1-huella", "xrv"),
     sv("C1-huella", "oai")],
    ["Anomalías de MRKR frente a FracAtlas", "Huella de fuente dentro de la anomalía", sv("C1-anomalías", "xrv"),
     sv("C1-anomalías", "oai")],
    ["Anomalía con todas las rodillas", "Señal de la capa 1 con las fuentes mezcladas", sv("C1-conjunto", "xrv"),
     sv("C1-conjunto", "oai")],
    ["Región, 4 clases (válidas)", "Señal de la capa 2", sv("C2-región", "xrv"), sv("C2-región", "oai")],
    ["Cadera frente a otra región en FracAtlas", "Señal de región sin efecto de fuente", sv("C2-FracAtlas", "xrv"),
     sv("C2-FracAtlas", "oai")],
    ["Otra región: FracAtlas frente a Zenodo sin rodilla", "Huella de fuente dentro de otra región", sv("C2-otra", "xrv"),
     sv("C2-otra", "oai")],
], [2700, 2600, 2000, 2000], size=9)

figura("a3_tsne.png", "t-SNE de DenseNet121-XRay con el corpus y las fuentes nuevas: a la izquierda, color por fuente; a "
       "la derecha, color por región y anomalías marcadas con una x. Fuente: fuentesNuevasA1A6.", 6.5)
I("Cada punto es una radiografía, representada por DenseNet121-XRay congelado y proyectada con t-SNE. Por fuente "
  "(izquierda), MRKR forma sus propios grupos, separados de Zenodo y Mendeley aunque todas son rodillas; mano, hombro y "
  "cadera de FracAtlas quedan en zonas distintas. Por región (derecha), las regiones se separan casi sin mezcla y las "
  "anomalías de rodilla se juntan en una zona propia dentro de las rodillas de MRKR. La región y la anomalía están en la "
  "imagen, pero la fuente también: lo confirman las sondas de huella de la tabla anterior.")

figura("a6_histogramas.png", "Histograma medio de intensidad (sin fondo) de las rodillas válidas del corpus y de MRKR con "
       "mín-máx (I0) y con percentiles 0,5–99,5 (I0p). Fuente: fuentesNuevasA1A6.", 5.6)
I("Comparamos dos formas de pasar los DICOM de MRKR a 8 bits. Con percentiles el histograma de MRKR se acerca al del "
  "corpus (distancia de Wasserstein de %s a %s), pero la huella frente al corpus no baja (DenseNet121-XRay %s con I0 y "
  "%s con I0p) y la señal de anomalía baja un poco (%s y %s). La regla de la Actividad 6 pide bajar la huella más de "
  "0,02 sin perder más de 0,02 de señal; I0p no la cumple y mantenemos mín-máx. La diferencia de histograma no es lo que "
  "delata a la fuente." % (c(i6.loc[("I0", "xrv"), "distancia_intensidad"], 0), c(i6.loc[("I0p", "xrv"), "distancia_intensidad"], 0),
                           c(i6.loc[("I0", "xrv"), "huella_vs_corpus"]), c(i6.loc[("I0p", "xrv"), "huella_vs_corpus"]),
                           c(i6.loc[("I0", "xrv"), "señal_anomalia"]), c(i6.loc[("I0p", "xrv"), "señal_anomalia"])))

H("Observaciones", 3)
B("Señal real de anomalía. ", "Dentro de MRKR, donde válidas y anomalías vienen de la misma fuente, la anomalía se "
  "distingue con exactitud balanceada de 0,91 a 0,92; la capa 1 no depende solo de la procedencia.")
B("Huella de MRKR. ", "MRKR se reconoce frente a las rodillas del corpus en el 97–98 % de los casos, igual que la "
  "huella residual de las demás fuentes (Actividad 6). Por eso incluimos 284 rodillas válidas de MRKR: con válidas y "
  "anomalías de la misma fuente, reconocer MRKR no basta para decidir si hay anomalía. Las 24 rodillas con osteosíntesis "
  "de FracAtlas suman una segunda fuente de anomalía de rodilla.")
B("Señal de región. ", "Dentro de FracAtlas, una sola fuente, la cadera se separa de la otra región con 0,99; la capa 2 "
  "tiene señal anatómica y no solo de fuente. En cambio, la otra región de FracAtlas se distingue casi por completo de las "
  "placas de Zenodo sin rodilla (≈1,00): son placas de anatomía y fuente distintas.")
B("Otra región de una sola fuente. ", "Mano, hombro y pierna vienen todas de FracAtlas, lo mismo que parte de la cadera. "
  "La capa 2 aprende otra región con placas de una sola fuente; placas de otras regiones de fuentes nuevas solo pueden "
  "evaluarse en uso real.")
B("Cantidades reales. ", "Sin las placas de región mixta, FracAtlas tiene 1 281 de mano y 101 de hombro, menos de lo que "
  "indicaba el total por región del dataset. El hombro queda con pocas placas dentro de la otra región.")
B("JPG truncados. ", "%d placas de FracAtlas vienen sin el marcador final del JPG desde el original (lo verificamos con "
  "el MD5 de la descarga); se leen sin pérdida visible y quedan marcadas en la auditoría." % trunc.sum())
B("Revisión visual. ", "La anomalía de MRKR se basa en un metadato inferido por un modelo y en nuestra revisión visual, "
  "no en la de un radiólogo; lo declaramos como limitación, igual que la revisión de la población del corpus.")

# ---------- mover la seccion antes de la redaccion formal ----------
body = d.element.body
nuevos = list(body)[marca:-1]
red = next(p for p in d.paragraphs if p.text.startswith("Redacción formal del objetivo específico 2"))
for el in nuevos:
    red._p.addprevious(el)
d.save(F)

d = docx.Document(F)
figs = [int(m.group(1)) for p in d.paragraphs for m in [re.match(r"Figura (\d+)\. ", p.text)] if m]
assert figs == list(range(1, 56)), figs
print("elementos movidos:", len(nuevos), "| figuras:", figs[-8:])
