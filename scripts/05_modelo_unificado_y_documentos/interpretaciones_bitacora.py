"""Bitacora OE2: agrega debajo de cada figura que no la tiene una interpretacion (que se hizo, por que y que significa)."""
import sys, os, copy, shutil
import docx
from docx.shared import Pt
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = os.path.dirname(os.path.abspath(__file__))
assert not os.path.exists("~$" + F[2:]), "la bitacora esta abierta en Word"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_interpretaciones.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Interpretación. ") for p in d.paragraphs), "ya tiene interpretaciones"

T = {
1: "Con el protocolo de la Actividad 5 (correlación de píxeles después de girar y ampliar) se reunieron las copias de una misma "
   "radiografía. La misma placa de Mendeley aparece en Zenodo varias veces, girada o recortada, y con las tres etiquetas a la vez. "
   "Significa que Zenodo no es independiente de Mendeley y que, en esas copias, su etiqueta no es confiable: sin deduplicar, el "
   "modelo vería la misma rodilla con clases distintas o la encontraría a la vez en entrenamiento y en prueba. Por eso los grupos "
   "con etiquetas distintas se excluyen completos.",
2: "Se revisaron a la vista muestras de cada parte del paquete 73n3kz2k4k para confirmar lo que indicaba la correlación de píxeles. "
   "Las partes 2 y 3 contienen las mismas panorámicas, y Secondpart es la parte 1 reescalada a 512×1024. El paquete tiene menos "
   "radiografías distintas de las que declara (149 frente a 221) y, sin deduplicar, una misma panorámica podría quedar en "
   "entrenamiento y en prueba.",
3: "Se tomó al azar una radiografía distinta por clase para ver si las clases difieren en algo más que el hueso. La osteopenia es "
   "casi siempre una placa con las dos rodillas, girada; la normal y la osteoporosis son placas de una sola rodilla, muchas "
   "laterales. El tipo de placa delata la clase: un modelo puede acertar la osteopenia por el formato y no por la densidad ósea. "
   "Este atajo se vigila en todas las evaluaciones siguientes (prueba externa, evaluación por tipo de placa y explicabilidad).",
4: "Las placas de Mendeley se agruparon por su tamaño original, porque la sonda adivinaba ese tamaño casi sin error. Cada tamaño "
   "corresponde a un formato distinto: una rodilla en placa vertical (1994×2430) o las dos rodillas (1024×1024 y 2660×2180). Lo "
   "que el modelo reconoce es el formato de la placa, no un rasgo de la enfermedad; y como casi todas las placas bilaterales son "
   "osteopenia, el formato también se mezcla con la clase.",
5: "Para cada dataset se compara la mejor sonda que lee la etiqueta en la imagen (azul) con la mejor que la adivina sin mirar la "
   "lesión, solo con tamaño, brillo, formato o procedencia (rojo); la línea punteada es el azar. Si ambas quedan juntas, el modelo "
   "podría estar usando el atajo y no el hallazgo. Zenodo y Kaggle tienen señal por encima del atajo; en Mendeley la señal no se "
   "separa del azar, y en FracAtlas, PelviXNet y DENTEX los intervalos de señal y atajo se tocan o coinciden. Sin armonizar, solo "
   "Zenodo y Kaggle muestran una señal propia clara.",
6: "Resume todas las sondas sin armonizar en una sola escala, la ganancia sobre el azar (0 = azar, 1 = perfecto), para comparar "
   "datasets con distinto número de clases. Las columnas de huella son las más altas en todos (0,98 a 1,00 entre datasets): la "
   "fuente se reconoce mucho mejor que la etiqueta. Las señales más altas son las de Zenodo y FracAtlas (0,50 y 0,49), pero en "
   "FracAtlas el atajo y la procedencia son casi igual de altos. Este resultado motivó la armonización (Actividad 6) y la decisión de "
   "medir siempre el atajo junto con la señal.",
7: "Cada punto es una imagen, representada por el vector que produce DenseNet121-XRay y proyectada a dos dimensiones con t-SNE, "
   "con un color por dataset. En las tres regiones los datasets forman nubes separadas: el modelo distingue la fuente antes que "
   "cualquier hallazgo. En rodilla, Zenodo y Mendeley se mezclan en parte, porque comparten placas, y Kaggle queda aparte. Es el "
   "riesgo principal de juntar fuentes: si una clase viene de una sola fuente, el modelo puede aprender la fuente en lugar de la clase.",
8: "Para cada radiografía de Zenodo y Mendeley se buscó su candidato más parecido después de girar y ampliar (azul), y se comparó con "
   "un modelo nulo: la misma búsqueda entre radiografías de Mendeley que se sabe que son distintas (rojo). El umbral de copia es el "
   "percentil 99 del nulo (0,977): por encima, el parecido es mayor que el de dos radiografías distintas. Los candidatos se "
   "concentran cerca de 1, lo que confirma que la mayoría son copias y no rodillas parecidas.",
9: "Se revisaron a la vista pares a ambos lados del umbral para validar el criterio numérico. Arriba, entre 0,977 y 0,985, los pares "
   "son la misma radiografía girada o recortada, por lo que el primer umbral (0,985) se bajó a 0,977. Abajo, justo por debajo del "
   "umbral, son radiografías distintas. El umbral elegido separa bien las copias de las radiografías distintas.",
10: "Ejemplos de pares entre Mendeley y Zenodo encontrados con giro y zoom, con su correlación después de alinearlos (0,99 a 1,00). "
    "Las imágenes de Zenodo son las de Mendeley giradas, ampliadas o espejadas, a veces con otra clase. Confirma que ambos datasets "
    "no son independientes; por eso de cada grupo entra una sola imagen, la de Mendeley, que es el original.",
11: "Grupos en los que la misma radiografía tiene etiquetas distintas según el archivo (por ejemplo, osteoporosis en Mendeley y normal "
    "en Zenodo). Como no se puede saber cuál es la correcta, se excluyen completos: conservarlos enseñaría al modelo dos respuestas "
    "para la misma imagen. Son 112 radiografías, lo que indica además que las etiquetas de Zenodo deben tomarse con cautela.",
12: "Muestra lo que recibe el modelo con cada método de geometría (G0 a G4), para ver qué cambia antes de medirlo. G0, G1 y G2 casi no "
    "cambian las imágenes; G3 y G4 recortan la articulación, de modo que las placas completas de Mendeley se parecen a los recortes "
    "de Kaggle, que es lo que podría reducir la huella. También se ve que en Zenodo el recorte amplía imágenes que ya eran pequeñas y "
    "deja fuera parte de la rodilla, lo que explica que G3 baje la señal.",
13: "Lo mismo para la intensidad: los cinco métodos (I0 a I4) aplicados sobre G0. La ecualización, CLAHE y Nyul dejan las tres fuentes "
    "con brillo y contraste parecidos, pero la forma y el encuadre de las placas siguen siendo distintos. Por eso la huella no baja "
    "con la intensidad: lo que delata la fuente es la geometría de la placa.",
14: "Exactitud de la sonda que adivina el dataset de origen con cada combinación; menor es mejor y la línea punteada es el azar "
    "(0,333). Todas quedan cerca de 1 salvo G3 y G4 con DenseNet121-XRay (cerca de 0,88), y esas dos, igual que CLAHE, bajan la señal "
    "o el control positivo, por lo que la regla las descarta. Se elige G0 + I0: en rodilla ninguna armonización admisible reduce la "
    "huella.",
15: "Lo que recibe el modelo en cadera con cada geometría. Las tres fuentes abarcan partes distintas del cuerpo (fémur proximal, pelvis "
    "completa o ambas) y rellenar o recortar bordes no cambia eso. Para igualar el encuadre haría falta un detector de la "
    "articulación, que no se usa; por eso la diferencia de encuadre queda como limitación declarada de la región.",
16: "Huella de origen en cadera con cada combinación. Todas quedan entre 0,97 y 1,00, lejos del azar, y la ecualización, CLAHE y Nyul "
    "además bajan la señal o el control. Ninguna combinación reduce la huella sin perder señal, así que se mantiene G0 + I0 y la "
    "cadera conserva la huella de encuadre como limitación.",
17: "Lo que recibe el modelo en mandíbula con cada geometría. G1 y G2 conservan los bordes, las ramas y los rótulos de cada fuente; G3 "
    "recorta la zona dental central y deja las tres fuentes con un encuadre parecido, que es lo que se buscaba para reducir la huella.",
18: "Huella de origen en mandíbula con cada combinación. Solo las combinaciones con G3 (recorte dental) la bajan, a 0,93–0,96; entre "
    "ellas se eligió G3 + I1 (z-score por fuente), la más simple de las que cumplen la regla. Es la única región donde la "
    "armonización redujo la huella, aunque sigue lejos del azar.",
19: "Cantidad de imágenes por partición y etiqueta en cada tarea del corpus v1, para comprobar el reparto 70 / 15 / 15 y el balance de "
    "clases. Las proporciones de cada clase se mantienen entre entrenamiento, validación y prueba gracias a la estratificación. Se ven "
    "los desbalances que luego se compensan con pesos de muestreo: pocas fracturas en FracAtlas, casi todas las panorámicas de DENTEX "
    "con caries y pocos grados 4 en KL. La prueba externa de rodilla (Mendeley) tiene más osteopenia que la interna.",
20: "Muestra de imágenes ya armonizadas tal como quedan guardadas en el corpus, con su partición, para revisar que se aplicó bien la "
    "cadena de cada región. Rodilla y cadera quedan sin cambios de geometría (G0) y mandíbula recortada a la zona dental. Es el "
    "control visual de que no hay imágenes vacías, invertidas o mal recortadas antes de entrenar.",
21: "Ejemplo de lo que hace cada política de aumento en rodilla (giro, escala, desplazamiento y cambios suaves de brillo), con dos "
    "sorteos de cada una. Las variaciones son pequeñas y anatómicamente plausibles, y el relleno negro de los giros es igual en todas "
    "las clases, para no crear un atajo como el de Zenodo. En rodilla se decidió no aumentar (Figura 24 y Actividad 12).",
22: "Lo mismo para cadera. Las variaciones conservan la anatomía de la pelvis y del fémur; en esta región se adoptó la política suave.",
23: "Lo mismo para mandíbula, con giros menores (±3° y ±5°), porque la panorámica es ancha y un giro grande saca dientes del cuadro. "
    "En esta región se adoptó la política moderada.",
24: "Para saber si cada política es segura, las sondas se entrenaron con imágenes originales y se evaluaron con imágenes aumentadas: "
    "si el aumento borra la señal o un control, la sonda deja de acertar. Cada fila es una sonda; si los tres puntos coinciden, el "
    "aumento no cambia lo que el modelo reconoce. En rodilla la política suave baja el grado KL con DenseNet121-XRay (0,32 a 0,22), "
    "probablemente por el espejo, y por eso la rodilla queda sin aumento; en cadera la suave cumple, y en mandíbula la moderada "
    "cumple y además baja algo la huella (0,95 a 0,87).",
25: "Ganancia sobre el azar de la sonda lineal de cada uno de los 28 modelos congelados (filas) en cada tarea (columnas). En "
    "osteoporosis casi todos quedan entre 0,58 y 0,75, con diferencias pequeñas; en el grado KL destaca ResNet34-OAI (0,50), el único "
    "preentrenado con radiografías de rodilla; los diagnósticos de DENTEX, salvo el diente retenido, quedan cerca del azar en todos. "
    "Ningún modelo domina todas las tareas, por lo que la selección combinó familias de arquitecturas distintas.",
26: "Compara la misma arquitectura con preentrenamiento general (ImageNet o DINOv2) y con preentrenamiento médico (RadImageNet, "
    "radiografías de tórax o RAD-DINO). En casi todas las tareas el general iguala o supera al médico; una explicación probable es que "
    "esos preentrenamientos médicos usan tomografía, resonancia, ecografía o tórax, no radiografías óseas. Justifica seleccionar "
    "modelos con preentrenamiento general y conservar ResNet34-OAI como único modelo médico, por su ventaja en el grado KL.",
27: "Exactitud balanceada en validación de cada tarea con las cuatro estrategias (E1 por tarea, E2 por región, E3 general y E4 general "
    "con ajuste), con ResNet50 y EfficientNet-B3. En osteoporosis E1 queda por encima de las demás en los dos modelos, y E3 cae mucho "
    "en PelviXNet con ResNet50 (0,33). Los intervalos de cadera son muy anchos por las validaciones chicas. Sostiene la elección de "
    "un modelo por tarea en la primera iteración.",
28: "Exactitud de osteoporosis época por época con cada estrategia. E1 sube rápido y se mantiene estable cerca de 0,85; E2 y E3, que "
    "comparten el modelo con el grado KL o con otras regiones, oscilan entre 0,65 y 0,80; E4 continúa desde E3 y mejora, pero no "
    "alcanza a E1. Muestra que entrenar la osteoporosis junto con el grado KL la vuelve inestable.",
29: "Exp. A: osteoporosis en validación con tres condiciones de aumento, por modelo y semilla. Los intervalos de las tres condiciones "
    "se superponen ampliamente, y la ganancia media del aumento con espejo (+0,016) no llega al 0,02 exigido. Por eso la rodilla se "
    "entrena sin aumento.",
30: "Exp. B: curva de validación de cada modelo con dos tasas de aprendizaje; la línea gruesa es la media móvil de tres épocas y la "
    "discontinua, las épocas elegidas. La tasa se eligió por la media de las últimas cinco épocas: 1e-4 en cinco modelos y 3e-5 en "
    "Swin-T, que con 1e-4 cae al inicio. Las curvas se estabilizan entre las épocas 10 y 20, de donde salen las 15 o 20 épocas de "
    "cada modelo.",
31: "Exactitud balanceada en validación de cada modelo en cada tarea; los puntos son las semillas y la línea, su media. En rodilla los "
    "seis modelos quedan dentro de unos 0,03 y la dispersión entre semillas es del mismo tamaño que las diferencias entre modelos; en "
    "las tareas chicas de cadera las semillas se dispersan más. El grado KL tiene una sola semilla. En validación ningún modelo se "
    "separa con claridad de los demás.",
34: "Muestra de panorámicas de Cluj-Napoca normales y con lesión, originales y armonizadas, para verificar la cadena de mandíbula "
    "(recorte dental y z-score) en este dataset nuevo. A simple vista normal y lesión no se distinguen: las lesiones periapicales y "
    "la pérdida de hueso son pequeñas dentro de la panorámica. Anticipa que la mandíbula será la región más difícil.",
35: "Sondas sobre modelos congelados en Cluj-Napoca, sin armonizar y armonizada: señal de lesión, atajo sin imagen y huella de origen "
    "frente a las otras fuentes de mandíbula. La señal es débil (0,54 a 0,60) y del mismo orden que el atajo (0,55 a 0,58); la "
    "armonización baja la huella de 0,97–0,99 a 0,93–0,96 sin perder señal. Justifica aplicar la misma cadena de mandíbula y "
    "advierte que la lesión será difícil de detectar.",
}

ya_tienen = {32, 33, 36, 37, 38, 39, 40, 41, 42}
pies = {}
for p in d.paragraphs:
    if p.text.startswith("Figura ") and ". " in p.text[:12]:
        n = int(p.text.split(".")[0].split()[1])
        pies[n] = p
assert sorted(pies) == list(range(1, 43)), sorted(pies)
assert set(T) | ya_tienen == set(range(1, 43)) and not (set(T) & ya_tienen)

modelo = next(p for p in d.paragraphs if p.style.name == "Normal" and p.text.startswith("Corpus v2:"))
for n in sorted(T):
    pie = pies[n]
    nuevo = copy.deepcopy(modelo._p)
    for ch in list(nuevo):
        if ch.tag != qn("w:pPr"):
            nuevo.remove(ch)
    pie._p.addnext(nuevo)
    pn = docx.text.paragraph.Paragraph(nuevo, pie._parent)
    pn.paragraph_format.space_after = Pt(10)
    r = pn.add_run("Interpretación. ")
    r.bold = True
    pn.add_run(T[n])
d.save(F)
print("Interpretaciones agregadas:", len(T))
