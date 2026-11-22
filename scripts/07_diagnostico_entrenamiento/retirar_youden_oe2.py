"""Retira el umbral de Youden de la Bitácora OE2 (Actividad 13, segunda iteración): elimina su procedimiento, figuras y
tablas, deja el umbral fijo de 0,5, actualiza las figuras del diagnóstico y renumera las figuras siguientes."""
import io, re, sys
import docx
from docx.oxml.ns import qn
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
RUTA, DIAG = sys.argv[1], sys.argv[2]
d = docx.Document(RUTA)


def par(prefijo):
    c = [p for p in d.paragraphs if p.text.startswith(prefijo)]
    assert len(c) == 1, (prefijo, len(c))
    return c[0]


def texto(p, nuevo):
    p.runs[0].text = nuevo
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def titulo_y_texto(p, tit, cuerpo):
    """Viñetas con título en negrita: conserva el primer run (título) y reemplaza el resto."""
    p.runs[0].text = tit + " "
    p.runs[1].text = cuerpo
    for r in p.runs[2:]:
        r._r.getparent().remove(r._r)


def reemplazar(p, viejo, nuevo):
    for r in p.runs:
        if viejo in r.text:
            r.text = r.text.replace(viejo, nuevo); return
    raise ValueError(viejo[:50])


