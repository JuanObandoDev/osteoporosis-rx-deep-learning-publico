"""Ajustes sobre la versión del informe editada por el usuario: atribución de imágenes, requerimientos de la aplicación
futura, columna de prototipado, nota de comprensión de los datos y Anexo G (protocolo de búsqueda del OE1)."""
import copy, sys
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

sys.stdout.reconfigure(encoding="utf-8")
RUTA = sys.argv[1]
d = docx.Document(RUTA)
P = d.paragraphs


def texto_celda(celda, texto, negrita=False):
    par = celda.paragraphs[0]
    for r in par.runs[1:]:
        r._r.getparent().remove(r._r)
    for extra in celda.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    if par.runs:
        par.runs[0].text = texto
        par.runs[0].bold = negrita
    else:
        r = par.add_run(texto); r.bold = negrita; r.font.size = Pt(8.5)


def fijar_anchos(tabla, pulgadas):
    gc = tabla._tbl.tblGrid.findall(qn("w:gridCol"))
    for x, w in zip(gc, pulgadas):
        x.set(qn("w:w"), str(int(w * 1440)))
    for fila in tabla.rows:
        for c, w in zip(fila.cells, pulgadas):
            c.width = Inches(w)


def agregar_fila(tabla, valores):
    nueva = copy.deepcopy(tabla.rows[-1]._tr)
    tabla.rows[-1]._tr.addnext(nueva)
    fila = tabla.rows[-1]
    for c, v in zip(fila.cells, valores):
        texto_celda(c, v)


def tabla_por_encabezado(inicio):
    for t in d.tables:
        if [c.text for c in t.rows[0].cells][:len(inicio)] == inicio:
            return t
    raise KeyError(inicio)


def parrafo_que_empieza(prefijo):
    for p in d.paragraphs:
        if p.text.startswith(prefijo) and not p.style.name.lower().startswith(("toc", "table of")):
            return p
    raise KeyError(prefijo)


def agregar_al_final(p, texto):
    p.add_run(texto)


# ------------------------------------------------------------ 1. atribución de las imágenes de los datasets
ATRIB = {"Una radiografía de Mendeley fxjm8fb6mw y siete": "imágenes de [30], [31]",
         "Zenodo 20053147: radiografías al azar": "imágenes de [30]",
         "Copias de una misma radiografía con etiquetas": "imágenes de [30], [31]",
         "Rodilla: lo que entra al modelo con cada geometría": "imágenes de [30], [31], [33]"}
hechas = 0
for i, p in enumerate(P):
    if p.style.name == "Pie de figura" and p.text.startswith("Fig."):
        for clave, atrib in ATRIB.items():
            if clave in p.text:
                f = P[i + 1]
                assert f.text.startswith("Fuente:") and f.text.endswith(")."), f.text
                r = f.runs[-1]
                assert r.text.endswith(")."), r.text
                r.text = r.text[:-1] + ", con " + atrib + "."
                hechas += 1
assert hechas == 4, hechas

# ------------------------------------------------------------ 2. comprensión de los datos en el OE2 (nota en el OE1)
p = parrafo_que_empieza("Fuentes de datos del negocio.")
agregar_al_final(p, " La revisión de esos datasets (fuentes, estructura, variables, volumen, calidad, consistencia, datos "
                    "faltantes, limitaciones y pertinencia) se realizó como comprensión de los datos, la segunda fase de "
                    "CRISP-DM, dentro del objetivo específico 2, y se presenta en la subsección IV-A.")
p = parrafo_que_empieza("Procedimiento. Buscamos en PubMed")
agregar_al_final(p, " El protocolo completo, con las cadenas de búsqueda registradas, la ficha de extracción y la "
                    "verificación de las referencias, se presenta en el Anexo G.")

# ------------------------------------------------------------ 3. requerimientos de la aplicación de software (prevista)
rf = tabla_por_encabezado(["ID", "Requerimiento", "Necesidad de origen (OE1)"])
agregar_fila(rf, ["RF-07", "Ofrecer una aplicación de software que permita cargar una radiografía, indicar la región y "
                  "consultar la clase, la probabilidad y el mapa de explicabilidad.",
                  "Oportunidad y carga laboral [12], [15]", "Aplicación de software (OE3 y OE4)",
                  "Previsto; se detallará desde el OE3"])
