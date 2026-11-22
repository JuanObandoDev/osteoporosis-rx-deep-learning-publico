"""Actualiza la Actividad 2 de Bitacora_OE2.docx con la auditoria corregida de rodilla."""
import sys, shutil, docx
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
shutil.copy(F, sys.argv[1])
d = docx.Document(F)
P = d.paragraphs


def bullet(i, lead_esperado, cuerpo):
    p = P[i]
    assert p.runs[0].text == lead_esperado, (i, p.runs[0].text)
    p.runs[1].text = cuerpo
    for r in p.runs[2:]:
        r._r.getparent().remove(r._r)


def normal(i, inicio, texto):
    p = P[i]
    assert p.text.startswith(inicio), (i, p.text[:40])
    p.runs[0].text = texto
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


bullet(44, "Criterios revisados. ",
       "(1) Duplicados por hash promedio de 8×8, exacto y canónico (el mínimo sobre las 8 rotaciones y "
       "espejos, para detectar copias rotadas o espejadas). (2) Duplicados por correlación de píxeles: en "
       "rodilla se compara cada imagen contra todas las demás en miniaturas de 64×64 con las 8 rotaciones y "
       "espejos; los pares con correlación de al menos 0,97 se vuelven a comparar a 224×224 con el mismo "
       "umbral, y los confirmados se agrupan por representante, sin encadenar (cada imagen se une a la más "
       "parecida de las ya agrupadas o abre un grupo nuevo). En cadera 2 y mandíbula se compararon las "
       "imágenes que comparten hash, en miniaturas de 64×64 con el mismo umbral. Entre 0,92 y 0,97 se cuentan "
       "como casi-duplicados, sin fusionarlos. (3) Duplicados que cruzan clases, es decir, la misma "
       "radiografía con dos etiquetas (conflicto de etiqueta). (4) Duplicados que cruzan particiones (fuga de "
       "datos). (5) Formato y resolución: modo de color, profundidad de bits, tamaños y archivos ilegibles. "
       "(6) Intensidad: brillo medio y contraste por clase. (7) Anotaciones propias de cada dataset (marcas, "
       "máscaras, segmentaciones y diagnósticos). (8) Trazabilidad: identificador de paciente, convención de "
       "nombre y formato de los archivos, y marcas de aumentación (imágenes rotadas con las esquinas de relleno).")

normal(46, "Las imágenes únicas se contaron",
       "Las imágenes únicas se contaron por hash canónico, por correlación de píxeles o, en Kaggle, por "
       "paciente. El hash no es confiable en ninguna de las dos direcciones: junta radiografías distintas que "
       "se parecen mucho y deja pasar copias con un recorte o un brillo levemente distinto. Los datasets de "
       "cadera 1 y 3 todavía se auditaron solo por hash.")

bullet(48, "Zenodo 20053147. ",
       "5 400 imágenes, todas de 224×224 y exactamente 1 800 por clase, un balance que sugiere aumentación "
       "artificial. Por correlación de píxeles quedan 3 394 radiografías distintas (el hash marcaba 2 756); "
       "el grupo de copias más grande reúne 17 imágenes. 105 radiografías aparecen con clases distintas "
       "(690 imágenes): 65 como osteopenia y osteoporosis, 22 como normal y osteopenia, 14 como normal y "
       "osteoporosis y 4 en las tres clases. 529 grupos de copias cruzan particiones (301 entre train y val, "
       "167 entre train y test, 57 en las tres y 4 entre test y val). Los nombres de archivo siguen dos "
       "convenciones (por ejemplo N26_aug_2.jpeg y Normal 624_aug_0.jpeg) y el número del nombre no "
       "identifica la radiografía de origen: solo en el 8,3 % de los casos las copias con el mismo número son "
       "la misma imagen. La convención corta (N, OP, OS) reúne 36, 154 y 49 radiografías base por clase, los "
       "mismos conteos de Mendeley fxjm8fb6mw; queda por verificar si son las mismas imágenes. El formato y la "
       "aumentación varían por clase: no hay archivos PNG en osteopenia, y la proporción de imágenes rotadas en "
       "ángulos arbitrarios (con las esquinas de relleno) es del 41 % en normal, 64 % en osteopenia y 56 % en "
       "osteoporosis.")

