# Utilidades para anotar actividades al final de la Bitacora OE3 (mismo formato que las bitacoras anteriores).
# Antes de escribir: comprueba que Word no tenga el archivo abierto y guarda un respaldo.
import os, re, shutil, time
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ARCHIVO = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE3.docx")
RESPALDOS = "C:/tesis_datos/respaldos_bitacora"
FIG = os.path.join(RAIZ, "resultados", "oe3", "figuras")


class Bitacora:
    def __init__(self, etiqueta):
        carpeta = os.path.dirname(ARCHIVO)
        assert not any(f.startswith("~$") for f in os.listdir(carpeta)), "Word tiene abierta una bitacora: cierrala"
        os.makedirs(RESPALDOS, exist_ok=True)
        shutil.copy(ARCHIVO, os.path.join(RESPALDOS, "%s_antes_%s_%s.docx" % (os.path.basename(ARCHIVO)[:-5], etiqueta, time.strftime("%Y%m%d_%H%M"))))
        self.d = docx.Document(ARCHIVO)
        self.num = sum(1 for p in self.d.paragraphs if re.match(r"Figura \d+\. ", p.text))
        self.estilo_tabla = self.d.tables[0].style

    def existe(self, texto):
        return any(p.text.startswith(texto) for p in self.d.paragraphs)

    def quitar(self, inicio):
        """Quita el primer parrafo que empieza con 'inicio' (p. ej. una vineta 'Pendiente.')."""
        for p in self.d.paragraphs:
            if p.text.startswith(inicio):
                p._p.getparent().remove(p._p)
                return True
        return False

    def H(self, texto, nivel=2):
        self.d.add_paragraph(texto, style="Heading %d" % nivel)

    def B(self, lead, texto):
        p = self.d.add_paragraph(style="List Bullet")
        r = p.add_run(lead + " ")
        r.bold = True
        p.add_run(texto)

    def P(self, texto):
        self.d.add_paragraph(texto, style="Normal")

    def I(self, texto):
        p = self.d.add_paragraph(style="Normal")
        r = p.add_run("Interpretación. ")
        r.bold = True
        p.add_run(texto)

    def _celda(self, cell, texto, w, head=False, size=9):
        tcPr = cell._tc.get_or_add_tcPr()
        tcW = OxmlElement("w:tcW"); tcW.set(qn("w:w"), str(w)); tcW.set(qn("w:type"), "dxa"); tcPr.append(tcW)
        if head:
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "D9D9D9"); tcPr.append(shd)
        r = cell.paragraphs[0].add_run(texto)
        r.font.size = Pt(size)
        r.bold = head

    def tabla(self, filas, anchos=None, size=9):
        """filas[0] es el encabezado. anchos en dxa (total ~9000)."""
        nc = len(filas[0])
        anchos = anchos or [9000 // nc] * nc
        t = self.d.add_table(rows=len(filas), cols=nc)
        t.style = self.estilo_tabla
        t.alignment = 1
        for i, fila in enumerate(filas):
            for j, v in enumerate(fila):
                self._celda(t.rows[i].cells[j], str(v), anchos[j], head=(i == 0), size=size)
        for j, gc in enumerate(t._tbl.tblGrid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(anchos[j]))
        trPr = t.rows[0]._tr.get_or_add_trPr()
        h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)
        self.d.add_paragraph(style="Normal")

    def figura(self, archivo, pie, interpretacion, ancho=6.2):
        self.num += 1
        pi = self.d.add_paragraph()
        pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pi.paragraph_format.keep_with_next = True
        pi.paragraph_format.space_before = Pt(8)
        pi.add_run().add_picture(os.path.join(FIG, archivo), width=Inches(ancho))
        pc = self.d.add_paragraph()
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_after = Pt(10)
        r1 = pc.add_run("Figura %d. " % self.num); r1.bold = True; r1.font.size = Pt(9)
        r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)
        self.I(interpretacion)
        return self.num

    def guardar(self):
        self.d.save(ARCHIVO)
        print("%s guardada (%d figuras)" % (os.path.basename(ARCHIVO), self.num))
