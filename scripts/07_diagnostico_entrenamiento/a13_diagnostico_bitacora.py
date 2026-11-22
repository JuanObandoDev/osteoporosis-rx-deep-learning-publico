"""Inserta en Bitacora_OE2.docx la subsección 'Diagnóstico del entrenamiento' de la Actividad 13 (segunda iteración),
antes de sus Observaciones, y renumera las figuras de 'Redacción formal del objetivo específico 2'."""
import copy, os, re, sys
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

sys.stdout.reconfigure(encoding="utf-8")
RUTA, FIGS = sys.argv[1], sys.argv[2]
d = docx.Document(RUTA)
P = d.paragraphs

ini = [i for i, p in enumerate(P) if p.text.startswith("Actividad 13 — segunda")][0]
obs = [i for i in range(ini, len(P)) if P[i].style.name == "Heading 3" and P[i].text.strip() == "Observaciones"][0]
red = [i for i in range(obs, len(P)) if P[i].text.startswith("Redacción formal del objetivo específico 2")][0]
ANCLA = P[obs]
M_H3 = P[[i for i in range(ini, obs) if P[i].style.name == "Heading 3"][0]]
M_BUL = [p for p in P[ini:obs] if p.style.name == "List Bullet"][0]
M_IMG = [p for p in P[ini:obs] if p._p.findall(".//" + qn("w:drawing"))][0]
M_CAP = [p for p in P[ini:obs] if p.text.startswith("Figura 36.")][0]
M_INT = [p for p in P if p.text.startswith("Interpretación.")][0]
M_NOR = [p for p in P[ini:obs] if p.style.name == "Normal" and p.text.startswith("Validación cruzada — media")][0]
M_TAB = [t for t in d.tables if t.rows[0].cells[0].text == "Modelo" and "Brecha final" in "".join(c.text for c in t.rows[0].cells)][0]
ult_fig = max(int(m.group(1)) for p in P[:red] for m in [re.match(r"Figura (\d+)\.", p.text)] if m)
assert ult_fig == 42, ult_fig
NUEVAS = 7


def clonar(modelo):
    el = copy.deepcopy(modelo._p)
    for r in el.findall(qn("w:r")) + el.findall(qn("w:hyperlink")):
        el.remove(r)
    ANCLA._p.addprevious(el)
    return docx.text.paragraph.Paragraph(el, ANCLA._parent)


def run_como(p, modelo_run, texto, negrita=None, cursiva=None):
    r = p.add_run(texto)
    if modelo_run is not None and modelo_run._r.rPr is not None:
        r._r.insert(0, copy.deepcopy(modelo_run._r.rPr))
    if negrita is not None:
        r.bold = negrita
    if cursiva is not None:
        r.italic = cursiva
    return r


def h3(texto):
    p = clonar(M_H3); run_como(p, M_H3.runs[0], texto)


def bullet(titulo, texto):
    p = clonar(M_BUL)
    run_como(p, M_BUL.runs[0], titulo + " ", negrita=True)
    run_como(p, M_BUL.runs[-1], texto, negrita=False)


def normal(texto):
    p = clonar(M_NOR); run_como(p, M_NOR.runs[0], texto)


def interp(texto):
    p = clonar(M_INT)
    run_como(p, M_INT.runs[0], "Interpretación. ", negrita=True)
    run_como(p, M_INT.runs[-1], texto, negrita=False)


num = [ult_fig]


def figura(archivo, texto, ancho=6.4):
    num[0] += 1
    p = clonar(M_IMG)
    p.add_run().add_picture(os.path.join(FIGS, archivo), width=Inches(ancho))
    c = clonar(M_CAP)
    run_como(c, M_CAP.runs[0], "Figura %d. " % num[0], negrita=True)
    run_como(c, M_CAP.runs[1], texto + " Fuente: diagnosticoEntrenamiento.", cursiva=True)


