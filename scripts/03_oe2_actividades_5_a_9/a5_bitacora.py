"""Agrega la Fase 2 y la Actividad 5 a Bitacora_OE2.docx (mismo formato que las actividades anteriores)."""
import sys, shutil, docx
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
shutil.copy(F, sys.argv[1])
d = docx.Document(F)
assert not any("Actividad 5" in p.text for p in d.paragraphs), "La Actividad 5 ya existe"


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


H("Fase 2 — Preparación de los datos", 1)
H("Actividad 5 — Protocolo de deduplicación y de conflictos de etiqueta", 2)
B("Propósito. ", "Definir qué imágenes de los nueve datasets entran al corpus y con qué etiqueta, de modo que cada radiografía "
  "cuente una sola vez, que ninguna radiografía con etiquetas contradictorias llegue al entrenamiento y que las copias de una "
  "misma radiografía (o del mismo paciente) no puedan quedar en particiones distintas.")
B("Procedimiento. ", "Se preparó el notebook protocoloDeduplicacion, que no necesita GPU. Parte de los índices auditados de la "
  "Actividad 2 y de los embeddings de la Actividad 3, y solo descarga las imágenes de Zenodo y Mendeley de rodilla. El "
  "resultado es un manifiesto con una fila por imagen (manifiesto_dedup.csv) que registra su grupo, su representante, su "
  "etiqueta final y la decisión tomada con su motivo. No se borra ningún archivo: las actividades siguientes leen el "
  "manifiesto.")
B("Unidad. ", "La radiografía distinta, es decir, el grupo de duplicados confirmados de la auditoría. En Kaggle la unidad es "
  "la rodilla y la partición se agrupa por paciente, porque sus duplicados por píxeles eran la rodilla izquierda y la derecha "
  "espejadas.")
B("Copias con giro arbitrario y zoom. ", "La búsqueda de la auditoría solo prueba las 8 rotaciones y espejos, y en Zenodo hay "
  "copias giradas en cualquier ángulo y ampliadas. Entre todas las radiografías distintas de Zenodo y Mendeley se buscaron "
  "copias girando de −44° a +44° (cada 4°, sobre las 8 rotaciones y espejos) y ampliando hasta 1,5 veces, comparando el centro "
  "de la imagen a 48×48 y confirmando a 128×128 con el ángulo y el zoom afinados. Como referencia se usó un modelo nulo: la "
  "misma búsqueda entre radiografías distintas de Mendeley (mediana 0,949; percentil 99, 0,977; máximo 0,983). Se considera "
  "copia lo que supera el percentil 99 del nulo (0,977). Primero se probó un umbral de 0,985, por encima del máximo del nulo; "
  "la revisión visual mostró que los pares entre 0,977 y 0,985 también eran copias, y por debajo de 0,977 radiografías "
  "distintas.")
B("Casi-duplicados. ", "Las imágenes con un vecino de correlación entre 0,92 y 0,97 no se fusionan, pero se obligan a quedar "
  "en la misma partición junto a su vecino más parecido (por embeddings). Lo mismo se previó para los pares sospechosos entre "
  "datasets de cadera y de mandíbula.")
B("Representante. ", "De cada radiografía entra una sola imagen, elegida con una regla fija: el dataset original antes que el "
  "derivado (Mendeley antes que Zenodo); en DENTEX, el subconjunto con la anotación más completa; un nombre de archivo que no "
  "indique aumentación ni exportación de Roboflow; sin las esquinas de relleno de un giro; la mayor resolución; y, si sigue el "
  "empate, la ruta en orden alfabético. Las copias aumentadas no entran; el aumento de datos se hará de forma controlada en la "
  "Actividad 8.")
B("Conflictos de etiqueta. ", "Si las imágenes de una misma radiografía tienen etiquetas distintas, se excluye la radiografía "
  "completa. No hay una referencia clínica (DXA o T-score) para decidir cuál es la correcta, y votar por mayoría no sirve, "
  "porque las copias de un mismo archivo no son evidencias independientes. En DENTEX los diagnósticos son por diente y se "
  "unen los de todas las copias; una radiografía sin anotación de diagnóstico queda como desconocida, no como sana.")
B("Otras exclusiones. ", "Se excluye auto_test de Kaggle (1 526 recortes de 811 pacientes que ya están en test). Los "
  "datasets sin etiqueta se deduplican y entran como material sin etiqueta.")

H("Resultados por dataset", 3)
Pn("Decisión del protocolo para cada imagen. Grupos de partición: unidades que deben quedar juntas al repartir el corpus "
   "(copias, casi-duplicados y, en Kaggle, paciente).")
cols = ["Dataset", "Imágenes", "Conservadas", "Excluidas por duplicado", "Excluidas por conflicto",
        "Excluidas por redundancia", "Grupos de partición"]
rows = [
    ["Rodilla — Zenodo 20053147", "5 400", "1 410", "2 441", "1 549", "—", "1 410"],
    ["Rodilla — Mendeley fxjm8fb6mw", "239", "152", "8", "79", "—", "152"],
    ["Rodilla — Kaggle KL", "9 786", "8 260", "—", "—", "1 526", "4 130 pacientes"],
    ["Cadera — FracAtlas", "337", "332", "5", "—", "—", "230"],
    ["Cadera — Mendeley zm6bxzhmfz", "140", "140", "—", "—", "—", "58"],
    ["Cadera — PelviXNet", "150", "150", "—", "—", "—", "150"],
    ["Mandíbula — Mendeley hxt48yk462", "116", "115", "1", "—", "—", "115"],
    ["Mandíbula — Mendeley 73n3kz2k4k", "275", "149", "126", "—", "—", "143"],
    ["Mandíbula — DENTEX", "3 653", "2 716", "937", "—", "—", "2 654"],
    ["Total", "20 096", "13 424", "3 518", "1 628", "1 526", "—"],
]
tabla(cols, rows, [2350, 1000, 1150, 1300, 1300, 1300, 1250])

