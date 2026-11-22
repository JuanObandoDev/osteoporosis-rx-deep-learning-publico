"""Ajusta la propuesta v3 limpia al flujo de tres etapas (criterios del estudio, región y hallazgos por región):
población, muestra, definición operativa del modelo, plan de análisis y comparación con especialistas.
Solo edita párrafos de una corrida sin campos. Uso: python propuesta_pipeline.py <propuesta_v3_limpia.docx>"""
import sys
import docx

sys.stdout.reconfigure(encoding="utf-8")
RUTA = sys.argv[1]
d = docx.Document(RUTA)


def parrafo(inicio):
    ps = [p for p in d.paragraphs if p.text.startswith(inicio)]
    assert len(ps) == 1, inicio
    p = ps[0]
    assert len(p.runs) == 1 and "fldChar" not in p._p.xml and "instrText" not in p._p.xml, inicio
    return p


p = parrafo("Modelo de análisis: Se evaluará")
p.runs[0].text = p.text + (
    " Los modelos se organizarán en un flujo de tres etapas, cada una con su propio modelo: la primera verificará si la "
    "radiografía cumple los criterios del estudio (paciente adulto y sin material de osteosíntesis o prótesis en la región "
    "evaluada); la segunda identificará la región anatómica (rodilla, cadera, mandíbula u otra) e informará que la región no "
    "está disponible cuando no sea ninguna de las tres; y la tercera detectará hallazgos asociados a osteoporosis frente a "
    "casos normales con un modelo específico para cada región. En cada etapa se compararán las mismas arquitecturas con "
    "validación cruzada de cinco pliegues y se elegirá la de mayor exactitud balanceada; si los intervalos de confianza se "
    "solapan, se preferirá la de menor costo computacional. En la primera etapa se priorizará la sensibilidad, porque una "
    "radiografía fuera de criterio que no se detecte llegaría a la etapa de hallazgos.")

parrafo("Se excluirán las radiografías").runs[0].text = (
    "Las radiografías que no correspondan a la población del estudio —placas de pacientes pediátricos o con signos dudosos de "
    "esqueleto inmaduro (fisis o cartílagos de crecimiento abiertos, dentición temporal o mixta) y placas con material de "
    "osteosíntesis o prótesis en la región evaluada— no formarán parte de la evaluación de la hipótesis, pero se conservarán "
    "como clase «fuera de criterio» para entrenar y evaluar la etapa que verifica si una imagen cumple los criterios del "
    "estudio. Las placas que no muestren la región de interés se usarán, junto con radiografías de otras regiones anatómicas, "
    "como clase «otra región» en la etapa de identificación de la región. Esta revisión se hará imagen por imagen con criterios "
    "explícitos y cada caso quedará registrado con su motivo.")

parrafo("La muestra incluye radiografías normales").runs[0].text = (
    "La muestra incluye radiografías normales y radiografías con hallazgos asociados a osteoporosis en cada región, a las que "
    "se suman, para las dos primeras etapas del flujo, las radiografías fuera de criterio y las de otras regiones anatómicas. "
    "Si los repositorios seleccionados tienen pocos casos fuera de criterio, se buscarán repositorios complementarios para que "
    "esa clase provenga de varias fuentes y el modelo no aprenda a reconocer la fuente en lugar del criterio. Dado que la "
    "proporción entre clases no es igual en todas las regiones, el desbalance se aborda mediante particiones estratificadas, "
    "muestreo balanceado dentro de cada región durante el entrenamiento y métricas adecuadas para datos desbalanceados [17].")

parrafo("Las métricas se reportan con intervalos").runs[0].text = (
    "Las métricas se reportan con intervalos de confianza del 95 % por bootstrap agrupado [88]. Como se comparan varias "
    "arquitecturas en las tres regiones, el modelo de hallazgos de referencia para la hipótesis en cada región se fija con la "
    "validación cruzada antes de mirar la prueba, y las demás comparaciones se reportan como secundarias con corrección de "
    "Holm [107]. Las dos primeras etapas del flujo se reportan con las mismas métricas, y el flujo completo se evalúa además de "
    "extremo a extremo, contando como error toda radiografía válida que las etapas previas descarten o asignen a otra región.")

p = parrafo("Participan como mínimo un especialista")
p.runs[0].text = p.text + (" El desempeño de los especialistas se contrastará con el del flujo completo y, por separado, con el "
                           "del modelo de hallazgos de cada región.")

d.save(RUTA)
print("ok")