def imagen(caption_prefijo, archivo):
    cap = par(caption_prefijo)
    img = cap._p.getprevious()
    blip = list(img.iter(qn("a:blip")))[0]
    part = d.part.related_parts[blip.get(qn("r:embed"))]
    datos = open(archivo, "rb").read()
    part._blob = datos
    w, h = Image.open(io.BytesIO(datos)).size
    ext = list(img.iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent"))[0]
    cx = int(ext.get("cx")); cy = int(cx * h / w)
    ext.set("cy", str(cy))
    for e in img.iter(qn("a:ext")):
        if e.get("cx"):
            e.set("cy", str(cy))


# ---------------------------------------------------------------- 1. eliminar el bloque del umbral
ini = par("Umbral de decisión por región. Lo revisamos")._p
fin = par("Efecto en mandíbula. Con el umbral adoptado")._p
el, borrar = ini, []
while True:
    borrar.append(el)
    if el is fin:
        break
    el = el.getnext()
for e in borrar:
    e.getparent().remove(e)
g = par("Resultado guardado. Los umbrales por modelo")._p
g.getparent().remove(g)

# ---------------------------------------------------------------- 2. textos
titulo_y_texto(par("Posibles ajustes antes de la evaluación"), "Posibles ajustes antes de la evaluación.",
               "El umbral de decisión se mantiene en 0,5 en todas las tareas: mover el corte con la validación no corrige la "
               "causa del desequilibrio entre sensibilidad y especificidad, que está en el muestreo y en la calibración (ver "
               "el diagnóstico de la segunda iteración). Las épocas de Swin-T en las tareas chicas se revisan en la segunda "
               "iteración; una vez evaluada la prueba no se ajusta nada.")
reemplazar(par("Procedimiento. Ejecutamos el notebook modeloUnificado"),
           "El notebook resultadosUnificado analiza la validación cruzada y umbralUnificado decide el umbral de decisión por "
           "región; ambos corren sin GPU.",
           "El notebook resultadosUnificado analiza la validación cruzada sin GPU; las métricas que dependen de un umbral usan "
           "0,5.")
reemplazar(par("Figura 38. Matrices de confusión por región"), "Fuente: umbralUnificado.",
           "Fuente: umbralUnificado (notebook archivado).")
reemplazar(par("Curvas ROC. La capacidad de separar"),
           "pero el corte en 0,5 no le sirve. Esto nos lleva a revisar el umbral de decisión (Figura 40).",
           "pero con el corte en 0,5 clasifica casi todo como lesión. No movemos el umbral para compensarlo: la causa está "
           "en el muestreo y en la calibración, como muestra el diagnóstico del entrenamiento, y se corrige en el "
           "reentrenamiento (Figura 40).")
reemplazar(par("Propósito. Entender qué produce los resultados anteriores"), "por qué el umbral de mandíbula queda cerca de 1",
           "por qué la especificidad de mandíbula es tan baja con el umbral 0,5")
titulo_y_texto(par("Lectura. Si el único efecto"), "Lectura.",
               "Dentro de cada región el modelo ve muchos más hallazgos que normales: 8 a 1 en rodilla, 2 a 1 en cadera y 4 a "
               "1 en mandíbula, frente a una proporción de hallazgo en los datos de 0,56, 0,34 y 0,93. Ese desbalance empuja "
               "las probabilidades hacia el hallazgo y explica buena parte de la especificidad baja con el umbral 0,5, sobre "
               "todo en mandíbula. Además, cada normal de mandíbula se muestrea unas tres veces más que cada lesión, de modo "
               "que el modelo memoriza esos pocos normales y no generaliza a los que no vio. Las osteopenias de rodilla y las "
               "fracturas de FracAtlas también se repiten mucho por época (2,40 y 4,75 veces).")
reemplazar(par("Figura 43. Probabilidad de hallazgo"), "raya discontinua: umbral adoptado (0,5 en rodilla y cadera)",
           "línea: umbral 0,5")
reemplazar(par("Interpretación. En rodilla y cadera las dos clases"),
           "por eso el umbral que mejor separa queda en 0,996 a 0,9998.",
           "por eso, con el umbral 0,5, casi todos los normales de mandíbula se clasifican como lesión.")
reemplazar(par("Errores por fuente en cadera."), "Con el umbral adoptado", "Con el umbral 0,5")
reemplazar(par("Figura 47. Radiografías en las que se equivocan"), "umbral adoptado", "umbral 0,5")
reemplazar(par("Interpretación. Los errores que comparten todas las arquitecturas"),
           "En mandíbula los errores comunes son sobre todo lesiones (53, frente a 2 normales) que quedan por debajo del "
           "umbral cercano a 1; las del mosaico tienen una probabilidad de hallazgo de 0,14 a 0,40.",
           "En mandíbula, con el umbral 0,5, los errores comunes son todos normales: 31 de los 52 normales se clasifican como "
           "lesión en las seis arquitecturas, y ninguna lesión falla en todas.")
reemplazar(par("Validación cruzada frente a validación sola."),
           " y el umbral de mandíbula con esta misma validación cruzada", "")
titulo_y_texto(par("Mandíbula. La limitación está en los datos"), "Mandíbula.",
               "La limitación está en los datos: 52 panorámicas normales en entrenamiento + validación. Con el umbral 0,5 la "
               "especificidad queda entre 0,10 y 0,29; mover el umbral no reemplaza tener más casos normales ni corregir el "
               "muestreo dentro de la región.")
p530 = par("Con la misma validación cruzada ajustamos el umbral")
texto(p530, "Así, el objetivo específico 2 entrega al objetivo específico 3 los pesos de los 18 modelos finales (seis "
            "arquitecturas con tres semillas) y sus probabilidades de validación, prueba y prueba externa todavía sin evaluar; "
            "y al objetivo específico 4, los mismos pesos para el análisis de explicabilidad.")

# pies de las figuras ROC (40 y 53): primer run en negrita = "Figura N. "
for pref, rep in [("Figura 40.", "(validación cruzada, fuera de pliegue); el círculo marca el umbral 0,5. Fuente: diagnosticoEntrenamiento."),
                  ("Figura 53.", "; el círculo marca el umbral 0,5 (repetida de la Figura 40). Fuente: diagnosticoEntrenamiento.")]:
    c = [p for p in d.paragraphs if p.text.startswith(pref)]
    if c:
        p = c[0]
        base = "Curvas ROC por región del modelo unificado "
        p.runs[1].text = base + rep if pref == "Figura 40." else "Curvas ROC por región del modelo unificado" + rep
        for r in p.runs[2:]:
            r._r.getparent().remove(r._r)

# ---------------------------------------------------------------- 3. tabla del muestreo: quitar columnas de umbral
t = [x for x in d.tables if x.rows[0].cells[0].text == "Región" and "muestreo" in x.rows[0].cells[1].text][0]
for tr in [r._tr for r in t.rows]:
    tcs = tr.findall(qn("w:tc"))
    for tc in tcs[3:]:
        tr.remove(tc)
gc = t._tbl.tblGrid.findall(qn("w:gridCol"))
for x in gc[3:]:
    t._tbl.tblGrid.remove(x)
for x in t._tbl.tblGrid.findall(qn("w:gridCol")):
    x.set(qn("w:w"), str(int(6.4 * 1440 / 3)))

# ---------------------------------------------------------------- 4. imágenes nuevas
imagen("Figura 40.", DIAG + "/diag_roc.png")
imagen("Figura 53.", DIAG + "/diag_roc.png")
imagen("Figura 43.", DIAG + "/diag_distribuciones.png")
imagen("Figura 46.", DIAG + "/diag_acuerdo.png")
imagen("Figura 47.", DIAG + "/diag_errores_comunes.png")

# ---------------------------------------------------------------- 5. renumerar figuras (quedan 2 menos desde la 43)
def ren(m):
    n = int(m.group(1)); return "Figura %d" % (n - 2 if n >= 43 else n)
for p in d.paragraphs:
    for r in p.runs:
        if "Figura" in r.text:
            r.text = re.sub(r"Figura (\d+)", ren, r.text)
for tb in d.tables:
    for row in tb.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    r.text = re.sub(r"Figura (\d+)", ren, r.text)
d.save(RUTA)
quedan = [p.text[:80] for p in d.paragraphs if re.search(r"Youden|umbral adoptado|umbrales.json", p.text)]
caps = [int(m.group(1)) for p in d.paragraphs for m in [re.match(r"Figura (\d+)\.", p.text)] if m]
print("menciones restantes:", quedan)
print("figuras:", caps[0], "...", caps[-1], "| total", len(caps), "| consecutivas:", caps == list(range(caps[0], caps[0] + len(caps))))