def tabla(cab, filas):
    el = copy.deepcopy(M_TAB._tbl)
    ANCLA._p.addprevious(el)
    t = docx.table.Table(el, ANCLA._parent)
    while len(t.rows) > 2:
        t._tbl.remove(t.rows[-1]._tr)
    n = len(cab)
    grid = t._tbl.tblGrid
    gcs = grid.findall(qn("w:gridCol"))
    for x in gcs[n:]:
        grid.remove(x)
    for tr in [r._tr for r in t.rows]:
        tcs = tr.findall(qn("w:tc"))
        for x in tcs[n:]:
            tr.remove(x)
    ancho_total = 6.4 * 1440
    for x in grid.findall(qn("w:gridCol")):
        x.set(qn("w:w"), str(int(ancho_total / n)))

    def poner(celda, texto, negrita):
        pp = celda.paragraphs[0]
        for r in pp.runs[1:]:
            r._r.getparent().remove(r._r)
        pp.runs[0].text = texto
        pp.runs[0].bold = negrita

    for j, h in enumerate(cab):
        poner(t.rows[0].cells[j], h, True)
    plantilla = copy.deepcopy(t.rows[1]._tr)
    t._tbl.remove(t.rows[1]._tr)
    for f in filas:
        t._tbl.append(copy.deepcopy(plantilla))
        for j, v in enumerate(f):
            poner(t.rows[-1].cells[j], v, False)
    for fila in t.rows:
        for c in fila.cells:
            c.width = Inches(6.4 / n)


# ====================================================================== contenido
h3("Diagnóstico del entrenamiento")
bullet("Propósito.", "Entender qué produce los resultados anteriores: por qué el modelo se inclina hacia el hallazgo, por "
       "qué el umbral de mandíbula queda cerca de 1, si el sobreajuste daña la discriminación o solo la confianza, si los "
       "errores dependen de la arquitectura o de los datos y qué organización aprende la red. Todo se calcula con las "
       "predicciones fuera de pliegue de la validación cruzada y con la validación de los modelos finales; la prueba y la "
       "prueba externa no se usan, porque su evaluación corresponde al OE3.")
bullet("Procedimiento.", "Preparamos el notebook diagnosticoEntrenamiento, que lee las predicciones, las historias por "
       "época y los pesos guardados por modeloUnificado, sin reentrenar. Las partes 1 a 6 corren sin GPU; la parte 7 extrae "
       "las representaciones de la penúltima capa en la GPU local (RTX 3050).")

bullet("Proporción de clases que ve el modelo al entrenar.", "El muestreo reparte cada época por igual entre las 5 clases y, "
       "dentro de cada clase, por igual entre las fuentes que la aportan (Actividad 7). La clase normal la aportan cuatro "
       "fuentes, una por región y dos en cadera, de modo que cada fuente de normales recibe solo el 5 % de las muestras. "
       "Dentro de cada región el modelo no ve las clases balanceadas:")
tabla(["Región", "Hallazgo : normal en el muestreo", "Proporción de hallazgo en los datos",
       "Umbral equivalente al cambio de proporción", "Umbral de Youden (Figura 41)"],
      [["Rodilla", "8 : 1 (0,889)", "0,558", "0,889", "0,52 a 0,77"],
       ["Cadera", "2 : 1 (0,667)", "0,340", "0,667", "0,01 a 0,42"],
       ["Mandíbula", "4 : 1 (0,800)", "0,927", "0,800", "0,996 a 1,000"]])
normal("Veces que se muestrea en promedio cada imagen en una época: rodilla normal 0,22, osteopenia 2,40 y osteoporosis 0,97; "
       "FracAtlas fractura 4,75 y normal 0,52; PelviXNet fractura y normal 2,79; Cluj-Napoca lesión 0,70 y normal 2,21.")
