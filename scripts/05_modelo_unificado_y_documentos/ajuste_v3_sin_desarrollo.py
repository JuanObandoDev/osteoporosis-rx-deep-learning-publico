"""Ajusta propuesta_v3.py: sin menciones a resultados del desarrollo, textos en futuro y Rivera Rosero restaurado."""
import os, re
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "propuesta_v3.py")
s = open(F, encoding="utf-8").read()


def sub(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:70], s.count(a))
    s = s.replace(a, b)


def reemplazar_E(i, texto):
    """Reemplaza el texto completo de E[i] = (...)."""
    global s
    m = re.search(r"^E\[%d\] = \(.*?\)\n(?=E\[|\n# Parrafos)" % i, s, re.S | re.M)
    assert m, i
    s = s[:m.start()] + "E[%d] = (%r)\n" % (i, texto) + s[m.end():]


sub('23: ["morapaz2020"], 24: [],', '23: ["morapaz2020"], 24: ["riverarosero"],')
sub('BORRAR = {157, 159, 165}', 'BORRAR = {157, 159}')
sub('MANUAL = {\n', 'MANUAL = {\n    "riverarosero": "J. A. Rivera Rosero, «Innovación tecnológica y optimización de procesos en entornos educativos y '
    'productivos», Repositorio institucional, Universidad CESMAG, Pasto, 2022.",\n')

reemplazar_E(124, "La pertinencia operativa se ve reforzada por la existencia de investigaciones locales en inteligencia artificial y "
    "generación de datasets sintéticos, que han demostrado la capacidad de la región para desarrollar soluciones tecnológicas "
    "aplicadas a distintos contextos ⟦medinabarahona2023,soto2022⟧. Asimismo, estudios sobre comparación de funciones kernel para "
    "predicción en sistemas energéticos evidencian experiencia en la evaluación de modelos y en la selección de metodologías de "
    "aprendizaje automático ⟦morapaz2020⟧. Estos antecedentes muestran que existe un entorno académico con competencias en el "
    "diseño de sistemas inteligentes y en la preparación de datos para entrenamiento de modelos, lo que respalda la capacidad "
    "operativa del presente proyecto. De igual forma, aportes metodológicos en innovación tecnológica y optimización de procesos en "
    "entornos educativos y productivos fortalecen la base operativa, al demostrar que se cuenta con experiencia en la integración de "
    "herramientas digitales y en la implementación de soluciones interdisciplinarias ⟦riverarosero⟧.")
reemplazar_E(138, "El proyecto se centra en el área de la inteligencia artificial aplicada al análisis de imágenes médicas, "
    "específicamente en la comparación entre modelos de Deep Learning y la interpretación clínica para la detección de hallazgos "
    "radiográficos asociados a osteoporosis. A partir de la revisión de los datasets públicos disponibles, el estudio se delimita a "
    "tres zonas anatómicas: rodilla, cadera y mandíbula. En rodilla se distingue entre casos normales y casos con baja masa ósea "
    "(osteopenia u osteoporosis); en cadera, entre casos normales y casos con fractura, consecuencia característica de la fragilidad "
    "ósea; y en mandíbula, entre panorámicas normales y panorámicas con lesión ósea, como la periodontitis apical o la reabsorción "
    "ósea. La mandíbula tiene carácter exploratorio, dado que los datasets públicos de panorámicas con casos normales confirmados son "
    "escasos. El desequilibrio entre clases y entre zonas se abordará con particiones estratificadas, muestreo ponderado durante el "
    "entrenamiento, aumento controlado de datos (traslación, rotación, ajuste de contraste, escalado) sin generación de datos "
    "sintéticos, y métricas adecuadas para datos desbalanceados. Las limitaciones de los datos, como la procedencia de las etiquetas "
    "o el sesgo asociado a la fuente de las imágenes, se documentarán y se considerarán en la interpretación de los resultados.")