bullet(49, "Mendeley fxjm8fb6mw. ",
       "239 imágenes sin partición y desbalanceadas (36 normal, 154 osteopenia y 49 osteoporosis). Por "
       "correlación de píxeles quedan 215 radiografías distintas (el hash marcaba 154) y 8 aparecen con dos "
       "clases distintas (4 como osteopenia y osteoporosis y 4 como normal y osteopenia). Tiene 12 tamaños "
       "distintos, de 1024×1024 a 2660×2180 píxeles, en orientación vertical y horizontal.")

bullet(50, "Kaggle (grado Kellgren-Lawrence). ",
       "9 786 imágenes de 224×224 en cuatro particiones (train, val, test y auto_test), con fuerte "
       "desbalance (3 857 de grado 0 frente a 295 de grado 4). Los nombres de archivo traen el identificador "
       "de paciente del estudio OAI y el lado de la rodilla (por ejemplo 9414488L.png). train, val y test "
       "suman 8 260 imágenes de 4 130 pacientes, con una imagen por rodilla y las dos rodillas de cada "
       "paciente; ningún paciente aparece en dos particiones. auto_test contiene 1 526 recortes automáticos "
       "de 811 pacientes que ya están en test, es decir, una versión redundante de test. Los duplicados que "
       "marcaba el hash (4 098 imágenes únicas y 658 grupos que mezclaban grados) son en su mayoría la rodilla "
       "izquierda y la derecha de un mismo paciente, que se parecen al compararlas con espejo; no son copias "
       "ni conflictos de etiqueta, ya que 1 918 pacientes tienen un grado distinto en cada rodilla. La "
       "correlación de píxeles tampoco sirve en este dataset: de los 615 grupos que formó, 401 mezclan "
       "pacientes distintos, porque los recortes estandarizados se parecen demasiado entre sí. Por eso aquí "
       "la unidad de agrupación es el paciente. Su brillo medio (cerca de 155 en escala de 0 a 255) es muy "
       "distinto al de los otros dos datasets de rodilla (entre 55 y 64).")

bullet(60, "Método de duplicados. ",
       "En rodilla la búsqueda por correlación compara todos los pares de imágenes; en cadera 2 y mandíbula "
       "solo los que comparten hash, y FracAtlas y PelviXNet se auditaron solo por hash, por lo que sus cifras "
       "son una cota superior. El método tiene dos límites: no detecta copias rotadas en ángulos arbitrarios "
       "(no múltiplos de 90 grados), y en recortes muy estandarizados confunde radiografías de pacientes "
       "distintos, como se vio en Kaggle. Cuando hay identificador de paciente, la agrupación se hace por "
       "paciente.")

bullet(61, "Metadatos clínicos. ",
       "Solo Kaggle trae identificador de paciente, en el nombre de archivo. Ningún dataset incluye datos "
       "clínicos (edad, sexo o T-score). En los demás la fuga entre particiones solo puede detectarse por "
       "similitud de imagen, no por paciente. Queda por verificar si Mendeley fxjm8fb6mw trae en sus archivos "
       "el T-score que menciona su ficha.")

# --- tabla resumen: filas de rodilla ---
t = d.tables[3]
assert t.rows[0].cells[0].text == "Dataset"
filas = {
    "Rodilla — Zenodo 20053147": ["5 400", "3 394 (correlación)", "105", "529", "1 (224×224)", "Imagen 8 bits"],
    "Rodilla — Mendeley fxjm8fb6mw": ["239", "215 (correlación)", "8", "Sin partición", "12 (1994×2430)", "Imagen 8 bits"],
    "Rodilla — Kaggle KL": ["9 786", "8 260 rodillas de 4 130 pacientes, más 1 526 recortes repetidos de test (por paciente)",
                            "0 (cada rodilla tiene un solo grado)", "0 pacientes (auto_test repite pacientes de test)",
                            "1 (224×224)", "Imagen 8 bits"],
}
for row in t.rows[1:]:
    nombre = row.cells[0].text
    if nombre in filas:
        for j, v in enumerate(filas[nombre], start=1):
            runs = row.cells[j].paragraphs[0].runs
            runs[-1].text = v
            for r in runs[:-1]:
                if r.text:
                    r.text = ""
d.save(F)
print("Actividad 2 actualizada")
