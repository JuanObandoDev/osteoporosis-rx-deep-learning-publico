"""Complementa la Actividad 1 del OE1 con el desempeño de los especialistas en las tareas del estudio (C18–C24),
agrega una fila a la matriz (Actividad 3) y un párrafo a la redacción formal (Actividad 4)."""
import copy, sys
import docx
from docx.shared import Pt, Inches
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
RUTA = sys.argv[1]
d = docx.Document(RUTA)
P = d.paragraphs
assert P[16].text.startswith("[C6]") and P[17].text.startswith("Actividad 2")
ANCLA = P[17]
M_H2, M_BUL = P[10], P[7]
M_NOR = [p for p in P if p.style.name == "Normal" and p.text.startswith("Abordamos")][0]


def nuevo(modelo, partes):
    el = copy.deepcopy(modelo._p)
    for r in el.findall(qn("w:r")) + el.findall(qn("w:hyperlink")):
        el.remove(r)
    ANCLA._p.addprevious(el)
    p = docx.text.paragraph.Paragraph(el, ANCLA._parent)
    rpr = modelo.runs[-1]._r.find(qn("w:rPr")) if modelo.runs else None
    for texto, negrita in partes:
        r = p.add_run(texto)
        if rpr is not None:
            r._r.insert(0, copy.deepcopy(rpr))
        r.bold = negrita
    return p


h2 = lambda t: nuevo(M_H2, [(t, False)])
bul = lambda tit, t: nuevo(M_BUL, [(tit + " ", True), (t, False)])

h2("Desempeño de los especialistas en las tareas del estudio")
bul("Propósito.", "Las cifras de la QCT frente a la DXA [C3] describen otro método de imagen, no la lectura de una radiografía "
    "por un especialista. Para contrastar la hipótesis del estudio necesitamos el desempeño que la literatura reporta para "
    "especialistas que leen radiografías en las mismas tareas que resuelven los modelos: baja masa ósea en radiografía de "
    "rodilla, fractura de cadera o pelvis en radiografía anteroposterior y lesión ósea (periodontitis apical o pérdida ósea) "
    "en radiografía panorámica.")
bul("Procedimiento.", "Buscamos en PubMed y en los textos completos de PubMed Central estudios con lectores humanos "
    "(radiólogos, ortopedistas, médicos de urgencias, odontólogos o cirujanos maxilofaciales) que leyeran radiografías "
    "convencionales en esas tareas con un estándar de referencia, y extrajimos sensibilidad, especificidad, exactitud, "
    "valores predictivos, AUC-ROC, kappa, tamaño de la muestra y prevalencia. Las métricas que los estudios no reportan "
    "(exactitud balanceada, F1 y MCC) las calculamos solo cuando su definición lo permite con los datos publicados: la "
    "exactitud balanceada con la sensibilidad y la especificidad; el F1 con el valor predictivo positivo y la sensibilidad; "
    "y el F1 y el MCC con la sensibilidad, la especificidad y la prevalencia declarada de la muestra. El AUC-PR no se puede "
    "derivar sin la curva y ningún estudio lo reporta para lectores humanos.")

# ------------------------------------------------------------------ tabla
cab = ["Región y tarea", "Estudio y lectores", "Muestra (prevalencia)", "Sens.", "Espec.", "Exact.", "Exact. bal.", "F1",
       "MCC", "AUC-ROC"]
filas = [
    ["Rodilla — baja masa ósea", "Sin estudios con especialistas en radiografía de rodilla", "—", "—", "—", "—", "—", "—", "—", "—"],
    ["Referencia cercana: osteopenia en radiografía de columna", "9 lectores frente a DXA [C1]", "—", "—", "—", "—", "—", "—", "—",
     "—  (kappa con DXA 0,347–0,555)"],
    ["Cadera — fractura en radiografía AP de pelvis", "2 radiólogos y 4 ortopedistas [C18]", "100 (0,50)", "0,993", "0,877",
     "0,935*", "0,935*", "0,939*", "0,876*", "—"],
    ["", "15 médicos de primer contacto [C18]", "100 (0,50)", "0,956", "0,822", "0,889*", "0,889*", "0,896*", "0,785*", "—"],
    ["", "5 ortopedistas, fractura intertrocantérea [C19]", "3 346 (0,53)", "0,883", "0,968", "0,922", "0,925*", "0,924*",
     "0,850*", "—"],
    ["", "Clínicos, metaanálisis de fracturas (todas las regiones) [C20]", "Agrupado", "0,91–0,94", "0,92–0,94", "—",
     "0,915–0,940*", "—", "—", "—"],
    ["Mandíbula — pérdida ósea periodontal en panorámica", "6 odontólogos [C21]", "2 001 segmentos dentales", "0,92", "0,63",
     "0,76", "0,775*", "—", "—", "—"],
    ["Mandíbula — lesión periapical en panorámica", "24 cirujanos maxilofaciales [C22]", "102 panorámicas", "0,51", "—", "—",
     "—", "0,587*", "—", "—"],
    ["", "Observadores frente a tomografía de haz cónico [C23]", "1 508 dientes", "0,28", "—", "—", "—", "—", "—", "0,84"],
]
modelo_t = d.tables[0]
el = copy.deepcopy(modelo_t._tbl)
ANCLA._p.addprevious(el)
t = docx.table.Table(el, ANCLA._parent)
while len(t.rows) > 2:
    t._tbl.remove(t.rows[-1]._tr)