bullet("Lectura.", "Si el único efecto fuera el cambio de proporción, el umbral que lo corrige sobre 1 − p(normal) sería la "
       "proporción de hallazgo del muestreo (0,889, 0,667 y 0,800). En rodilla y cadera el umbral de Youden queda por debajo "
       "de ese valor, así que el cambio de proporción no explica sus errores. En mandíbula queda muy por encima (0,996 a "
       "1,000): además del muestreo 4 : 1, el modelo da a los normales de mandíbula probabilidades de hallazgo casi tan altas "
       "como a las lesiones. Cada normal de mandíbula se muestrea unas tres veces más que cada lesión, de modo que el "
       "modelo las memoriza en entrenamiento y no generaliza a los normales que no vio. Las osteopenias de rodilla y las "
       "fracturas de FracAtlas también se repiten mucho por época (2,40 y 4,75 veces).")

figura("diag_distribuciones.png", "Probabilidad de hallazgo fuera de pliegue (escala logit) por región, clase real y "
       "modelo; barra: rango intercuartílico; raya discontinua: umbral adoptado (0,5 en rodilla y cadera).")
interp("En rodilla y cadera las dos clases quedan separadas: la mediana de los normales está entre −2,7 y −8,5 en escala "
       "logit y la de los hallazgos entre +3,7 y +7,0. El solapamiento lo producen colas: entre 20 % y 29 % de los normales "
       "de rodilla y entre 8 % y 14 % de los de cadera superan 0,5. En mandíbula las dos distribuciones están desplazadas "
       "hacia el hallazgo: la mediana de los normales está entre +3,0 y +5,2 (probabilidad de hallazgo de 0,95 a 0,99), "
       "71 % a 90 % de los normales superan 0,5 y 37 % a 56 % superan 0,99. El modelo ordena algo los casos (las lesiones "
       "quedan más arriba), pero con todo el rango comprimido cerca de 1; por eso el umbral que mejor separa queda en 0,996 "
       "a 0,9998.")

figura("diag_calibracion.png", "Calibración fuera de pliegue por región: frecuencia observada de hallazgo frente a la "
       "probabilidad predicha (10 intervalos por cuantiles); la diagonal es la calibración perfecta.")
interp("En las tres regiones el modelo está sobreconfiado. Entre 45 % y 67 % de las predicciones de rodilla, 61 % a 80 % de "
       "las de cadera y 71 % a 85 % de las de mandíbula son menores que 0,01 o mayores que 0,99. Cuando predice un hallazgo "
       "casi seguro, la frecuencia observada queda entre 0,8 y 0,95, y en cadera las predicciones cercanas a 0 corresponden "
       "a fracturas hasta en 30 % de los casos. El error de calibración esperado es de 0,07 a 0,10 en rodilla y cadera y de "
       "0,04 a 0,07 en mandíbula, donde es menor solo porque casi todo es lesión. Es la consecuencia de memorizar el "
       "entrenamiento con entropía cruzada: la pérdida de entrenamiento llega a 0,02–0,10 y empuja las salidas a los "
       "extremos.")

figura("diag_dinamica.png", "Dinámica del entrenamiento (media de los 5 pliegues): pérdida de entrenamiento y de validación, "
       "AUC de validación y exactitud balanceada de validación por época.")
interp("La pérdida de validación cae en las primeras 3 a 5 épocas y después casi no baja: en cuatro modelos su mínimo "
       "está en la época 12 o 13, apenas 0,004 a 0,021 por debajo del valor final, y en EfficientNet-B3 sube de 0,54 (época "
       "3) a 0,60. Mientras tanto, el AUC y la exactitud balanceada siguen subiendo o se mantienen: en EfficientNet-B3 el "
       "AUC pasa de 0,962 a 0,974 y la exactitud balanceada de 0,841 a 0,866 entre la época 3 y la última. El sobreajuste "
       "afecta a la confianza de las probabilidades (calibración), no a la capacidad de ordenar los casos. Detenerse en la "
       "menor pérdida de validación habría dejado a EfficientNet-B3 y Swin-T con un AUC de 0,962 y 0,965 en lugar de 0,974 y "
       "0,972; mantener las épocas del protocolo es correcto.")

