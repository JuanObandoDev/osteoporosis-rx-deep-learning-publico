"""Actualiza la Actividad 2 y agrega la Actividad 3 en Bitacora_OE2.docx."""
import sys, shutil, docx
from docx.shared import Pt
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
shutil.copy(F, sys.argv[1])
d = docx.Document(F)
P = d.paragraphs


def bullet_set(i, lead, cuerpo):
    p = P[i]
    assert p.runs[0].text == lead, (i, p.runs[0].text)
    p.runs[1].text = cuerpo
    for r in p.runs[2:]:
        r._r.getparent().remove(r._r)


def reemplazar(i, viejo, nuevo):
    p = P[i]
    for r in p.runs:
        if viejo in r.text:
            r.text = r.text.replace(viejo, nuevo)
            return
    raise AssertionError((i, viejo))


# ===================== ACTIVIDAD 2: correcciones =====================
reemplazar(44, "(2) Duplicados por correlación de píxeles: en rodilla se compara cada imagen contra todas las demás",
           "(2) Duplicados por correlación de píxeles: en los nueve datasets se compara cada imagen contra todas las demás")
reemplazar(44, " En cadera 2 y mandíbula se compararon las imágenes que comparten hash, en miniaturas de 64×64 con el mismo umbral.", "")
reemplazar(46, " Los datasets de cadera 1 y 3 todavía se auditaron solo por hash.", "")
reemplazar(52, "Hay 22 imágenes en grupos de copias por hash; ninguno mezcla clases y uno cruza particiones.",
           "Por correlación de píxeles quedan 332 radiografías distintas (el hash marcaba 325): hay 5 pares de copias, ninguno con clases distintas, y 2 de esos pares cruzan train y valid.")
reemplazar(53, "pero la correlación de píxeles no confirmó ninguno (hay 11 casi-duplicados).",
           "pero la correlación de píxeles no confirmó ninguno, ni siquiera comparando todos los pares de imágenes.")
reemplazar(54, "Un par de imágenes comparte hash, sin confirmar por correlación.",
           "Un par de imágenes comparte hash, pero la correlación de píxeles no lo confirma: las 150 placas son distintas.")
reemplazar(57, "pero solo 152 radiografías distintas confirmadas por correlación",
           "pero solo 149 radiografías distintas confirmadas por correlación")
reemplazar(57, "En total, 110 grupos confirmados cruzan partes o particiones.",
           "En total, 113 grupos confirmados cruzan partes o particiones (53 entre los dos .rar y 60 entre Secondpart.rar y la parte suelta).")
reemplazar(58, "633 grupos cruzan subconjuntos, 18 de ellos con el de validación.",
           "633 grupos cruzan subconjuntos, 20 de ellos con el de validación.")
bullet_set(60, "Método de duplicados. ",
           "En los nueve datasets la búsqueda por correlación compara todos los pares de imágenes, con confirmación a 224×224 "
           "y agrupación por representante. Ningún grupo encadena imágenes: el más grande reúne 17 en Zenodo y 7 o menos en "
           "los demás. El método tiene dos límites: no detecta copias rotadas en ángulos arbitrarios (no múltiplos de 90 "
           "grados), y en recortes muy estandarizados confunde radiografías de pacientes distintos, como se vio en Kaggle. "
           "Cuando hay identificador de paciente, la agrupación se hace por paciente.")

t = d.tables[3]
filas = {
    "Cadera — FracAtlas (hip == 1)": {2: "332 (correlación)", 4: "2 (train y valid)"},
    "Cadera — PelviXNet": {2: "150 (correlación)"},
    "Mandíbula — Mendeley 73n3kz2k4k": {2: "149 (correlación)", 4: "113 (entre partes)"},
}
for row in t.rows[1:]:
    for j, v in filas.get(row.cells[0].text, {}).items():
        runs = row.cells[j].paragraphs[0].runs
        runs[-1].text = v
        for r in runs[:-1]:
            r.text = ""

# ===================== ACTIVIDAD 3 =====================
def H(text, lvl):
    d.add_paragraph(text, style="Heading %d" % lvl)


def B(lead, text):
    p = d.add_paragraph(style="List Bullet")
    r = p.add_run(lead); r.bold = True
    p.add_run(text)


H("Actividad 3 — Análisis exploratorio de la señal diagnóstica y de los factores de confusión", 2)
B("Propósito. ", "Antes de armonizar y entrenar, determinar en cada dataset si la etiqueta se puede leer en las imágenes, "
  "si se mezcla con variables de adquisición o de procedencia (factores de confusión) y cuánta huella de adquisición traen "
  "las imágenes, dentro de cada dataset y entre los datasets de una misma región.")