grid = t._tbl.tblGrid
anchos = [1.05, 1.35, 0.75, 0.42, 0.45, 0.45, 0.5, 0.42, 0.42, 0.62]
for tr in [r._tr for r in t.rows]:
    tcs = tr.findall(qn("w:tc"))
    while len(tcs) < len(cab):
        tcs[-1].addnext(copy.deepcopy(tcs[-1])); tcs = tr.findall(qn("w:tc"))
gcs = grid.findall(qn("w:gridCol"))
while len(gcs) < len(cab):
    gcs[-1].addnext(copy.deepcopy(gcs[-1])); gcs = grid.findall(qn("w:gridCol"))
for x, a in zip(gcs, anchos):
    x.set(qn("w:w"), str(int(a * 1440)))


def poner(celda, texto, negrita):
    p = celda.paragraphs[0]
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if p.runs:
        p.runs[0].text = texto
    else:
        p.add_run(texto)
    p.runs[0].bold = negrita
    p.runs[0].font.size = Pt(8)


for j, h in enumerate(cab):
    poner(t.rows[0].cells[j], h, True)
plantilla = copy.deepcopy(t.rows[1]._tr)
t._tbl.remove(t.rows[1]._tr)
for f in filas:
    t._tbl.append(copy.deepcopy(plantilla))
    for j, v in enumerate(f):
        poner(t.rows[-1].cells[j], v, False)
for fila in t.rows:
    for c, a in zip(fila.cells, anchos):
        c.width = Inches(a)

nuevo(M_NOR, [("* Calculada por nosotros a partir de los datos publicados (ver Procedimiento). Sens.: sensibilidad; Espec.: "
               "especificidad; Exact.: exactitud; Exact. bal.: exactitud balanceada. Ningún estudio reporta el AUC-PR de los "
               "lectores humanos.", False)])

bul("Rodilla.", "No encontramos estudios que midan el desempeño de especialistas al leer osteopenia u osteoporosis en "
    "radiografías de rodilla frente a DXA. La referencia más cercana es la lectura de osteopenia en radiografía de columna, "
    "con un acuerdo débil a moderado con la DXA (kappa 0,347–0,555) [C1], y un estudio con 25 ortopedistas que muestra que la "
    "pérdida de densidad ósea solo se estima con exactitud a simple vista cuando es mínima o muy grande [C24]. Es un vacío de "
    "la literatura: la lectura de especialistas en rodilla tendrá que medirse en el propio estudio (OE3).")
bul("Cadera.", "Es la tarea con más evidencia. Radiólogos y ortopedistas alcanzan una sensibilidad de 0,88 a 0,99 y una "
    "especificidad de 0,88 a 0,97 en la detección de fracturas de cadera [C18][C19]; los médicos de primer contacto quedan "
    "por debajo (especificidad 0,82) [C18], y el metaanálisis de fracturas en todas las regiones sitúa a los clínicos en "
    "0,91–0,94 de sensibilidad y 0,92–0,94 de especificidad [C20]. Con la prevalencia declarada, el F1 de los expertos es de "
    "0,92 a 0,94 y el MCC de 0,85 a 0,88.")
bul("Mandíbula.", "El desempeño es claramente menor y más variable. En la pérdida ósea periodontal los odontólogos tienen alta "
    "sensibilidad (0,92) pero baja especificidad (0,63) [C21]; en la lesión periapical, los cirujanos maxilofaciales detectan "
    "en promedio la mitad de las lesiones (sensibilidad 0,51, valor predictivo positivo 0,69) [C22], y en panorámica solo se "
    "identifica el 28 % de las lesiones que confirma la tomografía, aunque el ordenamiento de los casos alcanza un AUC-ROC de "
    "0,84 [C23].")