figura("diag_acuerdo.png", "Acuerdo entre arquitecturas: correlación de Spearman de las probabilidades de hallazgo por "
       "región (arriba) y fracción de imágenes de cada clase en la que se equivocan de 1 a 6 arquitecturas (abajo).")
interp("En rodilla y cadera las seis arquitecturas ordenan los casos de forma muy parecida (correlación media 0,88) y el "
       "ensamble por promedio apenas mejora a la mejor (AUC 0,930 frente a 0,902–0,925 en rodilla y 0,945 frente a "
       "0,924–0,937 en cadera). Los errores son, en buena parte, los mismos: 64 normales de rodilla (12 %) y 22 radiografías "
       "de cadera fallan en las seis. Eso indica que esos errores vienen de las imágenes o de sus etiquetas, no de la "
       "arquitectura. En mandíbula la correlación baja a 0,68 y el ensamble gana más (0,815 frente a 0,752–0,803): ahí cada "
       "arquitectura se equivoca en casos distintos, lo esperable cuando la señal es débil y hay pocos normales.")

bullet("Errores por fuente en cadera.", "Con el umbral adoptado, la cadera mezcla dos comportamientos opuestos:")
tabla(["Fuente", "Fracturas / normales", "Sensibilidad", "Especificidad", "AUC"],
      [["FracAtlas", "52 / 222", "0,64 a 0,77", "0,94 a 0,99", "0,93 a 0,95"],
       ["PelviXNet", "84 / 42", "0,77 a 0,91", "0,45 a 0,69", "0,77 a 0,82"]])
normal("Rango entre las seis arquitecturas; validación cruzada fuera de pliegue.")

figura("diag_errores_comunes.png", "Radiografías en las que se equivocan las seis arquitecturas (validación cruzada, "
       "umbral adoptado), ordenadas por la probabilidad media; hasta seis por región y clase real.", 6.0)
interp("Los errores que comparten todas las arquitecturas tienen causas visibles. En rodilla, varias placas de Zenodo que "
       "aparecen como baja masa ósea o como normal muestran la diáfisis de la tibia y el peroné, giradas, sin la "
       "articulación de la rodilla; el modelo no tiene en ellas la región que debía evaluar. En cadera, las fracturas de "
       "FracAtlas que nadie detecta incluyen placas de niños y de cuerpo entero o de un miembro completo, lo que coincide "
       "con la revisión de la población de FracAtlas registrada al cierre del OE2. Los normales de PelviXNet que se "
       "clasifican como fractura llevan prótesis, placas o tornillos: el modelo asocia el material de osteosíntesis con la "
       "fractura, y explica la especificidad baja de PelviXNet en la tabla anterior. En mandíbula los errores comunes son "
       "sobre todo lesiones (53, frente a 2 normales) que quedan por debajo del umbral cercano a 1; las del mosaico tienen "
       "una probabilidad de hallazgo de 0,14 a 0,40.")

figura("diag_sondas.png", "Sondas lineales sobre la penúltima capa en la validación de los modelos finales (semilla 42): "
       "exactitud balanceada con la red preentrenada (círculo vacío) y ajustada (círculo lleno); línea punteada: azar.")
interp("El ajuste fino vuelve más separable el hallazgo en las representaciones: en rodilla la sonda pasa de 0,71–0,79 a "
       "0,80–0,88 y en cadera de 0,70–0,81 a 0,79–0,93, con la mayor ganancia en ResNet34-OAI (de 0,71 a 0,88 en rodilla). "
       "En cambio, la fuente de las radiografías de cadera (FracAtlas o PelviXNet) se sigue reconociendo casi sin error "
       "después del ajuste (0,84 a 0,99, frente a 0,96 a 1,00 antes): la red aprende el hallazgo sin olvidar la procedencia. "
       "En mandíbula la sonda no se puede estimar, porque la validación tiene solo 9 normales.")

