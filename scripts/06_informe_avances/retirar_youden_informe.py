"""Retira el umbral de Youden del informe de avances: quita la subsección del umbral (Fig. 34 y 35), actualiza la Fig. 33
y el diagrama de nivel 3, ajusta textos y tablas, y elimina las referencias que quedan sin citar (renumerando)."""
import io, re, sys
import docx
from docx.oxml.ns import qn
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
RUTA, ROC, NIVEL3 = sys.argv[1:4]
d = docx.Document(RUTA)
cuerpo = lambda p: not p.style.name.lower().startswith(("toc", "table of"))


def par(prefijo):
    c = [p for p in d.paragraphs if p.text.startswith(prefijo) and cuerpo(p)]
    assert len(c) == 1, (prefijo, len(c))
    return c[0]


def reemplazar(p, viejo, nuevo):
    for r in p.runs:
        if viejo in r.text:
            r.text = r.text.replace(viejo, nuevo); return
    raise ValueError(viejo[:50])


def celda(texto_viejo, nuevo):
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        if texto_viejo in r.text:
                            r.text = r.text.replace(texto_viejo, nuevo); return
    raise ValueError(texto_viejo)


def imagen_de(pie, archivo):
    img = pie._p.getprevious()
    blip = list(img.iter(qn("a:blip")))[0]
    part = d.part.related_parts[blip.get(qn("r:embed"))]
    datos = open(archivo, "rb").read(); part._blob = datos
    w, h = Image.open(io.BytesIO(datos)).size
    for e in list(img.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent")) + \
             [x for x in img.iter(qn("a:ext")) if x.get("cx")]:
        e.set("cy", str(int(int(e.get("cx")) * h / w)))


# 1. quitar la subsección "6) Umbral de decisión por región" (hasta antes de "Aporte de la Fase 3")
ini, fin = par("6) Umbral de decisión por región")._p, par("Aporte de la Fase 3.")._p
el, borrar = ini, []
while el is not fin:
    borrar.append(el); el = el.getnext()
for e in borrar:
    e.getparent().remove(e)

# 2. figura ROC (Fig. 33) y diagrama de nivel 3
p33 = par("Fig. 33")
for r in p33.runs:
    if "El círculo marca" in r.text:
        r.text = r.text.replace("El círculo marca el umbral 0,5 y la estrella el umbral adoptado.", "El círculo marca el umbral 0,5.")
f33 = p33._p.getnext()
for t in f33.iter(qn("w:t")):
    t.text = t.text.replace("notebook umbralUnificado", "notebook diagnosticoEntrenamiento")
imagen_de(p33, ROC)
imagen_de(par("Fig. 39") if [p for p in d.paragraphs if p.text.startswith("Fig. 39") and cuerpo(p)] else None, NIVEL3) \
    if False else None
niv = [p for p in d.paragraphs if p.style.name == "Pie de figura" and "nivel 3" in p.text][0]
imagen_de(niv, NIVEL3)

# 3. textos
reemplazar(par("Interpretación. La separación entre hallazgo y normal"),
           "En mandíbula el umbral 0,5 cae en el extremo de alta sensibilidad y baja especificidad, lo que llevó a revisar el umbral.",
           "En mandíbula el umbral 0,5 cae en el extremo de alta sensibilidad y baja especificidad: el modelo ordena los casos, "
           "pero clasifica casi todo como lesión por el desequilibrio del muestreo, que se corrige en el reentrenamiento.")
reemplazar(par("Aporte de la Fase 3."), "todavía sin evaluar, y los umbrales por región;", "todavía sin evaluar;")
reemplazar(par("Interpretación. Cada proceso deja un almacén"), "pesos con sus predicciones y umbrales.", "pesos con sus predicciones.")
reemplazar(par("Interpretación. La región de la radiografía se conoce siempre"),
           "para decidir entre hallazgo y normal con el umbral de esa región.", "para decidir entre hallazgo y normal dentro de esa región.")
reemplazar(par("Análisis. El OE1 mostró"), "el protocolo y el umbral se eligieron con ellas.", "el protocolo se eligió con ellas.")
reemplazar(par("4) Las seis arquitecturas"), "y el umbral por región corrige el desequilibrio de la mandíbula.",
           "y en mandíbula, con el umbral 0,5, la especificidad es baja por el desequilibrio del muestreo, que se corrige en el "
           "reentrenamiento.")
reemplazar(par("5) El OE2 entrega"), "sus predicciones de prueba sin evaluar y los umbrales,", "y sus predicciones de prueba sin evaluar,")
celda("OE2: umbral por región", "OE2: probabilidades del modelo unificado")
celda("Los pesos de los modelos, los umbrales y el corpus", "Los pesos de los modelos y el corpus")
celda("Parcial: pesos, umbrales y corpus versionados", "Parcial: pesos y corpus versionados")
celda("Modelo unificado y umbrales por región", "Modelo unificado")
celda("Umbral por región; métricas para desbalance", "Probabilidades por región; métricas para desbalance")
celda("0,5 en rodilla y cadera; Youden en mandíbula (0,9962 a 0,9998 según el modelo)", "0,5 fijo en las tres regiones")
for t in d.tables:                       # inventario: la fila de umbralUnificado pasa a diagnosticoEntrenamiento
    for row in t.rows:
        if row.cells[0].text.strip() == "umbralUnificado":
            for c, v in zip(row.cells, ["diagnosticoEntrenamiento", "F3 / A13 (2.ª iteración)",
                                        "Diagnóstico del entrenamiento: muestreo, calibración, acuerdo y representaciones",
                                        "PC principal (RTX 3050)"]):
                p = c.paragraphs[0]; p.runs[0].text = v
                for r in p.runs[1:]:
                    r._r.getparent().remove(r._r)

# 4. figuras citadas en el texto: las Fig. 34 y 35 ya no existen
#    (solo se tocan runs de texto: asignar r.text a un run con campo borraria fldChar/instrText)
sin_campo = lambda r: r._r.find(qn("w:fldChar")) is None and r._r.find(qn("w:instrText")) is None
es_bib = lambda p: re.match(r"^\[\d+\]	", p.text) is not None
texto_runs = [r for p in d.paragraphs if cuerpo(p) and not es_bib(p) for r in p.runs if sin_campo(r)] +              [r for t in d.tables for row in t.rows for c in row.cells for p in c.paragraphs for r in p.runs if sin_campo(r)]


def ren_fig(m):
    n = int(m.group(1)); return "Fig. %d" % (n - 2 if n >= 36 else n)


def cambiar(r, nt):
    if nt != r.text:
        r.text = nt


for r in texto_runs:
    cambiar(r, re.sub(r"Fig\. (\d+)(?=\D|$)", ren_fig, r.text.replace(", Fig. 35", "")))

# 5. referencias sin citar: se eliminan y se renumera por orden
bib = [p for p in d.paragraphs if es_bib(p)]
cit = {int(x) for r in texto_runs for x in re.findall(r"\[(\d+)\]", r.text)}
mapa, k = {}, 0
for p in bib:
    n = int(re.match(r"^\[(\d+)\]", p.text).group(1))
    if n in cit:
        k += 1; mapa[n] = k
    else:
        print("se elimina la referencia", p.text[:70]); p._p.getparent().remove(p._p)
rr = lambda t: re.sub(r"\[(\d+)\]", lambda m: "[%d]" % mapa.get(int(m.group(1)), int(m.group(1))), t)
for r in texto_runs:
    cambiar(r, rr(r.text))
for p in d.paragraphs:
    if es_bib(p):
        for r in p.runs:
            if sin_campo(r):
                cambiar(r, rr(r.text))
d.save(RUTA)
rest = [p.text[:70] for p in d.paragraphs if cuerpo(p) and re.search(r"Youden|umbralUnificado|umbral adoptado", p.text)]
print("referencias:", k, "| menciones restantes:", rest)
