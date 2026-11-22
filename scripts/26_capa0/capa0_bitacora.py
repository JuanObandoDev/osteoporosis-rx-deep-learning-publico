# Registra la capa 0 en la Bitacora OE2, despues de "Pipeline formado". Cifras de scripts/26_capa0/capa0.json.
# Uso: python capa0_bitacora.py <Bitacora_OE2.docx> <respaldo.docx>
import copy, json, os, sys
import docx
from docx.table import Table
from docx.text.paragraph import Paragraph

RUTA, RESPALDO = sys.argv[1], sys.argv[2]
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "capa0.json"), encoding="utf-8"))
d = docx.Document(RUTA)
d.save(RESPALDO)
B = list(d.element.body.iterchildren())
txt = lambda e: Paragraph(e, d).text if e.tag.endswith('}p') else ""
assert not any("Capa 0" in txt(e) for e in B), "la capa 0 ya esta registrada"
H = [e for e in B if txt(e) == "Pipeline formado"][0]
VI = [e for e in B if txt(e).startswith("Sin cambios después de la prueba.")][0]
NO = [e for e in B if txt(e).startswith("Configuración del pipeline, fijada antes")][0]
T4 = [e for e in B if e.tag.endswith('}tbl') and Table(e, d).rows[0].cells[0].text == "Posición" and len(Table(e, d).columns) == 4][0]


def poner(p, t):
    rs = p.runs
    if not rs:
        p.add_run(t)
        return
    rs[0].text = t
    for r in rs[1:]:
        r._r.getparent().remove(r._r)


def titulo(t):
    e = copy.deepcopy(H)
    poner(Paragraph(e, d), t)
    return e


def normal(t):
    e = copy.deepcopy(NO)
    poner(Paragraph(e, d), t)
    return e


def vineta(et, t):
    e = copy.deepcopy(VI)
    rs = Paragraph(e, d).runs
    rs[0].text, rs[1].text = et + " ", t
    for r in rs[2:]:
        r._r.getparent().remove(r._r)
    return e


def tabla(filas):
    e = copy.deepcopy(T4)
    trs = e.xpath('./w:tr')
    for tr in trs[2:]:
        e.remove(tr)
    for _ in range(len(filas) - 2):
        e.append(copy.deepcopy(trs[1]))
    for fila, datos in zip(Table(e, d).rows, filas):
        for c, t in zip(fila.cells, datos):
            poner(c.paragraphs[0], t)
    return e


f = lambda x: ("%.3f" % x).replace(".", ",")
nr = J["no_radiografias"]
nuevos = [
    titulo("Capa 0: filtro de imágenes que no son radiografías"),
    vineta("Pregunta.", "La capa 1 aprendió a separar radiografías válidas de radiografías con anomalía, pero nunca vio "
           "imágenes que no fueran radiografías. Una foto sube por el pipeline y termina, por ejemplo, como región no "
           "disponible. ¿Podemos rechazarla antes, sin reentrenar las capas 1 a 3?"),
    vineta("Procedimiento.", "Agregamos una capa 0 con tres revisiones. Color: rechazamos la imagen si más del 5 %% de sus "
           "píxeles tiene color (diferencia mayor que 20 entre el canal mayor y el menor). Imagen casi uniforme: "
           "rechazamos si la desviación de intensidad es menor que 8, en una escala de 0 a 255. Fuera de lo conocido: "
           "con las características del modelo de la capa 2 (ResNet34-OAI, semilla 44) buscamos la radiografía de "
           "entrenamiento más parecida, entre %d, y rechazamos si la distancia coseno supera el límite." % J["n_referencia"]),
    vineta("Límites.", "Los fijamos solo con entrenamiento y validación. El de distancia es el percentil 99,5 de las "
           "radiografías de validación (%s). El de uniformidad queda por debajo del mínimo de 3 838 radiografías de "
           "entrenamiento y validación (14,5)." % f(J["limite_distancia"])),
    vineta("Imágenes de prueba.", "Para medir si rechaza lo que no es radiografía usamos los %d fondos de pantalla de "
           "Windows del equipo y %d imágenes sintéticas (blanca, negra, ruido, degradado y un documento con texto), "
           "en color y convertidas a gris." % (nr["n"] - 5, 5)),
    normal("Resultado de cada revisión:"),
    tabla([["Revisión", "Límite", "Radiografías reales rechazadas", "Otras imágenes rechazadas"],
           ["Color", "Más del 5 % de píxeles con color", "0 de 381 originales de validación", "Las fotos en color"],
           ["Imagen casi uniforme", "Desviación menor que 8", "0 de 3 838", "Las sintéticas blanca y negra"],
           ["Fuera de lo conocido", "Distancia mayor que %s" % f(J["limite_distancia"]),
            "%d de %d de validación" % (J["validacion_rechazada"], J["n_validacion"]), "Parte de las imágenes en gris"],
           ["Las tres juntas", "—", "%d de %d de validación" % (J["validacion_rechazada"], J["n_validacion"]),
            "%d de %d; %d de %d si estuvieran en gris" % (nr["rechazadas"], nr["n"], nr["rechazadas_sin_color"], nr["n"])]]),
    vineta("Fotos en gris.", "El filtro de color hace casi todo el trabajo. Sin él, la capa 0 rechaza %d de %d imágenes: "
           "una foto en blanco y negro puede pasar. Lo declaramos como limitación; mejorarlo exige un clasificador "
           "entrenado con imágenes naturales." % (nr["rechazadas_sin_color"], nr["n"])),
    vineta("Costo en radiografías reales.", "La capa 0 rechaza %d de %d radiografías de validación (%s %%). En la "
           "evaluación de punta a punta del objetivo específico 3 esos rechazos cuentan como errores del pipeline." % (
               J["validacion_rechazada"], J["n_validacion"],
               ("%.1f" % (100 * J["validacion_rechazada"] / J["n_validacion"])).replace(".", ","))),
    vineta("Parte del pipeline.", "La capa 0 queda fija, igual que el resto de la configuración, antes de abrir la "
           "prueba (scripts/26_capa0; referencia en tesis_modelos/pipeline/capa0)."),
]
ancla = VI
for e in nuevos:
    ancla.addnext(e)
    ancla = e
d.save(RUTA)
print("ok", len(nuevos))
