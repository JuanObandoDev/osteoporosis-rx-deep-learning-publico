"""OE1: limitaciones de la lectura por region (Actividad 2, matriz y redaccion formal). OE2: unidad de analisis en el cierre."""
import sys, os, copy, shutil
import docx

sys.stdout.reconfigure(encoding="utf-8")
SP = os.path.dirname(os.path.abspath(__file__))
for f in ("Bitacora_OE1.docx", "Bitacora_OE2.docx"):
    assert not os.path.exists("~$" + f[2:]), f + " abierta en Word"
    shutil.copy(f, os.path.join(SP, f.replace(".docx", "_respaldo_antes_regional.docx")))


def clonar_despues(ref, lead, texto, plantilla=None, antes=False):
    base = plantilla if plantilla is not None else ref
    nuevo = copy.deepcopy(base._p)
    W = docx.oxml.ns.qn
    primero = None
    for ch in list(nuevo):
        if ch.tag == W("w:pPr"):
            continue
        if ch.tag == W("w:r") and primero is None and (ch.find(W("w:t")) is not None):
            primero = ch
            continue
        nuevo.remove(ch)
    if antes:
        ref._p.addprevious(nuevo)
    else:
        ref._p.addnext(nuevo)
    p = docx.text.paragraph.Paragraph(nuevo, ref._parent)
    run0 = p.runs[0]
    if lead:
        run0.text = lead
        run0.bold = True
        nr = p.add_run(texto)
        nr.bold = False
    else:
        run0.text = texto
    return p


# ------------------------------------------------------------------ OE1
d = docx.Document("Bitacora_OE1.docx")
P = d.paragraphs
assert P[22].text.startswith("Ampliación con evidencia regional") and P[31].text.startswith("[C13]") and P[46].text.startswith("En conjunto")
clonar_despues(P[22], "Limitaciones de la lectura por región anatómica. ",
               "Ampliamos la revisión a las tres regiones que estudia la propuesta ajustada. En cadera, el índice de Singh, una "
               "clasificación visual del trabeculado del fémur proximal, tiene una variación entre observadores grande (kappa de 0.15 "
               "a 0.54 entre seis observadores y de 0.63 a 0.88 en un mismo observador) y no se correlaciona con la densidad mineral "
               "ósea medida por DXA [C14]; además, entre el 3 % y el 4 % de los pacientes de urgencias con radiografía de cadera tiene "
               "una fractura oculta que la radiografía inicial no muestra y que requiere TC, gammagrafía o resonancia [C15]. En "
               "mandíbula, los índices de las radiografías panorámicas tienen una eficacia limitada para clasificar la osteoporosis "
               "frente a la DXA [C16], y la valoración visual de la porosidad de la cortical mandibular predice la osteoporosis peor "
               "que la medición del ancho cortical [C17]. En rodilla no encontramos estudios específicos sobre la variabilidad de la "
               "lectura de osteopenia; la evidencia disponible es la general de radiografía ósea descrita en la Actividad 1 [C1][C2].")
fuentes = [
    "[C17] Diagnosing osteoporosis by using dental panoramic radiographs: the OSTEODENT project — Oral Surgery, Oral Medicine, Oral "
    "Pathology, Oral Radiology, and Endodontology (2007). https://doi.org/10.1016/j.tripleo.2006.12.027",
    "[C16] Pantomography in assessment of the osteoporosis risk group — Scandinavian Journal of Dental Research (1994). "
    "https://doi.org/10.1111/j.1600-0722.1994.tb01156.x",
    "[C15] Imaging choices in occult hip fracture — The Journal of Emergency Medicine (2009). "
    "https://doi.org/10.1016/j.jemermed.2007.12.039",
    "[C14] Evaluation of the Singh index for measuring osteoporosis — The Journal of Bone and Joint Surgery, British volume (1996). "
    "https://doi.org/10.1302/0301-620X.78B5.0780831",
]
for t in fuentes:
    clonar_despues(P[31], None, t)
clonar_despues(P[46], None,
               "La revisión por región muestra que estas limitaciones alcanzan también a los índices radiográficos propios de cada "
               "zona. En cadera, el índice de Singh varía mucho entre observadores y no se correlaciona con la DXA [C14], y una "
               "fracción de las fracturas no es visible en la radiografía inicial [C15]; en mandíbula, los índices de las panorámicas "
               "tienen una eficacia diagnóstica limitada y su lectura visual es menos fiable que una medición [C16][C17]. En rodilla no "
               "encontramos evidencia específica, lo que constituye un vacío de la literatura que la comparación con especialistas del "
               "objetivo específico 3 ayuda a cubrir.", antes=True)
t = d.tables[0]
filas = [("Consistencia", "Lectura visual de índices radiográficos regionales (Singh en cadera, porosidad cortical en mandíbula)",
          "Kappa entre observadores 0.15-0.54 para el índice de Singh y sin correlación con DXA [C14]; porosidad cortical, predictor "
          "más débil que el ancho cortical [C17]; índices panorámicos con eficacia limitada [C16]"),
         ("Precisión", "Fracturas de cadera ocultas en la radiografía inicial",
          "3-4 % de los pacientes de urgencias con radiografía de cadera tiene una fractura oculta; requiere TC, gammagrafía o RM [C15]")]
modelo = t.rows[-1]._tr
for fila in filas:
    nueva = copy.deepcopy(modelo)
    modelo.addnext(nueva)
    modelo = nueva
    celdas = nueva.findall(docx.oxml.ns.qn("w:tc"))
    for tc, texto in zip(celdas, fila):
        c = docx.table._Cell(tc, t)
        p = c.paragraphs[0]
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        p.runs[0].text = texto
        for extra in c.paragraphs[1:]:
            extra._p.getparent().remove(extra._p)
d.save("Bitacora_OE1.docx")

# ------------------------------------------------------------------ OE2
d = docx.Document("Bitacora_OE2.docx")
fin = next(p for p in reversed(d.paragraphs) if p.text.startswith("Las limitaciones que trasladamos a la evaluación"))
a = ("y la mandíbula cuenta con pocos casos normales.")
nuevo = ("y la mandíbula cuenta con pocos casos normales. Además, salvo en Kaggle, la unidad de análisis es la radiografía y no el "
         "paciente, de modo que no podemos descartar que un mismo paciente aporte radiografías distintas a particiones distintas.")
txt = fin.text
assert a in txt
for r in fin.runs[1:]:
    r._r.getparent().remove(r._r)
fin.runs[0].text = txt.replace(a, nuevo)
d.save("Bitacora_OE2.docx")
print("listo")
