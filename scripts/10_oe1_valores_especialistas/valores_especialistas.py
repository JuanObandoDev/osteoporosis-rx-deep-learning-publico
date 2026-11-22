"""Precisa los valores del desempeño de los especialistas en la Actividad 1 del OE1: tabla resumen con IC95 o DE,
ficha de extracción con las cifras textuales y su ubicación, dos fuentes nuevas (C26, C27), viñetas, matriz (A3) y
párrafo de la redacción formal (A4). Escribe además documentos/oe1/especialistas_valores.csv.
Uso: python valores_especialistas.py <Bitacora_OE1.docx> <salida.csv>"""
import copy, csv, sys
import docx
from docx.shared import Pt, Inches
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
RUTA, CSV = sys.argv[1], sys.argv[2]
d = docx.Document(RUTA)
P = d.paragraphs
T = d.tables[0]
assert T.rows[0].cells[0].text == "Región y tarea"
NOTA = [p for p in P if p.text.startswith("* Calculada por nosotros")][0]

# ------------------------------------------------------------------ tabla resumen
filas = [
    ["Rodilla — baja masa ósea", "Sin estudios con especialistas en radiografía de rodilla", "—", "—", "—", "—", "—", "—", "—", "—"],
    ["Referencia cercana: osteopenia en radiografía de columna", "9 lectores sin criterios ni entrenamiento específico, frente a DXA [C1]",
     "100 pacientes", "—", "—", "—", "—", "—", "—", "— (kappa con DXA 0,347–0,555)"],
    ["", "4 radiólogos musculoesqueléticos frente a DXA, radiografía convencional [C25]", "128 (0,64†)", "0,86", "0,36", "0,68",
     "0,610*", "0,775*", "0,255*", "—"],
    ["", "Los mismos lectores, radiografía digital [C25]", "158 (0,68†)", "0,72", "0,47", "0,64", "0,595*", "0,731*", "0,187*", "—"],
    ["Cadera — fractura en radiografía AP de pelvis", "2 radiólogos y 4 ortopedistas [C18]", "100 (0,50)", "0,993 (0,982–1,000)",
     "0,877 (0,815–0,938)", "0,935*", "0,935*", "0,939*", "0,876*", "—"],
    ["", "15 médicos de primer contacto [C18]", "100 (0,50)", "0,956 (0,936–0,976)", "0,822 (0,762–0,883)", "0,889*", "0,889*",
     "0,896*", "0,785*", "—"],
    ["", "5 ortopedistas, fractura intertrocantérea [C19]", "3 346 (0,53)", "0,883 (0,833–0,928)", "0,968 (0,951–0,984)",
     "0,922 (0,892–0,949)", "0,925*", "0,924*", "0,850*", "—"],
    ["", "Clínicos, metaanálisis de fracturas (todas las regiones), prueba interna [C20]", "Agrupado", "0,91 (0,85–0,95)",
     "0,92 (0,89–0,92)", "—", "0,915*", "—", "—", "—"],
    ["", "Clínicos, mismo metaanálisis, prueba externa [C20]", "Agrupado", "0,94 (0,90–0,96)", "0,94 (0,91–0,95)", "—", "0,940*",
     "—", "—", "—"],
    ["Mandíbula — baja masa ósea (cortical mandibular) en panorámica", "27 odontólogos generales sin entrenamiento, frente a DXA "
     "lumbar / de cuello femoral [C26]", "100 mujeres posmenopáusicas", "0,77 / 0,75", "0,40 / 0,39", "—", "0,585* / 0,570*", "—",
     "—", "—"],
    ["Mandíbula — pérdida ósea periodontal en panorámica", "6 odontólogos [C21]", "2 001 segmentos; 1 635 por pliegue (0,45)",
     "0,92 (DE 0,02)", "0,63 (DE 0,14)", "0,76 (DE 0,06)", "0,775*", "0,78 (DE 0,04)", "0,563*", "0,77 (DE 0,06)"],
    ["Mandíbula — lesión periapical en panorámica", "24 cirujanos maxilofaciales [C22]", "102 panorámicas", "0,51 (DE 0,14)", "—",
     "—", "—", "0,587*", "—", "—"],
    ["", "Observadores frente a tomografía de haz cónico [C23][C27]", "1 508 dientes (0,64†)", "0,28", "1,00", "0,54", "0,640*",
     "0,437*", "0,351*", "0,84"],
]
cab_ficha = ["Fuente", "Lectores", "Estándar de referencia", "Cifras tal como las publica el estudio", "Ubicación"]
ficha = [
    ["[C1] Jergas 1994", "9 lectores, decisión binaria sin criterios ni entrenamiento", "DXA PA lumbar (DMO < 0,83 g/cm²)",
     "Kappa lector–DXA 0,347 a 0,555; kappa entre pares de lectores 0,458 a 0,691; acuerdo completo de los 9 en 43 de 100 pacientes",
     "Resumen"],
    ["[C25] Wagner 2005", "4 radiólogos musculoesqueléticos con experiencia, ciegos a la DXA y a la edad",
     "DXA (T < −1, OMS); se excluyen fracturas vertebrales previas",
     "Sens./espec. 86 %/36 % (convencional) y 72 %/47 % (digital); exactitud 68 % y 64 %; acuerdo entre observadores 73 % y 35 %",
     "Resumen"],
    ["[C18] Cheng 2019", "21 lectores: 6 expertos (2 radiólogos, 4 ortopedistas) y 15 médicos de primer contacto",
     "Diagnóstico confirmado; 100 radiografías AP de pelvis de 2017",
     "Expertos: sens. 99,3 % (IC95 98,2–100), espec. 87,7 % (81,5–93,8). Primer contacto: sens. 95,6 % (93,6–97,6; rango 84–100), "
     "espec. 82,2 % (76,2–88,3; rango 46–94)", "Resultados, párrafo de la Fig. 2"],
    ["[C19] Urakawa 2019", "5 ortopedistas", "Diagnóstico de fractura intertrocantérea; excluye seudoartrosis y objetos artificiales",
     "Exactitud 92,2 % (IC95 89,2–94,9), sens. 88,3 % (83,3–92,8), espec. 96,8 % (95,1–98,4); 1 773 con fractura y 1 573 sin fractura",
     "Resumen"],
    ["[C20] Kuo 2022", "Clínicos de 42 estudios (37 en radiografía, 5 en TC)", "El de cada estudio",
     "Prueba interna: sens. 91 % (IC95 85–95), espec. 92 % (89–92). Prueba externa: sens. 94 % (90–96), espec. 94 % (91–95)",
     "Resumen"],
    ["[C26] Nakamoto 2003", "27 odontólogos generales sin entrenamiento previo", "DXA lumbar y de cuello femoral (normal frente a "
     "osteopenia u osteoporosis)", "Sens. 77 % y espec. 40 % (DXA lumbar); 75 % y 39 % (cuello femoral)", "Resumen"],
    ["[C21] Krois 2019", "6 odontólogos con experiencia", "Pérdida ósea medida en la panorámica (umbral 20 %)",
     "Exactitud 0,76 ± 0,06; AUC 0,77 ± 0,06; F1 0,78 ± 0,04; sens. 0,92 ± 0,02; espec. 0,63 ± 0,14; VPP 0,68 ± 0,07; VPN 0,90 ± 0,02; "
     "prevalencia 0,45", "Tabla 2 (caso base)"],
    ["[C22] Endres 2020", "24 cirujanos maxilofaciales (13 residentes y 11 especialistas)",
     "Examen clínico y radiográfico del cirujano tratante (102 pacientes)", "VPP 0,69 ± 0,13; sensibilidad (TPR) 0,51 ± 0,14",
     "Resumen; sección 3.1 y Tabla 2"],
    ["[C23] Estrela 2008", "Observadores del estudio", "Tomografía de haz cónico (CBCT)",
     "Panorámica: sens. 0,28 y AUC 0,84 (resumen); exactitud 54 %, espec. 100 %, VPP 99 %, VPN 44 % (reportadas en el original)",
     "Resumen; Tabla 4 de [C27]"],
]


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


