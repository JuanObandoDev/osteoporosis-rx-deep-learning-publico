# -*- coding: utf-8 -*-
import re
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_w2\word\document.xml"
with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

P_TAG = re.compile(r'<w:p(?![A-Za-z])')

def find_p_start_before(xml, pos):
    last = None
    for m in P_TAG.finditer(xml, 0, pos):
        last = m
    assert last is not None
    return last.start()

def heading1(text):
    return ('<w:p><w:pPr><w:pStyle w:val="Ttulo1"/></w:pPr>'
            '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>')

def plain_p(text, italic=False):
    rpr = '<w:rPr><w:i/></w:rPr>' if italic else ''
    return ('<w:p><w:r>' + rpr + '<w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>')

def bullet(lead, rest):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">' + escape(lead) + ' </w:t></w:r>'
        '<w:r><w:t xml:space="preserve">' + escape(rest) + '</w:t></w:r></w:p>'
    )

def plain_bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="Listaconvietas"/></w:pPr>'
        '<w:r><w:t xml:space="preserve">' + escape(text) + '</w:t></w:r></w:p>'
    )

# ------------------------------------------------------------------
# 1) Marcar el objetivo como completado, justo despues del texto del objetivo
# ------------------------------------------------------------------
anchor1 = "identificando factores que afectan la precisión, la oportunidad y la consistencia diagnóstica."
idx1 = xml.find(anchor1)
assert idx1 != -1
insert_after = xml.find("</w:p>", idx1) + len("</w:p>")

estado_obj = plain_p(
    "Estado del objetivo específico: Completado (22 de septiembre de 2026). La validación con el asesor "
    "queda como paso de aprobación pendiente, fuera del alcance de caracterización de esta bitácora."
)
xml = xml[:insert_after] + estado_obj + xml[insert_after:]

# ------------------------------------------------------------------
# 2) Insertar Actividad 4 justo antes de "Proximos pasos"
# ------------------------------------------------------------------
pos_proximos = xml.find("Pr\u00f3ximos pasos")
assert pos_proximos != -1
p_start_proximos = find_p_start_before(xml, pos_proximos + 1)