s = s.replace("E[145] = (", "E[97] = ('A esta limitación se suma la escasez de radiografías públicas con etiquetas de osteoporosis: los "
    "repositorios públicos de radiografías con etiquetas de osteoporosis u osteopenia se concentran en la rodilla, mientras que en "
    "cadera y mandíbula los datos disponibles registran hallazgos asociados, como las fracturas por fragilidad o las lesiones "
    "observadas en radiografías panorámicas, y no la densidad mineral ósea. Por ello, el análisis se orienta a la detección de "
    "hallazgos radiográficos que constituyen indicios de osteoporosis en cada región.')\nE[83] = ('El estudio examina cómo los "
    "modelos de aprendizaje profundo pueden distinguir, en cada región, los casos normales de aquellos con hallazgos radiográficos que "
    "indican que la persona tiene o puede llegar a tener osteoporosis: baja masa ósea (osteopenia u osteoporosis) en rodilla, "
    "fracturas en cadera y lesiones óseas en radiografías panorámicas de mandíbula, y cómo su desempeño se compara con la "
    "interpretación de especialistas. Este enfoque se integra con la problemática sanitaria relacionada con la detección oportuna de "
    "una enfermedad de alto impacto en salud pública.')\nE[145] = (", 1)
reemplazar_E(339, "Representación de los datos: Se medirá mediante la organización estructurada de las radiografías en conjuntos de "
    "entrenamiento, validación y prueba, sin que una misma radiografía o paciente aparezca en más de un conjunto, y estratificados "
    "por clase y fuente. La unidad de análisis será la radiografía; cuando el repositorio incluya identificador de paciente, las "
    "particiones se formarán por paciente. Las etiquetas se expresan como un problema binario por región: normal frente a baja masa "
    "ósea (osteopenia u osteoporosis) en rodilla, normal frente a fractura en cadera y normal frente a lesión ósea en mandíbula "
    "⟦willemink2020⟧.")
reemplazar_E(342, "Procesamiento y armonización de datos: El preprocesamiento se medirá comparando, con reglas fijadas antes de cada "
    "experimento, métodos de geometría (redimensionamiento, relleno, recorte al contenido y recorte a la región de interés) y de "
    "intensidad (reescala lineal, z-score por fuente, ecualización de histograma, CLAHE y normalización de Nyul-Udupa) "
    "⟦willemink2020,trojani2024⟧. La reducción de ruido y la corrección de artefactos se incorporarán si el análisis exploratorio "
    "de los datos indica que contribuyen a las diferencias entre fuentes.")
reemplazar_E(345, "La evaluación operativa será cuantitativa y cualitativa: en los datasets que incluyan anotaciones de las lesiones, "
    "como cajas delimitadoras, se medirá la proporción de la activación que cae dentro de la lesión anotada; en todas las regiones, "
    "uno o varios especialistas calificarán la plausibilidad clínica de una muestra de mapas en una escala de 1 a 5 ⟦saporta2022⟧.")
reemplazar_E(353, "Capacidad de generalización del modelo: Se medirá evaluando su capacidad para mantener un rendimiento estable "
    "cuando se enfrenta a radiografías de otras fuentes o con condiciones no vistas durante el entrenamiento, mediante conjuntos de "
    "prueba externos procedentes de fuentes distintas a las de entrenamiento y el análisis del desempeño por subgrupos de fuente y de "
    "características de adquisición ⟦zech2018,yoon2024⟧.")
reemplazar_E(388, "La población de esta investigación está constituida por las radiografías de rodilla, cadera y mandíbula disponibles "
    "en los repositorios públicos seleccionados que cumplan las características técnicas necesarias para su análisis mediante "
    "modelos de Deep Learning. Esta población incluye casos normales y casos con hallazgos radiográficos asociados a osteoporosis "
    "⟦willemink2020⟧. La unidad de análisis será la radiografía. Cuando un repositorio no incluya la edad de cada paciente, la "
    "condición de población adulta se tomará de la descripción del dataset y de la revisión de las imágenes, y se declarará como "
    "limitación.")
