# -*- coding: utf-8 -*-
from xml.sax.saxutils import escape

DOC = r"C:\Users\RYZEN7~1\AppData\Local\Temp\docx_live\word\document.xml"

with open(DOC, "r", encoding="utf-8") as f:
    xml = f.read()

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
# 1) Actividad 2 — insertar bullet de ampliación regional, tras "Alternativas de tamizaje..."
# ------------------------------------------------------------------
anchor_a2 = 'como Nariño y Pasto [C8].</w:t></w:r></w:p>'
idx = xml.find(anchor_a2)
assert idx != -1
insert_pos = idx + len(anchor_a2)

nuevo_bullet_regional = bullet(
    "Ampliación con evidencia regional colombiana.",
    "Dos hallazgos adicionales, específicos de Colombia, refuerzan la dimensión de oportunidad. Primero, la "
    "densidad de especialistas en radiología e imágenes diagnósticas en el país es de 0.40 por cada 10 000 "
    "habitantes (2022), y las menores densidades del país se concentran en departamentos periféricos como Chocó, "
    "Córdoba, Sucre, Cauca y Vaupés; Nariño no aparece nombrado en ese listado específico, aunque comparte la "
    "condición de departamento intermedio/periférico [C12]. Segundo, el registro nacional de salud (SISPRO) reporta "
    "una prevalencia de osteoporosis equivalente a solo una quinta parte de lo proyectado por la International "
    "Osteoporosis Foundation, lo que los autores atribuyen a subdiagnóstico y subregistro; los departamentos con "
    "mayor prevalencia ajustada se concentran en el eje cafetero (Risaralda, Antioquia, Caldas) y Nariño no figura "
    "entre ellos, un patrón compatible con un mayor subdiagnóstico regional, aunque el estudio no lo demuestra de "
    "forma concluyente para Nariño en particular [C13]."
)

xml = xml[:insert_pos] + nuevo_bullet_regional + xml[insert_pos:]

# ------------------------------------------------------------------
# 2) Actividad 2 — reemplazar el bullet "Limitación reconocida"
# ------------------------------------------------------------------
old_limitacion = (
    '<w:p w14:paraId="6DBF361A"' if False else None
)
old_limitacion_marker_start = '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Limitación reconocida. </w:t></w:r>'
start = xml.find(old_limitacion_marker_start)
assert start != -1
# find enclosing <w:p ...> start and its closing </w:p>
p_open = xml.rfind("<w:p", 0, start)
p_close = xml.find("</w:p>", start) + len("</w:p>")
old_p = xml[p_open:p_close]
assert "Limitación reconocida" in old_p

new_limitacion = bullet(
    "Limitación reconocida.",
    "La búsqueda documental amplió sustancialmente la evidencia de Colombia a nivel nacional y departamental "
    "comparado (radiólogos por 10 000 habitantes, prevalencia registrada por departamento), pero no se encontraron "
    "cifras específicas para Nariño o Pasto (equipos DXA instalados, tiempos de espera locales para densitometría, "
    "número de radiólogos activos en la ciudad). Esa granularidad hiperlocal no está publicada en fuentes "
    "académicas ni institucionales abiertas; levantarla requeriría una consulta directa a las IPS de la región, lo "
    "cual queda fuera del alcance documental de esta actividad y se registra como una limitación explícita del OE1 "
    "para efectos de la tesis."
)
xml = xml.replace(old_p, new_limitacion, 1)

# ------------------------------------------------------------------
# 3) Actividad 2 — agregar C12 y C13 a la lista de fuentes
# ------------------------------------------------------------------
anchor_fuentes_a2 = '[C11] Work overload and diagnostic errors in radiology'
idx2_start = xml.find(anchor_fuentes_a2)
assert idx2_start != -1
idx2 = xml.find('</w:p>', idx2_start) + len('</w:p>')
insert_pos2 = idx2

nuevas_fuentes = "".join([
    plain_bullet(
        "[C12] Panorama laboral de la radiología en Colombia — IMEXHS (con base en la Política Pública del Talento "
        "Humano en Salud 2025-2035, Ministerio de Salud y Protección Social). "
        "https://imexhs.com/blog/panorama-laboral-de-la-radiologia-en-colombia"
    ),
    plain_bullet(
        "[C13] Fernández-Ávila D.G. et al. Prevalencia de osteoporosis en Colombia: datos del registro nacional de "
        "salud del 2012 al 2018 — Reumatología Clínica, 2021;17(10):570-574. "
        "https://www.reumatologiaclinica.org/es-prevalencia-osteoporosis-colombia-datos-del-articulo-S1699258X20301923"
    ),
])
xml = xml[:insert_pos2] + nuevas_fuentes + xml[insert_pos2:]

with open(DOC, "w", encoding="utf-8") as f:
    f.write(xml)

print("Actividad 2 patched. New length:", len(xml))