plantilla = copy.deepcopy(T.rows[1]._tr)
for r in list(T.rows)[1:]:
    T._tbl.remove(r._tr)
for f in filas:
    T._tbl.append(copy.deepcopy(plantilla))
    for j, v in enumerate(f):
        poner(T.rows[-1].cells[j], v, False)
anchos = [1.0, 1.4, 0.8, 0.62, 0.62, 0.5, 0.48, 0.42, 0.4, 0.55]
for x, a in zip(T._tbl.tblGrid.findall(qn("w:gridCol")), anchos):
    x.set(qn("w:w"), str(int(a * 1440)))
for fila in T.rows:
    for c, a in zip(fila.cells, anchos):
        c.width = Inches(a)


def texto_parrafo(p, partes):
    """Rehace las corridas de un párrafo sin campos: [(texto, negrita), ...] con el formato de la primera corrida."""
    assert "fldChar" not in p._p.xml and "instrText" not in p._p.xml
    rpr = p.runs[0]._r.find(qn("w:rPr"))
    for r in p._p.findall(qn("w:r")) + p._p.findall(qn("w:hyperlink")):
        p._p.remove(r)
    for t, b in partes:
        r = p.add_run(t)
        if rpr is not None:
            r._r.insert(0, copy.deepcopy(rpr))
        r.bold = b