reemplazar_E(394, "La recolección de la información se realizará mediante análisis documental y extracción sistemática de datos de "
    "repositorios públicos ⟦willemink2020,gebru2021⟧: se identificarán y descargarán los datasets que cumplan los criterios de "
    "inclusión (radiografía convencional 2D, población adulta, acceso público, licencia compatible y etiquetas útiles para la tarea) "
    "y se registrará para cada imagen su procedencia, su licencia y su etiqueta.")
reemplazar_E(395, "Sobre los datos descargados se aplicará una auditoría técnica a cada dataset: formato, resolución, legibilidad, "
    "duplicados exactos y casi idénticos (incluidas copias giradas o ampliadas), conflictos de etiqueta entre copias y fuga entre "
    "particiones. Las copias se reducirán a una sola imagen por radiografía y las radiografías con etiquetas contradictorias se "
    "excluirán completas. Cada decisión quedará registrada en un manifiesto y el corpus resultante se versionará con sumas de "
    "verificación SHA-256, de modo que pueda reconstruirse y verificarse ⟦oakden2020,northcutt2021⟧.")
reemplazar_E(397, "La validez de las técnicas de recolección se evalúa considerando su capacidad para garantizar que las radiografías "
    "obtenidas representen de manera adecuada el fenómeno investigado. Se asegurará la validez de contenido porque los datasets se "
    "seleccionarán con criterios explícitos de inclusión y exclusión y cada uno se auditará antes de usarlo, de modo que las "
    "radiografías correspondan a las regiones y hallazgos que se pretende estudiar ⟦oakden2020⟧.")
reemplazar_E(398, "En segundo lugar, la validez de constructo depende del estándar de referencia. En este estudio el estándar será la "
    "etiqueta asignada por cada repositorio y no una densitometría (DXA) de cada paciente, lo que constituye una amenaza a la "
    "validez: los datasets públicos pueden contener etiquetas contradictorias entre copias de una misma radiografía y factores de "
    "confusión, es decir, variables de adquisición asociadas a la clase. Para controlarla se excluirán los conflictos de etiqueta, se "
    "medirán los atajos (variables de adquisición que predicen la etiqueta sin mirar la lesión) y se usarán controles positivos "
    "⟦geirhos2020,degrave2021⟧.")
reemplazar_E(399, "Finalmente, la validez de criterio se abordará contrastando las predicciones de los modelos con la interpretación "
    "independiente de especialistas sobre las mismas imágenes (objetivo específico 3) y con conjuntos de prueba externos de otras "
    "fuentes, que no intervendrán en ninguna decisión del entrenamiento ⟦bossuyt2015,park2018⟧.")
reemplazar_E(402, "La confiabilidad de las técnicas de recolección se garantizará con procedimientos automatizados y versionados: el "
    "código de auditoría, deduplicación, armonización y construcción del corpus se conservará en un repositorio con control de "
    "versiones, y cada versión del corpus tendrá sus sumas de verificación, de modo que el proceso produzca el mismo conjunto de datos "
    "en distintos momentos ⟦gebru2021⟧.")
reemplazar_E(403, "Asimismo, la estabilidad de los resultados se evaluará repitiendo los entrenamientos con varias semillas y mediante "
    "validación cruzada, y la concordancia entre especialistas se medirá con el coeficiente kappa, lo que permite distinguir la "
    "variabilidad del modelo de la variabilidad de la lectura humana ⟦pineau2021,cohen1960⟧.")
sub("Como se comparan seis arquitecturas en tres regiones,", "Como se comparan varias arquitecturas en las tres regiones,")
sub("licencias (CC BY 4.0 y, en dos datasets, uso solo no comercial), y el corpus armonizado",
    "licencias, incluidas las que restringen el uso a fines no comerciales, y el corpus armonizado")
sub("que se usa para los entrenamientos de mayor costo computacional.", "que se usará para los entrenamientos de mayor costo computacional.")
open(F, "w", encoding="utf-8").write(s)
print("ok")
