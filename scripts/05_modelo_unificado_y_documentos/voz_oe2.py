"""Bitacora OE2: primera persona plural y presente, correcciones de alcance (OE2 v2, OE3/OE4) y notas sobre lo no realizado."""
import sys, os, copy, shutil
import docx
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = os.path.dirname(os.path.abspath(__file__))
assert not os.path.exists("~$" + F[2:]), "abierta en Word"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_voz.docx"))
d = docx.Document(F)
P = list(d.paragraphs)
assert P[3].text.startswith("Componer un conjunto de modelos de aprendizaje profundo para el análisis automatizado")
assert P[477].text.startswith("Sobreajuste.") and P[215].text.startswith("Huella residual.") and P[367].text.startswith("Estabilidad.")

# Texto completo del cuerpo (sin el titulo en negrita) por indice de parrafo. (lead, texto) cambia tambien el titulo.
R = {
3: "Componer un conjunto de modelos de aprendizaje profundo para la detección automatizada de hallazgos radiográficos asociados a "
   "osteoporosis frente a casos normales en radiografías de rodilla, cadera y mandíbula, con proceso de armonización de datos para "
   "la estandarización de características visuales.",
6: "El estudio se limita a tres zonas anatómicas: rodilla, cadera y mandíbula. Para cada zona buscamos tres datasets públicos, con el "
   "fin de disponer de fuentes heterogéneas (distintos equipos, instituciones y protocolos de adquisición) sobre las cuales aplicamos "
   "después el proceso de armonización. Descartamos ampliar a más zonas anatómicas para no aumentar la complejidad del proyecto.",
7: "(1) Solo imágenes radiográficas convencionales 2D (excluimos tomografía, resonancia, densitometría DXA y otras modalidades); (2) "
   "población adulta; (3) acceso público o con registro gratuito; (4) imágenes de la zona anatómica identificables sin ambigüedad; (5) "
   "preferencia por datasets con etiqueta de osteoporosis, osteopenia o densidad mineral ósea y, en su ausencia, datasets con otra "
   "etiqueta clínica documentada.",
8: "Consultamos Zenodo, Mendeley Data, Kaggle, figshare y sitios institucionales, además de las secciones de disponibilidad de datos "
   "de artículos científicos recientes. Los términos que empleamos (en inglés) son: \"knee / hip / dental panoramic X-ray osteoporosis "
   "dataset\", \"hip radiograph bone mineral density\", \"proximal femur radiograph DXA\", \"mandibular cortical index dataset\", "
   "\"panoramic radiographs mandible segmentation\".",
10: "En rodilla partimos de tres datasets identificados previamente por el investigador:",
23: "al intentar acceder, el dataset no carga. Además contiene varias zonas anatómicas (pie, rodilla, tobillo y cadera), por lo que "
    "presenta el mismo problema de extracción que Bone Fracture Multi-Region. Lo reemplazamos por Pelvic X-ray images for PelviXNet model.",
24: "sus 115 radiografías de pelvis son de proyección lateral. En esa vista el fémur proximal queda superpuesto y se aprecia peor que en "
    "la proyección anteroposterior (AP), que es la de los demás datasets de cadera. Por la posición del paciente y la vista de la "
    "radiografía preferimos la AP.",
27: "contiene muy pocas radiografías de cadera y pelvis; lo dejamos como respaldo.",
28: "sus términos permiten el uso para investigación no comercial, pero imponen restricciones incompatibles con el proyecto: (1) el "
    "investigador no puede dar acceso a la base a colegas ni asociados, lo que impide que otras personas revisen o reproduzcan el "
    "trabajo; (2) no se permite reproducir la base ni guardarla en otros medios de almacenamiento, en conflicto con nuestro flujo de "
    "trabajo en Google Colab y Google Drive; (3) se prohíbe su redistribución, por lo que el corpus armonizado derivado no podría "
    "compartirse para verificar resultados; (4) el acceso depende de la aprobación de un formulario y el investigador asume "
    "responsabilidad legal personal por el uso. Además, no aporta etiquetas de osteoporosis que los demás datasets no tengan. Lo "
    "reemplazamos por DENTEX, de acceso libre con licencia CC BY 4.0.",
30: "Solo los datasets de rodilla traen etiqueta de osteoporosis. En cadera y mandíbula no encontramos ningún dataset público con "
    "etiqueta de osteoporosis, osteopenia o densidad mineral ósea: los seleccionados tienen etiquetas de fractura, de segmentación o de "
    "hallazgos dentales. Los datasets de cadera y mandíbula con DXA pareada que reporta la literatura solo están disponibles por "
    "solicitud a sus autores.",
43: "Preparamos un notebook por dataset (nueve en total: auditoriaDatasetRodilla1-3, auditoriaDatasetCadera1-3 y "
    "auditoriaDatasetMandibula1-3) y los ejecutamos en Google Colab sin GPU. Cada notebook descarga el dataset, lo indexa registrando "
    "la partición de origen de cada imagen (train, test, val o la subdivisión propia del dataset) y genera un índice auditado, con una "
    "fila por imagen (clase, partición, formato, tamaño, estadísticas de intensidad y huellas), que guardamos en Google Drive junto con "
    "una tabla comparativa común a los nueve datasets.",
44: "(1) Duplicados por hash promedio de 8×8, exacto y canónico (el mínimo sobre las 8 rotaciones y espejos, para detectar copias "
    "rotadas o espejadas). (2) Duplicados por correlación de píxeles: en los nueve datasets comparamos cada imagen contra todas las "
    "demás en miniaturas de 64×64 con las 8 rotaciones y espejos; los pares con correlación de al menos 0,97 los volvemos a comparar a "
    "224×224 con el mismo umbral, y los confirmados los agrupamos por representante, sin encadenar (cada imagen se une a la más "
    "parecida de las ya agrupadas o abre un grupo nuevo). Los pares entre 0,92 y 0,97 los contamos como casi-duplicados, sin "
    "fusionarlos. (3) Duplicados que cruzan clases, es decir, la misma radiografía con dos etiquetas (conflicto de etiqueta). (4) "
    "Duplicados que cruzan particiones (fuga de datos). (5) Formato y resolución: modo de color, profundidad de bits, tamaños y "
    "archivos ilegibles. (6) Intensidad: brillo medio y contraste por clase. (7) Anotaciones propias de cada dataset (marcas, máscaras, "
    "segmentaciones y diagnósticos). (8) Trazabilidad: identificador de paciente, convención de nombre y formato de los archivos, y "
    "marcas de aumentación (imágenes rotadas con las esquinas de relleno).",
46: "Contamos las imágenes únicas por hash canónico, por correlación de píxeles o, en Kaggle, por paciente. El hash no es confiable en "
    "ninguna de las dos direcciones: junta radiografías distintas que se parecen mucho y deja pasar copias con un recorte o un brillo "
    "levemente distinto.",
51: "Con el protocolo de la Actividad 5 (correlación de píxeles después de girar y ampliar) reunimos las copias de una misma "
    "radiografía. La misma placa de Mendeley aparece en Zenodo varias veces, girada o recortada, y con las tres etiquetas a la vez. "
    "Significa que Zenodo no es independiente de Mendeley y que, en esas copias, su etiqueta no es confiable: sin deduplicar, el modelo "
    "vería la misma rodilla con clases distintas o la encontraría a la vez en entrenamiento y en prueba. Por eso excluimos completos "
    "los grupos con etiquetas distintas.",
59: "116 panorámicas en gris de 8 bits, cada una con las segmentaciones de los dos odontólogos. Hay un par duplicado confirmado (2.png "
    "y 32.png), así que quedan 115 únicas. El acuerdo entre anotadores es alto (Dice medio 0,985; mínimo 0,953) y 20 segmentaciones son "
    "idénticas píxel a píxel. En la imagen 109.png las segmentaciones miden 1 320 píxeles de alto y la imagen 1 310, por lo que la "
    "excluimos de la comparación. Tiene 96 tamaños distintos y la mandíbula ocupa en promedio el 49 % de la imagen.",
63: "Revisamos a la vista muestras de cada parte del paquete 73n3kz2k4k para confirmar lo que indica la correlación de píxeles. Las "
    "partes 2 y 3 contienen las mismas panorámicas, y Secondpart es la parte 1 reescalada a 512×1024. El paquete tiene menos "
    "radiografías distintas de las que declara (149 frente a 221) y, sin deduplicar, una misma panorámica podría quedar en "
    "entrenamiento y en prueba.",
66: "En los nueve datasets la búsqueda por correlación compara todos los pares de imágenes, con confirmación a 224×224 y agrupación "
    "por representante. Ningún grupo encadena imágenes: el más grande reúne 17 en Zenodo y 7 o menos en los demás. El método tiene dos "
    "límites: no detecta copias rotadas en ángulos arbitrarios (no múltiplos de 90 grados), y en recortes muy estandarizados confunde "
    "radiografías de pacientes distintos, como vemos en Kaggle. Cuando hay identificador de paciente, agrupamos por paciente.",
71: "Preparamos un notebook por dataset (analisisExploratorioDatasetRodilla1-3, analisisExploratorioDatasetCadera1-3 y "
    "analisisExploratorioDatasetMandibula1-3) y uno conjunto para cadera y otro para mandíbula (analisisExploratorioCaderaConjunto y "
    "analisisExploratorioMandibulaConjunto). Cada notebook lee el índice auditado de la Actividad 2, conserva una imagen por grupo de "
    "duplicados confirmados y extrae representaciones (embeddings) con dos modelos preentrenados, sin reentrenarlos: ResNet34-OAI, "
    "entrenado en radiografías de rodilla del estudio OAI y usado con su preprocesado original a 512 píxeles, y DenseNet121-XRay, "
    "entrenado en radiografías de tórax. No existe un modelo público de cadera ni de panorámicas dentales con pesos descargables, por "
    "lo que en esas regiones usamos el ResNet34-OAI como modelo musculoesquelético de otra región. En rodilla comparamos además otras "
    "dos formas de entregarle la imagen al ResNet34-OAI. Los resultados de esta actividad corresponden a las imágenes sin armonizar.",
72: "(1) Agrupamiento (clustering): k-means, aglomerativo y agrupamiento por densidad sobre los embeddings; consideramos estable un "
    "agrupamiento si se reproduce al remuestrear los datos (índice de Rand ajustado de al menos 0,80), y lo comparamos con la etiqueta "
    "y con las variables de adquisición (brillo, contraste, tamaño, partición). (2) Sondas lineales: una regresión logística sobre los "
    "embeddings con validación cruzada de 5 particiones, agrupada por duplicados confirmados (por paciente en Kaggle) y sin las "
    "imágenes con etiquetas en conflicto. Reportamos la exactitud balanceada con su intervalo de confianza del 95 % y, en la sonda "
    "principal, la distancia a un modelo nulo con etiquetas permutadas. Las sondas son: señal (la etiqueta desde la imagen), atajo (la "
    "etiqueta solo con tamaño, brillo y contraste), procedencia (la etiqueta solo con el formato y el nombre del archivo y la "
    "rotación), contenido (la etiqueta solo con las marcas del propio dataset), huella (la partición, el tamaño original o la parte del "
    "dataset desde la imagen), control positivo (rasgos muy visibles que el método tiene que detectar) y origen (de cuál de los tres "
    "datasets de la región viene la imagen).",
77: "Tomamos al azar una radiografía distinta por clase para ver si las clases difieren en algo más que el hueso. La osteopenia es "
    "casi siempre una placa con las dos rodillas, girada; la normal y la osteoporosis son placas de una sola rodilla, muchas laterales. "
    "El tipo de placa delata la clase: un modelo puede acertar la osteopenia por el formato y no por la densidad ósea. Vigilamos este "
    "atajo en todas las evaluaciones siguientes (prueba externa, evaluación por tipo de placa y explicabilidad).",
81: "Agrupamos las placas de Mendeley por su tamaño original, porque la sonda adivina ese tamaño casi sin error. Cada tamaño "
    "corresponde a un formato distinto: una rodilla en placa vertical (1994×2430) o las dos rodillas (1024×1024 y 2660×2180). Lo que "
    "el modelo reconoce es el formato de la placa, no un rasgo de la enfermedad; y como casi todas las placas bilaterales son "
    "osteopenia, el formato también se mezcla con la clase.",
84: "La fractura se lee en las imágenes con 0,747 (IC95 0,69–0,82; azar 0,50), pero se adivina casi igual sin mirar la lesión: 0,752 "
    "solo con las marcas del dataset (material metálico, otra región en la placa y vista) y 0,698 solo con tamaño, forma y brillo. La "
    "señal no se puede atribuir a la fractura. El control positivo se cumple: los dos modelos detectan el material metálico "
    "(0,81–0,87), la otra región (0,88–0,92) y la vista (0,62–0,74). La imagen delata su tamaño original (0,84–0,86; azar 0,33). No "
    "usamos la partición como huella porque solo las placas fracturadas la tienen.",
86: "La etiqueta (fractura de cadera, fractura de pelvis o normal) se lee con 0,500 (IC95 0,41–0,58; azar 0,333), a 3,3 desvíos del "
    "modelo nulo. La procedencia no la predice (0,32) y el tamaño, brillo y contraste solo en parte (0,42). La huella de tamaño no se "
    "puede medir porque 101 de las 150 placas tienen el mismo tamaño.",
89: "Sin etiqueta. No hay agrupamientos estables y la huella de tamaño no se puede medir (96 tamaños distintos, ninguno con 10 imágenes).",
100: "Las sondas lineales sobre modelos sin reentrenar subestiman la señal, como muestra el control positivo de Kaggle. Las panorámicas "
     "se deforman al llevarlas a una imagen cuadrada. La vista radiográfica (frontal o lateral) no se puede medir de forma automática. "
     "Salvo en Kaggle, la unidad de análisis es la imagen y no el paciente.",
103: "Preparamos el notebook sintesisComparativaDatasets, que no necesita GPU ni imágenes: lee de Google Drive los índices auditados, la "
     "tabla comparativa de las auditorías, las tablas de sondas y los embeddings de los análisis exploratorios. Medimos la huella de "
     "origen en rodilla con la misma sonda lineal que en cadera y mandíbula, agrupando por paciente en Kaggle y sin auto_test. Buscamos "
     "las imágenes repetidas entre datasets por similitud de embeddings (DenseNet121-XRay, sin armonizar), y el único caso sospechoso, "
     "Zenodo frente a Mendeley fxjm8fb6mw, lo confirmamos comparando los píxeles con el mismo método de la Actividad 2 (correlación de "
     "al menos 0,97 a 224×224, con las 8 rotaciones y espejos) y revisando los pares a simple vista.",
108: "Resume todas las sondas sin armonizar en una sola escala, la ganancia sobre el azar (0 = azar, 1 = perfecto), para comparar "
     "datasets con distinto número de clases. Las columnas de huella son las más altas en todos (0,98 a 1,00 entre datasets): la fuente "
     "se reconoce mucho mejor que la etiqueta. Las señales más altas son las de Zenodo y FracAtlas (0,50 y 0,49), pero en FracAtlas el "
     "atajo y la procedencia son casi igual de altos. Este resultado motiva la armonización (Actividad 6) y nuestra decisión de medir "
     "siempre el atajo junto con la señal.",
114: "Las 239 imágenes de Mendeley fxjm8fb6mw están dentro de Zenodo 20053147: todas tienen una gemela con correlación de píxeles de "
     "0,999 a 1,000, y los pares se ven idénticos, con las mismas marcas. Los archivos de Mendeley usan la convención de nombre corta "
     "(por ejemplo N1.JPEG). Con el método de esta actividad, que solo prueba las 8 rotaciones y espejos, 1 163 de los 5 400 archivos de "
     "Zenodo (21 %) aparecen como copias de imágenes de Mendeley y 12 de ellas tienen otra clase en Zenodo. La búsqueda de la "
     "Actividad 5, que admite giros en cualquier ángulo y zoom, muestra que todas las radiografías de Mendeley tienen copias en Zenodo "
     "y que 62 aparecen allí con otra clase. Entre los demás pares de datasets no aparece ninguna imagen repetida: la similitud máxima "
     "queda por debajo de la que tienen las imágenes de cada dataset entre sí.",
125: "Preparamos el notebook protocoloDeduplicacion, que no necesita GPU. Parte de los índices auditados de la Actividad 2 y de los "
     "embeddings de la Actividad 3, y solo descarga las imágenes de Zenodo y Mendeley de rodilla. El resultado es un manifiesto con una "
     "fila por imagen (manifiesto_dedup.csv) que registra su grupo, su representante, su etiqueta final y la decisión tomada con su "
     "motivo. No borramos ningún archivo: las actividades siguientes leen el manifiesto.",
127: "La búsqueda de la auditoría solo prueba las 8 rotaciones y espejos, y en Zenodo hay copias giradas en cualquier ángulo y "
     "ampliadas. Entre todas las radiografías distintas de Zenodo y Mendeley buscamos copias girando de −44° a +44° (cada 4°, sobre las "
     "8 rotaciones y espejos) y ampliando hasta 1,5 veces, comparando el centro de la imagen a 48×48 y confirmando a 128×128 con el "
     "ángulo y el zoom afinados. Como referencia usamos un modelo nulo: la misma búsqueda entre radiografías distintas de Mendeley "
     "(mediana 0,949; percentil 99, 0,977; máximo 0,983). Consideramos copia lo que supera el percentil 99 del nulo (0,977). Primero "
     "probamos un umbral de 0,985, por encima del máximo del nulo; la revisión visual muestra que los pares entre 0,977 y 0,985 también "
     "son copias, y que por debajo de 0,977 son radiografías distintas.",
130: "Para cada radiografía de Zenodo y Mendeley buscamos su candidato más parecido después de girar y ampliar (azul) y lo comparamos "
     "con un modelo nulo: la misma búsqueda entre radiografías de Mendeley que sabemos que son distintas (rojo). El umbral de copia es "
     "el percentil 99 del nulo (0,977): por encima, el parecido es mayor que el de dos radiografías distintas. Los candidatos se "
     "concentran cerca de 1, lo que confirma que la mayoría son copias y no rodillas parecidas.",
133: "Revisamos a la vista pares a ambos lados del umbral para validar el criterio numérico. Arriba, entre 0,977 y 0,985, los pares son "
     "la misma radiografía girada o recortada, por lo que bajamos el primer umbral (0,985) a 0,977. Abajo, justo por debajo del umbral, "
     "son radiografías distintas. El umbral elegido separa bien las copias de las radiografías distintas.",
134: "Las imágenes con un vecino de correlación entre 0,92 y 0,97 no las fusionamos, pero las obligamos a quedar en la misma partición "
     "junto a su vecino más parecido (por embeddings). Lo mismo aplicamos a los pares sospechosos entre datasets de cadera y de mandíbula.",
135: "De cada radiografía entra una sola imagen, elegida con una regla fija: el dataset original antes que el derivado (Mendeley antes "
     "que Zenodo); en DENTEX, el subconjunto con la anotación más completa; un nombre de archivo que no indique aumentación ni "
     "exportación de Roboflow; sin las esquinas de relleno de un giro; la mayor resolución; y, si sigue el empate, la ruta en orden "
     "alfabético. Las copias aumentadas no entran; el aumento de datos lo hacemos de forma controlada en la Actividad 8.",
136: "Si las imágenes de una misma radiografía tienen etiquetas distintas, excluimos la radiografía completa. No hay una referencia "
     "clínica (DXA o T-score) para decidir cuál es la correcta, y votar por mayoría no sirve, porque las copias de un mismo archivo no "
     "son evidencias independientes. En DENTEX los diagnósticos son por diente y unimos los de todas las copias; una radiografía sin "
     "anotación de diagnóstico queda como desconocida, no como sana.",
137: "Excluimos auto_test de Kaggle (1 526 recortes de 811 pacientes que ya están en test). Los datasets sin etiqueta los deduplicamos y "
     "entran como material sin etiqueta.",
141: "La búsqueda con giro y zoom encuentra 1 193 enlaces de copia entre Zenodo y Mendeley: todas las radiografías de Mendeley tienen "
     "copias en Zenodo, giradas, ampliadas o espejadas. También encuentra 4 549 enlaces de copia dentro de Zenodo, con lo que sus 3 394 "
     "radiografías distintas según la auditoría se reducen a 1 674. El grupo más grande reúne 43 imágenes de una misma radiografía.",
145: "112 radiografías aparecen con etiquetas distintas: 62 entre Mendeley y sus copias de Zenodo y 50 solo dentro de Zenodo. Las "
     "combinaciones son osteopenia y osteoporosis (56), normal y osteoporosis (36), normal y osteopenia (15) y las tres clases (5). Las "
     "excluimos completas: 1 549 archivos de Zenodo y 79 de Mendeley.",
148: "Grupos en los que la misma radiografía tiene etiquetas distintas según el archivo (por ejemplo, osteoporosis en Mendeley y normal "
     "en Zenodo). Como no se puede saber cuál es la correcta, los excluimos completos: conservarlos enseñaría al modelo dos respuestas "
     "para la misma imagen. Son 112 radiografías, lo que indica además que las etiquetas de Zenodo deben tomarse con cautela.",
149: "Conservamos las 8 260 rodillas de 4 130 pacientes, sin conflictos de etiqueta. Sus particiones originales no tienen fuga entre pacientes.",
152: "Excluimos 5 duplicados y quedan 332 radiografías. Sus 119 casi-duplicados los agrupamos para la partición (230 grupos), y 13 de "
     "esos grupos están repartidos entre particiones originales distintas.",
156: "Excluimos 126 copias y quedan 149 radiografías: la parte Secondpart es una exportación de Roboflow de la parte 1 y la tercera "
     "parte repite casi por completo a la segunda. Conservamos el archivo original de la parte 1 y, en la otra serie, el de mayor "
     "resolución. Registramos el lote de cada imagen (partes 1 y Secondpart frente a partes 2 y 3) para comprobar en la Actividad 6 si la "
     "separación entre partes se debe al equipo.",
157: "Excluimos 937 copias entre subconjuntos y quedan 2 716 radiografías; 678 tienen diagnósticos y 2 038 quedan como desconocidas. "
     "650 grupos están repartidos entre subconjuntos distintos.",
158: "Excluimos 1 duplicado y quedan 115 radiografías.",
162: "El corpus con esta etiqueta se reduce a 1 562 radiografías que, en la práctica, vienen de una sola fuente. Osteopenia es la clase "
     "más afectada por la exclusión (312 radiografías), lo que tenemos en cuenta al balancear el corpus en la Actividad 7.",
163: "Zenodo, FracAtlas, 73n3kz2k4k y DENTEX traen copias o casi-duplicados repartidos entre particiones. Rehacemos las particiones en la "
     "Actividad 7 por grupo de partición; las de Kaggle se mantienen.",
164: "La búsqueda por correlación no detecta copias con recortes mayores a 1,5 veces o con cambios fuertes de brillo, y alguna copia "
     "puede quedar justo por debajo del umbral. Fuera de rodilla, elegimos el vecino de cada casi-duplicado por embeddings y solo lo "
     "usamos para la partición.",
167: "Preparamos el notebook evaluacionArmonizacion, que corremos una vez por región con GPU. Usa solo las imágenes conservadas en la "
     "Actividad 5, con una muestra de 1 500 pacientes de Kaggle (3 000 rodillas) y, en DENTEX, las 678 panorámicas con diagnósticos más "
     "una muestra del resto hasta 1 200. Reducimos cada imagen una vez (lado mayor de 1 024 píxeles, sin deformar) y sobre ella "
     "aplicamos cada combinación. Los embeddings salen de los mismos dos modelos de las actividades anteriores: DenseNet121-XRay y "
     "ResNet34-OAI con su preprocesado nativo a 512 píxeles.",
168: "G0, redimensionar a un cuadrado deformando (lo usado hasta ahora); G1, rellenar hasta un cuadrado sin deformar; G2, recortar al "
     "contenido (quitar bordes y rellenos de giro) y rellenar; G3, recorte a la región de interés con reglas simples, sin modelo: en "
     "rodilla, separar las placas bilaterales y quedarse con una rodilla, enderezar con el eje óseo y recortar alrededor de la interlínea "
     "articular; en mandíbula, recortar la zona dental central de la panorámica; en cadera, igual que G2, porque ubicar la articulación "
     "en placas que abarcan partes distintas del cuerpo necesitaría un detector. En rodilla probamos además G4, una región de interés "
     "adaptativa que no vuelve a recortar las imágenes que ya son un recorte de la articulación (ancho del hueso / alto de la imagen ≥ "
     "0,40; en las placas completas de Mendeley llega como máximo a 0,38). G4 decide mirando solo la imagen, sin el dataset ni la etiqueta.",
169: "I0, reescala lineal por imagen; I1, z-score con la media y el desvío de cada fuente; I2, ecualización de histograma; I3, CLAHE; I4, "
     "Nyul-Udupa. Calculamos las estadísticas de I1 e I4 solo sobre el contenido (sin fondo ni relleno), con 100 imágenes por dataset y "
     "sin etiquetas. En I4, la escala estándar es una sola por región: el promedio de los landmarks de las tres fuentes, con el mismo "
     "peso cada una.",
170: "Primero evaluamos las geometrías con I0; luego, las intensidades sobre la mejor geometría y sobre G0, para comparar con la Actividad 3.",
172: "Fijada antes de correr: elegimos la combinación con menor huella media (promedio de los dos modelos) entre las que no bajan ninguna "
     "señal ni control más de 0,02 respecto de G0 + I0, salvo que el IC95 de la nueva aún alcance el valor de G0 + I0. Si dos "
     "combinaciones quedan a menos de 0,005, gana la más simple.",
176: "Es lo único que reduce la huella: con DenseNet pasa de 0,984 a 0,875 (G3) y el atajo sin imagen de 0,779 a 0,643, porque las "
     "placas completas de Mendeley quedan recortadas en la articulación, como los recortes de Kaggle. Pero baja la señal de Zenodo (0,80 "
     "a 0,76) y el grado KL de Kaggle con ResNet34-OAI (0,632 a 0,588), porque también recorta otra vez imágenes que ya eran un recorte. "
     "G4 reconoce como recorte el 91 % de Kaggle, el 33 % de Zenodo y ninguna placa de Mendeley. Su primera versión separa como "
     "bilaterales algunos recortes por la escotadura intercondílea; al corregirlo, G4 mantiene la reducción (0,880), pero el grado KL aún "
     "baja de 0,632 a 0,600, fuera del margen.",
180: "Muestra lo que recibe el modelo con cada método de geometría (G0 a G4); la revisamos para ver qué cambia antes de medirlo. G0, G1 "
     "y G2 casi no cambian las imágenes; G3 y G4 recortan la articulación, de modo que las placas completas de Mendeley se parecen a los "
     "recortes de Kaggle, que es lo que podría reducir la huella. También vemos que en Zenodo el recorte amplía imágenes que ya eran "
     "pequeñas y deja fuera parte de la rodilla, lo que explica que G3 baje la señal.",
186: "Exactitud de la sonda que adivina el dataset de origen con cada combinación; menor es mejor y la línea punteada es el azar "
     "(0,333). Todas quedan cerca de 1 salvo G3 y G4 con DenseNet121-XRay (cerca de 0,88), y esas dos, igual que CLAHE, bajan la señal "
     "o el control positivo, por lo que la regla las descarta. Elegimos G0 + I0: en rodilla ninguna armonización admisible reduce la huella.",
194: "Lo que recibe el modelo en cadera con cada geometría. Las tres fuentes abarcan partes distintas del cuerpo (fémur proximal, pelvis "
     "completa o ambas) y rellenar o recortar bordes no cambia eso. Para igualar el encuadre haría falta un detector de la articulación, "
     "que no usamos; por eso dejamos la diferencia de encuadre como limitación declarada de la región.",
197: "Huella de origen en cadera con cada combinación. Todas quedan entre 0,97 y 1,00, lejos del azar, y la ecualización, CLAHE y Nyul "
     "además bajan la señal o el control. Ninguna combinación reduce la huella sin perder señal, así que mantenemos G0 + I0 y la cadera "
     "conserva la huella de encuadre como limitación.",
205: "Lo que recibe el modelo en mandíbula con cada geometría. G1 y G2 conservan los bordes, las ramas y los rótulos de cada fuente; G3 "
     "recorta la zona dental central y deja las tres fuentes con un encuadre parecido, que es lo que buscamos para reducir la huella.",
208: "Huella de origen en mandíbula con cada combinación. Solo las combinaciones con G3 (recorte dental) la bajan, a 0,93–0,96; entre "
     "ellas elegimos G3 + I1 (z-score por fuente), la más simple de las que cumplen la regla. Es la única región donde la armonización "
     "reduce la huella, aunque sigue lejos del azar.",
211: "En la Actividad 3 cada dataset ajusta sus propios landmarks, de modo que cada fuente va a una escala estándar distinta y la huella "
     "sube (hasta 1,000 en cadera y mandíbula). Con una escala común por región la huella ya no sube de forma apreciable, pero tampoco baja.",
213: "Lo único que la reduce es igualar qué parte del cuerpo y con qué escala muestra la imagen: en mandíbula funciona; en rodilla la "
     "reduce (0,98 a 0,88 con DenseNet), pero con reglas simples cuesta algo de señal válida (grado KL −0,03). Parte de lo que baja en "
     "Zenodo podría ser señal espuria del tipo de placa, que la regla no distingue. Un localizador de la articulación más fiable queda "
     "como opción.",
215: "Aun en el mejor caso, la fuente de cada imagen se adivina con 0,95 o más (azar 0,333): un modelo entrenado con este corpus puede "
     "reconocer de qué dataset viene cada imagen.",
218: "Preparamos el notebook corpusArmonizado, que no necesita GPU y reutiliza las funciones de lectura y armonización de la Actividad 6. "
     "Antes de empezar verifica que la cadena de cada región coincida con la seleccionada en la Actividad 6.",
221: "No eliminamos ninguna imagen. En entrenamiento cada imagen lleva un peso para que, dentro de cada tarea, cada clase pese lo mismo "
     "y, dentro de cada clase, cada fuente también. Validación y prueba conservan su distribución natural. En el diagnóstico dental "
     "(multietiqueta) y en las imágenes sin etiqueta el peso es 1; el desbalance de cada diagnóstico lo compensamos en la Fase 3 con un "
     "peso por etiqueta. El aumento de datos lo definimos en la Actividad 8.",
223: "PNG de 8 bits con lado mayor de 1 024 píxeles, sin deformar (en mandíbula, recortadas a la región de interés y rellenadas a "
     "cuadrado). Las guardamos en Google Drive como un zip por región (tesis_corpus/v1), junto con corpus_v1.csv, que registra para cada "
     "imagen su ruta original y armonizada, tarea, etiqueta, grupo, partición y peso.",
226: "Ningún grupo de partición queda en dos particiones; Mendeley fxjm8fb6mw está completo en la prueba externa; Kaggle conserva sus "
     "particiones; las 3 imágenes sin etiqueta que quedan en prueba pertenecen al grupo de una imagen etiquetada de prueba; solo las "
     "imágenes de entrenamiento llevan peso, y todas tienen su archivo armonizado.",
240: "Con Mendeley fuera, cada tarea con etiqueta se entrena con un solo dataset, de modo que el peso por fuente no actúa todavía y el "
     "peso queda en un balanceo por clase. El mecanismo queda listo por si se agregan fuentes. La huella de origen (0,95 o más) sigue "
     "presente y la controlamos en la evaluación (OE3).",
241: "La prueba de FracAtlas tiene 8 fracturas y la de PelviXNet 8 por clase: sus métricas tienen intervalos de confianza amplios.",
243: "Definir las variaciones que aplicamos en la Fase 3 a las imágenes de entrenamiento para que los modelos no memoricen detalles de "
     "cada placa, sin repetir lo encontrado en Zenodo, donde la aumentación es distinta para cada clase y delata la etiqueta.",
244: "Preparamos el notebook aumentoDatos, que lee el corpus v1 de la Actividad 7 y usa los mismos dos modelos y sondas de las "
     "actividades anteriores. Definimos la función de aumento una sola vez y la guardamos como aumento.py junto al corpus, de modo que la "
     "Fase 3 aplique exactamente lo evaluado.",
245: "La misma política para todas las clases y fuentes de una región; solo en entrenamiento y al vuelo, sin guardar copias (la Actividad "
     "5 elimina las copias justamente para evitarlas); variaciones anatómicamente plausibles, sobre la imagen ya armonizada y con "
     "intensidades suaves para no deshacer la Actividad 6. Las zonas vacías que dejan los giros las rellenamos con negro, igual en todas "
     "las clases.",
247: "Con una muestra del entrenamiento de cada región (rodilla 1 500: Zenodo 750 y Kaggle 750; cadera 441; mandíbula 1 500) comparamos "
     "tres condiciones: sin aumento, suave y moderada. Cada imagen recibe siempre la misma variación (semilla fija). Entrenamos las "
     "sondas de señal y de los controles positivos con imágenes originales y las evaluamos con las aumentadas; la huella de origen la "
     "medimos con las imágenes aumentadas.",
248: "Fijada antes de correr: una política cumple si no baja ninguna señal ni control más de 0,02 respecto de sin aumento (salvo que su "
     "IC95 aún alcance ese valor) y no sube la huella más de 0,02 (con la misma salvedad). Avanzamos de la suave a la moderada y elegimos "
     "la última que cumple sin saltar ninguna; si la suave no cumple, la región queda sin aumento.",
251: "Sin aumento. Con la política suave el grado KL de Kaggle baja con DenseNet121-XRay de 0,315 a 0,221; con ResNet34-OAI no baja "
     "(0,582 a 0,592) y la osteoporosis apenas cambia (0,768 a 0,750). La caída es igual con la suave que con la moderada, lo que apunta "
     "al espejo izquierda-derecha, la única transformación que no es pequeña en la política suave: el modelo de tórax no reconoce igual "
     "una rodilla espejada, mientras que el de rodilla está entrenado con ambos lados.",
256: "Ejemplo de lo que hace cada política de aumento en rodilla (giro, escala, desplazamiento y cambios suaves de brillo), con dos "
     "sorteos de cada una. Las variaciones son pequeñas y anatómicamente plausibles, y el relleno negro de los giros es igual en todas "
     "las clases, para no crear un atajo como el de Zenodo. En rodilla decidimos no aumentar (Figura 24 y Actividad 12).",
259: "Lo mismo para cadera. Las variaciones conservan la anatomía de la pelvis y del fémur; en esta región adoptamos la política suave.",
262: "Lo mismo para mandíbula, con giros menores (±3° y ±5°), porque la panorámica es ancha y un giro grande saca dientes del cuadro. En "
     "esta región adoptamos la política moderada.",
265: "Para saber si cada política es segura, entrenamos las sondas con imágenes originales y las evaluamos con imágenes aumentadas: si "
     "el aumento borra la señal o un control, la sonda deja de acertar. Cada fila es una sonda; si los tres puntos coinciden, el aumento "
     "no cambia lo que el modelo reconoce. En rodilla la política suave baja el grado KL con DenseNet121-XRay (0,32 a 0,22), "
     "probablemente por el espejo, y por eso la rodilla queda sin aumento; en cadera la suave cumple, y en mandíbula la moderada cumple "
     "y además baja algo la huella (0,95 a 0,87).",
269: "Como la rodilla entrena con 986 imágenes de Zenodo, sin aumento hay más riesgo de sobreajuste. En la Actividad 12 (protocolo de "
     "entrenamiento) comparamos sobre la validación entrenar con y sin aumento, por ejemplo con la política suave sin espejo; ahí la "
     "evaluación es con modelos ajustados.",
271: "Que el corpus v1 se pueda entender, verificar y reproducir: qué contiene, de dónde viene cada imagen y con qué licencia, qué "
     "decisiones tomamos y con qué limitaciones, cómo comprobar que los archivos son los de la versión v1, y que cualquier cambio futuro "
     "genere una versión nueva en lugar de modificar la anterior.",
272: "Preparamos el notebook documentacionCorpus, que no necesita GPU. Lee la carpeta tesis_corpus/v1 de Google Drive, calcula las sumas "
     "de verificación, arma la ficha de versión y la ficha del corpus con las cifras del propio corpus y prueba la función de carga. La "
     "ficha, la versión, el registro de cambios y la función de carga también quedan en la carpeta corpus_v1 del repositorio, "
     "versionados con git; las imágenes y los zips no.",
273: "Las consultamos en las API de Zenodo, figshare, Mendeley Data y Kaggle. Ocho datasets tienen licencia CC BY 4.0; Mendeley "
     "hxt48yk462 tiene CC BY-NC 3.0, que solo permite uso no comercial. El dataset de Kaggle declara como origen el de Chen (2018, "
     "Mendeley Data 56rmx5bjcr), construido con datos del estudio OAI.",
282: "Con esta actividad queda listo el corpus que usa la Fase 3: deduplicado, armonizado por región, particionado sin fuga, con pesos "
     "y política de aumento, documentado y verificable.",
285: "Elegir, entre modelos de aprendizaje profundo ya publicados, los que ajustamos en las actividades siguientes, con el mismo cuidado "
     "que la selección de datasets de la Actividad 1: un catálogo amplio, un filtro documental, una prueba empírica sobre el corpus v1 y "
     "una tabla de modelos seleccionados y descartados, cada uno con su razón.",
286: "No creamos ninguna arquitectura: solo reutilizamos modelos publicados, respaldados por un artículo o una biblioteca de referencia "
     "(torchvision, timm, torchxrayvision, Hugging Face del autor) y con pesos oficiales descargables. En la Fase 3 solo reemplazamos la "
     "última capa (la cabeza de clasificación) para ajustarla a las clases de cada tarea; la arquitectura y el preentrenamiento son los "
     "publicados.",
288: "Cada modelo, congelado, convierte cada imagen en un vector, y una sonda lineal (regresión logística) predice cada tarea con "
     "validación cruzada agrupada por grupo de partición (5 particiones) sobre entrenamiento y validación del corpus v1; no usamos la "
     "prueba ni la prueba externa. Muestra: 4 578 imágenes (osteoporosis de Zenodo 1 198; KL de Kaggle 2 000, pacientes completos; "
     "FracAtlas 274; PelviXNet 126; DENTEX con diagnósticos 576; y las imágenes sin etiqueta de cadera y mandíbula para la huella). "
     "Entrada: la imagen armonizada en un cuadrado de 512 píxeles con relleno negro, sin deformarla; los transformers que solo admiten su "
     "resolución nativa usan 224 o 518. Cada modelo recibe la normalización de su preentrenamiento.",
300: "Con la misma arquitectura, el preentrenamiento médico no supera con claridad al general: en osteoporosis, KL, fractura de "
     "FracAtlas y diente retenido, RadImageNet (TC, RM y ecografía) y los modelos de rayos X de tórax (torchxrayvision, RAD-DINO) quedan "
     "iguales o por debajo de su par de ImageNet o DINOv2 (Figura 26); las pocas diferencias a favor, como caries con ResNet50-XRV "
     "(0,578 frente a 0,523), tienen IC95 solapados. BiomedCLIP, sin par general, es el mejor en caries (0,624) pero queda en la mitad "
     "baja en osteoporosis (0,777). La excepción clara es el ResNet34-OAI en el grado KL, que es su propio dominio.",
305: "Ganancia sobre el azar de la sonda lineal de cada uno de los 28 modelos congelados (filas) en cada tarea (columnas). En "
     "osteoporosis casi todos quedan entre 0,58 y 0,75, con diferencias pequeñas; en el grado KL destaca ResNet34-OAI (0,50), el único "
     "preentrenado con radiografías de rodilla; los diagnósticos de DENTEX, salvo el diente retenido, quedan cerca del azar en todos. "
     "Ningún modelo domina todas las tareas, por lo que en la selección combinamos familias de arquitecturas distintas.",
313: "Las sondas miden qué tan útil es la representación de cada modelo sin ajustarlo. Un modelo ajustado puede cambiar el orden, y en "
     "rodilla las diferencias entre los mejores son pequeñas. Fijamos la regla de selección con los resultados del cribado a la vista: "
     "combina desempeño con cobertura de familias y no prueba que un modelo sea superior. Esa comparación corresponde al entrenamiento "
     "(Actividad 13) y a la evaluación formal del OE3.",
314: "Modelos preentrenados con fotografías, que no saben nada de hueso, separan las clases de osteoporosis de Zenodo con 0,80 o más. Es "
     "coherente con lo encontrado en la Actividad 3: en Zenodo la clase va con el tipo de placa (osteopenia en placas bilaterales "
     "giradas). Esta señal no demuestra que los modelos midan densidad ósea; por eso mantenemos la prueba externa y la evaluación por "
     "tipo de placa para el OE3, y la explicabilidad para el OE4.",
316: "Corremos el cribado en Colab con una GPU T4. Los embeddings, costos, tablas y figuras quedan en tesis_modelos/cribado de Google "
     "Drive, y los pesos descargados (ResNet34-OAI y RadImageNet), en tesis_modelos/pesos.",
318: "Decidir cómo organizamos los modelos que ajustamos: un modelo por tarea, uno por región o uno general para las tres regiones. Cada "
     "región tiene tareas distintas (osteoporosis y grado KL en rodilla, fractura en cadera, diagnóstico dental en mandíbula) y solo "
     "rodilla tiene etiqueta de osteoporosis, por lo que no es obvio si compartir un modelo entre tareas y regiones ayuda o perjudica.",
320: "Hacemos un experimento piloto con el notebook estrategiaModelos y dos de los modelos seleccionados en la Actividad 10: ResNet50 (el "
     "primero en osteoporosis) y EfficientNet-B3 (la mayor señal media entre regiones). Lo que decidimos es la estrategia, que después "
     "aplicamos a los seis modelos. Lo corremos en la GPU local (RTX 3050 de 6 GB) en unas 3,5 horas.",
321: "Igual para todas las estrategias: imagen armonizada en un cuadrado de 512 píxeles con relleno; AdamW (backbone 1e-4, cabezas 1e-3, "
     "decaimiento 1e-4) con calentamiento y coseno; 15 épocas; precisión mixta; lotes de 8 imágenes de una sola tarea; muestreo con los "
     "pesos de muestreo del corpus y aumento según la política de la Actividad 8 (rodilla sin aumento). En cada época cada tarea aporta "
     "las mismas imágenes en todas las estrategias (KL, 1 500 por época, para que no domine). Reportamos la última época, sin elegir la "
     "mejor. El protocolo definitivo lo define la Actividad 12.",
322: "Solo en validación; no usamos la prueba ni la prueba externa. Exactitud balanceada con IC95 por bootstrap de grupos (1 000 "
     "remuestreos) y AUC; en DENTEX, el promedio de los cuatro diagnósticos.",
323: "Fijada antes de correr. Criterio principal: osteoporosis en validación, promediando los dos modelos. Una estrategia supera a E2 si "
     "la diferencia es mayor que 0,02 y su IC95 pareado no alcanza a E2. E3 o E4 también se eligen si mejoran cadera o mandíbula en más "
     "de 0,05 (con IC95 que no alcanza a E2) sin bajar la osteoporosis más de 0,02. Si ninguna cumple, elegimos E2, la más simple; si "
     "varias cumplen, la de mayor diferencia en osteoporosis.",
338: "Entrenamos un modelo por tarea y por modelo seleccionado. La osteoporosis, tarea central de la tesis, la ajustamos sola, sin el "
     "grado KL ni las otras regiones. El preentrenamiento multirregión con ajuste por región previsto al cerrar la Fase 2 no mejora a "
     "entrenar cada tarea por separado, por lo que no lo usamos. La Actividad 12 define qué tareas y modelos entrenamos con el tiempo "
     "disponible.",
340: "Ajustada, la osteoporosis llega a 0,85, casi lo mismo que la sonda sobre el modelo congelado de la Actividad 10 (0,835). Con el "
     "atajo del tipo de placa de Zenodo, juzgamos la validez de esta señal en el OE3, con la prueba externa y la evaluación por tipo de "
     "placa, y en el OE4, con la explicabilidad.",
341: "En la primera corrida, EfficientNet-B3 produce predicciones no numéricas en mandíbula por un desborde de la precisión mixta (fp16). "
     "Agregamos una protección: omitimos el paso con valores no finitos y restauramos las estadísticas de BatchNorm, y repetimos en "
     "precisión simple una predicción no finita. En la corrida final no se omite ningún paso; ResNet50 no la necesita.",
342: "En la segunda iteración de la Actividad 13 adoptamos, además, un modelo unificado por arquitectura: una sola red que aprende "
     "rodilla, cadera y mandíbula juntas, con las clases normal, osteopenia, osteoporosis, fractura y lesión. Permite evaluar cada "
     "arquitectura con una sola matriz de confusión sobre el corpus armonizado completo y comparar las arquitecturas entre sí en las "
     "mismas condiciones. Los modelos por tarea de la primera iteración los conservamos como referencia; en esta actividad el modelo "
     "general con varias cabezas (E3) rinde peor en las tareas chicas, por lo que evaluamos el unificado con desglose por región.",
344: "Fijar, antes de entrenar los modelos definitivos, cómo entrenamos cada uno: lo que ya viene de las actividades anteriores y lo que "
     "falta decidir, el aumento de datos en rodilla y la tasa de aprendizaje y el número de épocas de cada modelo. Solo usamos la "
     "validación; la prueba y la prueba externa quedan para la evaluación.",
345: "Reunimos el código de entrenamiento en el módulo entrenamiento.py, el mismo que usa la Actividad 13, para que el protocolo aprobado "
     "sea exactamente el que se aplica. Con el notebook protocoloEntrenamiento corremos dos experimentos sobre la osteoporosis, con un "
     "modelo por tarea (Actividad 11), en la GPU local (RTX 3050 de 6 GB) en unas 5,5 horas.",
346: "Imagen armonizada en un cuadrado de 512 píxeles con relleno; normalización de ImageNet, salvo el ResNet34-OAI, que recibe el "
     "preprocesado de su repositorio original (recorte de 448 píxeles); solo reemplazamos la última capa, con una cabeza lineal y "
     "dropout de 0,2 (en VGG19-BN, sobre el promedio global de la última capa convolucional); AdamW con calentamiento y coseno, la "
     "cabeza con diez veces la tasa del backbone y decaimiento de 1e-4; precisión mixta con la protección contra desbordes de la "
     "Actividad 11; lotes de 8 imágenes; muestreo con los pesos del corpus; aumento suave en cadera y moderado en mandíbula (Actividad "
     "8); reportamos la última época, sin elegir la mejor.",
347: "Pendiente desde la Actividad 8, donde lo evaluamos con modelos congelados. Tres condiciones: sin aumento, suave sin espejo y suave "
     "con espejo (giro de ±5°, escala y desplazamiento de ±5 %, brillo y contraste de ±5 %, gamma de 0,95 a 1,05). ResNet50 y "
     "EfficientNet-B3, semillas 42 y 43, 15 épocas, tasa 1e-4. Regla, fijada antes de correr: mantenemos la rodilla sin aumento salvo que "
     "otra condición mejore la osteoporosis en más de 0,02 (promedio sobre modelos y semillas) con un IC95 pareado que no alcance a sin "
     "aumento.",
351: "El aumento suave con espejo mejora la osteoporosis en las cuatro corridas, pero poco: +0,016 en promedio, con un IC95 que incluye "
     "el cero, por debajo del margen de 0,02. Sin espejo no cambia nada (−0,001). Mantenemos la rodilla sin aumento, como en la "
     "Actividad 8.",
358: "Exp. A: osteoporosis en validación con tres condiciones de aumento, por modelo y semilla. Los intervalos de las tres condiciones se "
     "superponen ampliamente, y la ganancia media del aumento con espejo (+0,016) no llega al 0,02 exigido. Por eso entrenamos la rodilla "
     "sin aumento.",
361: "Exp. B: curva de validación de cada modelo con dos tasas de aprendizaje; la línea gruesa es la media móvil de tres épocas y la "
     "discontinua, las épocas elegidas. Elegimos la tasa por la media de las últimas cinco épocas: 1e-4 en cinco modelos y 3e-5 en "
     "Swin-T, que con 1e-4 cae al inicio. Las curvas se estabilizan entre las épocas 10 y 20, de donde salen las 15 o 20 épocas de cada "
     "modelo.",
364: "Con modelos ajustados, el espejo izquierda-derecha, si acaso, ayuda: es la única condición con una tendencia favorable. En la "
     "Actividad 8, con modelos congelados, el espejo baja el grado KL; un modelo que se ajusta aprende a reconocer las rodillas "
     "espejadas. La mejora es menor que el margen fijado y mantenemos la decisión.",
365: "Elegimos la tasa y las épocas con la validación, por lo que la exactitud de validación de los modelos finales es algo optimista. "
     "La evaluación del OE3 usa la prueba y la prueba externa, que no usamos en ninguna decisión.",
366: "Al elegir menos épocas que las 25 del experimento, el coseno de la tasa se recorre más rápido. La regla toma la meseta de la curva "
     "de 25 épocas como aproximación; las curvas de la Actividad 13 permiten comprobar que los modelos llegan a la misma zona de "
     "rendimiento.",
367: "En las 24 corridas no se omite ningún paso por desbordes de la precisión mixta.",
369: "Nota para tener en cuenta en las actividades siguientes. Registramos las decisiones que tomamos el 14 de octubre de 2026 al "
     "revisar el avance y la búsqueda de datasets complementarios que hacemos a partir de ellas. No modifica lo hecho en las actividades "
     "1 a 12.",
370: "Lo encontrado en las fases 1 y 2: solo los datasets públicos de rodilla traen etiqueta de osteoporosis; en cadera y mandíbula los "
     "datos disponibles registran hallazgos asociados (fracturas, diagnósticos dentales) y no la densidad mineral ósea (actividades 1, 3 "
     "y 4). Con estos datos, la hipótesis de la propuesta original (Deep Learning frente a métodos tradicionales en la detección de "
     "osteoporosis \"en las diferentes zonas anatómicas\") solo es evaluable en rodilla.",
371: "Ajustamos la propuesta a lo encontrado: los modelos detectan, en cada región, hallazgos radiográficos que indican que la persona "
     "tiene o puede llegar a tener osteoporosis, en forma binaria frente a los casos normales.",
372: "Sin acceso a un odontólogo o radiólogo que clasifique la cortical mandibular, la región queda como parte exploratoria con la "
     "limitación declarada (opción que elegimos).",
375: "El corpus v1 está desbalanceado por región (rodilla 73 %, mandíbula 22 %, cadera 5 % de las imágenes) y, dentro de algunas tareas, "
     "por clase (FracAtlas 18 % de fracturas). Como entrenamos un modelo por tarea, el desbalance entre regiones no afecta el "
     "entrenamiento; el de clases lo manejamos con el muestreo ponderado por clase y fuente y con las métricas anteriores, sin descartar "
     "imágenes. Mantenemos el corpus v1, sin una versión balanceada.",
376: "Preparamos PlantillaJuanJosePropuesta2026_v2.docx, con control de cambios, para su revisión: título, objeto, planteamiento, "
     "formulación, objetivo general, OE2, OE3, delimitación, métricas, definición operativa de las variables, hipótesis, población y "
     "muestra. El OE1 no cambia.",
378: "Buscamos con los criterios de la Actividad 1 (radiografía convencional 2D, población adulta, acceso público sin aprobación, "
     "licencia compatible, procedencia clara y etiquetas útiles para la tarea binaria) casos normales y hallazgos asociados a "
     "osteoporosis, sobre todo en mandíbula y cadera. En esta búsqueda no incorporamos ninguno:",
380: "En este punto, como no incorporamos datos nuevos, no hace falta repetir las actividades 1 a 6 ni construir un corpus v2: las "
     "tareas binarias se derivan del corpus v1 agrupando sus etiquetas (en rodilla, osteopenia y osteoporosis como baja masa ósea; en "
     "PelviXNet, fractura de cadera y de pelvis como fractura). Más adelante, el dataset de Cluj-Napoca da lugar al corpus v2 (ver la "
     "sección correspondiente).",
381: "La selección de modelos (A10), la estrategia de un modelo por tarea (A11) y el protocolo de entrenamiento (A12) se mantienen: los "
     "evaluamos sobre la osteoporosis de rodilla y las tareas de cadera y mandíbula del mismo corpus. El entrenamiento definitivo (A13) "
     "usa las tareas binarias.",
382: "Las limitaciones de los datos siguen vigentes y las consideramos al interpretar los resultados: la etiqueta de rodilla viene en la "
     "práctica de una sola fuente y se asocia al tipo de placa; la huella de origen es alta en las tres regiones; la mandíbula no tiene "
     "casos normales confirmados. Si más adelante obtenemos datos con DXA o una clasificación de la cortical mandibular, pueden "
     "incorporarse en una versión nueva del corpus.",
385: "Usamos el notebook entrenamientoModelos, con el mismo módulo entrenamiento.py de la Actividad 12 y el protocolo de "
     "protocolo_a12.json. Entrenamos un modelo por tarea, modelo y semilla sobre el corpus v1 en la segunda PC del investigador (GPU AMD "
     "Radeon RX 9070 XT de 16 GB, PyTorch con ROCm), después de verificar con el notebook verificacionGPU que el código y el protocolo "
     "funcionan igual que en la PC principal. Con ROCm desactivamos la búsqueda automática de algoritmos de convolución "
     "(cudnn.benchmark), que bloquea la GPU; el resto del protocolo no cambia.",
386: "Cada tarea se nombra por la región, el dataset de donde vienen las imágenes (entre paréntesis) y lo que detecta el modelo. "
     "FracAtlas y PelviXNet son dos datasets de cadera: ambas tareas detectan fractura frente a normal, pero las entrenamos por separado.",
387: "Entrenamos FracAtlas y PelviXNet por separado porque sus proporciones de fractura son muy distintas y un modelo conjunto podría "
     "aprender la fuente. En las tareas binarias recalculamos los pesos de muestreo para las clases agrupadas, por clase y fuente. El "
     "grado KL usa todo su entrenamiento en cada época. De cada corrida guardamos la historia por época, las métricas de validación, las "
     "probabilidades de validación, prueba y prueba externa (esta última solo en rodilla) y los pesos del modelo. No calculamos métricas "
     "de prueba en esta actividad. El notebook resultadosEntrenamiento analiza después esos resultados de validación (exactitud, matrices "
     "de confusión, curvas, DENTEX por diagnóstico y costo) sin reentrenar.",
389: "Las 78 corridas terminan sin errores en unas 5 horas, sin pasos omitidos por desbordes de la precisión mixta.",
407: "VGG19-BN y EfficientNet-B3 son los más costosos (unos 6,6 minutos por modelo de rodilla y más de 35 en el grado KL); ResNet34-OAI, "
     "el más liviano (1,2 y 8,1 minutos). El grado KL concentra cerca de la mitad del tiempo total. En la RTX 3050 de la PC principal el "
     "mismo entrenamiento tomaría unas tres veces más.",
409: "Elegimos la tasa de aprendizaje y las épocas con esta misma validación (Actividad 12), y las validaciones de cadera son muy chicas "
     "(52 y 24 imágenes), así que estas cifras orientan pero no comparan formalmente los modelos. La comparación formal se hace en la "
     "evaluación del OE3, con la prueba y la prueba externa, que no usamos en ninguna decisión.",
411: ("Posibles ajustes antes de la evaluación. ",
      "Hay dos puntos que se pueden ajustar con la validación antes de evaluar en la prueba: el umbral de decisión (hasta aquí 0,5 en "
      "todas las tareas) y más épocas para Swin-T en las tareas chicas de cadera y mandíbula. Los decidimos antes de la evaluación del "
      "OE3 (ver la segunda iteración de esta actividad); una vez evaluada la prueba no se ajustan."),
412: "Entrenamos todos los modelos en la misma GPU, de modo que la comparación entre ellos no depende del equipo. Cada resultado registra "
     "la GPU usada.",
413: "Los pesos de los 78 modelos quedan guardados como referencia para la evaluación (OE3) y para la explicabilidad (XAI) del OE4.",
415: "Incorporar en mandíbula las clases normal y lesión, del mismo origen, para que la región entre al modelo unificado con un hallazgo "
     "óseo y casos normales. En la búsqueda de datasets complementarios no encontramos panorámicas públicas 100 % sanas; el dataset de "
     "Cluj-Napoca permite definir ambas clases dentro de la misma fuente, lo que evita que el modelo las distinga por la procedencia.",
417: "Lesión: periodontitis apical o reabsorción ósea, dos hallazgos de pérdida de hueso. Normal: sin ningún hallazgo patológico, sin "
     "dispositivos quirúrgicos ni ortodónticos y sin implantes; puede tener obturaciones, coronas o endodoncias. Excluimos las demás "
     "panorámicas (caries u otros hallazgos sin lesión ósea, dispositivos, implantes). Ninguna panorámica del dataset está libre de "
     "anotaciones, y en una revisión visual las que solo tienen tratamientos incluyen bocas sin dientes rehabilitadas con implantes y "
     "placas de osteosíntesis; por eso nuestra definición de normal excluye dispositivos e implantes.",
418: "Usamos el notebook complementoMandibulaCluj, con los mismos métodos aplicados a los demás datasets: auditoría técnica y duplicados "
     "internos (Actividad 2), análisis exploratorio con los dos modelos congelados y sondas lineales (Actividad 3), deduplicación contra "
     "el corpus v1 (Actividad 5) y la cadena de armonización de mandíbula (Actividad 6). Después, con el notebook corpusV2 construimos "
     "la versión v2 del corpus.",
420: "Selección final: de las 1 808 panorámicas conservamos 953 (886 con lesión y 67 normales) y excluimos 685 por etiqueta, 126 copias "
     "internas, 16 de grupos con etiquetas distintas y 28 normales con implantes.",
428: "No usamos las particiones originales de Cluj porque tienen copias repartidas entre ellas; reparticionamos 70 / 15 / 15 por grupo, "
     "estratificado por etiqueta, y las panorámicas de otras clínicas forman la prueba externa de mandíbula, como Mendeley en rodilla. "
     "Mantenemos el corpus v2 desbalanceado: no descartamos imágenes ni guardamos copias aumentadas; manejamos el desbalance con "
     "muestreo balanceado por clase y, dentro de cada clase, por fuente, con el aumento al vuelo de la Actividad 8 (igual para todas las "
     "clases de una región) y con métricas para datos desbalanceados. La carpeta v1 no se modifica; v2 tiene sus propias sumas SHA-256, "
     "ficha y registro de cambios.",
433: "Normal y lesión vienen del mismo dataset, de modo que la huella de origen no ayuda a distinguirlas; agregar normales de otra "
     "fuente crearía ese atajo.",
435: "Entrenar cada una de las seis arquitecturas seleccionadas como una sola red que aprende las tres regiones juntas, con cinco "
     "clases, y evaluarla con validación cruzada antes de la evaluación del OE3.",
436: "Con un modelo por tarea (primera iteración), cada arquitectura queda repartida en cinco modelos que no se pueden comparar con una "
     "sola medida. El modelo unificado permite evaluar cada arquitectura con una sola matriz de confusión sobre el corpus armonizado "
     "completo y comparar las seis en las mismas condiciones. La validación cruzada mide, además, cuánto varía el resultado según qué "
     "imágenes quedan para validar, y las curvas de pérdida de entrenamiento y de validación muestran la brecha entre ambas "
     "(sobreajuste). Registramos también los tiempos de entrenamiento y de predicción. Anotamos la decisión como actualización al final "
     "de la Actividad 11.",
438: "Ejecutamos el notebook modeloUnificado en la segunda PC (RX 9070 XT) con el módulo entrenamiento.py y el protocolo de la Actividad "
     "12 (tasa de aprendizaje y épocas por arquitectura). El aumento de cada imagen sigue la política de su región (Actividad 8) y el "
     "muestreo se equilibra por clase y, dentro de cada clase, por fuente. Hacemos dos partes: (1) validación cruzada de 5 pliegues "
     "sobre entrenamiento + validación, repartidos por grupo de partición (sin fuga) y estratificados por clase y fuente, con una semilla "
     "por pliegue (2026 a 2030); cada imagen se predice una vez, en el pliegue en que queda afuera; (2) un modelo final por arquitectura "
     "y semilla (42, 43 y 44), entrenado con el entrenamiento y monitoreado con la validación, del que guardamos los pesos y las "
     "probabilidades de validación, prueba y prueba externa. No usamos la prueba en esta actividad. El notebook resultadosUnificado "
     "analiza la validación cruzada y umbralUnificado decide el umbral de decisión por región; ambos corren sin GPU.",
440: "Las 48 corridas (30 de validación cruzada y 18 modelos finales) terminan sin errores en unas 6 horas y 40 minutos; los 18 pesos "
     "finales quedan guardados.",
442: "Las seis arquitecturas quedan cerca: exactitud balanceada de 0,843 a 0,881, F1 macro de 0,836 a 0,858 y MCC de 0,801 a 0,823, con "
     "AUC de 0,97 en todas. Swin-T tiene la exactitud balanceada más alta (0,881) y EfficientNet-B3 el mejor F1 macro y MCC (0,858 y "
     "0,823); ResNet34-OAI queda último en las tres medidas. La desviación entre pliegues (0,008 a 0,027) es del mismo orden que las "
     "diferencias entre modelos.",
443: "En rodilla y cadera la detección es parecida en todas las arquitecturas (0,839 a 0,859 y 0,822 a 0,861). En mandíbula queda entre "
     "0,540 y 0,629: con el umbral 0,5, los modelos detectan casi todas las lesiones pero casi ningún caso normal.",
461: "La capacidad de separar hallazgo de normal es alta en rodilla (AUC de 0,90 a 0,92) y cadera (0,92 a 0,94) y menor en mandíbula "
     "(0,75 a 0,80), y en cada región las curvas de los seis modelos casi se superponen: la diferencia entre regiones es mayor que entre "
     "arquitecturas. En rodilla y cadera el umbral 0,5 cae cerca del codo de la curva, el punto de mejor equilibrio. En mandíbula, en "
     "cambio, cae en el extremo superior derecho (sensibilidad cerca de 1 y especificidad baja): el modelo ordena los casos "
     "razonablemente bien, pero el corte en 0,5 no le sirve. Esto nos lleva a revisar el umbral de decisión (Figura 40).",
462: "Lo revisamos con la validación cruzada, sin mirar la prueba. Dentro de la región de la radiografía, la probabilidad de hallazgo es "
     "1 − p(normal), y si alcanza el umbral, la clase es el hallazgo más probable de esa región. La región la tomamos de la radiografía "
     "(la parte del cuerpo examinada, siempre conocida) y no la deducimos de las probabilidades: como la clase normal es común a las tres "
     "regiones, en los casos normales la región deducida acierta solo entre 66 % y 97 % según el modelo y el pliegue. Elegimos el umbral "
     "con el índice de Youden (el que maximiza sensibilidad + especificidad). Para medir la ganancia sin sesgo, lo elegimos con cuatro "
     "pliegues y lo medimos en el quinto, rotando, con IC95 por bootstrap estratificado. Regla: adoptamos el umbral nuevo si la ganancia "
     "media en exactitud balanceada es de al menos 0,02 (el mismo margen de las actividades anteriores); si no, queda 0,5.",
466: "Solo la mandíbula cumple la regla, en los seis modelos (ganancia de 0,05 a 0,17); en rodilla (−0,007 a 0,014) y cadera (−0,014 a "
     "0,018) ninguna arquitectura llega a 0,02 y el umbral queda en 0,5. En mandíbula, el IC95 de Swin-T incluye el cero, pero su "
     "ganancia media cumple la regla. El umbral adoptado en mandíbula queda muy cerca de 1 (0,9962 a 0,9998): el caso se considera "
     "normal solo si p(normal) es al menos de 0,0002 a 0,004, porque el modelo aprende a dar muy poca probabilidad al normal de "
     "mandíbula, la clase con menos casos (Figura 41).",
470: "Con el umbral adoptado, la especificidad pasa de 0,10–0,29 a 0,73–0,83 y la sensibilidad baja de 0,96–0,99 a 0,65–0,75: el "
     "modelo deja de clasificar casi todo como lesión, a cambio de dejar pasar más lesiones (Figura 42). En la validación de los modelos "
     "finales, que no usamos para elegir el umbral, la exactitud balanceada de mandíbula mejora en cinco de los seis modelos; en "
     "ResNet34-OAI baja (0,547 → 0,513), señal de que un umbral tan cerca de 1 es sensible a pequeños cambios de calibración entre "
     "modelos. La exactitud balanceada de cinco clases baja (0,844 a 0,881 con 0,5 y 0,799 a 0,823 con el umbral), porque la lesión de "
     "mandíbula pesa un quinto de esa medida, mientras que los 52 normales de mandíbula son una parte chica de todos los normales: el "
     "umbral mejora la detección por región, que es la tarea del estudio, y castiga la medida global de cinco clases. En la evaluación "
     "del OE3 informamos ambas.",
471: "Mantenemos las del protocolo de la Actividad 12. Solo EfficientNet-B3 y Swin-T alcanzan antes su menor pérdida de validación, y "
     "después de ese punto la pérdida de validación sube poco y la exactitud no cae; acortar el entrenamiento obligaría a reentrenar sin "
     "una mejora clara.",
472: "Los umbrales por modelo y región quedan en tesis_modelos/unificado/umbrales.json; la evaluación del OE3 los aplica sin cambios a la "
     "prueba y a la prueba externa.",
474: "Con validación cruzada, las seis arquitecturas quedan dentro de unos 0,04 de exactitud balanceada, del orden de la variación entre "
     "pliegues; ninguna se separa con claridad. La comparación formal se hace en la evaluación del OE3, con la prueba y la prueba externa.",
475: "Cada imagen se predice cuando no forma parte del entrenamiento y con cinco particiones distintas, lo que da una estimación menos "
     "dependiente de una sola partición que la de la primera iteración. Aun así, elegimos el protocolo (tasas y épocas) con la validación "
     "en la Actividad 12 y el umbral de mandíbula con esta misma validación cruzada.",
477: "Todas las arquitecturas memorizan el entrenamiento (pérdida casi cero) sin que la validación empeore; es esperable con ajuste fino "
     "completo y corpus chicos. La explicabilidad (OE4) nos permite ver si lo aprendido corresponde a hallazgos óseos o a atajos de "
     "adquisición.",
}