texto_parrafo(NOTA, [("* Calculada por nosotros a partir de los datos publicados (ver Procedimiento). † Prevalencia deducida de la "
                      "exactitud, la sensibilidad y la especificidad publicadas. Entre paréntesis, el IC95 que publica el estudio; "
                      "DE: desviación estándar entre lectores. Sens.: sensibilidad; Espec.: especificidad; Exact.: exactitud; "
                      "Exact. bal.: exactitud balanceada. Ningún estudio reporta el AUC-PR de los lectores humanos.", False)])

# ------------------------------------------------------------------ ficha de extracción (nueva tabla tras la nota)
viñeta = [p for p in P if p.text.startswith("Procedimiento.")][0]
p_ficha = copy.deepcopy(viñeta._p)
NOTA._p.addnext(p_ficha)
p_ficha = docx.text.paragraph.Paragraph(p_ficha, NOTA._parent)
texto_parrafo(p_ficha, [("Ficha de extracción.", True), (" Para que cada cifra se pueda rastrear, la tabla siguiente transcribe "
                         "los valores tal como los publica cada estudio, con sus intervalos o desviaciones, quiénes leyeron, "
                         "contra qué estándar y en qué parte del artículo aparecen. Los valores de la tabla anterior se toman de "
                         "aquí; los marcados con * o † son los únicos que calculamos nosotros.", False)])
tf = copy.deepcopy(T._tbl)
p_ficha._p.addnext(tf)
tf = docx.table.Table(tf, NOTA._parent)
for r in list(tf.rows)[2:]:
    tf._tbl.remove(r._tr)
for tr in [r._tr for r in tf.rows]:
    for tc in tr.findall(qn("w:tc"))[len(cab_ficha):]:
        tr.remove(tc)
for gc in tf._tbl.tblGrid.findall(qn("w:gridCol"))[len(cab_ficha):]:
    tf._tbl.tblGrid.remove(gc)
anchos_f = [0.85, 1.35, 1.25, 2.55, 0.9]
for x, a in zip(tf._tbl.tblGrid.findall(qn("w:gridCol")), anchos_f):
    x.set(qn("w:w"), str(int(a * 1440)))
for j, h in enumerate(cab_ficha):
    poner(tf.rows[0].cells[j], h, True)
pl = copy.deepcopy(tf.rows[1]._tr)
tf._tbl.remove(tf.rows[1]._tr)
for f in ficha:
    tf._tbl.append(copy.deepcopy(pl))
    for j, v in enumerate(f):
        poner(tf.rows[-1].cells[j], v, False)
for fila in tf.rows:
    for c, a in zip(fila.cells, anchos_f):
        c.width = Inches(a)

# ------------------------------------------------------------------ viñetas
def viñeta_(inicio, titulo, texto):
    p = [p for p in d.paragraphs if p.text.startswith(inicio)][0]
    texto_parrafo(p, [(titulo + " ", True), (texto, False)])


