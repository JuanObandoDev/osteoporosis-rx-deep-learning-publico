"""Contenido del informe de avances de Investigación II (objetivos específicos 1 y 2).
Marcas: {c:clave} cita IEEE, {fig:x} / {tab:x} / {anx:x} referencias cruzadas, **negrita**."""
import os

H = os.path.dirname(os.path.abspath(__file__))


def B1(n):
    return os.path.join(H, "img_oe1", "img%02d.png" % n)


def B2(n):
    return os.path.join(H, "img_oe2", "img%02d.png" % n)


def N(n):
    return os.path.join(H, "figs_nuevas", n + ".png")


def K(n):
    return os.path.join(H, "capturas", n + ".png")


TITULO = ("Comparación de modelos de Deep Learning y métodos clínicos para la detección de hallazgos radiográficos "
          "asociados a osteoporosis en rodilla, cadera y mandíbula mediante armonización de datos e IA explicable (XAI)")
SUBTITULO = "Informe de avances de Investigación II: ejecución de los objetivos específicos 1 y 2"

CONTENIDO = [
    # ================================================================== RESUMEN
    ("h1", "RESUMEN"),
    ("p", "Este informe documenta la ejecución de los dos primeros objetivos específicos del proyecto. En el objetivo "
          "específico 1 (OE1) caracterizamos, mediante análisis documental, las limitaciones de la interpretación "
          "clínica de radiografías óseas para el diagnóstico de osteoporosis en tres dimensiones: precisión, "
          "oportunidad y consistencia diagnóstica. Revisamos 17 fuentes, construimos una matriz dimensión × factor y "
          "derivamos de ella los requerimientos funcionales y no funcionales de los modelos. En el objetivo específico "
          "2 (OE2) seguimos las fases de comprensión de los datos, preparación y modelado de CRISP-DM. Auditamos nueve "
          "datasets públicos de rodilla, cadera y mandíbula y un dataset complementario de mandíbula; aplicamos un "
          "protocolo de deduplicación con giro arbitrario y zoom; evaluamos hasta 12 combinaciones de armonización "
          "por región; construimos y versionamos dos corpus (v1 con 13 424 imágenes y v2 con 14 377); seleccionamos seis "
          "arquitecturas entre 28 candidatas mediante un cribado empírico, y entrenamos un modelo unificado de cinco "
          "clases por arquitectura, evaluado con validación cruzada de cinco pliegues. La exactitud balanceada de las "
          "seis arquitecturas fue de 0,843 a 0,881, con AUC-ROC de 0,90 a 0,94 en rodilla y cadera y de 0,75 a 0,80 "
          "en mandíbula. La evaluación con el conjunto de prueba, la comparación con especialistas y la explicabilidad "
          "corresponden a los objetivos 3 y 4."),
    ("p", "**Palabras clave:** osteoporosis, radiografía, aprendizaje profundo, armonización de datos, CRISP-DM, "
          "validación cruzada, rodilla, cadera, mandíbula."),
    ("h1", "ABSTRACT"),
    ("p", "This report documents the execution of the first two specific objectives of the project. For the first "
          "objective, we characterized through a documentary analysis the limitations of the clinical interpretation "
          "of bone radiographs for osteoporosis in terms of diagnostic accuracy, timeliness and consistency, and "
          "derived the functional and non-functional requirements of the models. For the second objective, we followed "
          "the data understanding, data preparation and modeling phases of CRISP-DM: we audited nine public knee, hip "
          "and mandible datasets plus a complementary mandible dataset, deduplicated them, evaluated harmonization "
          "methods, built two versioned corpora, selected six architectures out of 28 candidates and trained a "
          "five-class unified model per architecture, assessed with five-fold cross-validation (balanced accuracy "
          "0.843–0.881). Test-set evaluation, the comparison with specialists and explainability belong to objectives "
          "3 and 4."),
    ("p", "**Keywords:** osteoporosis, radiography, deep learning, data harmonization, CRISP-DM, cross-validation."),

    # ================================================================== I. INTRODUCCIÓN
    ("h1", "I. INTRODUCCIÓN"),
    ("p", "La osteoporosis es una enfermedad esquelética que disminuye la masa y la calidad del hueso y aumenta el riesgo "
          "de fractura {c:compston2019}. Su prevalencia mundial es alta {c:salari2021} y en Colombia el registro "
          "nacional reporta una cifra muy inferior a la esperada, lo que sugiere subdiagnóstico {c:fernandez2021}. El "
          "estándar diagnóstico es la densitometría por absorciometría dual de rayos X (DXA), cuya disponibilidad es "
          "limitada fuera de los grandes centros {c:guia2026}. En cambio, la radiografía convencional se toma con "
          "frecuencia por otros motivos, y en ella pueden observarse hallazgos asociados a la fragilidad ósea. El "
          "proyecto compara modelos de aprendizaje profundo con la interpretación de especialistas para detectar esos "
          "hallazgos en radiografías de rodilla, cadera y mandíbula, con un proceso de armonización de datos y con "
          "inteligencia artificial explicable."),
    ("p", "Este informe corresponde a Investigación II y presenta, de forma narrativa y con sus evidencias, lo realizado "
          "para cumplir los objetivos específicos 1 y 2. Para cada actividad explicamos qué hicimos, cómo lo hicimos, "
          "con qué recursos, qué resultados obtuvimos y cómo contribuyen al objetivo. El informe se organiza así: la "
          "sección II presenta la metodología y el contexto de la fase; las secciones III y IV desarrollan el OE1 y el "
          "OE2; la sección V analiza los avances; la sección VI reúne las conclusiones parciales, y la sección VII "
          "describe el trabajo pendiente. Los anexos contienen los instrumentos y registros de soporte."),
    ("p", "Varios aspectos de la guía del informe no aplican a este proyecto y por eso no se incluyen: no realizamos "
          "encuestas, entrevistas, observación directa ni visitas, porque la caracterización del OE1 se basó en la "
          "literatura; y el producto del OE2 son modelos de aprendizaje profundo y un corpus de datos, no una "
          "aplicación con interfaz, de modo que no hay historias de usuario, diagramas UML, wireframes, pantallas ni "
          "base de datos relacional. En su lugar presentamos los productos equivalentes del proyecto: la arquitectura "
          "del flujo de datos y modelos por niveles, el diagrama de despliegue, el diccionario de datos del corpus y "
          "las capturas de los notebooks ejecutados."),
    ("p", "El código, los notebooks y la documentación del proyecto se encuentran en un repositorio git privado en "
          "GitHub; el acceso puede concederse a los evaluadores que lo soliciten. Los datos de trabajo (corpus, "
          "resultados y pesos de los modelos) se encuentran en una cuenta de Google Drive del proyecto. A lo largo del "
          "informe nos referimos a cada notebook por su nombre, sin rutas."),

    # ================================================================== II. CONTEXTO Y METODOLOGÍA
    ("h1", "II. CONTEXTUALIZACIÓN DE LA FASE Y METODOLOGÍA APLICADA"),
    ("h2", "A. Objetivos del proyecto"),
    ("p", "El objetivo general es comparar el desempeño de modelos de aprendizaje profundo y la interpretación de "
          "especialistas en la detección de hallazgos radiográficos asociados a osteoporosis en radiografías de "
          "rodilla, cadera y mandíbula, con armonización de datos e IA explicable. Los objetivos específicos y su "
          "estado al cierre de esta fase se resumen en la {tab:objetivos}."),
    ("tab", "objetivos", "Objetivos específicos y estado al cierre de la fase",
     ["Objetivo", "Enunciado (resumido)", "Fase CRISP-DM", "Estado"],
     [["OE1", "Caracterizar las limitaciones actuales en la interpretación clínica de radiografías óseas para el "
              "diagnóstico de osteoporosis (precisión, oportunidad y consistencia diagnóstica).",
       "Comprensión del negocio", "Completado"],
      ["OE2", "Componer un conjunto de modelos de aprendizaje profundo para detectar hallazgos asociados a osteoporosis "
              "frente a casos normales en rodilla, cadera y mandíbula, con armonización de datos.",
       "Comprensión de los datos, preparación y modelado", "Completado (con una corrección en curso, sección VII)"],
      ["OE3", "Aplicar un protocolo experimental de validación con métricas generales y para datos desbalanceados y "
              "contrastar las predicciones con especialistas.", "Evaluación", "Pendiente"],
      ["OE4", "Analizar con técnicas de IA explicable qué regiones de la imagen sustentan las predicciones.",
       "Evaluación (explicabilidad)", "Pendiente"]],
     "elaboración propia a partir de la propuesta del proyecto.", [0.6, 3.2, 1.4, 1.3]),
    ("h2", "B. Metodología CRISP-DM"),
    ("p", "Seguimos el modelo CRISP-DM {c:wirth2000,chapman2000}, que organiza un proyecto de analítica de datos en seis "
          "fases iterativas: comprensión del negocio, comprensión de los datos, preparación, modelado, evaluación y "
          "despliegue. Lo adaptamos al proyecto como muestra la {fig:crisp}: la comprensión del negocio corresponde al "
          "OE1; la comprensión de los datos, la preparación y el modelado, al OE2; la evaluación, al OE3, y la "
          "explicabilidad, al OE4. El despliegue clínico queda fuera del alcance de una investigación de pregrado."),
    ("fig", "crisp", N("n01_crisp"), "Adaptación de las fases de CRISP-DM a los objetivos del proyecto y estado de cada una.",
     "elaboración propia a partir de {c:wirth2000}."),
    ("interp", "La figura ubica este informe dentro del ciclo completo: las cuatro primeras fases están completas y las "
               "dos últimas quedan para los objetivos 3 y 4. La flecha de retorno indica que lo encontrado en los datos "
               "(sección IV) nos llevó a ajustar el enfoque del estudio, algo previsto en CRISP-DM, que es un proceso "
               "iterativo y no lineal {c:martinez2021}."),
    ("p", "En todas las actividades del OE2 aplicamos tres reglas de trabajo. Primero, fijamos cada regla de decisión "
          "antes de mirar los resultados del experimento que la usa. Segundo, reservamos el conjunto de prueba y la "
          "prueba externa para el OE3: no los usamos en ninguna decisión de esta fase. Tercero, documentamos cada "
          "actividad en una bitácora con su propósito, procedimiento, resultados y observaciones, y versionamos el "
          "código y los datos. Estas reglas responden a errores metodológicos frecuentes en la literatura de "
          "aprendizaje automático en imágenes médicas {c:varoquaux2022,roberts2021}."),
    ("h2", "C. Ajuste del enfoque durante la fase"),
    ("p", "La propuesta inicial planteaba detectar osteoporosis en las tres regiones. La comprensión de los datos mostró "
          "que solo los datasets públicos de rodilla traen etiqueta de osteoporosis; en cadera y mandíbula los datos "
          "disponibles registran hallazgos asociados (fracturas y lesiones óseas), no la densidad mineral ósea. Con base "
          "en esta evidencia ajustamos la propuesta: los modelos detectan, en cada región, hallazgos radiográficos "
          "asociados a osteoporosis frente a casos normales ({tab:tareas}). El ajuste se registró en la propuesta "
          "(versiones 2 y 3) y no modificó el OE1."),
    ("tab", "tareas", "Tareas del estudio por región después del ajuste del enfoque",
     ["Región", "Hallazgo asociado", "Clases", "Datasets con etiqueta"],
     [["Rodilla", "Baja masa ósea (osteopenia u osteoporosis)", "Normal, osteopenia, osteoporosis", "Zenodo 20053147; Mendeley fxjm8fb6mw (prueba externa)"],
      ["Cadera", "Fractura de cadera o pelvis, consecuencia típica de la fragilidad ósea", "Normal, fractura", "FracAtlas; PelviXNet"],
      ["Mandíbula", "Lesión ósea (periodontitis apical o reabsorción ósea)", "Normal, lesión", "Cluj-Napoca (Zenodo 15487430)"]],
     "elaboración propia.", [0.9, 2.2, 1.6, 1.9]),
    ("h2", "D. Recursos de la fase"),
    ("p", "El trabajo lo realizó el investigador con el acompañamiento del asesor. Usamos tres entornos de cómputo: Google "
          "Colab con una GPU NVIDIA T4 {c:bisong2019}, una PC con GPU NVIDIA RTX 3050 de 6 GB y una segunda PC con GPU "
          "AMD Radeon RX 9070 XT de 16 GB. Google Drive sirvió de almacenamiento común. El detalle de los componentes y "
          "de las herramientas se presenta en las subsecciones IV-F y IV-G."),

    # ================================================================== III. OE1
    ("h1", "III. DESARROLLO DEL OBJETIVO ESPECÍFICO 1"),
    ("p", "**Objetivo.** Caracterizar las limitaciones actuales en la interpretación clínica de radiografías óseas para "
          "el diagnóstico de osteoporosis, identificando factores que afectan la precisión, la oportunidad y la "
          "consistencia diagnóstica."),
    ("p", "El OE1 corresponde a la fase de comprensión del negocio. Lo desarrollamos con análisis documental porque las "
          "limitaciones que se querían caracterizar (desempeño de los métodos, tiempos y barreras del diagnóstico, "
          "variación entre lectores) están medidas en la literatura científica y en documentos institucionales, con "
          "muestras mucho mayores de las que podríamos obtener con encuestas o entrevistas propias en el tiempo del "
          "proyecto. Realizamos cuatro actividades: delimitación de las dimensiones de análisis, revisión documental, "
          "síntesis en una matriz dimensión × factor y redacción de la caracterización. A partir de la matriz derivamos "
          "además los requerimientos de los modelos (subsección III-F)."),
    ("h2", "A. Entendimiento del negocio"),
    ("p", "**Contexto del problema.** La osteoporosis no produce síntomas hasta que ocurre una fractura. El diagnóstico se "
          "confirma con la DXA (puntaje T igual o menor a −2,5) {c:compston2019}, y la guía colombiana recomienda "
          "tamizar con DXA a las mujeres desde los 65 años y a los hombres desde los 70, y usar la herramienta FRAX "
          "cuando no hay acceso a DXA {c:guia2026}. En Colombia, el registro nacional de salud reporta una prevalencia "
          "equivalente a una quinta parte de la proyectada por la International Osteoporosis Foundation, una brecha que "
          "sus autores atribuyen a subdiagnóstico y subregistro {c:fernandez2021,iofLatam}."),
    ("p", "**Actores involucrados.** Identificamos los actores del proceso diagnóstico y su relación con el problema "
          "({tab:actores}). El proyecto no reemplaza a ninguno de ellos: plantea una herramienta de apoyo que podría "
          "señalar hallazgos en radiografías que ya se toman por otros motivos."),
    ("tab", "actores", "Actores del proceso diagnóstico y su relación con el problema",
     ["Actor", "Rol en el proceso", "Relación con las limitaciones"],
     [["Persona en riesgo", "Consulta por edad, menopausia, fractura u otros motivos; se toma radiografías por causas diversas.",
       "Puede no adherirse al estudio solicitado; las fracturas vertebrales pasan inadvertidas {c:choksi2023,bottai2016}."],
      ["Médico general", "Identifica el riesgo y solicita DXA o radiografía.", "Barreras de tiempo, costo y prioridad clínica {c:choksi2023}."],
      ["Radiólogo", "Interpreta la radiografía o la densitometría.", "Variación entre observadores, carga laboral y fatiga {c:jergas1994,kasalak2023}."],
      ["Odontólogo o radiólogo oral", "Interpreta las radiografías panorámicas.", "Índices panorámicos con eficacia limitada {c:klemetti1994,devlin2007}."],
      ["Sistema de salud (EPS e IPS)", "Provee los equipos DXA y el talento humano.", "Baja densidad de radiólogos y de equipos en regiones periféricas {c:imexhs}."],
      ["Investigador", "Desarrolla y evalúa los modelos.", "Depende de datos públicos sin DXA pareada (sección IV)."]],
     "elaboración propia.", [1.3, 2.5, 2.7]),
    ("p", "**Proceso actual y reglas del negocio.** La {fig:proceso} representa el proceso diagnóstico y los puntos donde "
          "actúan las limitaciones encontradas. Las reglas que lo gobiernan son: el diagnóstico confirmado requiere DXA; "
          "el tamizaje se define por edad y sexo; FRAX estima el riesgo cuando no hay DXA, y la radiografía convencional "
          "no es un método diagnóstico de osteoporosis, aunque en ella se observan hallazgos asociados, como fracturas "
          "por fragilidad o índices corticales {c:guia2026,gomez2026}."),
    ("fig", "proceso", N("n02_proceso"), "Proceso diagnóstico actual de la osteoporosis y puntos donde actúan las limitaciones documentadas.",
     "elaboración propia a partir de {c:guia2026,choksi2023,jergas1994,kasalak2023,aboyoussef2007,bottai2016}."),
    ("interp", "El diagrama muestra que las limitaciones no se concentran en un solo punto. La oportunidad se pierde antes "
               "de la imagen (consulta y acceso a la DXA) y después de ella (fracturas no reconocidas); la consistencia y "
               "la precisión se juegan en la lectura. Un modelo que trabaje sobre radiografías convencionales actuaría en "
               "la etapa de lectura y podría ayudar a la oportunidad, porque usa imágenes que ya existen."),
    ("p", "**Fuentes de datos del negocio.** Las fuentes de información del dominio son los registros de salud (SISPRO), "
          "las guías de práctica clínica y la literatura científica. Para el modelado, las fuentes son repositorios "
          "públicos de radiografías, analizados en la sección IV. No accedimos a historias clínicas ni a imágenes de "
          "instituciones de salud."),
    ("h2", "B. Análisis documental"),
    ("p", "**Procedimiento.** Buscamos en PubMed y PubMed Central, Crossref, ScienceDirect, SpringerLink, MDPI y sitios "
          "institucionales, con términos en español e inglés sobre variación entre observadores en la detección de "
          "osteopenia, exactitud diagnóstica de los métodos, subdiagnóstico tras fractura por fragilidad, barreras del "
          "tamizaje, carga laboral en radiología y disponibilidad de DXA y de radiólogos en Colombia."),
    ("p", "**Criterios de selección.** Incluimos documentos que (1) midieran al menos una de las tres dimensiones del "
          "objetivo, (2) fueran artículos revisados por pares, guías clínicas, registros oficiales o informes "
          "institucionales, (3) reportaran cifras verificables y (4) dieran prioridad al contexto colombiano cuando "
          "existiera. Excluimos documentos sin datos cuantitativos y opiniones sin respaldo. Como resultado retuvimos 17 "
          "fuentes, publicadas entre 1986 y 2026, que se resumen en la {tab:fuentes}."),
    ("tab", "fuentes", "Fuentes del análisis documental e información extraída",
     ["Fuente", "Tipo", "Dimensión", "Información extraída"],
     [["{c:jergas1994}", "Artículo", "Consistencia", "Kappa entre observadores de 0,347 a 0,691 en osteopenia por radiografía"],
      ["{c:epstein1986}", "Artículo", "Consistencia", "Kappa intraobservador medio de 0,54 (0,38–0,47 en repeticiones)"],
      ["{c:dheeraj2022}", "Artículo", "Precisión", "QCT frente a DXA: sensibilidad 92,8 % y especificidad 81,2 %"],
      ["{c:yen2024}", "Revisión sistemática", "Precisión", "Aprendizaje profundo en radiografía: sensibilidad 0,81 y especificidad 0,87 agrupadas"],
      ["{c:aboyoussef2007}", "Artículo", "Oportunidad", "26,9 % diagnosticados en los 6 meses posteriores a una fractura por fragilidad"],
      ["{c:bottai2016}", "Artículo", "Oportunidad", "Fracturas vertebrales con frecuencia inadvertidas"],
      ["{c:guia2026}", "Guía clínica colombiana", "Oportunidad", "Tamizaje con DXA por edad y sexo; FRAX ante la falta de DXA"],
      ["{c:gomez2026}", "Revisión", "Precisión", "Índices CTI y CCR como tamizaje auxiliar en entornos de bajos recursos"],
      ["{c:choksi2023}", "Encuesta nacional", "Oportunidad", "Barreras: no adherencia 63 %, costo 56 %, tiempo 51 %, baja prioridad 45 %"],
      ["{c:ivanovic2025}", "Artículo", "Consistencia", "Error retrospectivo cercano al 30 %, 3–5 % en tiempo real"],
      ["{c:kasalak2023}", "Artículo", "Consistencia", "Sobrecarga y fatiga asociadas a errores de percepción"],
      ["{c:imexhs}", "Informe institucional", "Oportunidad", "0,40 radiólogos por 10 000 habitantes en Colombia (2022)"],
      ["{c:fernandez2021}", "Registro nacional", "Oportunidad", "Prevalencia registrada de una quinta parte de la proyectada"],
      ["{c:koot1996}", "Artículo", "Consistencia", "Índice de Singh: kappa 0,15–0,54 entre observadores, sin correlación con DXA"],
      ["{c:cannon2009}", "Revisión", "Precisión", "3–4 % de fracturas de cadera ocultas en la radiografía inicial"],
      ["{c:klemetti1994}", "Artículo", "Precisión", "Índices panorámicos con eficacia limitada frente a DXA"],
      ["{c:devlin2007}", "Artículo (OSTEODENT)", "Consistencia", "La porosidad cortical visual predice peor que el ancho cortical medido"]],
     "elaboración propia.", [0.7, 1.3, 1.1, 3.4]),
    ("p", "**Aporte.** El análisis documental aportó las cifras que sustentan la caracterización y, por región, mostró "
          "que los índices visuales propios de cadera (Singh) y mandíbula (índices panorámicos) también son poco "
          "consistentes. En rodilla no encontramos estudios específicos sobre la variabilidad de la lectura de "
          "osteopenia, un vacío que la comparación con especialistas del OE3 ayudará a cubrir."),
    ("h2", "C. Delimitación de las dimensiones de análisis"),
    ("p", "Antes de clasificar los hallazgos definimos operativamente cada dimensión del objetivo, con su forma de "
          "medición ({tab:dimensiones}). Estas definiciones orientaron la búsqueda y luego la elección de las métricas "
          "de los modelos."),
    ("tab", "dimensiones", "Definición operativa de las dimensiones de análisis",
     ["Dimensión", "Definición operativa", "Medida"],
     [["Precisión diagnóstica", "Capacidad de un método o profesional para clasificar correctamente los casos positivos y negativos.",
       "Sensibilidad, especificidad, valores predictivos, razones de verosimilitud; en modelos, además exactitud, F1 y AUC-ROC"],
      ["Oportunidad diagnóstica", "Tiempo entre la aparición del riesgo o de una fractura por fragilidad y el diagnóstico confirmado.",
       "Proporción diagnosticada en un plazo, barreras de acceso, subdiagnóstico"],
      ["Consistencia diagnóstica", "Grado de acuerdo entre profesionales (interobservador) y de un mismo profesional en distintos momentos (intraobservador).",
       "Coeficiente kappa {c:cohen1960}"]],
     "elaboración propia.", [1.4, 3.0, 2.1]),
    ("h2", "D. Limitaciones identificadas"),
    ("p", "**Precisión.** El desempeño varía mucho según el método. La tomografía cuantitativa frente a la DXA alcanza una "
          "sensibilidad de 92,8 % y una especificidad de 81,2 % {c:dheeraj2022}, y los modelos de aprendizaje profundo "
          "sobre radiografía simple, 0,81 y 0,87 en una revisión sistemática {c:yen2024} ({fig:oe1precision}). Sin DXA, "
          "índices calculados sobre la radiografía, como el CTI y el CCR, han mostrado utilidad como tamizaje auxiliar "
          "{c:gomez2026}."),
    ("fig", "oe1precision", B1(1), "Sensibilidad y especificidad por método diagnóstico.", "elaboración propia a partir de {c:dheeraj2022,yen2024}.", 5.0),
    ("interp", "La figura compara dos métodos alternativos a la DXA. Los valores agrupados del aprendizaje profundo sobre "
               "radiografía simple quedan en un rango útil para tamizaje, lo que justifica estudiar modelos sobre "
               "radiografías convencionales, siempre como apoyo y no como reemplazo del estándar."),
    ("p", "**Oportunidad.** Solo el 26,9 % de los pacientes con fractura por fragilidad recibe un diagnóstico de "
          "osteoporosis u osteopenia en los seis meses siguientes {c:aboyoussef2007}, y las fracturas vertebrales suelen "
          "pasar inadvertidas {c:bottai2016}. En la consulta, los médicos reportan como barreras la no adherencia del "
          "paciente (63 %), el costo (56 %), el tiempo (51 %) y la baja prioridad del tamizaje (45 %) {c:choksi2023} "
          "({fig:oe1barreras})."),
    ("fig", "oe1barreras", B1(2), "Barreras organizacionales reportadas por los médicos para el tamizaje de osteoporosis.",
     "elaboración propia a partir de {c:choksi2023}.", 5.0),
    ("interp", "Las cuatro barreras más frecuentes son organizacionales o del paciente y ocurren antes de cualquier "
               "imagen. Muestran que la oportunidad diagnóstica no depende solo de la tecnología disponible, sino del "
               "proceso de atención, y que una herramienta sobre radiografías existentes podría actuar sin requerir un "
               "estudio adicional."),
    ("p", "**Consistencia.** En la detección de osteopenia por radiografía el kappa entre observadores va de 0,347 a "
          "0,691 {c:jergas1994} y el kappa intraobservador medio es de 0,54 {c:epstein1986} ({fig:oe1kappa}). Se reportan "
          "tasas de error retrospectivo cercanas al 30 % en radiología, sobre todo de percepción, asociadas a la carga "
          "laboral y a la fatiga {c:ivanovic2025,kasalak2023}. En Colombia hay 0,40 radiólogos por cada 10 000 "
          "habitantes, con las menores densidades en departamentos periféricos {c:imexhs}."),
    ("fig", "oe1kappa", B1(3), "Coeficiente kappa inter e intraobservador en la detección de osteopenia por radiografía, con las bandas de interpretación de Landis y Koch.",
     "elaboración propia a partir de {c:jergas1994,epstein1986}.", 5.0),
    ("interp", "La mayoría de los valores de kappa se ubica en las bandas de acuerdo débil a moderado: dos radiólogos, o "
               "el mismo radiólogo en dos momentos, no coinciden con frecuencia al leer la misma placa. Esta variabilidad "
               "es la referencia contra la cual el OE3 comparará la concordancia de los modelos con los especialistas."),
    ("p", "**Por región.** En cadera, el índice de Singh varía mucho entre observadores (kappa de 0,15 a 0,54) y no se "
          "correlaciona con la DXA {c:koot1996}, y entre el 3 % y el 4 % de los pacientes de urgencias tiene una "
          "fractura de cadera oculta en la radiografía inicial {c:cannon2009}. En mandíbula, los índices de las "
          "panorámicas tienen una eficacia limitada frente a la DXA {c:klemetti1994} y la valoración visual de la "
          "porosidad cortical predice peor que la medición del ancho cortical {c:devlin2007}."),
    ("h2", "E. Matriz dimensión × factor"),
    ("p", "Cruzamos las dimensiones con los factores identificados en una matriz que asocia a cada factor su evidencia "
          "({tab:matriz}). La matriz completa, con todas las cifras, está en el {anx:matriz}."),
    ("tab", "matriz", "Matriz dimensión × factor (síntesis)",
     ["Dimensión", "Factor", "Evidencia principal"],
     [["Consistencia", "Variabilidad inter e intraobservador", "{c:jergas1994,epstein1986}"],
      ["Consistencia", "Carga laboral y fatiga del personal radiológico", "{c:ivanovic2025,kasalak2023,imexhs}"],
      ["Consistencia", "Lectura visual de índices regionales (Singh, porosidad cortical)", "{c:koot1996,devlin2007,klemetti1994}"],
      ["Precisión", "Desempeño distinto según el método", "{c:dheeraj2022,yen2024}"],
      ["Precisión", "Alternativas radiográficas en entornos de bajos recursos", "{c:gomez2026}"],
      ["Precisión", "Fracturas de cadera ocultas en la radiografía inicial", "{c:cannon2009}"],
      ["Oportunidad", "Baja disponibilidad de DXA", "{c:guia2026,imexhs}"],
      ["Oportunidad", "Barreras organizacionales en la consulta", "{c:choksi2023}"],
      ["Oportunidad", "Subdiagnóstico por ausencia de síntomas tempranos", "{c:aboyoussef2007,bottai2016,fernandez2021}"]],
     "elaboración propia.", [1.2, 3.4, 1.9]),
    ("p", "**Resultado de la caracterización.** Las limitaciones de la interpretación clínica forman un problema "
          "multifactorial: la precisión depende del método; la oportunidad se ve comprometida por barreras de acceso y "
          "organizacionales, y la consistencia, por la subjetividad de la lectura y por las condiciones laborales del "
          "personal. Una limitación del OE1 es que no encontramos cifras específicas para Nariño y Pasto (equipos DXA, "
          "tiempos de espera o radiólogos activos); los hallazgos regionales se apoyan en la evidencia nacional."),
    ("h2", "F. Requerimientos derivados de la caracterización"),
    ("p", "En este proyecto no hubo un levantamiento de requerimientos con usuarios: las necesidades ya estaban "
          "documentadas en la literatura. Por eso derivamos los requerimientos directamente de la matriz del OE1. El "
          "procedimiento fue: (1) tomar cada factor de la matriz; (2) preguntarnos qué debe hacer o garantizar un modelo "
          "para no reproducir esa limitación o para ayudar a reducirla; (3) clasificar la respuesta como funcional (lo "
          "que el modelo hace) o no funcional (cómo debe hacerlo), y (4) asignar cada requerimiento a la actividad del "
          "proyecto que lo atiende y registrar su estado: diseñado, desarrollado, validado o pendiente. Verificamos cada "
          "requerimiento comprobando que tuviera una evidencia en el OE2 o una actividad prevista en los objetivos "
          "siguientes. Los requerimientos funcionales se presentan en la {tab:rf} y los no funcionales en la {tab:rnf}."),
    ("tab", "rf", "Requerimientos funcionales derivados de la caracterización",
     ["ID", "Requerimiento", "Necesidad de origen (OE1)", "Dónde se atiende", "Estado"],
     [["RF-01", "Clasificar una radiografía de rodilla, cadera o mandíbula como hallazgo asociado a osteoporosis o normal.",
       "Baja disponibilidad de DXA; alternativas radiográficas {c:guia2026,gomez2026}", "OE2: modelo unificado", "Desarrollado y validado con validación cruzada"],
      ["RF-02", "Entregar una probabilidad, además de la clase, para ajustar el punto de corte.", "Desempeño distinto según el método {c:yen2024}",
       "OE2: umbral por región", "Desarrollado"],
      ["RF-03", "Trabajar sobre radiografía convencional, sin requerir DXA.", "Subdiagnóstico y acceso limitado {c:aboyoussef2007,imexhs}",
       "OE2: corpus de radiografías", "Desarrollado"],
      ["RF-04", "Procesar las tres regiones con un mismo flujo y una armonización propia de cada región.",
       "Limitaciones por región {c:koot1996,klemetti1994}", "OE2: armonización y modelo unificado", "Desarrollado"],
      ["RF-05", "Guardar las predicciones de prueba para compararlas con la lectura de especialistas.",
       "Variabilidad entre observadores {c:jergas1994,epstein1986}", "OE2 (guardado) y OE3 (comparación)", "Desarrollado; comparación pendiente"],
      ["RF-06", "Mostrar qué regiones de la imagen sustentan cada predicción.", "Lectura visual poco fiable {c:devlin2007}",
       "OE4: explicabilidad", "Pendiente"]],
     "elaboración propia.", [0.55, 1.95, 1.65, 1.2, 1.15], 8.5),
    ("tab", "rnf", "Requerimientos no funcionales derivados de la caracterización",
     ["ID", "Atributo", "Requerimiento", "Origen", "Estado"],
     [["RNF-01", "Reproducibilidad", "Semillas fijas, reglas de decisión fijadas antes de cada experimento y corpus versionado con sumas SHA-256.",
       "Inconsistencia entre lecturas {c:epstein1986}", "Desarrollado y verificado"],
      ["RNF-02", "Validez", "Sin fuga de datos entre particiones; prueba y prueba externa reservadas para el OE3.",
       "Precisión reportada optimista {c:varoquaux2022}", "Verificado"],
      ["RNF-03", "Medición", "Métricas para datos desbalanceados con intervalos de confianza del 95 %.",
       "Subdiagnóstico y clases poco frecuentes {c:fernandez2021}", "Desarrollado"],
      ["RNF-04", "Rendimiento", "Predicción en milisegundos por imagen y entrenamiento posible en GPU de 6 a 16 GB.",
       "Carga laboral {c:kasalak2023}", "Medido (menos de 5 ms por imagen)"],
      ["RNF-05", "Seguridad y ética", "Solo datos públicos anonimizados, licencias compatibles y uso no comercial; Resolución 8430 de 1993.",
       "Marco ético {c:res8430}", "Cumplido"],
      ["RNF-06", "Mantenibilidad", "Código común en un solo módulo; un notebook por actividad; documentación del corpus.",
       "Trazabilidad de las decisiones", "Desarrollado"],
      ["RNF-07", "Portabilidad", "El mismo código debe correr en Colab, en CUDA y en ROCm con resultados equivalentes.",
       "Recursos de cómputo limitados", "Verificado"],
      ["RNF-08", "Interpretabilidad", "La salida debe poder auditarse con métodos de explicabilidad.", "Confianza clínica {c:amann2020}", "Pendiente (OE4)"]],
     "elaboración propia.", [0.6, 1.0, 2.4, 1.5, 1.0], 8.5),
    ("p", "La trazabilidad completa entre los factores de la matriz, los requerimientos y las actividades del OE2 se "
          "presenta en el {anx:trazabilidad}."),
    ("h2", "G. Aporte al cumplimiento del objetivo específico 1"),
    ("p", "Con estas actividades cumplimos el OE1: definimos las tres dimensiones, identificamos y cuantificamos los "
          "factores que las afectan, los organizamos en una matriz y redactamos la caracterización. El OE1 aporta tres "
          "elementos a los objetivos siguientes: la justificación de trabajar sobre radiografía convencional, las "
          "métricas de evaluación (sensibilidad, especificidad, kappa) y los requerimientos que guiaron las decisiones "
          "del OE2. El OE1 fue revisado con el asesor el 14 de octubre de 2026."),

    # ================================================================== IV. OE2
    ("h1", "IV. DESARROLLO DEL OBJETIVO ESPECÍFICO 2"),
    ("p", "**Objetivo.** Componer un conjunto de modelos de aprendizaje profundo para la detección automatizada de "
          "hallazgos radiográficos asociados a osteoporosis frente a casos normales en radiografías de rodilla, cadera y "
          "mandíbula, con proceso de armonización de datos para la estandarización de características visuales."),
    ("p", "Desarrollamos el OE2 en tres fases de CRISP-DM con 13 actividades, más dos ajustes registrados durante la "
          "fase: el del enfoque del estudio y la incorporación de un dataset complementario de mandíbula. Cada "
          "actividad tiene su notebook (inventario en el {anx:notebooks}) y su registro en la bitácora del OE2."),

    # ---------------- Fase 1
    ("h2", "A. Fase 1: comprensión de los datos"),
    ("h3", "1) Identificación y selección de datasets"),
    ("p", "**Propósito.** Reunir, para cada región, datasets públicos de distintas fuentes, de modo que el proceso de "
          "armonización tuviera heterogeneidad real que corregir."),
    ("p", "**Procedimiento y criterios.** Buscamos en Zenodo, Mendeley Data, Kaggle, figshare y en las secciones de "
          "disponibilidad de datos de artículos recientes. Los criterios de inclusión fueron: radiografía convencional "
          "2D; población adulta; acceso público o con registro gratuito; región anatómica identificable, y preferencia "
          "por etiquetas de osteoporosis o densidad ósea y, en su ausencia, por otra etiqueta clínica documentada. "
          "Seleccionamos tres datasets por región ({tab:datasets}) y descartamos doce candidatos con su razón: por "
          "ejemplo, Tufts Dental Database por restricciones de uso incompatibles con el proyecto, varios datasets de "
          "displasia de cadera por ser población infantil y LERA porque no fue posible acceder a él."),
    ("tab", "datasets", "Datasets públicos seleccionados por región",
     ["Región", "Dataset", "Contenido y etiquetas", "Licencia"],
     [["Rodilla", "Multi-Class Knee Osteoporosis {c:ds_zenodo_rod}", "5 400 imágenes en tres clases: normal, osteopenia y osteoporosis", "CC BY 4.0"],
      ["Rodilla", "Knee X-ray Osteoporosis Database {c:ds_mend_rod,wani2023}", "239 imágenes en tres clases", "CC BY 4.0"],
      ["Rodilla", "Knee Osteoarthritis Severity Grading {c:ds_chen} (redistribuido en Kaggle)", "9 786 imágenes con grado Kellgren-Lawrence 0–4 {c:kellgren1957}", "CC BY 4.0"],
      ["Cadera", "FracAtlas {c:ds_fracatlas,abedeen2023}", "4 083 radiografías musculoesqueléticas, 338 marcadas como cadera, con etiqueta de fractura", "CC BY 4.0"],
      ["Cadera", "X-ray images of the hip joints {c:ds_mend_cad}", "140 radiografías con máscara de segmentación, sin diagnóstico", "CC BY 4.0"],
      ["Cadera", "PelviXNet {c:ds_pelvix,cheng2021}", "150 radiografías AP de pelvis: fractura de cadera, de pelvis y normal", "CC BY 4.0"],
      ["Mandíbula", "Panoramic Dental X-rays With Segmented Mandibles {c:ds_hxt,abdi2015}", "116 panorámicas con segmentación de la mandíbula", "CC BY-NC 3.0"],
      ["Mandíbula", "Panoramic Dental Xray Dataset {c:ds_73n}", "275 archivos de panorámicas de dos equipos, con anotación de dientes", "CC BY 4.0"],
      ["Mandíbula", "DENTEX {c:ds_dentex,hamamci2023}", "3 653 archivos de panorámicas con diagnósticos dentales", "CC BY 4.0"]],
     "elaboración propia a partir de los repositorios de cada dataset.", [0.8, 2.2, 2.6, 0.9]),
    ("p", "**Resultado y aporte.** Solo los datasets de rodilla traen etiqueta de osteoporosis. En cadera y mandíbula no "
          "encontramos datasets públicos con etiqueta de osteoporosis ni con DXA pareada: los que reporta la literatura "
          "solo se entregan por solicitud a sus autores. Este hallazgo es el que motivó el ajuste del enfoque (sección "
          "II-C)."),
    ("h3", "2) Auditoría técnica de cada dataset"),
    ("p", "**Propósito.** Conocer el estado real de cada dataset antes de usarlo. La auditoría solo detecta y reporta; no "
          "modifica ni descarta imágenes."),
    ("p", "**Procedimiento.** Preparamos un notebook de auditoría por dataset (nueve en total) y los ejecutamos en Google "
          "Colab ({fig:capauditoria}). Cada uno descarga el dataset, lo indexa y genera un índice auditado con una fila "
          "por imagen. Revisamos ocho criterios: duplicados por hash exacto y canónico (sobre las ocho rotaciones y "
          "espejos); duplicados por correlación de píxeles entre todos los pares (umbral 0,97 confirmado a 224 × 224); "
          "duplicados que cruzan clases (conflictos de etiqueta); duplicados que cruzan particiones (fuga); formato y "
          "resolución; intensidad por clase; anotaciones propias, y trazabilidad (identificador de paciente, nombres y "
          "marcas de aumentación)."),
    ("fig", "capauditoria", K("cap01_auditoria"), "Celda de reporte del notebook auditoriaDatasetCadera1 con su salida: conteo de duplicados, particiones, tamaños, formato y marcas propias de FracAtlas.",
     "captura del notebook ejecutado en Google Colab."),
    ("interp", "La captura muestra el reporte que genera cada auditoría. En FracAtlas, el hash encuentra 325 imágenes "
               "distintas de 337, pero la correlación de píxeles, más fiable, deja 332; también se ven las marcas propias "
               "del dataset (46,9 % de placas con otra región además de la cadera y 21 con material metálico). Estas "
               "marcas se usaron después como controles positivos."),
    ("tab", "auditoria", "Resumen de la auditoría técnica",
     ["Dataset", "Imágenes", "Únicas", "Grupos que cruzan clases", "Grupos que cruzan particiones", "Formato"],
     [["Rodilla — Zenodo", "5 400", "3 394", "105", "529", "224 × 224, 8 bits"],
      ["Rodilla — Mendeley", "239", "215", "8", "sin partición", "12 tamaños, 8 bits"],
      ["Rodilla — Kaggle (OAI)", "9 786", "8 260 rodillas de 4 130 pacientes", "0", "0 pacientes", "224 × 224, 8 bits"],
      ["Cadera — FracAtlas", "337 (+1 dañada)", "332", "0", "2", "gris y RGB, 4 tamaños"],
      ["Cadera — Mendeley", "140", "140", "sin etiqueta", "sin partición", "NIfTI, coma flotante"],
      ["Cadera — PelviXNet", "150", "150", "0", "sin partición", "RGB, 43 tamaños"],
      ["Mandíbula — Mendeley segmentadas", "116", "115", "sin etiqueta", "sin partición", "gris, 96 tamaños"],
      ["Mandíbula — Mendeley panorámicas", "275", "149", "sin etiqueta", "113 (entre partes)", "RGB, 3 tamaños"],
      ["Mandíbula — DENTEX", "3 653", "2 716", "sin etiqueta", "633 (entre subconjuntos)", "RGB, 365 tamaños"]],
     "elaboración propia (notebooks auditoriaDataset).", [1.6, 0.8, 1.2, 0.9, 1.1, 1.0], 8.5),
    ("p", "**Resultados.** La auditoría mostró que los datasets no siempre son lo que declaran ({tab:auditoria}). Zenodo "
          "contiene copias aumentadas de las mismas radiografías, 105 de ellas con clases distintas; el paquete de "
          "panorámicas de Mendeley repite sus propias placas entre partes (149 radiografías distintas frente a las 221 "
          "declaradas), y en Kaggle los aparentes duplicados son la rodilla izquierda y la derecha de un mismo paciente, "
          "por lo que allí la unidad de agrupación es el paciente. Ningún dataset incluye edad, sexo ni T-score. La "
          "{fig:copias} muestra el caso más importante."),
    ("fig", "copias", B2(1), "Una radiografía de Mendeley fxjm8fb6mw y siete de sus copias en Zenodo 20053147, giradas, recortadas y etiquetadas como normal, osteopenia u osteoporosis.",
     "elaboración propia (notebook figurasBitacoraOE2)."),
    ("interp", "La misma placa de Mendeley aparece en Zenodo varias veces, girada o recortada, y con las tres etiquetas a la "
               "vez. Significa que Zenodo no es independiente de Mendeley y que en esas copias su etiqueta no es "
               "confiable. Sin deduplicar, el modelo vería la misma rodilla con clases distintas o la encontraría a la "
               "vez en entrenamiento y en prueba."),
    ("h3", "3) Análisis exploratorio de la señal diagnóstica y de los factores de confusión"),
    ("p", "**Propósito.** Determinar si la etiqueta de cada dataset se puede leer en las imágenes o si se adivina con "
          "variables de adquisición (factores de confusión), y medir la huella que deja cada fuente."),
    ("p", "**Procedimiento.** Con un notebook por dataset y dos conjuntos (cadera y mandíbula), extrajimos "
          "representaciones con dos modelos preentrenados sin reentrenarlos: ResNet34-OAI, entrenado con radiografías de "
          "rodilla {c:w_oai}, y DenseNet121-XRay, entrenado con radiografías de tórax {c:cohen2022}. Sobre ellas "
          "aplicamos agrupamiento no supervisado y sondas lineales (regresión logística {c:pedregosa2011}) con "
          "validación cruzada agrupada por duplicados. Las sondas miden la señal (la etiqueta desde la imagen), el "
          "atajo (la etiqueta solo con tamaño, brillo y contraste), la procedencia, los controles positivos y la huella "
          "de origen (de qué dataset viene la imagen). Este enfoque sigue la evidencia de que los modelos médicos "
          "aprenden atajos de adquisición {c:zech2018,geirhos2020,degrave2021}."),
    ("fig", "senal", B2(5), "Exactitud balanceada (IC95) de la mejor sonda de la etiqueta y de la mejor sonda que la adivina sin mirar la lesión, sin armonizar; la línea punteada marca el azar.",
     "elaboración propia (notebook figurasBitacoraOE2)."),
    ("interp", "Para cada dataset se compara la sonda que lee la etiqueta en la imagen (azul) con la que la adivina sin "
               "mirar la lesión (rojo). Solo Zenodo y Kaggle muestran una señal por encima del atajo; en Mendeley la señal "
               "no se separa del azar, y en FracAtlas, PelviXNet y DENTEX los intervalos de señal y atajo se tocan. Por "
               "eso decidimos medir siempre el atajo junto con la señal en las actividades siguientes."),
    ("p", "**Resultados.** En Zenodo la señal de osteoporosis es real pero está mezclada con el tipo de placa: la "
          "osteopenia es casi siempre una placa frontal de las dos rodillas girada, mientras que la normal y la "
          "osteoporosis son placas de una sola rodilla ({fig:zenodo}). La huella de adquisición es muy alta: en las tres "
          "regiones la fuente de cada imagen se adivina en el 98 al 99 % de los casos, y en buena parte solo con el "
          "tamaño, la forma y la intensidad de la imagen ({fig:tsne})."),
    ("fig", "zenodo", B2(3), "Zenodo 20053147: radiografías al azar de cada clase. La osteopenia son placas de las dos rodillas giradas; la normal y la osteoporosis, placas de una sola rodilla.",
     "elaboración propia (notebook figurasBitacoraOE2)."),
    ("interp", "El tipo de placa delata la clase: un modelo puede acertar la osteopenia por el formato y no por la "
               "densidad ósea. Este atajo se vigila en la evaluación del OE3 (prueba externa y evaluación por tipo de "
               "placa) y en la explicabilidad del OE4."),
    ("fig", "tsne", B2(7), "Representaciones de DenseNet121-XRay sin armonizar, proyectadas con t-SNE y coloreadas por dataset, con la exactitud de la sonda de origen de cada región.",
     "elaboración propia (notebook figurasBitacoraOE2), proyección según {c:vandermaaten2008}."),
    ("interp", "En las tres regiones los datasets forman nubes separadas: el modelo distingue la fuente antes que "
               "cualquier hallazgo. Es el riesgo principal de juntar fuentes: si una clase viene de una sola fuente, el "
               "modelo puede aprender la fuente en lugar de la clase. Este resultado motivó la armonización de la Fase 2."),
    ("h3", "4) Síntesis comparativa entre datasets y regiones"),
    ("p", "**Procedimiento y resultados.** Reunimos los resultados de las auditorías y de los análisis en una sola "
          "comparación, medida como ganancia sobre el azar ({fig:sintesis}), y buscamos imágenes repetidas entre "
          "datasets. El hallazgo principal fue que las 239 imágenes de Mendeley fxjm8fb6mw están dentro de Zenodo "
          "20053147: los dos datasets de rodilla con etiqueta de osteoporosis no son fuentes independientes. Entre los "
          "demás pares de datasets no encontramos imágenes repetidas."),
    ("fig", "sintesis", B2(6), "Síntesis sin armonizar: ganancia sobre el azar de cada sonda y dataset (0 = azar, 1 = perfecto).",
     "elaboración propia (notebook sintesisComparativaDatasets)."),
    ("interp", "Las columnas de huella son las más altas en todos los datasets (0,98 a 1,00 entre datasets): la fuente se "
               "reconoce mucho mejor que la etiqueta. Las señales más altas son las de Zenodo y FracAtlas, pero en "
               "FracAtlas el atajo y la procedencia son casi igual de altos."),
    ("p", "**Aporte de la Fase 1.** La comprensión de los datos estableció qué tareas son posibles con datos públicos, "
          "identificó las copias y los conflictos de etiqueta que había que resolver, y midió los atajos y la huella de "
          "origen contra los que se evaluó la armonización. Con ello se cumplió la primera parte del OE2."),

    # ---------------- Fase 2
    ("h2", "B. Fase 2: preparación de los datos"),
    ("h3", "1) Protocolo de deduplicación y de conflictos de etiqueta"),
    ("p", "**Propósito.** Que cada radiografía cuente una sola vez, que ninguna con etiquetas contradictorias llegue al "
          "entrenamiento y que las copias de una misma radiografía no queden en particiones distintas."),
    ("p", "**Procedimiento.** Preparamos el notebook protocoloDeduplicacion, que produce un manifiesto con una fila por "
          "imagen y la decisión tomada con su motivo; no borra archivos. Como la auditoría solo probaba las ocho "
          "rotaciones y espejos, buscamos copias con giro arbitrario (−44° a +44°) y zoom (hasta 1,5 veces) entre las "
          "radiografías de Zenodo y Mendeley. Para fijar el umbral usamos un modelo nulo: la misma búsqueda entre "
          "radiografías que sabemos distintas. Consideramos copia lo que supera su percentil 99 (0,977) ({fig:nulo}), y "
          "lo validamos con revisión visual a ambos lados del umbral. De cada radiografía conservamos un representante "
          "con una regla fija (original antes que derivado, sin aumentación, mayor resolución), y excluimos completos los "
          "grupos con etiquetas distintas, porque no hay una referencia clínica para decidir cuál es la correcta."),
    ("fig", "nulo", B2(8), "Similitud de cada radiografía de Zenodo o Mendeley con su mejor candidato, frente al modelo nulo; la línea marca el umbral de copia.",
     "elaboración propia (notebook figurasBitacoraOE2)."),
    ("interp", "Los candidatos (azul) se concentran cerca de 1, muy por encima de la similitud entre radiografías distintas "
               "(rojo). El umbral en el percentil 99 del nulo separa las copias de las radiografías parecidas pero "
               "distintas, lo que confirma que la mayoría de los candidatos son copias y no rodillas similares."),
    ("fig", "conflictos", B2(11), "Copias de una misma radiografía con etiquetas distintas; estos grupos se excluyen completos.",
     "elaboración propia (notebook protocoloDeduplicacion)."),
    ("interp", "La misma radiografía tiene etiquetas distintas según el archivo. Como no se puede saber cuál es la "
               "correcta, conservarla enseñaría al modelo dos respuestas para la misma imagen. Encontramos 112 "
               "radiografías en esta situación, lo que indica además que las etiquetas de Zenodo deben tomarse con "
               "cautela."),
    ("tab", "dedup", "Resultado del protocolo de deduplicación por dataset",
     ["Dataset", "Imágenes", "Conservadas", "Excluidas por duplicado", "Excluidas por conflicto", "Excluidas por redundancia"],
     [["Rodilla — Zenodo", "5 400", "1 410", "2 441", "1 549", "—"],
      ["Rodilla — Mendeley", "239", "152", "8", "79", "—"],
      ["Rodilla — Kaggle (OAI)", "9 786", "8 260", "—", "—", "1 526"],
      ["Cadera — FracAtlas", "337", "332", "5", "—", "—"],
      ["Cadera — Mendeley", "140", "140", "—", "—", "—"],
      ["Cadera — PelviXNet", "150", "150", "—", "—", "—"],
      ["Mandíbula — Mendeley segmentadas", "116", "115", "1", "—", "—"],
      ["Mandíbula — Mendeley panorámicas", "275", "149", "126", "—", "—"],
      ["Mandíbula — DENTEX", "3 653", "2 716", "937", "—", "—"],
      ["**Total**", "**20 096**", "**13 424**", "**3 518**", "**1 628**", "**1 526**"]],
     "elaboración propia (notebook protocoloDeduplicacion).", [1.9, 0.8, 0.9, 1.0, 1.0, 1.0], 8.5),
    ("fig", "capdedup", K("cap02_dedup"), "Celda de conflictos de etiqueta del notebook protocoloDeduplicacion con su salida.",
     "captura del notebook ejecutado en Google Colab."),
    ("interp", "La salida registra los 112 grupos con etiquetas distintas (62 entre Mendeley y Zenodo y 50 solo dentro de "
               "Zenodo), sus combinaciones de clases y los archivos excluidos. Es la evidencia directa de la decisión "
               "tomada en esta actividad."),
    ("p", "**Resultado y aporte.** Quedaron 13 424 radiografías de 20 096 archivos ({tab:dedup}). En rodilla, el corpus "
          "con etiqueta de osteoporosis se redujo a 1 562 radiografías (652 normales, 312 con osteopenia y 598 con "
          "osteoporosis). El protocolo garantiza que la evaluación posterior no se infle por imágenes repetidas, en línea "
          "con las advertencias sobre datasets públicos de imágenes médicas {c:oakden2020,willemink2020}."),
    ("h3", "2) Selección y evaluación de métodos de armonización"),
    ("p", "**Propósito.** Elegir para cada región la cadena de preprocesado que más reduzca la huella de origen sin perder "
          "la señal diagnóstica ni los controles positivos {c:mali2021}."),
    ("p", "**Procedimiento.** Con el notebook evaluacionArmonizacion, ejecutado en Colab con GPU ({fig:caparmonizacion}), "
          "combinamos cinco métodos de geometría (G0 redimensionar; G1 rellenar a cuadrado; G2 recortar al contenido; G3 "
          "recortar a la región de interés; G4 región de interés adaptativa en rodilla) con cinco de intensidad (I0 "
          "reescala lineal; I1 z-score por fuente; I2 ecualización de histograma; I3 CLAHE {c:pizer1987}; I4 "
          "Nyul-Udupa {c:nyul2000}). La regla, fijada antes de correr, fue elegir la combinación con menor huella de "
          "origen entre las que no bajan ninguna señal ni control en más de 0,02."),
    ("fig", "geomrodilla", B2(12), "Rodilla: lo que entra al modelo con cada geometría (intensidad I0).",
     "elaboración propia (notebook evaluacionArmonizacion)."),
    ("interp", "G0, G1 y G2 casi no cambian las imágenes; G3 y G4 recortan la articulación, de modo que las placas "
               "completas de Mendeley se parecen a los recortes de Kaggle. En Zenodo el recorte amplía imágenes que ya "
               "eran pequeñas y deja fuera parte de la rodilla, lo que explica que G3 baje la señal."),
    ("fig", "caparmonizacion", K("cap03_armonizacion"), "Celdas del notebook evaluacionArmonizacion para rodilla: dispositivo (GPU T4 de Colab) y tabla de la etapa 2 con la huella, el atajo y la admisibilidad de cada combinación.",
     "captura del notebook ejecutado en Google Colab."),
    ("interp", "La tabla muestra cómo se aplicó la regla: las combinaciones que bajan la señal de Zenodo o el grado KL más "
               "de lo permitido quedan marcadas como no admisibles, y entre las admisibles ninguna reduce la huella "
               "frente a G0 + I0, que resulta elegida para rodilla."),
    ("fig", "huellamand", B2(18), "Mandíbula: exactitud de la sonda de origen (IC95) por combinación; en negrita, la elegida.",
     "elaboración propia (notebook evaluacionArmonizacion)."),
    ("interp", "Solo las combinaciones con G3 (recorte de la zona dental) bajan la huella, a 0,93–0,96. Entre ellas "
               "elegimos G3 + I1, la más simple de las que cumplen la regla. Es la única región donde la armonización "
               "reduce la huella, aunque sigue lejos del azar."),
    ("tab", "armonizacion", "Cadena de armonización elegida por región",
     ["Región", "Armonización elegida", "Huella de origen (base → elegida)", "Atajo sin imagen (base → elegida)"],
     [["Rodilla", "G0 + I0 (sin armonizar)", "0,992", "0,779"],
      ["Cadera", "G0 + I0 (sin armonizar)", "0,989", "0,965"],
      ["Mandíbula", "G3 + I1 (región de interés y z-score por fuente)", "0,991 → 0,946", "0,939 → 0,690"]],
     "elaboración propia (notebook evaluacionArmonizacion).", [1.0, 2.5, 1.5, 1.5]),
    ("p", "**Resultados y aporte.** La ecualización y Nyul igualaron casi por completo las intensidades de las fuentes, "
          "pero la huella no bajó: está en el encuadre anatómico, no en la intensidad. En mandíbula el recorte dental la "
          "redujo; en rodilla, la región de interés la redujo pero a costa de la señal válida, y en cadera reducirla "
          "exigiría un detector de la articulación, por lo que quedó como limitación declarada ({tab:armonizacion}). "
          "Esta actividad cumple el componente de armonización del OE2 con una decisión medida y no supuesta."),
    ("h3", "3) Corpus armonizado sin fuga y balanceado (corpus v1)"),
    ("p", "**Procedimiento.** Con el notebook corpusArmonizado aplicamos a cada imagen conservada la cadena de su región y "
          "la guardamos como PNG de 8 bits con lado mayor de 1 024 píxeles. Repartimos 70 / 15 / 15 por grupo de "
          "partición (nunca imágenes sueltas), estratificando por etiqueta y fuente; Kaggle conservó sus particiones "
          "por paciente y Mendeley de rodilla completo quedó como prueba externa. El desbalance se manejó con pesos de "
          "muestreo por clase y fuente solo en entrenamiento, sin eliminar imágenes, y el z-score de mandíbula se "
          "calculó solo con entrenamiento para evitar fuga."),
    ("fig", "corpusv1", B2(19), "Corpus v1: imágenes por partición y etiqueta en cada tarea.", "elaboración propia (notebook corpusArmonizado)."),
    ("interp", "Las proporciones de cada clase se mantienen entre entrenamiento, validación y prueba gracias a la "
               "estratificación. Se ven los desbalances que luego se compensan con pesos: pocas fracturas en FracAtlas, "
               "casi todas las panorámicas de DENTEX con caries y pocos grados 4 en KL."),
    ("p", "**Resultado.** El corpus v1 quedó con 13 424 imágenes (entrenamiento 9 635, validación 1 582, prueba 2 055 y "
          "prueba externa 152), con seis verificaciones superadas, entre ellas que ningún grupo de partición quedara en "
          "dos particiones."),
    ("h3", "4) Aumento de datos controlado"),
    ("p", "**Procedimiento.** Con el notebook aumentoDatos comparamos tres condiciones por región (sin aumento, suave y "
          "moderada) {c:shorten2019}. Las políticas son iguales para todas las clases, se aplican al vuelo solo en "
          "entrenamiento y no guardan copias, para no repetir el problema de Zenodo. La regla fue avanzar de la suave a "
          "la moderada y quedarse con la última que no bajara ninguna señal ni control en más de 0,02."),
    ("fig", "aumento", B2(24), "Exactitud de las sondas (IC95) sin aumento y con cada política.", "elaboración propia (notebook aumentoDatos)."),
    ("interp", "Si el aumento borrara la señal o un control, la sonda entrenada con imágenes originales dejaría de acertar "
               "en las aumentadas. En rodilla la política suave bajó el grado KL con DenseNet121-XRay, por lo que la "
               "rodilla quedó sin aumento; en cadera la suave cumplió, y en mandíbula la moderada cumplió y además bajó "
               "algo la huella."),
    ("p", "**Resultado.** Rodilla sin aumento, cadera con aumento suave y mandíbula con aumento moderado. La política y la "
          "función que la aplica quedaron guardadas junto al corpus para que el entrenamiento use exactamente lo "
          "evaluado."),
    ("h3", "5) Documentación y versionado del corpus"),
    ("p", "**Procedimiento y resultado.** Con el notebook documentacionCorpus calculamos las sumas SHA-256 de los 16 "
          "archivos de datos y de cada imagen, generamos la ficha de versión y la ficha del corpus siguiendo el esquema "
          "Datasheets for Datasets {c:gebru2021} y probamos una función de carga que verifica las sumas y la ausencia "
          "de fuga ({fig:capverificacion}). Consultamos las licencias en las API de cada repositorio: ocho datasets "
          "tienen CC BY 4.0 y uno CC BY-NC 3.0, por lo que el corpus se usa solo con fines de investigación no "
          "comercial. La regla de versionado establece que una versión publicada no se modifica: cualquier cambio crea "
          "una versión nueva."),
    ("fig", "capverificacion", K("cap04_verificacion"), "Celda de prueba del notebook documentacionCorpus: verificación de sumas, carga de una tarea y detección de una alteración deliberada.",
     "captura del notebook ejecutado en Google Colab."),
    ("interp", "La verificación completa da OK y, cuando alteramos un byte de una copia de un archivo, la función lo "
               "detecta. Es la evidencia de que el corpus es verificable: cualquier persona con acceso puede comprobar que "
               "usa exactamente la versión documentada."),
    ("h3", "6) Dataset complementario de mandíbula y corpus v2"),
    ("p", "**Propósito.** Incorporar en mandíbula casos normales y un hallazgo óseo de la misma fuente, para que la región "
          "entrara al modelo con una tarea de hallazgo frente a normal sin que el modelo pudiera distinguir las clases "
          "por la procedencia."),
    ("p", "**Procedimiento.** Antes buscamos datasets complementarios con los criterios de la Fase 1 y descartamos doce "
          "(por ejemplo, BoneLoss-PAN769 exige acceso acreditado y MOPG-7 fue retirado por su autor). Incorporamos el "
          "dataset de panorámicas de Cluj-Napoca {c:ds_cluj}, con anotaciones de 14 hallazgos revisadas por tres "
          "investigadores. Definimos lesión como periodontitis apical o reabsorción ósea, y normal como sin hallazgos "
          "patológicos, dispositivos ni implantes. Le aplicamos las actividades 2 a 6 con el notebook "
          "complementoMandibulaCluj y construimos el corpus v2 con el notebook corpusV2 ({fig:capcorpusv2})."),
    ("fig", "cluj", B2(34), "Cluj-Napoca: panorámicas normales y con lesión, originales y armonizadas (región de interés dental y z-score).",
     "elaboración propia (notebook complementoMandibulaCluj) con imágenes de {c:ds_cluj}."),
    ("interp", "A simple vista normal y lesión no se distinguen: las lesiones periapicales y la pérdida de hueso son "
               "pequeñas dentro de la panorámica. La figura también verifica que la cadena de mandíbula se aplicó bien "
               "al dataset nuevo y anticipa que la mandíbula es la región más difícil."),
    ("fig", "capcorpusv2", K("cap08_corpusv2"), "Celda final del notebook corpusV2: verificación de la versión v2 (14 377 imágenes, sumas correctas y sin fuga).",
     "captura del notebook ejecutado en la PC principal."),
    ("interp", "La verificación confirma que el corpus v2 quedó completo y sin fuga entre particiones antes de entrenar. "
               "El corpus v1 no se modificó."),
    ("tab", "corpusv2", "Corpus v2: imágenes con clase unificada por región, clase y partición",
     ["Región", "Clase", "Entrenamiento", "Validación", "Prueba", "Prueba externa"],
     [["Rodilla", "Normal", "436", "94", "94", "28"], ["Rodilla", "Osteopenia", "158", "34", "34", "86"],
      ["Rodilla", "Osteoporosis", "392", "84", "84", "38"], ["Cadera", "Fractura", "108", "28", "24", "0"],
      ["Cadera", "Normal", "216", "48", "58", "0"], ["Mandíbula", "Lesión", "545", "117", "117", "107"],
      ["Mandíbula", "Normal", "43", "9", "10", "5"]],
     "elaboración propia (notebook corpusV2).", [1.1, 1.1, 1.1, 1.0, 0.9, 1.1]),
    ("p", "**Resultado y aporte de la Fase 2.** El corpus v2 suma 14 377 imágenes, de las cuales 2 997 tienen clase "
          "unificada (normal, osteopenia, osteoporosis, fractura o lesión) ({tab:corpusv2}). La mandíbula tiene solo 67 "
          "casos normales, una limitación que se declaró y que solo se resuelve con más datos. La Fase 2 dejó un corpus "
          "deduplicado, armonizado por región, particionado sin fuga, con pesos y política de aumento, documentado y "
          "verificable, que es la base de los modelos."),

    # ---------------- Fase 3
    ("h2", "C. Fase 3: modelado"),
    ("h3", "1) Selección de modelos de aprendizaje profundo"),
    ("p", "**Propósito y criterio.** Elegir los modelos a ajustar con el mismo cuidado que los datasets. No creamos "
          "arquitecturas: solo reutilizamos modelos publicados, con artículo y pesos oficiales, y en el ajuste fino solo "
          "reemplazamos la capa de clasificación {c:kim2022}."),
    ("p", "**Procedimiento.** Seguimos cuatro pasos ({fig:embudomodelos}): un catálogo de 37 candidatos por familia; un "
          "filtro documental (pesos públicos, licencia, artículo y costo en una T4), que superaron 28; un cribado "
          "empírico con el notebook cribadoModelos ({fig:capcribado}), en el que cada modelo congelado convierte las "
          "imágenes en vectores y una sonda lineal predice cada tarea con validación cruzada agrupada, y una selección "
          "con una regla explícita. Entre los descartados están las redes recurrentes, porque cada caso es una imagen "
          "estática, y los modelos sin pesos públicos."),
    ("fig", "embudomodelos", N("n09_embudo_modelos"), "Embudo de selección de modelos: catálogo, filtro documental y selección final.",
     "elaboración propia (notebook cribadoModelos).", 5.6),
    ("interp", "El embudo resume la trazabilidad de la selección: cada uno de los 31 modelos que no llegaron a la "
               "selección final tiene registrada su razón de descarte (anexos y bitácora), lo que permite justificar por "
               "qué se usan seis arquitecturas y no otras."),
    ("fig", "capcribado", K("cap05_cribado"), "Celda del catálogo del notebook cribadoModelos: 28 modelos que pasan el filtro documental, con su familia, dominio de preentrenamiento y resolución.",
     "captura del notebook ejecutado en Google Colab."),
    ("interp", "La salida lista los modelos que entraron al cribado y los nueve descartados en el filtro documental. El "
               "catálogo queda definido en el código y no a mano, de modo que el cribado se puede repetir."),
    ("fig", "cribado", B2(25), "Ganancia sobre el azar de la sonda lineal por modelo y tarea (0 = azar, 1 = perfecto); * preentrenamiento médico.",
     "elaboración propia (notebook cribadoModelos)."),
    ("interp", "En osteoporosis casi todos los modelos quedan entre 0,58 y 0,75 de ganancia, con diferencias pequeñas; en "
               "el grado KL destaca ResNet34-OAI, el único preentrenado con radiografías de rodilla. Ningún modelo domina "
               "todas las tareas, por eso la selección combinó familias de arquitecturas distintas. El preentrenamiento "
               "médico no superó con claridad al general {c:kornblith2019,mei2022}."),
    ("tab", "modelos", "Modelos seleccionados y criterio de selección",
     ["Modelo", "Criterio", "Razón"],
     [["ResNet50 {c:he2016}", "Mejor ResNet", "Primero en osteoporosis en el cribado (0,835)"],
      ["DenseNet121 {c:huang2017}", "Mejor DenseNet", "Osteoporosis 0,810, mejor DenseNet en mandíbula y la más liviana"],
      ["VGG19-BN {c:simonyan2015}", "Mejor VGG", "Mejor VGG en osteoporosis y en cadera; referencia clásica"],
      ["EfficientNet-B3 {c:tan2019}", "Mayor señal media entre regiones", "Ganancia media 0,484; la mejor en cadera (0,888)"],
      ["ResNet34-OAI {c:tiulpin2018,w_oai}", "Preentrenamiento médico", "Único preentrenado con radiografías de rodilla; muy superior en el grado KL"],
      ["Swin-T {c:liu2021swin}", "Mejor transformer", "Segundo en osteoporosis (0,827); acepta 512 píxeles"]],
     "elaboración propia (notebook cribadoModelos).", [1.7, 1.6, 3.2]),
    ("h3", "2) Organización de los modelos"),
    ("p", "**Procedimiento y resultado.** Con el notebook estrategiaModelos comparamos, en la GPU local, cuatro formas de "
          "organizar los modelos: uno por tarea (E1), uno por región (E2), uno general multirregión (E3) y uno general "
          "con ajuste por región (E4), con ResNet50 y EfficientNet-B3. La regla favoreció a E1, que mejoró la "
          "osteoporosis en +0,078 (IC95 0,038 a 0,117) frente a E2; el modelo general con varias cabezas (E3) "
          "perjudicó a las tareas con pocas imágenes ({fig:estrategias})."),
    ("fig", "estrategias", B2(27), "Exactitud balanceada en validación (IC95) por tarea y estrategia, con ResNet50 y EfficientNet-B3.",
     "elaboración propia (notebook estrategiaModelos)."),
    ("interp", "En osteoporosis E1 queda por encima de las demás en los dos modelos, y E3 cae en PelviXNet con ResNet50 "
               "hasta el azar. Los intervalos de cadera son muy anchos por el tamaño de la validación. Sostuvo la "
               "elección de un modelo por tarea en la primera iteración del entrenamiento."),
    ("h3", "3) Protocolo de entrenamiento"),
    ("p", "**Procedimiento.** Reunimos el código de entrenamiento en un módulo común (entrenamiento.py) para que el "
          "protocolo aprobado fuera exactamente el aplicado, y con el notebook protocoloEntrenamiento corrimos dos "
          "experimentos sobre la validación: aumento en rodilla y tasa de aprendizaje y épocas por modelo {c:smith2018}. "
          "La optimización usa AdamW {c:loshchilov2019} con calentamiento y coseno, precisión mixta y lotes de 8 "
          "imágenes, sobre PyTorch {c:paszke2019} y timm {c:timm}."),
    ("fig", "protocolo", B2(30), "Exactitud de osteoporosis en validación por época con cada tasa de aprendizaje (línea gruesa: media móvil de tres épocas; línea discontinua: épocas elegidas).",
     "elaboración propia (notebook protocoloEntrenamiento)."),
    ("interp", "Elegimos la tasa por la media de las últimas cinco épocas, que premia la estabilidad y no un pico: 1e-4 en "
               "cinco modelos y 3e-5 en Swin-T. Las curvas se estabilizan entre las épocas 10 y 20, de donde salen las "
               "15 o 20 épocas de cada modelo. El protocolo completo está en el {anx:protocolo}."),
    ("h3", "4) Primera iteración: un modelo por tarea"),
    ("p", "**Procedimiento y resultado.** Entrenamos los seis modelos con el protocolo en las tareas binarias por región, "
          "con tres semillas (42, 43 y 44), en la segunda PC: 78 corridas sin errores en unas 5 horas. En validación, "
          "la rodilla quedó entre 0,829 y 0,863 de exactitud balanceada, FracAtlas entre 0,774 y 0,867 y PelviXNet entre "
          "0,656 y 0,781 ({fig:primera}). Estos modelos quedaron como referencia."),
    ("fig", "primera", B2(31), "Primera iteración: exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media).",
     "elaboración propia (notebook resultadosEntrenamiento)."),
    ("interp", "En rodilla los seis modelos quedan dentro de unos 0,03 y la dispersión entre semillas es del mismo tamaño "
               "que las diferencias entre modelos. Con un modelo por tarea, cada arquitectura queda repartida en cinco "
               "modelos que no se pueden comparar con una sola medida, lo que motivó la segunda iteración."),
    ("h3", "5) Segunda iteración: modelo unificado con validación cruzada"),
    ("p", "**Propósito.** Entrenar cada arquitectura como una sola red que aprende las tres regiones juntas, con cinco "
          "clases (normal, osteopenia, osteoporosis, fractura y lesión), para evaluarla con una sola matriz de "
          "confusión y comparar las seis arquitecturas en las mismas condiciones."),
    ("p", "**Procedimiento.** Ejecutamos el notebook modeloUnificado en la segunda PC ({fig:captorre}) en dos partes: "
          "(1) validación cruzada de cinco pliegues sobre entrenamiento y validación, repartidos por grupo de partición y "
          "estratificados por clase y fuente, con una semilla por pliegue (2026 a 2030); (2) un modelo final por "
          "arquitectura y semilla (42, 43 y 44). Registramos las curvas de pérdida de entrenamiento y validación y los "
          "tiempos de entrenamiento y predicción. Las 48 corridas terminaron sin errores en unas 6 horas y 40 minutos."),
    ("fig", "captorre", K("cap06_torre"), "Celdas del notebook modeloUnificado ejecutado en la segunda PC: inicio en la GPU AMD Radeon RX 9070 XT y registro por época de la validación cruzada.",
     "captura del notebook ejecutado en la segunda PC."),
    ("interp", "El registro muestra, época por época, la pérdida de entrenamiento, la pérdida de validación y la exactitud "
               "balanceada de validación de cada pliegue. Permite comprobar que la pérdida de entrenamiento baja casi a "
               "cero mientras la de validación se estabiliza, que es lo que resumen las curvas de la {fig:perdidas}."),
    ("tab", "cv", "Validación cruzada del modelo unificado (media de los cinco pliegues; umbral 0,5)",
     ["Modelo", "Exactitud", "Exactitud balanceada", "F1 macro", "MCC", "AUC", "Rodilla", "Cadera", "Mandíbula"],
     [["ResNet50", "0,858", "0,861 ± 0,013", "0,851", "0,809", "0,972", "0,840", "0,861", "0,571"],
      ["DenseNet121", "0,859", "0,853 ± 0,027", "0,843", "0,811", "0,972", "0,846", "0,822", "0,592"],
      ["VGG19-BN", "0,859", "0,866 ± 0,015", "0,848", "0,811", "0,971", "0,842", "0,852", "0,540"],
      ["EfficientNet-B3", "0,869", "0,866 ± 0,014", "0,858", "0,823", "0,974", "0,859", "0,844", "0,593"],
      ["Swin-T", "0,860", "0,881 ± 0,011", "0,850", "0,817", "0,972", "0,839", "0,858", "0,629"],
      ["ResNet34-OAI", "0,853", "0,843 ± 0,008", "0,836", "0,801", "0,970", "0,844", "0,828", "0,567"]],
     "elaboración propia (notebook resultadosUnificado). Las columnas de región son la exactitud balanceada de hallazgo frente a normal.",
     [1.2, 0.65, 1.0, 0.65, 0.6, 0.6, 0.65, 0.65, 0.75], 8.5),
    ("fig", "cajas", B2(36), "Validación cruzada del modelo unificado: exactitud balanceada, F1 macro y MCC de cinco clases y exactitud balanceada por región (puntos: pliegues; rombo: media).",
     "elaboración propia (notebook resultadosUnificado)."),
    ("interp", "En cinco clases las cajas son estrechas y se superponen: las seis arquitecturas quedan dentro de unos 0,04, "
               "del orden de la variación entre pliegues, por lo que ninguna se separa con claridad. En mandíbula, con "
               "unos 10 normales por pliegue, la exactitud balanceada varía hasta 0,20 entre pliegues de un mismo modelo."),
    ("fig", "matriz5", B2(37), "Matriz de confusión de cinco clases por modelo, con las predicciones fuera de pliegue de la validación cruzada (casos y porcentaje de cada clase real).",
     "elaboración propia (notebook resultadosUnificado)."),
    ("interp", "Los modelos casi no confunden regiones (a lo sumo 0,1 % de las predicciones). Los errores están dentro de "
               "cada región: normales de rodilla clasificados como osteoporosis, fracturas no detectadas y lesiones "
               "clasificadas como normal. La osteopenia se reconoce en 89 % a 95 % de los casos, coherente con el atajo "
               "del tipo de placa encontrado en la Fase 1."),
    ("fig", "perdidas", B2(39), "Pérdida de entrenamiento y de validación por época del modelo unificado, una gráfica por modelo (media de los pliegues; área sombreada: brecha).",
     "elaboración propia (notebook resultadosUnificado)."),
    ("interp", "La pérdida de entrenamiento baja casi a cero y la de validación se estabiliza entre 0,5 y 0,6 desde las "
               "primeras épocas: hay sobreajuste, pero la validación no empeora de forma marcada. Swin-T, con la tasa más "
               "baja, es el que menos memoriza y tiene la menor brecha (0,41)."),
    ("fig", "roc", B2(40), "Curvas ROC por región del modelo unificado (validación cruzada, fuera de pliegue). El círculo marca el umbral 0,5 y la estrella el umbral adoptado.",
     "elaboración propia (notebook umbralUnificado)."),
    ("interp", "La separación entre hallazgo y normal es alta en rodilla (AUC 0,90 a 0,92) y cadera (0,92 a 0,94) y menor "
               "en mandíbula (0,75 a 0,80); en cada región las curvas de los seis modelos casi se superponen. En "
               "mandíbula el umbral 0,5 cae en el extremo de alta sensibilidad y baja especificidad, lo que llevó a "
               "revisar el umbral."),
    ("p", "**Costo.** Predecir una radiografía toma entre 0,68 ms (ResNet34-OAI) y 4,44 ms (EfficientNet-B3) en la RX 9070 "
          "XT, y entrenar un pliegue entre 3,1 y 13,1 minutos, lo que cumple el requerimiento RNF-04."),
    ("h3", "6) Umbral de decisión por región"),
    ("p", "**Procedimiento.** Con el notebook umbralUnificado revisamos el umbral con la validación cruzada, sin mirar la "
          "prueba. Elegimos el umbral con el índice de Youden {c:youden1950}; para medir la ganancia sin sesgo, lo "
          "elegimos con cuatro pliegues y lo medimos en el quinto, rotando, con IC95 por bootstrap {c:efron1993}. La "
          "regla fue adoptar el umbral nuevo si la ganancia media en exactitud balanceada era de al menos 0,02 "
          "({fig:capumbral})."),
    ("fig", "capumbral", K("cap07_umbral"), "Celda del notebook umbralUnificado: umbral de Youden y ganancia medida en el pliegue que queda afuera, por modelo y región.",
     "captura del notebook ejecutado en la PC principal."),
    ("interp", "La tabla muestra la decisión para cada combinación de modelo y región: solo en mandíbula la ganancia supera "
               "0,02 (de 0,05 a 0,17) y la columna «adopta» queda en verdadero; en rodilla y cadera el umbral se "
               "mantiene en 0,5."),
    ("fig", "umbral", B2(42), "Matrices de confusión por región del modelo unificado con el umbral adoptado (0,5 en rodilla y cadera; Youden en mandíbula).",
     "elaboración propia (notebook umbralUnificado)."),
    ("interp", "En mandíbula, con el umbral adoptado la especificidad pasa de 0,10–0,29 a 0,73–0,83 y la sensibilidad baja "
               "de 0,96–0,99 a 0,65–0,75: el modelo deja de clasificar casi todo como lesión. El umbral queda muy cerca "
               "de 1 porque el modelo da muy poca probabilidad a la clase con menos casos; no reemplaza tener más casos "
               "normales."),
    ("p", "**Aporte de la Fase 3.** El modelado entrega al OE3 los pesos de 18 modelos finales (seis arquitecturas con tres "
          "semillas), sus probabilidades de validación, prueba y prueba externa todavía sin evaluar, y los umbrales por "
          "región; y al OE4, los mismos pesos para la explicabilidad."),

    # ---------------- Arquitectura
    ("h2", "D. Arquitectura general y descomposición por niveles"),
    ("p", "Representamos el sistema como un flujo de datos y modelos, descompuesto en niveles. El nivel 0 ({fig:nivel0}) "
          "muestra el sistema como una caja con sus entradas (repositorios públicos y radiografías nuevas) y salidas "
          "(clase y probabilidad hacia la comparación con especialistas, y pesos hacia la explicabilidad)."),
    ("fig", "nivel0", N("n03_nivel0"), "Arquitectura del sistema, nivel 0 (contexto).", "elaboración propia."),
    ("interp", "El diagrama delimita el alcance: el sistema recibe imágenes públicas para construirse y una radiografía con "
               "su región para predecir. Sus salidas alimentan los objetivos 3 y 4, no un uso clínico directo."),
    ("p", "El nivel 1 ({fig:nivel1}) descompone el sistema en los procesos de CRISP-DM y los almacenes de datos que cada "
          "uno produce; el nivel 2 ({fig:nivel2}) detalla las actividades de preparación y modelado, y el nivel 3 "
          "({fig:nivel3}) describe cómo el modelo unificado clasifica una radiografía."),
    ("fig", "nivel1", N("n04_nivel1"), "Arquitectura del sistema, nivel 1: procesos y almacenes de datos.", "elaboración propia."),
    ("interp", "Cada proceso deja un almacén que el siguiente usa: índices auditados, manifiesto de deduplicación, corpus "
               "versionados, pesos con sus predicciones y umbrales. Los procesos 4.0 y 5.0 y sus almacenes están "
               "previstos para los objetivos 3 y 4."),
    ("fig", "nivel2", N("n05_nivel2"), "Arquitectura del sistema, nivel 2: actividades de la preparación de los datos y del modelado.", "elaboración propia."),
    ("interp", "El nivel 2 corresponde una a una con las actividades descritas en las subsecciones IV-B y IV-C, de modo que "
               "cada caja tiene su notebook y su registro en la bitácora."),
    ("fig", "nivel3", N("n06_nivel3"), "Arquitectura del sistema, nivel 3: inferencia del modelo unificado sobre una radiografía.", "elaboración propia."),
    ("interp", "La región de la radiografía se conoce siempre y se usa dos veces: para aplicar la armonización de esa región "
               "y para decidir entre hallazgo y normal con el umbral de esa región. Tomar la región de la radiografía, y "
               "no deducirla de las probabilidades, evita errores en los casos normales, porque la clase normal es común "
               "a las tres regiones."),

    ("h2", "E. Modelo de datos y diccionario de datos"),
    ("p", "El proyecto no usa una base de datos relacional. El modelo de datos es un archivo tabular por versión del "
          "corpus, con una fila por imagen, acompañado de los archivos de imágenes por región, las sumas de verificación y "
          "las fichas. La {fig:embudodatos} muestra cómo se redujo el volumen de datos a lo largo de la preparación, y la "
          "{tab:diccionario} resume las columnas del archivo del corpus v2 (diccionario completo en el {anx:diccionario})."),
    ("fig", "embudodatos", N("n08_embudo_datos"), "Volumen de imágenes a lo largo de la preparación de los datos.",
     "elaboración propia (notebooks protocoloDeduplicacion, corpusArmonizado y corpusV2).", 5.8),
    ("interp", "De 20 096 archivos quedaron 13 424 radiografías distintas en el corpus v1 y 14 377 en el v2, pero solo 2 997 "
               "tienen clase unificada: el modelo se entrena con un subconjunto pequeño, lo que explica la importancia de "
               "evitar la fuga y de reportar intervalos de confianza."),
    ("tab", "diccionario", "Diccionario de datos del archivo del corpus v2 (resumen)",
     ["Columna", "Tipo", "Descripción"],
     [["dataset", "texto", "Identificador del dataset de origen (10 valores)"],
      ["region", "texto", "rodilla, cadera o mandíbula"],
      ["ruta_armonizada", "texto", "Archivo de la imagen armonizada dentro del zip de su región"],
      ["tarea", "texto", "Tarea del corpus v1 o v2 (7 valores, incluida sin etiqueta)"],
      ["etiqueta", "texto", "Etiqueta original de la tarea; vacía en imágenes sin etiqueta"],
      ["grupo_particion", "texto", "Unidad que debe quedar junta al particionar (copias, casi-duplicados o paciente)"],
      ["particion", "texto", "entrenamiento, validación, prueba o prueba externa"],
      ["peso_muestreo", "real", "Peso por clase y fuente; solo en entrenamiento"],
      ["clase_unificada", "texto", "normal, osteopenia, osteoporosis, fractura o lesión; vacía fuera del modelo unificado"]],
     "elaboración propia (notebook corpusV2).", [1.4, 0.7, 4.4]),

    ("h2", "F. Despliegue e integración de componentes"),
    ("p", "La {fig:despliegue} muestra dónde se ejecutó cada parte. Google Drive integró los componentes: cada entorno lee "
          "el corpus versionado y el módulo de entrenamiento y escribe sus resultados en la misma estructura. Para usar la "
          "segunda PC preparamos un instructivo de instalación y ejecución y un notebook de verificación (verificacionGPU) "
          "que comprueba que el código y el protocolo funcionan igual que en la PC principal antes de entrenar. Con ROCm "
          "desactivamos la búsqueda automática de algoritmos de convolución, que bloqueaba la GPU; el resto del "
          "protocolo no cambió."),
    ("fig", "despliegue", N("n07_despliegue"), "Diagrama de despliegue: entornos de ejecución, almacenamiento común y repositorio.", "elaboración propia."),
    ("interp", "Separar el almacenamiento (Drive) de la ejecución permitió repartir el trabajo según la GPU disponible: Colab "
               "para las fases 1 y 2, la PC principal para pruebas y análisis, y la segunda PC para los entrenamientos "
               "largos. Cada resultado registra la GPU usada, y todos los modelos que se comparan entre sí se entrenaron en "
               "la misma GPU."),
    ("captura", "capcolab", "Insertar una captura de Google Colab con un notebook del proyecto abierto y el entorno de ejecución con GPU T4 visible (menú Entorno de ejecución > Cambiar tipo de entorno).",
     "Entorno de ejecución de Google Colab con GPU T4 usado en las fases 1 y 2.", "captura del entorno de Google Colab."),
    ("interp", "Evidencia el entorno de ejecución de los notebooks de las fases 1 y 2 y del cribado de modelos."),
    ("captura", "capdrive", "Insertar una captura de la carpeta del proyecto en Google Drive con las versiones del corpus (v1 y v2) y las carpetas de resultados de los modelos.",
     "Estructura del almacenamiento común en Google Drive: corpus versionados y resultados.", "captura de Google Drive."),
    ("interp", "Evidencia la integración de componentes: las versiones del corpus conviven sin modificarse y cada actividad "
               "guarda sus resultados en su propia carpeta."),

    ("h2", "G. Inventario del stack tecnológico"),
    ("p", "La {tab:stack} reúne las herramientas usadas, con sus versiones en el entorno local de referencia."),
    ("tab", "stack", "Inventario del stack tecnológico",
     ["Categoría", "Herramienta", "Versión", "Uso en el proyecto"],
     [["Lenguaje", "Python", "3.12", "Todo el procesamiento y el modelado"],
      ["Aprendizaje profundo", "PyTorch {c:paszke2019}; torchvision", "2.11.0; 0.26.0", "Entrenamiento y modelos de referencia"],
      ["Modelos preentrenados", "timm {c:timm}", "1.0.30", "Swin-T, EfficientNet-B3 y modelos del cribado"],
      ["Modelos preentrenados", "TorchXRayVision {c:cohen2022}", "1.5.5", "DenseNet121-XRay y ResNet50-XRay"],
      ["Modelos preentrenados", "open_clip_torch; transformers", "3.3.0; 5.19.0", "BiomedCLIP, DINOv2 y RAD-DINO en el cribado"],
      ["Aprendizaje automático", "scikit-learn {c:pedregosa2011}", "1.9.1", "Sondas lineales, validación cruzada y métricas"],
      ["Procesamiento de imagen", "scikit-image; Pillow", "0.26.0; 12.3.0", "Armonización e intensidad"],
      ["Datos y cálculo", "NumPy {c:harris2020}; pandas; SciPy", "2.5.2; 3.0.6; 1.18.1", "Índices, manifiestos y estadística"],
      ["Visualización", "Matplotlib", "3.11.2", "Figuras de la bitácora y del informe"],
      ["Entorno de notebooks", "Jupyter (ipykernel, nbconvert); Google Colab {c:bisong2019}", "7.4.0; 7.17.1", "Ejecución de las actividades"],
      ["Aceleración", "CUDA (NVIDIA); ROCm (AMD)", "—", "Entrenamiento en las GPU locales"],
      ["Almacenamiento", "Google Drive", "—", "Corpus, código común, resultados y pesos"],
      ["Control de versiones", "git y GitHub (privado)", "—", "Código, notebooks y documentación"],
      ["Documentación", "Microsoft Word; Markdown", "—", "Bitácoras, propuesta y fichas del corpus"]],
     "elaboración propia a partir de los requisitos del entorno del proyecto.", [1.4, 2.0, 1.2, 1.9], 8.5),

    ("h2", "H. Estado de los productos del objetivo específico 2"),
    ("p", "La {tab:estado} distingue qué productos están diseñados, cuáles desarrollados y cuáles validados. En este "
          "proyecto, validado significa verificado con una prueba objetiva (sumas de verificación, ausencia de fuga, "
          "validación cruzada), no evaluado en el conjunto de prueba, que corresponde al OE3."),
    ("tab", "estado", "Estado de los productos del OE2",
     ["Producto", "Diseñado", "Desarrollado", "Validado", "Evidencia"],
     [["Índices auditados de 9 datasets", "Sí", "Sí", "Sí", "Revisión visual de duplicados y controles"],
      ["Protocolo de deduplicación y manifiesto", "Sí", "Sí", "Sí", "Modelo nulo y revisión visual del umbral"],
      ["Cadena de armonización por región", "Sí", "Sí", "Sí", "Sondas de huella, señal y controles"],
      ["Corpus v1 y v2 con fichas y sumas", "Sí", "Sí", "Sí", "Verificación de sumas y de fuga"],
      ["Política de aumento", "Sí", "Sí", "Sí", "Sondas con imágenes aumentadas"],
      ["Selección de seis arquitecturas", "Sí", "Sí", "Sí", "Cribado con validación cruzada agrupada"],
      ["Protocolo de entrenamiento", "Sí", "Sí", "Sí", "Experimentos A y B en validación"],
      ["Modelos por tarea (primera iteración)", "Sí", "Sí", "En validación", "78 corridas, 3 semillas"],
      ["Modelo unificado y umbrales por región", "Sí", "Sí", "En validación cruzada", "48 corridas, 5 pliegues"],
      ["Evaluación en prueba y prueba externa", "Sí (plan)", "No", "No", "Pendiente (OE3)"],
      ["Explicabilidad", "Sí (plan)", "No", "No", "Pendiente (OE4)"]],
     "elaboración propia.", [2.2, 0.8, 0.9, 1.1, 1.9], 8.5),

    # ================================================================== V. RESULTADOS
    ("h1", "V. RESULTADOS Y ANÁLISIS DE LOS AVANCES"),
    ("p", "La {tab:indicadores} reúne los indicadores de avance de la fase."),
    ("tab", "indicadores", "Indicadores de avance de los objetivos específicos 1 y 2",
     ["Objetivo", "Indicador", "Resultado"],
     [["OE1", "Fuentes analizadas", "17 fuentes (1986–2026), 3 del contexto colombiano"],
      ["OE1", "Factores caracterizados", "9 factores en 3 dimensiones"],
      ["OE1", "Requerimientos derivados", "6 funcionales y 8 no funcionales, con trazabilidad"],
      ["OE2", "Datasets auditados", "9 públicos + 1 complementario"],
      ["OE2", "Radiografías distintas conservadas", "13 424 (v1) y 14 377 (v2) de 20 096 + 1 808 archivos"],
      ["OE2", "Combinaciones de armonización evaluadas", "9 en rodilla, 7 en cadera y 12 en mandíbula"],
      ["OE2", "Modelos cribados y seleccionados", "28 cribados, 6 seleccionados"],
      ["OE2", "Corridas de entrenamiento", "78 (por tarea) + 48 (unificado), sin errores"],
      ["OE2", "Exactitud balanceada de cinco clases (validación cruzada)", "0,843 a 0,881"],
      ["OE2", "AUC-ROC por región (validación cruzada)", "rodilla 0,90–0,92; cadera 0,92–0,94; mandíbula 0,75–0,80"],
      ["OE2", "Tiempo de predicción por imagen", "0,68 a 4,44 ms"]],
     "elaboración propia.", [0.8, 2.9, 2.8]),
    ("p", "**Análisis.** El OE1 mostró que la interpretación clínica es poco consistente y que el diagnóstico es tardío, lo "
          "que justifica explorar modelos sobre radiografías convencionales. El OE2 mostró que los datos públicos limitan "
          "lo que se puede afirmar: solo la rodilla tiene etiqueta de osteoporosis, en una fuente que en la práctica es "
          "única y cuya clase se asocia al tipo de placa; la huella de origen sigue siendo de 0,95 o más en las tres "
          "regiones; y la mandíbula tiene pocos casos normales. Con esas limitaciones, los seis modelos alcanzaron un "
          "desempeño alto y parejo en validación cruzada, con AUC de 0,90 a 0,94 en rodilla y cadera. Estas cifras son "
          "de validación y por eso algo optimistas: el protocolo y el umbral se eligieron con ellas. La comparación "
          "formal entre arquitecturas y frente a especialistas corresponde al OE3, con la prueba y la prueba externa, "
          "que no se usaron en ninguna decisión."),
    ("p", "**Limitación detectada al cierre de la fase.** En una revisión visual de las 332 placas de cadera de FracAtlas "
          "identificamos alrededor de 50 radiografías claramente pediátricas (lactantes y niños, algunas de cuerpo entero "
          "o de un miembro completo) y varias dudosas de adolescentes, lo que contradice el criterio de población adulta "
          "de la Fase 1. Lo documentamos como hallazgo propio y planeamos su corrección antes de la evaluación (sección "
          "VII): revisión imagen por imagen con criterios explícitos, exclusión de los casos pediátricos y dudosos en un "
          "corpus v3 y reentrenamiento del modelo unificado con el mismo protocolo. Los resultados de cadera de este "
          "informe deben leerse con esta salvedad."),

    # ================================================================== VI. CONCLUSIONES
    ("h1", "VI. CONCLUSIONES PARCIALES"),
    ("p", "1) Las limitaciones de la interpretación clínica de radiografías óseas para el diagnóstico de osteoporosis son "
          "multifactoriales: la precisión depende del método, la oportunidad se pierde por barreras de acceso y de "
          "proceso, y la consistencia es débil a moderada, con kappa entre observadores de 0,35 a 0,69. Estas "
          "limitaciones justifican estudiar modelos sobre radiografías convencionales como apoyo, no como reemplazo, de "
          "la DXA y del especialista."),
    ("p", "2) La auditoría de los datos públicos fue decisiva: encontró copias aumentadas con etiquetas contradictorias, "
          "datasets que no son independientes entre sí y atajos de adquisición. Sin esta fase, los modelos se habrían "
          "evaluado sobre datos con fuga y sus resultados habrían sido optimistas."),
    ("p", "3) La huella de origen está en el encuadre anatómico y no en la intensidad: la armonización de intensidad no la "
          "reduce, y solo el recorte a la región de interés lo logra en mandíbula. Declaramos esta huella como "
          "limitación de rodilla y cadera."),
    ("p", "4) Las seis arquitecturas seleccionadas alcanzan un desempeño parejo en validación cruzada (exactitud balanceada "
          "de 0,843 a 0,881), sin una ganadora clara. El modelo unificado casi no confunde regiones, y el umbral por "
          "región corrige el desequilibrio de la mandíbula."),
    ("p", "5) El OE2 entrega al OE3 los modelos finales, sus predicciones de prueba sin evaluar y los umbrales, todo "
          "versionado y reproducible, con una corrección pendiente sobre la población de FracAtlas."),

    # ================================================================== VII. TRABAJO PENDIENTE
    ("h1", "VII. TRABAJO PENDIENTE Y ACTIVIDADES SIGUIENTES"),
    ("p", "Antes de evaluar la prueba debemos corregir la población de cadera; después siguen las actividades del OE3 y "
          "el OE4 ({tab:pendiente})."),
    ("tab", "pendiente", "Trabajo pendiente y actividades siguientes",
     ["Actividad", "Descripción", "Objetivo"],
     [["Corrección de FracAtlas", "Revisión imagen por imagen (adulto, pediátrico, dudoso) con criterios de fisis, cartílago "
       "trirradiado, proporciones y campo de visión; revisión también de las demás fuentes; corpus v3; reentrenamiento del "
       "modelo unificado con validación cruzada (semillas 2026–2030) y modelos finales (semillas 42–44).", "OE2 (corrección)"],
      ["Plan de análisis estadístico", "Plan preregistrado y versionado antes de calcular métricas de prueba: AUC-ROC por "
       "región, no inferioridad con margen de 0,05, DeLong, Obuchowski-Rockette y McNemar con corrección de Holm "
       "{c:delong1988,obuchowski1995,mcnemar1947,holm1979}.", "OE3"],
      ["Evaluación en prueba interna y externa", "Métricas generales y para desbalance con IC95; prueba externa de rodilla y "
       "mandíbula; subgrupos por fuente y por tipo de placa {c:saito2015,chicco2020}.", "OE3"],
      ["Calibración, robustez y líneas base", "Calibración por región, perturbaciones controladas, control negativo del "
       "atajo y línea base de textura con un clasificador clásico.", "OE3"],
      ["Lectura de especialistas", "Diseño de la muestra y del formulario, aval ético, lectura a ciegas, concordancia con "
       "kappa y comparación modelo frente a especialistas.", "OE3"],
      ["Explicabilidad", "Mapas de activación y pruebas de cordura sobre los modelos finales {c:selvaraju2017,adebayo2018}.", "OE4"],
      ["Reporte", "Informe según CLAIM 2024 y TRIPOD+AI y ficha de cada modelo {c:tejani2024,collins2024,mitchell2019}.", "OE3 y OE4"]],
     "elaboración propia.", [1.5, 4.0, 1.0], 8.5),

    # ================================================================== REFERENCIAS
    ("h1", "REFERENCIAS"),
    ("refs",),

    # ================================================================== ANEXOS
    ("h1", "ANEXOS"),
    ("anexo", "matriz", "Matriz completa dimensión × factor × evidencia (OE1)"),
    ("tab", "matrizcompleta", "Matriz completa dimensión × factor × evidencia",
     ["Dimensión", "Factor", "Evidencia"],
     [["Consistencia", "Variabilidad inter e intraobservador en la lectura clínica", "Kappa interobservador 0,347–0,691; kappa intraobservador medio 0,54 {c:jergas1994,epstein1986}"],
      ["Consistencia", "Carga laboral y fatiga del personal radiológico", "Error retrospectivo cercano al 30 %, error en tiempo real de 3–5 %, 84 % de errores de percepción y menor exactitud al final del turno {c:ivanovic2025,kasalak2023}; 0,40 radiólogos por 10 000 habitantes en Colombia (2022), mínimo en Chocó, Córdoba, Sucre, Cauca y Vaupés {c:imexhs}"],
      ["Precisión", "Desempeño distinto según el método clínico", "Sensibilidad y especificidad de 92,8 % y 81,2 % en QCT frente a DXA {c:dheeraj2022}; 0,81 y 0,87 en aprendizaje profundo sobre radiografía simple {c:yen2024}"],
      ["Precisión", "Alternativas radiográficas en entornos de bajos recursos (CTI, CCR)", "Sensibilidad y especificidad aceptables como método auxiliar sin acceso a DXA {c:gomez2026}"],
      ["Oportunidad", "Baja disponibilidad de DXA", "La guía clínica colombiana prevé FRAX ante la falta de DXA {c:guia2026}; baja densidad de radiólogos en departamentos periféricos {c:imexhs}"],
      ["Oportunidad", "Barreras organizacionales que retrasan la solicitud del estudio", "No adherencia 63 %, costo 56 %, tiempo de consulta 51 %, baja prioridad 45 % {c:choksi2023}"],
      ["Oportunidad", "Subdiagnóstico por ausencia de síntomas tempranos", "26,9 % diagnosticados en 6 meses tras fractura por fragilidad {c:aboyoussef2007}; fracturas vertebrales inadvertidas {c:bottai2016}; prevalencia registrada de una quinta parte de la proyectada {c:fernandez2021}"],
      ["Consistencia", "Lectura visual de índices radiográficos regionales", "Índice de Singh: kappa 0,15–0,54 y sin correlación con DXA {c:koot1996}; porosidad cortical, predictor más débil que el ancho cortical {c:devlin2007}; índices panorámicos con eficacia limitada {c:klemetti1994}"],
      ["Precisión", "Fracturas de cadera ocultas en la radiografía inicial", "3–4 % de los pacientes de urgencias; requieren TC, gammagrafía o RM {c:cannon2009}"]],
     "bitácora del OE1.", [1.1, 2.0, 3.4], 8.5),
    ("anexo", "trazabilidad", "Trazabilidad entre factores, requerimientos y actividades"),
    ("tab", "traza", "Matriz de trazabilidad factor → requerimiento → actividad",
     ["Factor (OE1)", "Requerimientos", "Actividades del OE2 que los atienden", "Evidencia en este informe"],
     [["Baja disponibilidad de DXA", "RF-01, RF-03", "Selección de datasets, corpus v1 y v2, modelo unificado", "{tab:datasets}, {tab:cv}"],
      ["Desempeño distinto según el método", "RF-02, RNF-03", "Umbral por región; métricas para desbalance", "{fig:roc}, {fig:umbral}"],
      ["Variabilidad inter e intraobservador", "RF-05, RNF-01", "Predicciones guardadas; semillas y versionado", "{fig:capverificacion}, {tab:estado}"],
      ["Lectura visual de índices regionales", "RF-04, RF-06, RNF-08", "Armonización por región; explicabilidad (OE4)", "{tab:armonizacion}"],
      ["Carga laboral y fatiga", "RNF-04", "Medición de tiempos de predicción", "{tab:protocolo}"],
      ["Precisión reportada optimista en la literatura", "RNF-02", "Deduplicación, particiones sin fuga, prueba reservada", "{tab:dedup}, {fig:conflictos}"],
      ["Marco ético y licencias", "RNF-05", "Revisión de licencias y documentación del corpus", "{tab:datasets}"],
      ["Recursos de cómputo limitados", "RNF-06, RNF-07", "Módulo común, verificación en cada GPU", "{fig:despliegue}"]],
     "elaboración propia.", [1.7, 1.2, 2.1, 1.5], 8.5),
    ("anexo", "notebooks", "Inventario de notebooks del proyecto"),
    ("tab", "inventario", "Notebooks por fase, actividad y entorno de ejecución",
     ["Notebook", "Fase / actividad", "Propósito", "Entorno"],
     [["auditoriaDataset (rodilla, cadera y mandíbula; 9)", "F1 / A2", "Auditoría técnica de cada dataset", "Colab"],
      ["analisisExploratorioDataset (9) y dos conjuntos", "F1 / A3", "Señal, atajos y huella con sondas lineales", "Colab (GPU)"],
      ["sintesisComparativaDatasets", "F1 / A4", "Síntesis y repetidos entre datasets", "Colab"],
      ["registroSeleccionModelos", "F3 / A10 (evidencia previa)", "Registro de la evidencia previa sobre modelos", "Colab"],
      ["protocoloDeduplicacion", "F2 / A5", "Deduplicación con giro y zoom; manifiesto", "Colab"],
      ["evaluacionArmonizacion", "F2 / A6", "Combinaciones de geometría e intensidad por región", "Colab (GPU T4)"],
      ["corpusArmonizado", "F2 / A7", "Corpus v1 sin fuga, con pesos", "Colab"],
      ["aumentoDatos", "F2 / A8", "Política de aumento por región", "Colab (GPU)"],
      ["documentacionCorpus", "F2 / A9", "Sumas SHA-256, fichas y carga verificada", "Colab"],
      ["complementoMandibulaCluj", "F2 / complemento", "Actividades 2 a 6 sobre Cluj-Napoca", "PC principal"],
      ["corpusV2", "F2 / complemento", "Corpus v2 con clase unificada", "PC principal"],
      ["cribadoModelos", "F3 / A10", "Cribado de 28 modelos", "Colab (GPU T4)"],
      ["estrategiaModelos", "F3 / A11", "Organización de los modelos", "PC principal (RTX 3050)"],
      ["protocoloEntrenamiento", "F3 / A12", "Aumento en rodilla, tasa y épocas", "PC principal (RTX 3050)"],
      ["entrenamientoModelos", "F3 / A13", "Primera iteración: un modelo por tarea", "Segunda PC (RX 9070 XT)"],
      ["resultadosEntrenamiento", "F3 / A13", "Análisis de la primera iteración", "PC principal (CPU)"],
      ["modeloUnificado", "F3 / A13 (2.ª iteración)", "Validación cruzada y modelos finales", "Segunda PC (RX 9070 XT)"],
      ["resultadosUnificado", "F3 / A13 (2.ª iteración)", "Cajas, matrices, pérdidas y tiempos", "PC principal (CPU)"],
      ["umbralUnificado", "F3 / A13 (2.ª iteración)", "Umbral de decisión por región", "PC principal (CPU)"],
      ["verificacionGPU", "Utilidad", "Verificación del código y del protocolo en cada GPU", "PC principal y segunda PC"],
      ["figurasBitacoraOE2 y figurasLegibles", "Utilidad", "Figuras de la bitácora", "PC principal"]],
     "elaboración propia.", [2.4, 1.2, 2.0, 1.2], 8.5),
    ("anexo", "diccionario", "Diccionario de datos completo del corpus v2"),
    ("tab", "diccionariocompleto", "Diccionario de datos del archivo del corpus v2",
     ["Columna", "Tipo", "Valores o formato", "Nulos", "Descripción"],
     [["dataset", "texto", "10 identificadores", "0", "Dataset de origen"],
      ["region", "texto", "rodilla, cadera, mandíbula", "0", "Región anatómica"],
      ["path", "texto", "ruta relativa dentro del dataset", "0", "Archivo original, para rastrear la procedencia"],
      ["ruta_armonizada", "texto", "región / dataset / hash .png", "0", "Imagen armonizada dentro del zip de su región"],
      ["tarea", "texto", "7 valores", "0", "Tarea: osteoporosis de rodilla, grado KL, fractura (dos), diagnóstico dental, lesión de mandíbula, sin etiqueta"],
      ["etiqueta", "texto", "28 valores", "2 442", "Etiqueta original de la tarea"],
      ["grupo_particion", "texto", "dataset | número", "0", "Unidad que no puede separarse entre particiones (9 995 grupos)"],
      ["particion", "texto", "entrenamiento, validación, prueba, prueba externa", "0", "Partición asignada"],
      ["peso_muestreo", "real", "13 valores", "4 154", "Peso por clase y fuente en entrenamiento"],
      ["split_original", "texto", "14 valores", "0", "Partición declarada por el dataset de origen"],
      ["lote", "texto", "lote_1, lote_2", "14 228", "Serie del paquete de panorámicas de Mendeley"],
      ["subconjunto", "texto", "5 valores", "11 661", "Subconjunto de origen en DENTEX"],
      ["clase_unificada", "texto", "normal, osteopenia, osteoporosis, fractura, lesión", "11 380", "Clase del modelo unificado"]],
     "elaboración propia a partir del archivo del corpus v2 (14 377 filas).", [1.2, 0.6, 1.6, 0.6, 2.5], 8.5),
    ("anexo", "ficha", "Archivos de una versión del corpus y licencias de origen"),
    ("tab", "archivos", "Archivos que componen una versión del corpus",
     ["Archivo", "Contenido"],
     [["Tabla del corpus (una por versión)", "Una fila por imagen con las columnas del {anx:diccionario}"],
      ["Zips por región", "Imágenes PNG de 8 bits, lado mayor de 1 024 píxeles"],
      ["Parámetros de armonización", "Cadena de cada región y estadísticas del z-score (solo entrenamiento)"],
      ["Política de aumento y función de aumento", "Política por región y código que la aplica"],
      ["Función de carga", "Carga el corpus verificando sumas y ausencia de fuga"],
      ["Sumas de verificación", "SHA-256 de cada archivo de datos y de cada imagen"],
      ["Ficha de versión", "Versión, fecha, semilla, notebooks y commits que la generaron y conteos"],
      ["Ficha del corpus", "Esquema Datasheets for Datasets {c:gebru2021}: motivación, composición, origen, preparación, usos y limitaciones"],
      ["Registro de cambios", "Historial de versiones (v1 y v2)"]],
     "elaboración propia (notebooks documentacionCorpus y corpusV2).", [2.2, 4.3]),
    ("tab", "licencias", "Origen y licencia de los datasets del corpus",
     ["Dataset", "DOI", "Licencia"],
     [["Rodilla — Zenodo", "10.5281/zenodo.20053147", "CC BY 4.0"], ["Rodilla — Mendeley", "10.17632/fxjm8fb6mw.2", "CC BY 4.0"],
      ["Rodilla — Kaggle (origen)", "10.17632/56rmx5bjcr.1", "CC BY 4.0"], ["Cadera — FracAtlas", "10.6084/m9.figshare.22363012", "CC BY 4.0"],
      ["Cadera — Mendeley", "10.17632/zm6bxzhmfz.1", "CC BY 4.0"], ["Cadera — PelviXNet", "10.34747/f06m-m978", "CC BY 4.0"],
      ["Mandíbula — Mendeley segmentadas", "10.17632/hxt48yk462.2", "CC BY-NC 3.0"], ["Mandíbula — Mendeley panorámicas", "10.17632/73n3kz2k4k.3", "CC BY 4.0"],
      ["Mandíbula — DENTEX", "10.5281/zenodo.7812323", "CC BY 4.0"], ["Mandíbula — Cluj-Napoca", "10.5281/zenodo.15487430", "CC BY 4.0, uso no comercial"]],
     "consulta en las API de cada repositorio.", [2.2, 2.4, 1.9]),
    ("anexo", "protocolo", "Protocolo de entrenamiento"),
    ("tab", "protocolo", "Protocolo de entrenamiento de la Fase 3",
     ["Elemento", "Valor"],
     [["Entrada", "Cuadrado de 512 píxeles con relleno; normalización de ImageNet (ResNet34-OAI: preprocesado nativo, recorte de 448)"],
      ["Cabeza", "Capa lineal con dropout de 0,2; solo se reemplaza la última capa"],
      ["Optimización", "AdamW {c:loshchilov2019}; calentamiento lineal (5 % de los pasos, máximo 200) y coseno; cabeza con 10 veces la tasa; decaimiento 1e-4; lotes de 8; precisión mixta con protección contra desbordes"],
      ["Tasa y épocas", "ResNet50 1e-4 / 15; DenseNet121 1e-4 / 15; VGG19-BN 1e-4 / 20; EfficientNet-B3 1e-4 / 20; Swin-T 3e-5 / 15; ResNet34-OAI 1e-4 / 15"],
      ["Aumento", "Rodilla sin aumento; cadera suave; mandíbula moderada"],
      ["Muestreo", "Pesos por clase y, dentro de cada clase, por fuente"],
      ["Selección de época", "Se reporta la última época, sin elegir la mejor"],
      ["Semillas", "Validación cruzada: 2026 a 2030 (una por pliegue); modelos finales: 42, 43 y 44"],
      ["Umbral", "0,5 en rodilla y cadera; Youden en mandíbula (0,9962 a 0,9998 según el modelo)"],
      ["Tiempos medidos (RX 9070 XT)", "Entrenamiento de 3,1 a 13,1 min por pliegue; predicción de 0,68 a 4,44 ms por imagen"]],
     "bitácora del OE2 (actividades 12 y 13).", [1.6, 4.9], 8.5),
    ("anexo", "bitacoras", "Bitácoras de los objetivos específicos 1 y 2"),
    ("p", "Las bitácoras del OE1 y del OE2 se entregan como documentos complementarios. Registran, para cada actividad, su "
          "propósito, procedimiento, resultados, figuras con su interpretación y observaciones. La bitácora del OE2 "
          "contiene 46 figuras y 42 tablas, de las cuales este informe reproduce las más representativas. Ambas están "
          "versionadas en el repositorio del proyecto."),
]