SUST = {  # cambios puntuales dentro de un parrafo (cuerpo sin el titulo)
48: [("(el hash marcaba 2 756)", "(el hash marca 2 756)")],
52: [("(el hash marcaba 154)", "(el hash marca 154)")],
53: [("Los duplicados que marcaba el hash", "Los duplicados que marca el hash"), ("de los 615 grupos que formó", "de los 615 grupos que forma")],
55: [("está dañada y no se pudo leer, por lo que se auditaron 337", "está dañada y no se puede leer, por lo que auditamos 337"),
     ("(el hash marcaba 325)", "(el hash marca 325)")],
56: [("El hash marcó un 28,6 % de duplicados, pero la correlación de píxeles no confirmó ninguno",
      "El hash marca un 28,6 % de duplicados, pero la correlación de píxeles no confirma ninguno"),
     ("y se usan sin transponer", "y los usamos sin transponer")],
82: [("Una corrida anterior que agrupaba por similitud de píxeles daba 0,635: la diferencia se debía a fuga entre las dos rodillas de "
      "un mismo paciente y a que se excluían los casos difíciles.",
      "Una corrida anterior que agrupa por similitud de píxeles da 0,635: la diferencia se debe a la fuga entre las dos rodillas de un "
      "mismo paciente y a que esa agrupación excluye los casos difíciles.")],
}