rnf = tabla_por_encabezado(["ID", "Atributo", "Requerimiento"])
agregar_fila(rnf, ["RNF-09", "Usabilidad", "La aplicación debe presentar el resultado de forma comprensible para el "
                   "especialista (clase, probabilidad, región y mapa de explicabilidad) y obtenerlo en pocos pasos.",
                   "Tiempo limitado en la consulta [12]", "Previsto (OE3 y OE4)"])
agregar_fila(rnf, ["RNF-10", "Disponibilidad", "Los pesos de los modelos, los umbrales y el corpus versionado deben estar "
                   "guardados y ser recuperables, y la aplicación debe poder ejecutarse en un equipo local sin depender "
                   "de servicios externos.", "Acceso limitado a DXA y a radiólogos en regiones periféricas [18]",
                   "Parcial: pesos, umbrales y corpus versionados; aplicación prevista"])
# párrafo después de la fuente de la tabla de no funcionales
fuente_rnf = rnf._tbl.getnext()
nota = copy.deepcopy(parrafo_que_empieza("La trazabilidad completa entre los factores")._p)
fuente_rnf.addnext(nota)
np_ = docx.text.paragraph.Paragraph(nota, parrafo_que_empieza("La trazabilidad completa entre los factores")._parent)
for r in np_.runs[1:]:
    r._r.getparent().remove(r._r)
np_.runs[0].text = ("Los requerimientos RF-07, RNF-09 y RNF-10 corresponden a una aplicación de software que permitirá "
                    "usar los modelos sobre radiografías nuevas. El proyecto contempla desarrollarla, pero su alcance, "
                    "su diseño y sus detalles se definirán a partir del objetivo específico 3 y, en lo que corresponde a "
                    "la explicabilidad, del objetivo específico 4; en esta fase quedan identificados y trazados a las "
                    "limitaciones del OE1, sin diseño ni desarrollo.")
ind = tabla_por_encabezado(["Objetivo", "Indicador", "Resultado"])
for fila in ind.rows:
    if fila.cells[1].text == "Requerimientos derivados":
        texto_celda(fila.cells[2], "7 funcionales y 10 no funcionales, con trazabilidad (3 corresponden a la aplicación prevista)")
tz = tabla_por_encabezado(["Factor (OE1)", "Requerimientos"])
agregar_fila(tz, ["Barreras de tiempo y acceso en la atención", "RF-07, RNF-09, RNF-10",
                  "Aplicación de software (prevista; se detallará desde el OE3)", "Tabla VII, Tabla VIII"])

# ------------------------------------------------------------ 4. columna de prototipado en el estado de los productos
est = tabla_por_encabezado(["Producto", "Diseñado", "Desarrollado"])
grid = est._tbl.tblGrid
cols = grid.findall(qn("w:gridCol"))
cols[1].addnext(copy.deepcopy(cols[1]))
PROTO = ["Prototipado", "Sí (código de auditoría ajustado sobre rodilla)", "Sí (prueba local con imágenes de rodilla)",
         "Sí (prueba local con modelos simulados)", "Sí (prueba local con datos de muestra)",
         "Sí (prueba local con modelos simulados)", "Sí (prueba local con modelos simulados)",
         "Sí (piloto de organización de modelos)", "Sí (corrida corta en la RTX 3050)", "Sí (corrida corta en la RTX 3050)",
         "No", "No"]
for fila, v in zip(est.rows, PROTO):
    tc = fila.cells[1]._tc
    nuevo = copy.deepcopy(tc)
    tc.addnext(nuevo)
for fila, v in zip(est.rows, PROTO):
    texto_celda(fila.cells[2], v, negrita=(v == "Prototipado"))
fijar_anchos(est, [1.75, 0.75, 1.25, 0.8, 0.85, 1.1])
agregar_fila(est, ["Aplicación de software para aplicar los modelos", "No (prevista desde el OE3)", "No", "No", "No",
                   "Requerimientos RF-07, RNF-09 y RNF-10"])
p = parrafo_que_empieza("La Tabla XVIII distingue")
for r in p.runs[1:]:
    r._r.getparent().remove(r._r)