H("Resultados — Rodilla", 3)
B("Zenodo contiene todas las radiografías de Mendeley. ", "La búsqueda con giro y zoom encontró 1 193 enlaces de copia entre "
  "Zenodo y Mendeley: todas las radiografías de Mendeley tienen copias en Zenodo, giradas, ampliadas o espejadas. También "
  "encontró 4 549 enlaces de copia dentro de Zenodo, con lo que sus 3 394 radiografías distintas según la auditoría se "
  "reducen a 1 674. El grupo más grande reúne 43 imágenes de una misma radiografía.")
B("Conflictos de etiqueta. ", "112 radiografías aparecen con etiquetas distintas: 62 entre Mendeley y sus copias de Zenodo y "
  "50 solo dentro de Zenodo. Las combinaciones son osteopenia y osteoporosis (56), normal y osteoporosis (36), normal y "
  "osteopenia (15) y las tres clases (5). Se excluyen completas: 1 549 archivos de Zenodo y 79 de Mendeley.")
B("Kaggle. ", "Se conservan las 8 260 rodillas de 4 130 pacientes, sin conflictos de etiqueta. Sus particiones originales no "
  "tienen fuga entre pacientes.")
Pn("Corpus de rodilla con etiqueta de osteoporosis después del protocolo (radiografías distintas):")
tabla(["Clase", "Zenodo", "Mendeley", "Total"],
      [["Normal", "624", "28", "652"], ["Osteopenia", "226", "86", "312"], ["Osteoporosis", "560", "38", "598"],
       ["Total", "1 410", "152", "1 562"]],
      [2400, 1600, 1600, 1600])

H("Resultados — Cadera", 3)
B("FracAtlas. ", "Se excluyen 5 duplicados y quedan 332 radiografías. Sus 119 casi-duplicados se agrupan para la partición "
  "(230 grupos), y 13 de esos grupos estaban repartidos entre particiones originales distintas.")
B("Mendeley zm6bxzhmfz y PelviXNet. ", "No tienen duplicados. Los 104 casi-duplicados de Mendeley zm6bxzhmfz forman 58 grupos "
  "de partición (el mayor con 10 radiografías), lo que confirma que es una fuente muy homogénea.")
B("Entre datasets. ", "Ningún par de imágenes de dos datasets de cadera supera la similitud que tienen las imágenes de cada "
  "dataset entre sí.")

H("Resultados — Mandíbula", 3)
B("Mendeley 73n3kz2k4k. ", "Se excluyen 126 copias y quedan 149 radiografías: la parte Secondpart es una exportación de "
  "Roboflow de la parte 1 y la tercera parte repite casi por completo a la segunda. Se conserva el archivo original de la parte 1 y, en la otra "
  "serie, el de mayor resolución. Se registró el lote de cada imagen (partes 1 y Secondpart frente a partes 2 y 3) para "
  "comprobar en la Actividad 6 si la separación entre partes se debe al equipo.")
B("DENTEX. ", "Se excluyen 937 copias entre subconjuntos y quedan 2 716 radiografías; 678 tienen diagnósticos y 2 038 quedan "
  "como desconocidas. 650 grupos estaban repartidos entre subconjuntos distintos.")
B("Mendeley hxt48yk462. ", "Se excluye 1 duplicado y quedan 115 radiografías.")
B("Entre datasets. ", "No hay pares sospechosos. El más parecido, entre 73n3kz2k4k y DENTEX (similitud de 0,994), queda por "
  "debajo de la similitud que tienen las radiografías de cada uno de esos datasets entre sí (0,998).")

H("Observaciones", 3)
B("Zenodo y Mendeley. ", "Zenodo 20053147 no es un dataset independiente de Mendeley fxjm8fb6mw: incluye todas sus "
  "radiografías, aumentadas muchas veces y algunas con otra clase, además de radiografías de origen no declarado. De sus "
  "5 400 archivos quedan 1 410 radiografías propias y sin conflicto.")
B("Etiqueta de osteoporosis. ", "El corpus con esta etiqueta se reduce a 1 562 radiografías que, en la práctica, vienen de una "
  "sola fuente. Osteopenia es la clase más afectada por la exclusión (312 radiografías), lo que habrá que tener en cuenta al "
  "balancear el corpus en la Actividad 7.")
B("Particiones originales. ", "Zenodo, FracAtlas, 73n3kz2k4k y DENTEX traían copias o casi-duplicados repartidos entre "
  "particiones. Las particiones se rehacen en la Actividad 7 por grupo de partición; las de Kaggle se pueden mantener.")
B("Límites del método. ", "La búsqueda por correlación no detecta copias con recortes mayores a 1,5 veces o con cambios fuertes "
  "de brillo, y alguna copia puede quedar justo por debajo del umbral. Fuera de rodilla, el vecino de cada casi-duplicado se "
  "eligió por embeddings y solo se usa para la partición.")
d.save(F)
print("Actividad 5 agregada: parrafos", len(d.paragraphs), "| tablas", len(d.tables))
