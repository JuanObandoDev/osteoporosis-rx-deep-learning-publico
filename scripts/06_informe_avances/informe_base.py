"""Construye el informe de avances (Investigación II) a partir de la plantilla de la propuesta v3.
Uso: python informe_base.py <plantilla.docx> <salida.docx>"""
import copy, json, os, re, sys
import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import informe_contenido as C
import informe_refs as R

PLANTILLA, SALIDA = sys.argv[1], sys.argv[2]
d = docx.Document(PLANTILLA)
P = list(d.paragraphs)
assert P[66].text.strip() == "TABLA DE CONTENIDO"
assert P[71].text.strip() == "Tabla de Figuras"

ROMANOS = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI",
           "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI", "XXVII", "XXVIII", "XXIX", "XXX",
           "XXXI", "XXXII", "XXXIII", "XXXIV", "XXXV", "XXXVI", "XXXVII", "XXXVIII", "XXXIX", "XL"]


# ============================================================ portada y contraportada
def reemplazar_texto(p, texto):
    runs = p.runs
    if not runs:
        p.add_run(texto)
        return
    runs[0].text = texto
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


for i in (0, 32):
    reemplazar_texto(P[i], C.TITULO)
    sub = P[i + 2]
    reemplazar_texto(sub, C.SUBTITULO)
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in sub.runs:
        r.font.size = Pt(13); r.font.bold = True
for p in P[:66]:
    if "MARZO, 2026" in p.text:
        reemplazar_texto(p, "OCTUBRE, 2026")
        for r in p.runs:
            r.font.bold = True

# ============================================================ utilidades de campos
def run_campo(p, instr, resultado=""):
    def fc(t):
        r = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); r.append(f); return r
    p._p.append(fc("begin"))
    r = OxmlElement("w:r"); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " %s " % instr
    r.append(it); p._p.append(r)
    p._p.append(fc("separate"))
    rr = p.add_run(resultado)
    p._p.append(fc("end"))
    return rr


def vaciar(p):
    for r in list(p._p):
        if r.tag != qn("w:pPr"):
            p._p.remove(r)


def insertar_antes(ancla, texto="", estilo=None):
    np_ = ancla.insert_paragraph_before(texto)
    if estilo:
        np_.style = d.styles[estilo]
    return np_


# la plantilla trae su índice y sus listas dentro de controles de contenido (w:sdt): se quitan
for el in list(d.element.body):
    if el.tag == qn("w:sdt") and any((x.text or "").strip().startswith("TOC") for x in el.iter(qn("w:instrText"))):
        d.element.body.remove(el)

# índice general (sección 1) y listas (sección 2)
vaciar(P[66]); r = P[66].add_run("TABLA DE CONTENIDO"); r.bold = True
P[66].alignment = WD_ALIGN_PARAGRAPH.CENTER
vaciar(P[67]); P[67].alignment = WD_ALIGN_PARAGRAPH.RIGHT; P[67].add_run("Pág.").bold = True
toc = insertar_antes(P[68]); run_campo(toc, 'TOC \\o "1-3" \\h \\z', "Actualice los campos para ver el índice.")
listas = [("LISTA DE TABLAS", "Tabla"), ("LISTA DE FIGURAS", "Figura"), ("LISTA DE ANEXOS", "Anexo")]
for p in (P[69], P[70], P[71]):
    vaciar(p)
anc = P[72]
for k, (tit, ident) in enumerate(listas):
    h = insertar_antes(anc); h.alignment = WD_ALIGN_PARAGRAPH.CENTER; h.add_run(tit).bold = True
    pg = insertar_antes(anc); pg.alignment = WD_ALIGN_PARAGRAPH.RIGHT; pg.add_run("Pág.").bold = True
    lst = insertar_antes(anc); run_campo(lst, 'TOC \\h \\z \\c "%s"' % ident, "Actualice los campos para ver la lista.")
    if k < 2:
        br = insertar_antes(anc); br.add_run().add_break(WD_BREAK.PAGE)
for p in (P[69], P[70], P[71]):
    p._p.getparent().remove(p._p)

# borrar el cuerpo de la propuesta (todo lo posterior al salto de la sección 2), conservando el sectPr final
body = d.element.body
fin_sec2 = P[72]._p
borrar, despues = [], False
for el in list(body):
    if el is fin_sec2:
        despues = True
        continue
    if despues and el.tag != qn("w:sectPr"):
        borrar.append(el)
for el in borrar:
    body.remove(el)