p.runs[0].text = ("La Tabla XVIII distingue qué productos están diseñados, cuáles prototipados, cuáles desarrollados y cuáles "
                  "validados. Prototipado significa que el producto se probó primero en una versión reducida (con datos "
                  "de muestra, modelos simulados o una corrida corta) antes de su ejecución definitiva; validado "
                  "significa verificado con una prueba objetiva (sumas de verificación, ausencia de fuga, validación "
                  "cruzada), no evaluado en el conjunto de prueba, que corresponde al OE3.")

# ------------------------------------------------------------ 5. Anexo G: protocolo de búsqueda del análisis documental
anexo_f = [p for p in d.paragraphs if p.style.name == "Heading 2" and p.text.endswith("Protocolo de entrenamiento")][0]
tit_tabla = [p for p in d.paragraphs if p.style.name == "Título de tabla"][-1]
fuente_ult = [p for p in d.paragraphs if p.text.startswith("Fuente: bitácora del OE2")][-1]
cuerpo = parrafo_que_empieza("Abordamos") if False else None
modelo_p = parrafo_que_empieza("La trazabilidad completa entre los factores")
tabla_modelo = tabla_por_encabezado(["Elemento", "Valor"])
sectPr = d.element.body[-1]
assert sectPr.tag == qn("w:sectPr")


def al_final(el):
    sectPr.addprevious(el)
    return el


def p_copia(modelo, texto):
    el = al_final(copy.deepcopy(modelo._p))
    par = docx.text.paragraph.Paragraph(el, modelo._parent)
    for r in par.runs[1:]:
        r._r.getparent().remove(r._r)
    par.runs[0].text = texto
    return par


def encabezado_anexo(titulo):
    el = al_final(copy.deepcopy(anexo_f._p))
    # el último run de texto es ". Título"; el campo SEQ se actualiza solo
    ts = [t for t in el.iter(qn("w:t"))]
    ts[-1].text = ". " + titulo
    # resultado del campo: letra G
    for r in el.iter(qn("w:r")):
        pass
    return el


def titulo_tabla(texto, romano):
    el = al_final(copy.deepcopy(tit_tabla._p))
    ts = [t for t in el.iter(qn("w:t"))]
    for t in ts:
        if t.text and t.text.strip() and t.text.strip() not in ("TABLA", ".", "TABLA ") and not t.text.strip().isupper() is False:
            pass
    ts[-1].text = texto.upper()
    return el


def tabla_nueva(cab, filas, anchos=None):
    el = al_final(copy.deepcopy(tabla_modelo._tbl))
    t = docx.table.Table(el, tabla_modelo._parent)
    # dejar encabezado + una fila modelo
    while len(t.rows) > 2:
        t._tbl.remove(t.rows[-1]._tr)
    # columnas: ajustar a len(cab)
    n = len(cab)
    for tr in [r._tr for r in t.rows]:
        tcs = tr.findall(qn("w:tc"))
        while len(tcs) < n:
            tcs[-1].addnext(copy.deepcopy(tcs[-1])); tcs = tr.findall(qn("w:tc"))
    g = t._tbl.tblGrid; gc = g.findall(qn("w:gridCol"))
    while len(gc) < n:
        gc[-1].addnext(copy.deepcopy(gc[-1])); gc = g.findall(qn("w:gridCol"))
    anchos = anchos or [1.0 / n] * n
    for j, h in enumerate(cab):
        texto_celda(t.rows[0].cells[j], h, negrita=True)
    plantilla = copy.deepcopy(t.rows[1]._tr)
    t._tbl.remove(t.rows[1]._tr)
    for f in filas:
        tr = copy.deepcopy(plantilla); t._tbl.append(tr)
        fila = t.rows[-1]
        for j, v in enumerate(f):
            texto_celda(fila.cells[j], v)
    fijar_anchos(t, [6.5 * x for x in anchos])
    return t


encabezado_anexo("Protocolo de búsqueda del análisis documental (OE1)")
p_copia(modelo_p, "Este anexo documenta cómo buscamos, seleccionamos, extrajimos y verificamos las fuentes del OE1. Las "
                  "cadenas de búsqueda se tomaron del registro de las sesiones de trabajo del 22 de septiembre de 2026 "
                  "(búsqueda inicial por dimensión) y del 16 de octubre de 2026 (ampliación por región y verificación de "
                  "referencias). Usamos un buscador web académico, PubMed y PubMed Central, los sitios de las editoriales "
                  "(Springer, Elsevier, MDPI, SAGE), revistas colombianas (Revista Colombiana de Reumatología, Revista "
                  "Colombiana de Radiología, Reumatología Clínica) y sitios institucionales (Ministerio de Salud y Protección "
                  "Social). No registramos el número total de resultados revisados en cada búsqueda; sí registramos las "
                  "fuentes retenidas y su verificación.")
