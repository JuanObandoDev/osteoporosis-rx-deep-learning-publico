"""Bitacora OE1: primera persona plural y presente; estado actualizado."""
import sys, os, shutil
import docx

sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE1.docx"
SP = os.path.dirname(os.path.abspath(__file__))
assert not os.path.exists("~$" + F[2:]), "abierta en Word"
shutil.copy(F, os.path.join(SP, "Bitacora_OE1_respaldo_antes_voz.docx"))
d = docx.Document(F)
P = d.paragraphs

R = {
5: "Estado del objetivo específico: completado (22 de septiembre de 2026) y revisado con el asesor (14 de octubre de 2026).",
7: "La definimos operativamente como la capacidad de un método o de un profesional para clasificar correctamente los casos "
   "positivos y negativos de osteoporosis, medida mediante sensibilidad, especificidad, valor predictivo positivo/negativo y razones "
   "de verosimilitud (y, en modelos de IA, además exactitud, F1-score y AUC-ROC). La QCT (Tomografía Computarizada Cuantitativa) "
   "frente a DXA reporta sensibilidad/especificidad de 92.8%/81.2% [C3]; una revisión sistemática de modelos de Deep Learning "
   "sobre radiografía simple reporta sensibilidad y especificidad agrupadas de 0.81 y 0.87 [C4], lo que confirma que la precisión "
   "varía de forma importante según el método.",
8: "La definimos operativamente como el tiempo transcurrido entre la aparición del riesgo clínico (o de un evento como una "
   "fractura por fragilidad) y la obtención de un diagnóstico confirmado de osteoporosis, incluyendo los casos de subdiagnóstico "
   "por ausencia de síntomas tempranos. Evidencia de respaldo: solo el 26.9% de los pacientes con fractura por fragilidad recibe "
   "diagnóstico de osteoporosis u osteopenia dentro de los primeros 6 meses tras la fractura [C5]; las fracturas vertebrales, las "
   "más frecuentes, suelen pasar inadvertidas por su naturaleza asintomática [C6].",
9: "La definimos operativamente como el grado de acuerdo inter-observador (entre distintos profesionales) e intra-observador (el "
   "mismo profesional en momentos distintos) al interpretar la misma radiografía, medido típicamente con el coeficiente kappa. "
   "Evidencia de respaldo: estudios de variabilidad inter-observador en la detección de osteopenia por radiografía reportan kappa "
   "entre 0.347 y 0.691 según el par de observadores [C1]; el kappa intra-observador promedio es de 0.54 y baja a 0.38–0.47 en "
   "repeticiones [C2].",
23: "Nuestra búsqueda documental amplía sustancialmente la evidencia de Colombia a nivel nacional y departamental comparado "
    "(radiólogos por 10 000 habitantes, prevalencia registrada por departamento), pero no encontramos cifras específicas para "
    "Nariño o Pasto (equipos DXA instalados, tiempos de espera locales para densitometría, número de radiólogos activos en la "
    "ciudad). Esa granularidad hiperlocal no está publicada en fuentes académicas ni institucionales abiertas; levantarla "
    "requeriría una consulta directa a las IPS de la región, lo cual queda fuera del alcance documental de esta actividad, y la "
    "registramos como una limitación explícita del OE1.",
33: "Tomamos las tres dimensiones definidas en la actividad 1 (precisión, oportunidad, consistencia) y los factores clínicos y "
    "organizacionales identificados en la actividad 2, y los cruzamos en una tabla única de dimensión × factor × evidencia.",
36: "Abordamos la caracterización de las limitaciones actuales en la interpretación clínica de radiografías óseas para el "
    "diagnóstico de osteoporosis definiendo operativamente las tres dimensiones planteadas en el objetivo (precisión, oportunidad y "
    "consistencia diagnóstica) y contrastándolas con evidencia documental específica del problema clínico y, cuando es posible, "
    "del contexto colombiano.",
40: None,  # se edita abajo (una sola frase)
43: None,
47: "Una limitación de esta caracterización es que no encontramos cifras cuantitativas específicas para Nariño y Pasto en la "
    "literatura académica disponible; los hallazgos regionales se apoyan en la evidencia nacional más cercana.",
}
SUST = {
40: [("Respecto a la oportunidad diagnóstica es decir el tiempo transcurrido entre la aparición del riesgo clínico y la obtención "
      "de un diagnóstico confirmado, se identificaron varios factores que la afectan negativamente.",
      "Respecto a la oportunidad diagnóstica, es decir, el tiempo transcurrido entre la aparición del riesgo clínico y la obtención "
      "de un diagnóstico confirmado, identificamos varios factores que la afectan negativamente.")],
43: [("en cuanto a la consistencia diagnóstica que refiere a el grado de acuerdo", "en cuanto a la consistencia diagnóstica, que se "
      "refiere al grado de acuerdo")],
}


def poner(p, texto):
    runs = [r for r in p.runs if r.text]
    lead = runs[0] if runs and runs[0].bold else None
    cuerpo = [r for r in runs if r is not lead]
    if lead is not None:
        lead.text = lead.text.rstrip() + " "
    if cuerpo:
        cuerpo[0].text = texto
        for r in cuerpo[1:]:
            r.text = ""
    else:
        p.add_run(texto)


for i, t in R.items():
    if t is not None:
        poner(P[i], t)
for i, pares in SUST.items():
    t = P[i].text
    for a, b in pares:
        assert a in t, (i, a[:40])
        t = t.replace(a, b)
    poner(P[i], t)
d.save(F)
print("OE1 listo:", len(R))