viñeta_("Procedimiento.", "Procedimiento.",
        "Buscamos en PubMed y en los textos completos de PubMed Central estudios con lectores humanos (radiólogos, ortopedistas, "
        "médicos de urgencias, odontólogos o cirujanos maxilofaciales) que leyeran radiografías convencionales en esas tareas con "
        "un estándar de referencia, y extrajimos sensibilidad, especificidad, exactitud, valores predictivos, AUC-ROC, kappa, "
        "tamaño de la muestra y prevalencia. Cotejamos cada cifra con el texto del artículo (resumen, resultados o tablas) y "
        "anotamos dónde aparece. Las métricas que los estudios no reportan (exactitud balanceada, F1 y MCC) las calculamos solo "
        "cuando su definición lo permite con los datos publicados: la exactitud balanceada con la sensibilidad y la especificidad; "
        "el F1 con el valor predictivo positivo y la sensibilidad; y el F1 y el MCC con la sensibilidad, la especificidad y la "
        "prevalencia de la muestra, declarada o deducida de la exactitud publicada. El AUC-PR no se puede derivar sin la curva y "
        "ningún estudio lo reporta para lectores humanos.")
viñeta_("Rodilla.", "Rodilla.",
        "Tras una búsqueda ampliada (16 cadenas en PubMed y búsqueda web) no encontramos estudios que midan el desempeño de "
        "especialistas al leer osteopenia u osteoporosis en radiografías de rodilla frente a DXA. La referencia más cercana es la "
        "lectura de osteopenia en radiografía de columna: un acuerdo débil a moderado con la DXA (kappa 0,347–0,555) [C1] y, en "
        "cuatro radiólogos musculoesqueléticos, una sensibilidad de 0,86 con especificidad de 0,36 y exactitud de 0,68 en "
        "radiografía convencional, y de 0,72, 0,47 y 0,64 en radiografía digital [C25]; es decir, los especialistas detectan bien "
        "la baja masa ósea pero la sobrediagnostican (MCC 0,19–0,26). Los estudios sobre radiografía de rodilla que encontramos "
        "evalúan algoritmos o índices medidos, no la lectura de especialistas, y un estudio con 25 ortopedistas muestra que la "
        "pérdida de densidad ósea solo se estima con exactitud a simple vista cuando es mínima o muy grande [C24]. Es un vacío de "
        "la literatura: la lectura de especialistas en rodilla tendrá que medirse en el propio estudio (OE3).")
viñeta_("Cadera.", "Cadera.",
        "Es la tarea con más evidencia. Los radiólogos y ortopedistas alcanzan una sensibilidad de 0,993 (IC95 0,982–1,000) y una "
        "especificidad de 0,877 (0,815–0,938) en radiografías AP de pelvis [C18], y los ortopedistas, en fracturas "
        "intertrocantéreas, 0,883 (0,833–0,928) y 0,968 (0,951–0,984) con una exactitud de 0,922 (0,892–0,949) [C19]. Los médicos "
        "de primer contacto quedan por debajo en especificidad (0,822; 0,762–0,883) [C18], y el metaanálisis de fracturas en todas "
        "las regiones sitúa a los clínicos en 0,91 de sensibilidad y 0,92 de especificidad en prueba interna, y 0,94 y 0,94 en "
        "prueba externa [C20]. Con la prevalencia declarada, la exactitud balanceada de los expertos es de 0,925 a 0,935, el F1 de "
        "0,92 a 0,94 y el MCC de 0,85 a 0,88.")
viñeta_("Mandíbula.", "Mandíbula.",
        "El desempeño es claramente menor y más variable. Para la baja masa ósea, 27 odontólogos generales que leen la cortical "
        "mandibular en panorámicas detectan 0,75–0,77 de las mujeres con DXA baja, pero con una especificidad de solo 0,39–0,40 "
        "[C26]. En la pérdida ósea periodontal, seis odontólogos tienen alta sensibilidad (0,92; DE 0,02) y baja especificidad "
        "(0,63; DE 0,14), con exactitud 0,76, F1 0,78 y AUC-ROC 0,77 [C21]. En la lesión periapical, 24 cirujanos maxilofaciales "
        "detectan en promedio la mitad de las lesiones (sensibilidad 0,51; DE 0,14) con un valor predictivo positivo de 0,69 "
        "[C22], y frente a la tomografía de haz cónico la panorámica identifica solo el 28 % de las lesiones, con especificidad de "
        "1,00 y exactitud de 0,54, aunque el ordenamiento de los casos alcanza un AUC-ROC de 0,84 [C23][C27].")