# ============================================================ numeración de figuras, tablas y anexos (primera pasada)
NUM = {}
cont = {"fig": 0, "tab": 0, "anx": 0}
for it in C.CONTENIDO:
    t = it[0]
    if t in ("fig", "captura"):
        cont["fig"] += 1; NUM["fig:" + it[1]] = str(cont["fig"])
    elif t == "tab":
        cont["tab"] += 1; NUM["tab:" + it[1]] = ROMANOS[cont["tab"]]
    elif t == "anexo":
        cont["anx"] += 1; NUM["anx:" + it[1]] = chr(64 + cont["anx"])

# orden de aparición de las citas
ORDEN = []
for it in C.CONTENIDO:
    for campo in it[1:]:
        if isinstance(campo, str):
            for m in re.finditer(r"\{c:([^}]+)\}", campo):
                for k in m.group(1).split(","):
                    k = k.strip()
                    if k not in ORDEN:
                        ORDEN.append(k)
        elif isinstance(campo, list):
            for fila in campo:
                for cel in (fila if isinstance(fila, list) else [fila]):
                    for m in re.finditer(r"\{c:([^}]+)\}", str(cel)):
                        for k in m.group(1).split(","):
                            k = k.strip()
                            if k not in ORDEN:
                                ORDEN.append(k)
faltan = [k for k in ORDEN if k not in R.REFS]
assert not faltan, "referencias sin texto: %s" % faltan
NREF = {k: i + 1 for i, k in enumerate(ORDEN)}


def citas(m):
    ns = sorted(NREF[k.strip()] for k in m.group(1).split(","))
    return ", ".join("[%d]" % n for n in ns)


def resolver(t):
    t = re.sub(r"\{c:([^}]+)\}", citas, t)
    t = re.sub(r"\{fig:([^}]+)\}", lambda m: "Fig. " + NUM["fig:" + m.group(1)], t)
    t = re.sub(r"\{tab:([^}]+)\}", lambda m: "Tabla " + NUM["tab:" + m.group(1)], t)
    t = re.sub(r"\{anx:([^}]+)\}", lambda m: "Anexo " + NUM["anx:" + m.group(1)], t)
    assert "{" not in t, t
    return t


def con_formato(p, texto, tam=None):
    """**negrita** y _cursiva_ en línea."""
    for parte in re.split(r"(\*\*[^*]+\*\*|__[^_]+__)", resolver(texto)):
        if not parte:
            continue
        if parte.startswith("**"):
            r = p.add_run(parte[2:-2]); r.bold = True
        elif parte.startswith("__"):
            r = p.add_run(parte[2:-2]); r.italic = True
        else:
            r = p.add_run(parte)
        if tam:
            r.font.size = Pt(tam)
    return p


# ============================================================ elementos del cuerpo
def parrafo(texto, estilo="Normal", alin=WD_ALIGN_PARAGRAPH.JUSTIFY, tam=None):
    p = d.add_paragraph(style=estilo)
    con_formato(p, texto, tam)
    p.alignment = alin
    return p


def encabezado(texto, nivel):
    p = d.add_paragraph(style="Heading %d" % nivel)
    p.add_run(resolver(texto))
    return p


def salto():
    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def pie_figura(etiqueta, titulo, fuente):
    p = d.add_paragraph(style="Pie de figura")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Fig. ").bold = True
    r = run_campo(p, "SEQ Figura \\* ARABIC", NUM["fig:" + etiqueta]); r.bold = True
    p.add_run(". ").bold = True
    p.add_run(resolver(titulo))
    if fuente:
        p.paragraph_format.keep_with_next = True
        f = d.add_paragraph(style="Pie de figura"); f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = f.add_run("Fuente: " + resolver(fuente)); r.italic = True; r.font.size = Pt(9)


def figura(etiqueta, ruta, titulo, fuente, ancho=None):
    im = Image.open(ruta)
    rel = im.height / im.width
    if ancho is None:
        ancho = 6.3 if rel < 0.9 else (5.2 if rel < 1.4 else 4.3)
    if ancho * rel > 8.3:
        ancho = 8.3 / rel
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(ruta, width=Inches(ancho))
    pie_figura(etiqueta, titulo, fuente)


def bordes(tbl, color="808080"):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + lado); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def sombrear(celda, color="D9E2F3"):
    tcPr = celda._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), color)
    tcPr.append(s)


def repetir_encabezado(fila):
    trPr = fila._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)


