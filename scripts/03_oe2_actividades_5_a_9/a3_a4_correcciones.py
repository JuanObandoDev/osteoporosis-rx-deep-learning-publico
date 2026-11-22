"""Corrige la Actividad 4 (copias y discrepancias Zenodo-Mendeley) y matiza la Actividad 3 (vista lateral)."""
import sys, shutil, docx
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
shutil.copy(F, sys.argv[1])
d = docx.Document(F)

CAMBIOS = [
    # Actividad 3 - Zenodo
    ("pero la revisión visual muestra que la osteopenia es casi siempre una vista frontal y la normal y la osteoporosis, "
     "vistas laterales inclinadas, de modo que la señal no se puede atribuir a la densidad ósea.",
     "pero la revisión visual muestra que la osteopenia es casi siempre una placa frontal vertical y la normal y la "
     "osteoporosis, placas inclinadas u horizontales, de modo que la señal no se puede atribuir a la densidad ósea. Parte de "
     "esas placas son vistas laterales y parte son vistas frontales giradas por la aumentación, como se comprobó en la "
     "Actividad 5."),
    # Actividad 4 - imagenes repetidas entre datasets
    ("En 12 de ellas la gemela de Zenodo tiene otra clase. Los archivos de Mendeley usan la convención de nombre corta (por "
     "ejemplo N1.JPEG), y 1 163 de los 5 400 archivos de Zenodo (21 %) se parecen a alguna imagen de Mendeley con correlación "
     "de al menos 0,97 en miniatura, es decir, son copias o versiones aumentadas.",
     "Los archivos de Mendeley usan la convención de nombre corta (por ejemplo N1.JPEG). Con el método de esta actividad, que "
     "solo prueba las 8 rotaciones y espejos, 1 163 de los 5 400 archivos de Zenodo (21 %) aparecían como copias de imágenes "
     "de Mendeley y 12 de ellas tenían otra clase en Zenodo. La búsqueda de la Actividad 5, que admite giros en cualquier "
     "ángulo y zoom, mostró que todas las radiografías de Mendeley tienen copias en Zenodo y que 62 aparecen allí con otra "
     "clase."),
    # Actividad 4 - observaciones
    ("Zenodo 20053147 contiene a Mendeley fxjm8fb6mw, con algunas etiquetas cambiadas.",
     "Zenodo 20053147 contiene a Mendeley fxjm8fb6mw, con algunas etiquetas cambiadas (62 radiografías; ver la Actividad 5)."),
]
for viejo, nuevo in CAMBIOS:
    n = 0
    for p in d.paragraphs:
        for r in p.runs:
            if viejo in r.text:
                r.text = r.text.replace(viejo, nuevo)
                n += 1
    assert n == 1, "no se encontro (o se encontro mas de una vez): %s" % viejo[:60]
d.save(F)
print("Correcciones aplicadas:", len(CAMBIOS))