NOTAS = [  # (indice despues del cual se inserta, titulo, texto)
(215, "Reducción de ruido y corrección de artefactos. ",
 "No las evaluamos como métodos aparte. Las sondas de la Actividad 3 y de esta actividad muestran que la huella de origen está en la "
 "geometría y el encuadre de las placas, no en el ruido; por eso concentramos la armonización en la geometría y en la intensidad, que "
 "incluye la ecualización de histograma y Nyul-Udupa (equivalentes al histogram matching) y la normalización con estadísticas de cada "
 "fuente (z-score). Los rótulos y marcas de los bordes los retira el recorte a la región de interés donde lo aplicamos (mandíbula)."),
(367, "Tamaño de lote. ",
 "Lo fijamos en 8 imágenes para todos los modelos: es el que cabe en la GPU local de 6 GB con los seis modelos y mantiene la "
 "comparación pareja entre arquitecturas. Por eso no lo variamos como hiperparámetro; solo variamos la tasa de aprendizaje y las épocas."),
(367, "Seguimiento del entrenamiento. ",
 "Seguimos la convergencia con la pérdida de entrenamiento y la exactitud de validación por época (y, en la segunda iteración de la "
 "Actividad 13, también con la pérdida de validación y la brecha). No registramos la variación del gradiente ni la exactitud de "
 "entrenamiento: con aumento de datos y muestreo ponderado, la exactitud de entrenamiento no es comparable con la de validación, y la "
 "pérdida ya muestra la convergencia y el sobreajuste. La estabilidad numérica la vigilamos con el conteo de pasos omitidos por "
 "desbordes, que es cero en todas las corridas definitivas."),
]