B("Procedimiento. ", "Se preparó un notebook por dataset (analisisExploratorioDatasetRodilla1-3, analisisExploratorioDatasetCadera1-3 "
  "y analisisExploratorioDatasetMandibula1-3) y uno conjunto para cadera y otro para mandíbula (analisisExploratorioCaderaConjunto "
  "y analisisExploratorioMandibulaConjunto). Cada notebook lee el índice auditado de la Actividad 2, conserva una imagen por "
  "grupo de duplicados confirmados y extrae representaciones (embeddings) con dos modelos preentrenados, sin reentrenarlos: "
  "ResNet34-OAI, entrenado en radiografías de rodilla del estudio OAI y usado con su preprocesado original a 512 píxeles, y "
  "DenseNet121-XRay, entrenado en radiografías de tórax. No existe un modelo público de cadera ni de panorámicas dentales con "
  "pesos descargables, por lo que en esas regiones el ResNet34-OAI funciona como modelo musculoesquelético de otra región. "
  "En rodilla se compararon además otras dos formas de entregarle la imagen al ResNet34-OAI. Los resultados de esta "
  "actividad corresponden a las imágenes sin armonizar.")
B("Análisis. ", "(1) Agrupamiento (clustering): k-means, aglomerativo y agrupamiento por densidad sobre los embeddings; un "
  "agrupamiento se considera estable si se reproduce al remuestrear los datos (índice de Rand ajustado de al menos 0,80), "
  "y se compara con la etiqueta y con las variables de adquisición (brillo, contraste, tamaño, partición). (2) Sondas "
  "lineales: una regresión logística sobre los embeddings con validación cruzada de 5 particiones, agrupada por duplicados "
  "confirmados (por paciente en Kaggle) y sin las imágenes con etiquetas en conflicto. Se reporta la exactitud balanceada "
  "con su intervalo de confianza del 95 % y, en la sonda principal, la distancia a un modelo nulo con etiquetas permutadas. "
  "Las sondas son: señal (la etiqueta desde la imagen), atajo (la etiqueta solo con tamaño, brillo y contraste), procedencia "
  "(la etiqueta solo con el formato y el nombre del archivo y la rotación), contenido (la etiqueta solo con las marcas del "
  "propio dataset), huella (la partición, el tamaño original o la parte del dataset desde la imagen), control positivo "
  "(rasgos muy visibles que el método tiene que detectar) y origen (de cuál de los tres datasets de la región viene la imagen).")

H("Resultados — Rodilla", 3)
B("Zenodo 20053147. ", "La etiqueta se lee en las imágenes con una exactitud balanceada de 0,666 (IC95 0,645–0,682; azar 0,333) "
  "con DenseNet121-XRay y 0,643–0,655 con ResNet34-OAI. Pero la clase también se adivina sin mirar la anatomía: 0,442 solo con "
  "tamaño, brillo y contraste, y 0,478 solo con el formato, el nombre del archivo y la rotación. Dentro de un mismo formato y "
  "convención de nombre la señal se mantiene o sube (0,75–0,79 en las imágenes sin rotar), así que esas variables no la "
  "explican; pero la revisión visual muestra que la osteopenia es casi siempre una vista frontal y la normal y la "
  "osteoporosis, vistas laterales inclinadas, de modo que la señal no se puede atribuir a la densidad ósea. En las imágenes "
  "con la convención de nombre que coincide con Mendeley la señal baja a 0,42–0,49. La imagen delata además la partición de "
  "origen (0,45–0,53). Los agrupamientos siguen al brillo (información mutua normalizada 0,26), no a la etiqueta.")
B("Mendeley fxjm8fb6mw. ", "La etiqueta no se lee en las imágenes: 0,391 (IC95 0,305–0,482; azar 0,333). En cambio, la imagen "
  "delata casi perfectamente su tamaño original (0,96–1,00), porque unas placas son bilaterales y otras de una sola rodilla, "
  "y los agrupamientos estables separan esos dos formatos (información mutua normalizada 0,46 con el ancho).")
B("Kaggle (control positivo). ", "Agrupando por paciente y sin auto_test, el grado Kellgren-Lawrence se lee con 0,357 (IC95 "
  "0,338–0,377; azar 0,20; kappa ponderado 0,13), a 15 desvíos del modelo nulo, con el ResNet34-OAI y su preprocesado original "
  "a 512 píxeles; con la entrada de ImageNet a 1 024 píxeles baja a 0,304 y con DenseNet121-XRay a 0,254. El grado no se "
  "adivina con tamaño, brillo y contraste (0,270). El método detecta la señal pero la subestima. Una corrida anterior que "
  "agrupaba por similitud de píxeles daba 0,635: la diferencia se debía a fuga entre las dos rodillas de un mismo paciente y a "
  "que se excluían los casos difíciles. Los agrupamientos no recuperan los grados (índice de Rand ajustado 0,013); el único "
  "estable separa las placas sobreexpuestas de las de exposición normal.")