def tabla(etiqueta, titulo, cab, filas, fuente=None, anchos=None, tam=9):
    t = d.add_paragraph(style="Título de tabla"); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.paragraph_format.keep_with_next = True
    t.add_run("TABLA ").bold = True
    r = run_campo(t, "SEQ Tabla \\* ROMAN", NUM["tab:" + etiqueta]); r.bold = True
    t.add_run(". ").bold = True
    t.add_run(resolver(titulo).upper())
    tb = d.add_table(rows=1 + len(filas), cols=len(cab))
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordes(tb)
    for j, h in enumerate(cab):
        c = tb.rows[0].cells[j]; c.text = ""
        pp = c.paragraphs[0]; rr = pp.add_run(resolver(h)); rr.bold = True; rr.font.size = Pt(tam)
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        sombrear(c)
    repetir_encabezado(tb.rows[0])
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            c = tb.rows[i + 1].cells[j]; c.text = ""
            pp = c.paragraphs[0]; con_formato(pp, str(v), tam)
            pp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if anchos:
        for fila in tb.rows:
            for j, w in enumerate(anchos):
                fila.cells[j].width = Inches(w)
    if fuente:
        f = d.add_paragraph(style="Pie de figura"); f.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = f.add_run("Fuente: " + resolver(fuente)); r.italic = True; r.font.size = Pt(9)
    else:
        d.add_paragraph()


def captura_vacia(etiqueta, instruccion, titulo, fuente):
    tb = d.add_table(rows=1, cols=1); tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordes(tb, "A0A0A0")
    c = tb.rows[0].cells[0]; c.width = Inches(6.0)
    trPr = tb.rows[0]._tr.get_or_add_trPr()
    hgt = OxmlElement("w:trHeight"); hgt.set(qn("w:val"), str(int(2.6 * 1440))); hgt.set(qn("w:hRule"), "atLeast"); trPr.append(hgt)
    pp = c.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = pp.add_run("[Captura aquí]"); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
    p2 = c.add_paragraph(); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run(instruccion); r.italic = True; r.font.size = Pt(9.5); r.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
    pie_figura(etiqueta, titulo, fuente)


def anexo(etiqueta, titulo):
    p = d.add_paragraph(style="Heading 2")
    p.add_run("Anexo ")
    run_campo(p, "SEQ Anexo \\* ALPHABETIC", NUM["anx:" + etiqueta])
    p.add_run(". " + resolver(titulo))


def referencias():
    for k in ORDEN:
        p = d.add_paragraph(style="Normal")
        p.paragraph_format.left_indent = Inches(0.45)
        p.paragraph_format.first_line_indent = Inches(-0.45)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run("[%d]\t%s" % (NREF[k], R.REFS[k])); r.font.size = Pt(10)


# ============================================================ render
for it in C.CONTENIDO:
    t = it[0]
    if t == "h1":
        encabezado(it[1], 1)
    elif t == "h2":
        encabezado(it[1], 2)
    elif t == "h3":
        encabezado(it[1], 3)
    elif t == "p":
        parrafo(it[1])
    elif t == "interp":
        parrafo("**Interpretación.** " + it[1])
    elif t == "centro":
        parrafo(it[1], alin=WD_ALIGN_PARAGRAPH.CENTER)
    elif t == "fig":
        figura(it[1], it[2], it[3], it[4], it[5] if len(it) > 5 else None)
    elif t == "captura":
        captura_vacia(it[1], it[2], it[3], it[4])
    elif t == "tab":
        tabla(it[1], it[2], it[3], it[4], it[5] if len(it) > 5 else None, it[6] if len(it) > 6 else None,
              it[7] if len(it) > 7 else 9)
    elif t == "salto":
        salto()
    elif t == "anexo":
        anexo(it[1], it[2])
    elif t == "refs":
        referencias()
    else:
        raise ValueError(t)

# los estilos de pie de la plantilla tienen nivel de esquema: se fuerza texto independiente para que no entren al índice
for p in d.paragraphs:
    if p.style.name in ("Pie de figura", "Título de tabla"):
        pPr = p._p.get_or_add_pPr()
        for o in pPr.findall(qn("w:outlineLvl")):
            pPr.remove(o)
        ol = OxmlElement("w:outlineLvl"); ol.set(qn("w:val"), "9")
        despues = [pPr.find(qn(t)) for t in ("w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")]
        despues = [e for e in despues if e is not None]
        if despues:
            despues[0].addprevious(ol)
        else:
            pPr.append(ol)

d.core_properties.title = C.TITULO
d.core_properties.subject = C.SUBTITULO
d.core_properties.author = "Juan José Obando Patiño"
d.save(SALIDA)
print("figuras", cont["fig"], "tablas", cont["tab"], "anexos", cont["anx"], "referencias", len(ORDEN))
json.dump({"orden_refs": ORDEN, "num": NUM}, open(os.path.join(HERE, "numeracion.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