viñeta_("Implicación para la hipótesis.", "Implicación para la hipótesis.",
        "Los desenlaces primarios de la hipótesis son la sensibilidad y la especificidad por región. La literatura los reporta "
        "juntos y con intervalo de confianza solo en cadera (sensibilidad 0,88–0,99 y especificidad 0,82–0,97 en especialistas); "
        "en mandíbula los reporta para la baja masa ósea, la pérdida ósea periodontal y la lesión periapical, con sensibilidades "
        "de 0,28 a 0,92 y especificidades de 0,39 a 1,00, y en rodilla no hay referencia publicada (en columna, sensibilidad "
        "0,72–0,86 y especificidad 0,36–0,47). Estas cifras justifican el margen de no inferioridad de 0,05 —es menor que la "
        "variación entre estudios de una misma región— y muestran que el patrón de los especialistas en las tareas de baja masa "
        "ósea es de alta sensibilidad y baja especificidad. Como las muestras, los lectores y los estándares de referencia "
        "difieren entre estudios, la comparación formal tiene que hacerse con lectores propios sobre las mismas imágenes de "
        "prueba (OE3), y estas cifras sirven como marco de referencia del desempeño esperado.")

# ------------------------------------------------------------------ fuentes nuevas
c25 = [p for p in d.paragraphs if p.text.startswith("[C25]")][0]
for texto in reversed([
        "[C26] T. Nakamoto et al., «Dental panoramic radiograph as a tool to detect postmenopausal women with low bone mineral "
        "density: untrained general dental practitioners' diagnostic performance», Osteoporosis International, vol. 14, n.º 8, "
        "pp. 659-664, 2003. https://doi.org/10.1007/s00198-003-1419-y",
        "[C27] G. Stera et al., «Diagnostic accuracy of periapical radiography and panoramic radiography in the detection of apical "
        "periodontitis: a systematic review and meta-analysis», La Radiologia Medica, vol. 129, n.º 11, pp. 1682-1695, 2024. "
        "https://doi.org/10.1007/s11547-024-01882-z"]):
    el = copy.deepcopy(c25._p)
    c25._p.addnext(el)
    texto_parrafo(docx.text.paragraph.Paragraph(el, c25._parent), [(texto, False)])

# ------------------------------------------------------------------ matriz (A3) y redacción formal (A4)
m = d.tables[2]
celda = m.rows[-1].cells[2]
assert m.rows[-1].cells[1].text.startswith("Desempeño de los especialistas")
poner(celda, "Cadera: sensibilidad 0,883–0,993 y especificidad 0,822–0,968 [C18][C19][C20]; mandíbula: sensibilidad 0,28–0,92 y "
      "especificidad 0,39–1,00 [C21][C22][C23][C26]; rodilla: sin estudios con especialistas; en columna, sensibilidad 0,72–0,86, "
      "especificidad 0,36–0,47 y kappa con DXA 0,347–0,555 [C1][C25]", False)
celda.paragraphs[0].runs[0].font.size = None
pa = [p for p in d.paragraphs if p.text.startswith("En las tareas que resuelven los modelos")][0]
texto_parrafo(pa, [(
    "En las tareas que resuelven los modelos, la literatura muestra que la lectura de especialistas es muy precisa en la fractura "
    "de cadera (sensibilidad de 0,883 a 0,993 y especificidad de 0,877 a 0,968 en radiólogos y ortopedistas) [C18][C19][C20], "
    "bastante menos en la mandíbula, donde los odontólogos detectan la baja masa ósea con especificidad de 0,39 a 0,40 [C26], la "
    "pérdida ósea periodontal con especificidad de 0,63 [C21] y entre el 28 % y el 51 % de las lesiones periapicales [C22][C23], "
    "y que no existe una referencia publicada para la lectura de osteopenia en radiografías de rodilla; en columna, los "
    "radiólogos alcanzan sensibilidad de 0,72 a 0,86 con especificidad de 0,36 a 0,47 [C1][C25]. Estos valores son el marco de "
    "referencia del desempeño esperado de los especialistas frente al cual se interpretarán los modelos.", False)])

d.save(RUTA)

with open(CSV, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Región y tarea", "Estudio y lectores", "Muestra (prevalencia)", "Sens.", "Espec.", "Exact.", "Exact. bal.", "F1",
                "MCC", "AUC-ROC"])
    reg = ""
    for fl in filas:
        reg = fl[0] or reg
        w.writerow([reg] + fl[1:])
    w.writerow([])
    w.writerow(cab_ficha)
    w.writerows(ficha)
print("ok", len(T.rows), len(tf.rows))
