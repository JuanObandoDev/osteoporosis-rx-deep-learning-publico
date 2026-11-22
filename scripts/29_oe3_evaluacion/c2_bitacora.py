# Registro del analisis complementario 2 (protocolo de huella de la fuente y atajos) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "c2_protocolo_atajos.json"), encoding="utf-8"))
R = o["regiones"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
PERT = {"brillo_0.2": "brillo +20 %", "ruido_5": "ruido σ 5"}
si = lambda v: "Alerta" if v else "Sin alerta"

b = Bitacora("c2")
T = "Análisis complementario 2 — Protocolo de reporte de huella de la fuente y atajos"
assert not b.existe(T)
b.H(T)
b.B("Propósito.", "Reunir en una sola lista de verificación los indicadores que ya medimos en el OE2 y en el OE3 para "
    "saber si el desempeño de un modelo puede venir de la fuente de las imágenes y no del hueso. La propuesta es que "
    "estos cuatro indicadores se reporten siempre junto al desempeño, en este y en otros estudios que entrenen con "
    "repositorios públicos. Lo aplicamos aquí a las tres regiones de la capa 3.")
b.B("Indicadores.", "(1) Huella de la fuente: exactitud de una sonda lineal que identifica el repositorio de origen a "
    "partir de las características de los modelos preentrenados, con la receta de armonización elegida (OE2, Actividad "
    "6). (2) Atajo: AUC de la mejor línea base que predice la etiqueta solo con 6 rasgos globales de la imagen que no describen "
    "el hueso (tamaño de la imagen y del contenido, proporción, brillo y contraste; OE3, Actividad 7), y su diferencia con el modelo (DeLong). "
    "(3) Generalización: caída del AUC entre la prueba interna y la externa (Actividad 4); en cadera, que no tiene prueba "
    "externa, la diferencia de especificidad entre las dos fuentes de la prueba interna. (4) Perturbación: la mayor caída "
    "de sensibilidad o especificidad ante cambios leves de la imagen (contraste y brillo ±20 %, ruido σ 5, rotación ±5°; "
    "Actividad 6).")
b.B("Criterios de alerta.", "Huella ≥ 0,90; atajo a menos de 0,10 de AUC del modelo o sin diferencia significativa "
    "(p ≥ 0,05); caída de generalización ≥ 0,10; caída ante perturbación leve ≥ 0,10. Fijamos estos criterios en este "
    "análisis, después de conocer los resultados, así que el protocolo es descriptivo: no cambia ninguna decisión del "
    "pipeline ni ningún veredicto, y los umbrales deben validarse en otros estudios.")
filas = [["Indicador"] + [NOM[r] for r in NOM]]
filas.append(["AUC del modelo (prueba interna)"] + [coma(R[r]["auc_modelo"]) for r in NOM])
filas.append(["Huella de la fuente (receta)"] + ["%s (%s) · %s" % (coma(R[r]["huella_fuente"]), R[r]["receta"],
                                                                     si(R[r]["alertas"]["huella"])) for r in NOM])
filas.append(["Atajo: AUC (p DeLong)"] + ["%s (p %s) · %s" % (coma(R[r]["atajo"]["auc"]), coma(R[r]["atajo"]["p_delong"]),
                                                              si(R[r]["alertas"]["atajo"])) for r in NOM])
gen = []
for r in NOM:
    e = R[r]["externa"]
    if "auc" in e:
        gen.append("AUC externa %s (−%s) · %s" % (coma(e["auc"]), coma(e["caida"]), si(R[r]["alertas"]["generalizacion"])))
    else:
        ef = e["especificidad_por_fuente"]
        gen.append("Especificidad FracAtlas %s, PelviXNet %s · %s" % (coma(ef["fracatlas_cadera"]), coma(ef["pelvixnet_cadera"]),
                                                                       si(R[r]["alertas"]["generalizacion"])))
filas.append(["Generalización"] + gen)
filas.append(["Peor perturbación leve"] + ["%s: −%s · %s" % (PERT.get(R[r]["perturbacion"]["peor"], R[r]["perturbacion"]["peor"]),
                                                             coma(R[r]["perturbacion"]["caida"]), si(R[r]["alertas"]["perturbacion"]))
                                           for r in NOM])
filas.append(["Textura GLCM+LBP: AUC (p DeLong)"] + ["%s (p %s)" % (coma(R[r]["textura"]["auc"]), coma(R[r]["textura"]["p_delong"]))
                                                    for r in NOM])
b.tabla(filas, [2100, 2300, 2300, 2300], size=8)
b.figura("c2_protocolo_atajos.png", "AUC-ROC de la capa 3 en la prueba interna frente a las líneas base que no aprenden "
         "del hueso (atajo) o lo describen con rasgos clásicos (textura), y frente a la prueba externa.",
         "En rodilla el modelo supera con claridad al atajo (0,91 frente a 0,69), lo que indica que aprende algo de la "
         "imagen y no solo de su formato; la textura clásica llega al mismo nivel (0,92), y la caída en la prueba externa "
         "(0,65) señala que lo aprendido depende de la fuente. En cadera el atajo casi iguala al modelo (0,90 frente a "
         "0,97), que es la alerta más clara del estudio. En mandíbula ninguna aproximación es buena; el modelo no se "
         "distingue del atajo con significación estadística.", ancho=6.4)
b.B("Resultado.", "Las tres regiones tienen alerta de huella (0,95–0,99): la fuente es reconocible incluso con la "
    "armonización elegida, que en rodilla y cadera es la receta base (G0+I0), porque las recetas que igualaban la "
    "intensidad no bajaban la huella y sí la señal (OE2, Actividad 6). Cadera tiene alerta en los cuatro indicadores; "
    "rodilla, en todos menos en el atajo; mandíbula, en todos menos en la generalización, donde su desempeño ya era bajo "
    "en la prueba interna.")
b.B("Qué aporta.", "Un AUC alto en la prueba interna no basta para afirmar que el modelo aprendió el hallazgo. Con los "
    "mismos datos, la lista de verificación distingue un modelo que aprende de la imagen pero depende de la fuente "
    "(rodilla) de uno cuyo desempeño puede explicarse en buena parte por el formato de la imagen (cadera). El protocolo "
    "usa solo herramientas baratas (sondas lineales, regresión logística y random forest) y puede aplicarse antes de "
    "cualquier comparación con especialistas.")
b.B("Relación con el OE4.", "Las alertas de cadera son la hipótesis que el OE4 debe examinar con los mapas de "
    "explicabilidad: si la atención del modelo cae fuera de la anatomía en las normales de PelviXNet, la alerta queda "
    "confirmada con una segunda fuente de evidencia.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/c2_protocolo_atajos.py; resultados en resultados/oe3/c2_protocolo_atajos.json "
    "y resultados/oe3/figuras/c2_protocolo_atajos.png; huella en resultados/tesis_clustering_cache/armonizacion_seleccion.csv.")
b.guardar()