def poner(p, texto, lead_nuevo=None):
    runs = [r for r in p.runs if r.text]
    lead = runs[0] if runs and runs[0].bold else None
    cuerpo = [r for r in runs if r is not lead]
    if lead is not None:
        lead.text = (lead_nuevo or lead.text.rstrip() + " ")
    if cuerpo:
        cuerpo[0].text = texto
        for r in cuerpo[1:]:
            r.text = ""
    else:
        p.add_run(texto)


def cuerpo(p):
    runs = [r for r in p.runs if r.text]
    return "".join(r.text for r in (runs[1:] if runs and runs[0].bold else runs))


for i, t in R.items():
    if isinstance(t, tuple):
        poner(P[i], t[1], t[0])
    else:
        poner(P[i], t)
for i, pares in SUST.items():
    t = cuerpo(P[i])
    for a, b in pares:
        assert a in t, (i, a[:50])
        t = t.replace(a, b)
    poner(P[i], t)

for idx, lead, texto in reversed(NOTAS):
    ref = P[idx]
    nuevo = copy.deepcopy(ref._p)
    ref._p.addnext(nuevo)
    pn = docx.text.paragraph.Paragraph(nuevo, ref._parent)
    poner(pn, texto, lead)
d.save(F)
print("OE2: reescritos", len(R), "| sustituciones", len(SUST), "| notas", len(NOTAS))