titulo_tabla("Cadenas de búsqueda del análisis documental", "XXVIII")
tabla_nueva(["Fecha", "Dimensión o propósito", "Cadena de búsqueda", "Fuentes retenidas"],
            [["22-09-2026", "Consistencia", "interobserver variability reliability radiograph interpretation osteoporosis diagnostic consistency", "[14], [21]"],
             ["22-09-2026", "Precisión", "diagnostic accuracy definition sensitivity specificity precision clinical imaging osteoporosis", "[22], [23]"],
             ["22-09-2026", "Oportunidad", "diagnostic delay timeliness osteoporosis underdiagnosis fragility fracture", "[13], [20]"],
             ["22-09-2026", "Oportunidad (Colombia)", "acceso densitometría ósea DXA Colombia disponibilidad barreras diagnóstico osteoporosis", "[4]"],
             ["22-09-2026", "Consistencia (factores humanos)", "radiologist workload shortage diagnostic error rate impact interpretation accuracy", "[15], [24]"],
             ["22-09-2026", "Oportunidad (barreras)", "barriers to osteoporosis screening diagnosis primary care referral pathway low resource settings", "[12], [19]"],
             ["22-09-2026", "Contexto regional (Nariño)", "densitometría ósea Pasto Nariño clínica hospital; Análisis de Situación de Salud ASIS Nariño osteoporosis enfermedades óseas; radiólogos disponibilidad talento humano en salud Nariño Pasto déficit especialistas", "Sin cifras específicas (limitación declarada)"],
             ["22-09-2026", "Contexto nacional", "\"talento humano\" radiólogos Colombia inequidad regiones; \"radiólogos\" \"por cada 10.000 habitantes\" Colombia 2022; consulta del registro nacional de prevalencia", "[3], [18]"],
             ["16-10-2026", "Limitaciones por región (cadera)", "PubMed: Koot Singh index osteoporosis 1996; Cannon Silvestri Munro imaging choices in occult hip fracture", "[25], [26]"],
             ["16-10-2026", "Limitaciones por región (mandíbula)", "PubMed: diagnosing osteoporosis by using dental panoramic radiographs OSTEODENT project; pantomography osteoporosis risk group", "[16], [17]"]],
            [0.13, 0.2, 0.47, 0.2])
p_copia(fuente_ult, "Fuente: registro de las sesiones de trabajo del OE1 (22 de septiembre y 16 de octubre de 2026).")
titulo_tabla("Criterios de selección y ficha de extracción", "XXIX")
tabla_nueva(["Elemento", "Definición"],
            [["Criterio de inclusión 1", "El documento mide al menos una dimensión del objetivo: precisión, oportunidad o consistencia diagnóstica."],
             ["Criterio de inclusión 2", "Es un artículo revisado por pares, una guía clínica, un registro oficial o un informe institucional."],
             ["Criterio de inclusión 3", "Reporta cifras verificables (sensibilidad, especificidad, kappa, proporciones, tiempos o densidades)."],
             ["Criterio de inclusión 4", "Se da prioridad al contexto colombiano cuando existe."],
             ["Criterio de exclusión", "Documentos sin datos cuantitativos y opiniones sin respaldo."],
             ["Ficha: identificación", "Autores, título, revista o institución, año y DOI o PMID."],
             ["Ficha: clasificación", "Tipo de documento, dimensión y factor de la matriz."],
             ["Ficha: dato extraído", "Cifra principal y población o contexto en que se midió (ver Tabla IV)."],
             ["Verificación", "Cada fuente se comprobó en Crossref o PubMed por su DOI o PMID (16 de octubre de 2026); las citas se numeraron en orden de aparición en formato IEEE."],
             ["Resultado", "17 fuentes retenidas (1986–2026), 3 del contexto colombiano; sin cifras publicadas para Nariño y Pasto."]],
            [0.3, 0.7])
p_copia(fuente_ult, "Fuente: elaboración propia a partir de la bitácora del OE1.")

d.save(RUTA)
print("listo")