figura("diag_tsne.png", "t-SNE de la penúltima capa en validación, EfficientNet-B3 y Swin-T, preentrenados y ajustados; "
       "color: clase; marcador: fuente.")
interp("Antes del ajuste las representaciones ya se agrupan por región: la red preentrenada separa rodilla, cadera y "
       "mandíbula, lo que explica que el modelo unificado casi no confunda regiones. Después del ajuste, dentro de rodilla "
       "aparecen grupos de normal, osteoporosis y un grupo aparte de osteopenia, coherente con el formato de placa propio de "
       "esa clase en Zenodo (Actividad 3). En cadera, las fracturas de ambas fuentes se agrupan juntas, pero los normales de "
       "PelviXNet quedan junto a las fracturas y no con los normales de FracAtlas: el modelo separa sobre todo la pelvis "
       "completa de PelviXNet de las placas de FracAtlas, lo que coincide con la especificidad baja de PelviXNet y con la "
       "sonda de fuente. En mandíbula los normales quedan mezclados con las lesiones.")

bullet("Síntesis del diagnóstico.", "Los resultados de la validación cruzada se explican por tres causas, ninguna propia "
       "de una arquitectura en particular: (1) el muestreo jerárquico desbalancea las clases dentro de cada región y repite "
       "mucho las imágenes de las clases chicas, que el modelo memoriza; (2) la memorización vuelve las probabilidades "
       "sobreconfiadas, sin dañar la capacidad de ordenar los casos; y (3) una parte de los errores viene de los datos: "
       "placas sin la región de interés en Zenodo, placas pediátricas en FracAtlas y material de osteosíntesis en normales de "
       "PelviXNet. Las tres son corregibles en el entrenamiento y en el corpus, y las consideramos en la corrección de la "
       "población de FracAtlas (corpus v3) y antes de la evaluación del OE3.")

# observaciones nuevas al final de las existentes de la segunda iteración
obs_fin = [i for i in range(obs + 1, len(d.paragraphs)) if d.paragraphs[i].text.startswith("Redacción formal")][0]
ancla_obs = d.paragraphs[obs_fin]
for tit, txt in [("Muestreo por región.", "El reparto por clase y fuente no garantiza clases balanceadas dentro de cada región "
                  "en el modelo unificado. Una alternativa es balancear por región y clase (cada región con hallazgo y normal "
                  "en igual proporción) y comparar en validación cruzada; lo dejamos como ajuste para el reentrenamiento con "
                  "el corpus v3."),
                 ("Calibración.", "Las probabilidades del modelo no deben leerse como riesgo: están sobreconfiadas. Si la "
                  "aplicación prevista muestra probabilidades, hace falta recalibrarlas (por ejemplo, con escalado de "
                  "temperatura ajustado en validación).")]:
    el = copy.deepcopy(M_BUL._p)
    for r in el.findall(qn("w:r")):
        el.remove(r)
    ancla_obs._p.addprevious(el)
    p = docx.text.paragraph.Paragraph(el, ancla_obs._parent)
    run_como(p, M_BUL.runs[0], tit + " ", negrita=True)
    run_como(p, M_BUL.runs[-1], txt, negrita=False)

assert num[0] == ult_fig + NUEVAS, num

# ====================================================================== renumeración en la redacción formal
red_i = [i for i, p in enumerate(d.paragraphs) if p.text.startswith("Redacción formal del objetivo específico 2")][0]
cambios = 0
for p in d.paragraphs[red_i:]:
    for r in p.runs:
        nuevo = re.sub(r"Figura (4[3-6])\b", lambda m: "Figura %d" % (int(m.group(1)) + NUEVAS), r.text)
        if nuevo != r.text:
            r.text = nuevo; cambios += 1
print("figuras nuevas", NUEVAS, "| última", num[0], "| renumeradas en la redacción formal:", cambios)
d.save(RUTA)