redaccion_paragrafos = [
    "La caracterización de las limitaciones actuales en la interpretación clínica de radiografías óseas para el "
    "diagnóstico de osteoporosis se abordó definiendo operativamente las tres dimensiones planteadas en el objetivo "
    "—precisión, oportunidad y consistencia diagnóstica— y contrastándolas con evidencia documental específica al "
    "problema clínico y, cuando fue posible, al contexto colombiano.",

    "En cuanto a la precisión diagnóstica, entendida como la capacidad de clasificar correctamente los casos "
    "positivos y negativos de osteoporosis (sensibilidad, especificidad, valores predictivos y razones de "
    "verosimilitud), la literatura confirma que el desempeño varía de forma importante según el método empleado: la "
    "tomografía computarizada cuantitativa (QCT) frente a DXA reporta sensibilidad y especificidad de 92.8% y "
    "81.2% [C3], mientras que una revisión sistemática de modelos de Deep Learning sobre radiografía simple reporta "
    "valores agrupados de 0.81 y 0.87 [C4]. En entornos sin acceso a DXA, índices calculados directamente sobre la "
    "radiografía convencional, como el Cortical Thickness Index (CTI) y el Calcar-Canal Ratio (CCR), han mostrado "
    "sensibilidad y especificidad aceptables como método auxiliar de tamizaje [C8], lo que sustenta la pertinencia "
    "de explotar la radiografía convencional mediante Deep Learning como alternativa complementaria.",

    "Respecto a la oportunidad diagnóstica —el tiempo transcurrido entre la aparición del riesgo clínico y la "
    "obtención de un diagnóstico confirmado—, se identificaron varios factores que la afectan negativamente. Solo "
    "el 26.9% de los pacientes con fractura por fragilidad recibe diagnóstico de osteoporosis u osteopenia dentro "
    "de los primeros seis meses tras la fractura, y las fracturas vertebrales, las más frecuentes, suelen pasar "
    "inadvertidas por su naturaleza asintomática [C5][C6]. A nivel nacional, el registro de salud (SISPRO) reporta "
    "una prevalencia de osteoporosis equivalente a solo una quinta parte de lo proyectado por la International "
    "Osteoporosis Foundation, brecha que sus autores atribuyen a subdiagnóstico y subregistro [C13]. La guía de "
    "práctica clínica multidisciplinaria para osteoporosis en Colombia reconoce esta limitación al prever "
    "explícitamente el uso de FRAX como alternativa cuando no se dispone de DXA [C7], y una encuesta nacional "
    "identificó como barreras adicionales la no adherencia del paciente (63%), la preocupación del médico por el "
    "costo del estudio (56%), las restricciones de tiempo en la consulta (51%) y la baja prioridad clínica "
    "asignada al tamizaje (45%) [C9].",

    "Finalmente, en cuanto a la consistencia diagnóstica —el grado de acuerdo inter e intra-observador al "
    "interpretar una misma radiografía—, la evidencia muestra una variabilidad considerable: estudios de detección "
    "de osteopenia por radiografía reportan coeficientes kappa inter-observador entre 0.347 y 0.691 según el par "
    "de observadores, y un kappa intra-observador promedio de apenas 0.54 [C1][C2]. Esta variabilidad se explica en "
    "parte por factores organizacionales: la escasez de radiólogos frente al volumen de estudios genera sobrecarga "
    "laboral, con tasas de error retrospectivo cercanas al 30%, error en tiempo real de 3-5% y hasta un 84% de "
    "errores clasificados como de percepción; la fatiga acumulada durante el turno reduce además la exactitud de "
    "detección en las lecturas tardías [C10][C11]. En Colombia, la densidad de especialistas en radiología e "
    "imágenes diagnósticas es de apenas 0.40 por cada 10 000 habitantes (2022), con las menores densidades en "
    "departamentos periféricos como Chocó, Córdoba, Sucre, Cauca y Vaupés [C12].",

    "En conjunto, estos hallazgos permiten caracterizar las limitaciones actuales de la interpretación clínica de "
    "radiografías óseas para el diagnóstico de osteoporosis como un problema multifactorial: la precisión depende "
    "fuertemente del método empleado, la oportunidad se ve comprometida por barreras de acceso y organizacionales "
    "que retrasan el diagnóstico, y la consistencia se ve afectada tanto por la subjetividad inherente a la lectura "
    "radiográfica como por las condiciones laborales del personal que la realiza. Estas limitaciones, documentadas "
    "específicamente para el contexto clínico y, en la medida de lo posible, para Colombia, constituyen la base "
    "sobre la cual se justifica la exploración de modelos de Deep Learning con armonización de datos e "
    "inteligencia artificial explicable como alternativa complementaria a los métodos clínicos tradicionales, en "
    "línea con el objetivo general de la investigación.",

    "Una limitación de esta caracterización es la ausencia de cifras cuantitativas específicas para Nariño y Pasto "
    "en la literatura académica disponible; los hallazgos regionales se apoyan en la evidencia nacional más "
    "cercana disponible.",
]

actividad4_xml = (
    heading1("Actividad 4 — Redacción formal del apartado de caracterización del OE1")
    + bullet(
        "Apartado redactado.",
        "A continuación se presenta el texto listo para incorporar al capítulo de desarrollo del documento de "
        "tesis, bajo el Objetivo Específico 1. Integra únicamente lo producido en las actividades 1, 2 y 3."
    )
    + "".join(plain_p(p) for p in redaccion_paragrafos)
)

xml = xml[:p_start_proximos] + actividad4_xml + xml[p_start_proximos:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(xml)

print("Inserted objective status + Actividad 4. New length:", len(xml))