bul("Implicación para la hipótesis.", "La comparación entre los modelos y los especialistas solo puede apoyarse en la "
    "literatura en cadera y, con menos métricas, en mandíbula; en rodilla no hay referencia publicada. Además, casi ningún "
    "estudio reporta el AUC-ROC de los lectores, que es el desenlace primario de la hipótesis. Por eso la comparación formal "
    "tiene que hacerse con lectores propios sobre las mismas imágenes de prueba (OE3), y estas cifras sirven como marco de "
    "referencia del desempeño esperado.")

h2("Fuentes consultadas en esta actividad (complemento)")
for c in ["[C18] C.-T. Cheng et al., «Application of a deep learning algorithm for detection and visualization of hip fractures on plain pelvic radiographs», European Radiology, vol. 29, n.º 10, pp. 5469-5477, 2019. https://doi.org/10.1007/s00330-019-06167-y",
          "[C19] T. Urakawa et al., «Detecting intertrochanteric hip fractures with orthopedist-level accuracy using a deep convolutional neural network», Skeletal Radiology, vol. 48, n.º 2, pp. 239-244, 2019. https://doi.org/10.1007/s00256-018-3016-3",
          "[C20] R. Y. L. Kuo et al., «Artificial intelligence in fracture detection: a systematic review and meta-analysis», Radiology, vol. 304, n.º 1, pp. 50-62, 2022. https://doi.org/10.1148/radiol.211785",
          "[C21] J. Krois et al., «Deep learning for the radiographic detection of periodontal bone loss», Scientific Reports, vol. 9, art. 8495, 2019. https://doi.org/10.1038/s41598-019-44839-3",
          "[C22] M. G. Endres et al., «Development of a deep learning algorithm for periapical disease detection in dental radiographs», Diagnostics, vol. 10, n.º 6, art. 430, 2020. https://doi.org/10.3390/diagnostics10060430",
          "[C23] C. Estrela et al., «Accuracy of cone beam computed tomography and panoramic and periapical radiography for detection of apical periodontitis», Journal of Endodontics, vol. 34, n.º 3, pp. 273-279, 2008. https://doi.org/10.1016/j.joen.2007.11.023",
          "[C24] D. E. Garland et al., «Visual versus quantified digital radiographic determination of bone density», Contemporary Orthopaedics, vol. 26, n.º 6, pp. 591-595, 1993. PMID: 10148769"]:
    nuevo(P[11], [(c, False)])

# ------------------------------------------------------------------ matriz (Actividad 3) y redacción (Actividad 4)
m = [x for x in d.tables if x.rows[0].cells[0].text == "Dimensión"][0]
m._tbl.append(copy.deepcopy(m.rows[-1]._tr))
for c, v in zip(m.rows[-1].cells, ["Precisión", "Desempeño de los especialistas en las tareas del estudio",
                                    "Cadera: sensibilidad 0,88–0,99 y especificidad 0,82–0,97 [C18][C19][C20]; mandíbula: "
                                    "sensibilidad 0,28–0,92 y especificidad 0,63 [C21][C22][C23]; rodilla: sin estudios "
                                    "con especialistas; en columna, kappa con DXA 0,347–0,555 [C1][C24]"]):
    p = c.paragraphs[0]
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    p.runs[0].text = v
fin = [p for p in d.paragraphs if p.text.startswith("Una limitación de esta caracterización")][0]
el = copy.deepcopy(fin._p)
fin._p.addprevious(el)
pp = docx.text.paragraph.Paragraph(el, fin._parent)
for r in pp.runs[1:]:
    r._r.getparent().remove(r._r)
pp.runs[0].text = ("En las tareas que resuelven los modelos, la literatura muestra que la lectura de especialistas es muy precisa "
                   "en la fractura de cadera (sensibilidad de 0,88 a 0,99 y especificidad de 0,88 a 0,97 en radiólogos y "
                   "ortopedistas) [C18][C19][C20], bastante menos en las lesiones óseas de las panorámicas, donde se detecta "
                   "entre el 28 % y el 51 % de las lesiones periapicales [C22][C23] y la pérdida ósea con una especificidad de "
                   "0,63 [C21], y que no existe una referencia publicada para la lectura de osteopenia en radiografías de "
                   "rodilla [C1][C24]. Estos valores son el marco de referencia del desempeño esperado de los especialistas "
                   "frente al cual se interpretarán los modelos.")
d.save(RUTA)
print("ok")