H("Resultados — Cadera", 3)
B("FracAtlas. ", "La fractura se lee en las imágenes con 0,747 (IC95 0,69–0,82; azar 0,50), pero se adivina casi igual sin "
  "mirar la lesión: 0,752 solo con las marcas del dataset (material metálico, otra región en la placa y vista) y 0,698 solo con "
  "tamaño, forma y brillo. La señal no se puede atribuir a la fractura. El control positivo se cumple: los dos modelos detectan "
  "el material metálico (0,81–0,87), la otra región (0,88–0,92) y la vista (0,62–0,74). La imagen delata su tamaño original "
  "(0,84–0,86; azar 0,33). La partición no se usó como huella porque solo las placas fracturadas la tienen.")
B("Mendeley zm6bxzhmfz. ", "Sin etiqueta. La huella de tamaño es baja (0,38–0,44; azar 0,33) y no hay agrupamientos estables: es "
  "una fuente homogénea.")
B("PelviXNet. ", "La etiqueta (fractura de cadera, fractura de pelvis o normal) se lee con 0,500 (IC95 0,41–0,58; azar 0,333), a "
  "3,3 desvíos del modelo nulo. La procedencia no la predice (0,32) y el tamaño, brillo y contraste solo en parte (0,42). La "
  "huella de tamaño no se pudo medir porque 101 de las 150 placas tienen el mismo tamaño.")
B("Las tres fuentes juntas. ", "La fuente de cada imagen se adivina casi siempre: 0,976 con DenseNet121-XRay y 0,989 con "
  "ResNet34-OAI (azar 0,333). Sin mirar la imagen se adivina con 0,988 usando tamaño, forma e intensidad y con 0,922 usando solo "
  "intensidad. Las tres fuentes difieren también en el encuadre (placas con otras regiones, pelvis completa y recorte de la "
  "articulación), así que esta huella mezcla equipo y campo de visión.")

H("Resultados — Mandíbula", 3)
B("Mendeley hxt48yk462. ", "Sin etiqueta. No hay agrupamientos estables y la huella de tamaño no se pudo medir (96 tamaños "
  "distintos, ninguno con 10 imágenes).")
B("Mendeley 73n3kz2k4k. ", "Sin etiqueta. La imagen delata con exactitud 1,000 de cuál de sus dos partes viene, y el agrupamiento, "
  "sin conocer las partes, encuentra dos grupos estables que coinciden exactamente con ellas. Cada parte tiene su propio tamaño "
  "(1309×2888 y 1464×2964); la ficha declara dos equipos (Orthoralix 9200 y Dentio III), pero que cada parte corresponda a un "
  "equipo está por verificar.")
B("DENTEX. ", "En las 678 panorámicas con diagnósticos anotados, la señal es débil y no supera a lo que se adivina sin mirar la "
  "imagen: caries 0,587 (IC95 0,53–0,65) frente a 0,560 solo con tamaño, brillo y contraste; lesión periapical 0,560 frente a "
  "0,570; caries profunda, cerca del azar (0,53; azar 0,50). El control positivo, el diente impactado, se detecta pero débil "
  "(0,64 con ResNet34-OAI y 0,54 con DenseNet121-XRay): son hallazgos pequeños dentro de una panorámica completa reducida a "
  "512 o 224 píxeles. El único agrupamiento estable lo explica la altura de la imagen (información mutua normalizada 0,79).")
B("Las tres fuentes juntas. ", "La fuente se adivina con 0,990 (DenseNet121-XRay) y 0,987 (ResNet34-OAI); sin mirar la imagen, con "
  "0,945 usando tamaño, forma e intensidad y con 0,887 usando solo intensidad. A diferencia de cadera, las tres fuentes tienen el "
  "mismo encuadre, así que esta huella corresponde sobre todo al equipo y al protocolo.")

H("Observaciones", 3)
B("Agrupamiento. ", "En ningún dataset los agrupamientos reproducen la etiqueta. Cuando aparecen grupos estables, los explican "
  "variables de adquisición: brillo, exposición, tamaño o la parte del dataset.")
B("Señal y confusión. ", "Solo los datasets de rodilla traen etiqueta de osteoporosis. En Zenodo la señal está mezclada con la "
  "vista, la aumentación y la procedencia de las imágenes, y en Mendeley no se detecta. En cadera y mandíbula las etiquetas "
  "disponibles (fractura, diagnósticos dentales) también se adivinan en buena parte sin mirar la lesión.")
B("Huella de adquisición. ", "Es alta dentro de varios datasets y muy alta entre los datasets de cada región: la fuente se "
  "adivina en el 98–99 % de los casos, y en buena parte solo con el tamaño, la forma y la intensidad de la imagen.")
B("Límites. ", "Las sondas lineales sobre modelos sin reentrenar subestiman la señal, como mostró el control positivo de Kaggle. "
  "Las panorámicas se deforman al llevarlas a una imagen cuadrada. La vista radiográfica (frontal o lateral) no se pudo medir "
  "de forma automática. Salvo en Kaggle, la unidad de análisis es la imagen y no el paciente.")

d.save(F)
print("bitacora actualizada: parrafos", len(d.paragraphs))
