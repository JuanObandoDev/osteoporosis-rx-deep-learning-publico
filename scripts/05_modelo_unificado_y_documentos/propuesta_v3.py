"""Genera la propuesta v3 con control de cambios a partir de la v2 limpia: correcciones de contenido, secciones
metodologicas nuevas, figuras propias y bibliografia verificada (renumerada por orden de aparicion)."""
import copy, sys, os, re, json, datetime
import docx
from docx.shared import Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

sys.stdout.reconfigure(encoding="utf-8")
ORIG, DEST = sys.argv[1], sys.argv[2]
SP = os.path.dirname(os.path.abspath(__file__))
AUTOR = "Propuesta v3 (revisión metodológica)"
FECHA = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:00Z")
d = docx.Document(ORIG)
P = list(d.paragraphs)
assert P[433].text.strip() == "BIBLIOGRAFÍA" and P[265].text.strip() == "Precisión (Accuracy)"
_id = [20000]

# ====================================================================== referencias verificadas
M = json.load(open(os.path.join(SP, "dois_verificados.json"), encoding="utf-8"))
M["hong2023"]["anio"] = 2023
M["sozen2017"]["anio"] = 2017


def iniciales(nombre):
    partes = re.split(r"[\s]+", nombre.strip())
    out = []
    for p in partes:
        if not p:
            continue
        sub = [s for s in p.split("-") if s]
        out.append("-".join(s[0].upper() + "." for s in sub))
    return " ".join(out)


def limpiar(t):
    import html
    t = html.unescape(re.sub(r"<[^>]+>", "", t or ""))
    return re.sub(r"\s+", " ", t).strip()


def autores(lista):
    nombres = [("%s %s" % (iniciales(g), f)).strip() for g, f in lista if f]
    if len(nombres) > 6:
        return nombres[0] + " et al."
    if len(nombres) > 1:
        return ", ".join(nombres[:-1]) + " y " + nombres[-1]
    return nombres[0] if nombres else ""


def desde_crossref(k):
    m = M[k]
    partes = [autores(m["autores"]), "«%s»" % limpiar(m["titulo"])]
    rev = limpiar(m["revista"])
    if m.get("tipo") == "proceedings-article":
        partes.append("en " + rev)
    elif m.get("tipo") == "book-chapter":
        partes.append("en " + rev)
    else:
        partes.append(rev)
    if m.get("vol"):
        partes.append("vol. %s" % m["vol"])
    if m.get("num"):
        partes.append("n.º %s" % m["num"])
    if m.get("pag"):
        pag = str(m["pag"])
        partes.append(("pp. %s" % pag) if "-" in pag else ("art. %s" % pag))
    partes.append(str(m["anio"]))
    partes.append("doi: %s" % m["doi"])
    return ", ".join(p for p in partes if p) + "."


MANUAL = {
    "riverarosero": "J. A. Rivera Rosero, «Innovación tecnológica y optimización de procesos en entornos educativos y productivos», Repositorio institucional, Universidad CESMAG, Pasto, 2022.",
    "iofLatam": "International Osteoporosis Foundation, «LATAM Audit 2021: epidemiología, costo e impacto de la osteoporosis y "
                "las fracturas por fragilidad. Capítulo Colombia», Nyon, Suiza, 2021. [En línea]. Disponible en: "
                "https://www.osteoporosis.foundation/sites/iofbonehealth/files/2023-07/latam_audit_2021_-_capitulo_colombia.pdf",
    "guia2026": "G. Altamar-Canales, D. G. Fernández-Ávila, M. Á. González-Reyes, F. B. Linares-Restrepo, A. Medina-Orjuela, "
                "F. O. F. Rosero-Olarte et al., «Guía de Práctica Clínica multidisciplinaria para la osteoporosis en Colombia: "
                "recomendaciones basadas en la evidencia y adaptadas al contexto nacional», Revista Colombiana de Reumatología, "
                "vol. 33, n.º 2, art. 504840, 2026, doi: 10.1016/j.rcreu.2025.504840.",
    "morapaz2020": "H. Mora-Paz, J. A. Riascos, J. A. Salazar-Castro, G. Mora, A. Pantoja, J. Revelo-Fuelagán et al., «Comparación "
                   "de funciones kernel para la predicción de la oferta energética fotovoltaica», RISTI: Revista Ibérica de Sistemas "
                   "e Tecnologias de Informação, n.º 38, pp. 310-324, 2020.",
    "paszke2019": "A. Paszke et al., «PyTorch: an imperative style, high-performance deep learning library», en Advances in Neural "
                  "Information Processing Systems 32 (NeurIPS 2019), pp. 8024-8035, 2019, doi: 10.48550/arXiv.1912.01703.",
    "timm": "R. Wightman, «PyTorch Image Models», repositorio de software, GitHub, 2019, doi: 10.5281/zenodo.4414861.",
    "vaswani2017": "A. Vaswani et al., «Attention is all you need», en Advances in Neural Information Processing Systems 30 "
                   "(NIPS 2017), pp. 5998-6008, 2017, doi: 10.48550/arXiv.1706.03762.",
    "dosovitskiy2021": "A. Dosovitskiy et al., «An image is worth 16x16 words: transformers for image recognition at scale», en "
                       "International Conference on Learning Representations (ICLR), 2021, doi: 10.48550/arXiv.2010.11929.",
    "bahdanau2015": "D. Bahdanau, K. Cho y Y. Bengio, «Neural machine translation by jointly learning to align and translate», en "
                    "International Conference on Learning Representations (ICLR), 2015, doi: 10.48550/arXiv.1409.0473.",
    "hendrycks2019": "D. Hendrycks y T. Dietterich, «Benchmarking neural network robustness to common corruptions and "
                     "perturbations», en International Conference on Learning Representations (ICLR), 2019, "
                     "doi: 10.48550/arXiv.1903.12261.",
    "adebayo2018": "J. Adebayo, J. Gilmer, M. Muelly, I. Goodfellow, M. Hardt y B. Kim, «Sanity checks for saliency maps», en "
                   "Advances in Neural Information Processing Systems 31 (NeurIPS 2018), pp. 9505-9515, 2018, "
                   "doi: 10.48550/arXiv.1810.03292.",
    "smith2018": "L. N. Smith, «A disciplined approach to neural network hyper-parameters: Part 1 — learning rate, batch size, "
                 "momentum, and weight decay», arXiv:1803.09820, 2018, doi: 10.48550/arXiv.1803.09820.",
    "grandini2020": "M. Grandini, E. Bagli y G. Visani, «Metrics for multi-class classification: an overview», arXiv:2008.05756, "
                    "2020, doi: 10.48550/arXiv.2008.05756.",
    "northcutt2021": "C. G. Northcutt, A. Athalye y J. Mueller, «Pervasive label errors in test sets destabilize machine learning "
                     "benchmarks», en Proceedings of the Neural Information Processing Systems Track on Datasets and Benchmarks, "
                     "2021, doi: 10.48550/arXiv.2103.14749.",
    "pineau2021": "J. Pineau et al., «Improving reproducibility in machine learning research (a report from the NeurIPS 2019 "
                  "reproducibility program)», Journal of Machine Learning Research, vol. 22, n.º 164, pp. 1-20, 2021.",
    "bergstra2012": "J. Bergstra y Y. Bengio, «Random search for hyper-parameter optimization», Journal of Machine Learning "
                    "Research, vol. 13, pp. 281-305, 2012.",
    "goodfellow2016": "I. Goodfellow, Y. Bengio y A. Courville, Deep Learning. Cambridge, MA, EE. UU.: MIT Press, 2016.",
    "hernandez2018": "R. Hernández-Sampieri y C. P. Mendoza Torres, Metodología de la investigación: las rutas cuantitativa, "
                     "cualitativa y mixta. Ciudad de México: McGraw-Hill Interamericana, 2018.",
    "creswell2018": "J. W. Creswell y J. D. Creswell, Research design: qualitative, quantitative, and mixed methods approaches, "
                    "5.ª ed. Thousand Oaks, CA, EE. UU.: SAGE, 2018.",
    "bunge2004": "M. Bunge, La investigación científica: su estrategia y su filosofía, 3.ª ed. México: Siglo XXI, 2004.",
    "shadish2002": "W. R. Shadish, T. D. Cook y D. T. Campbell, Experimental and quasi-experimental designs for generalized causal "
                   "inference. Boston, MA, EE. UU.: Houghton Mifflin, 2002.",
    "efron1993": "B. Efron y R. J. Tibshirani, An introduction to the bootstrap. Nueva York: Chapman & Hall, 1993.",
    "holm1979": "S. Holm, «A simple sequentially rejective multiple test procedure», Scandinavian Journal of Statistics, vol. 6, "
                "n.º 2, pp. 65-70, 1979.",
    "wirth2000": "R. Wirth y J. Hipp, «CRISP-DM: towards a standard process model for data mining», en Proceedings of the 4th "
                 "International Conference on the Practical Applications of Knowledge Discovery and Data Mining, pp. 29-39, 2000.",
    "chapman2000": "P. Chapman et al., «CRISP-DM 1.0: step-by-step data mining guide», SPSS Inc., 2000.",
    "res8430": "Ministerio de Salud de Colombia, «Resolución 8430 de 1993: por la cual se establecen las normas científicas, "
               "técnicas y administrativas para la investigación en salud», Bogotá, 1993.",
}


def ref_texto(k):
    return MANUAL[k] if k in MANUAL else desde_crossref(k)


# ====================================================================== mapa de citas antiguas
MAP = {1: ["sing2023"], 2: ["compston2019"], 3: ["sozen2017"], 4: ["link2012"], 5: ["fernandez2021"], 6: ["cabrera2022"],
       7: ["guia2026"], 8: ["guglielmi2011"], 9: ["hong2023"], 10: ["nikitsina2024"], 11: ["kanis2008"], 12: ["iofLatam"],
       13: ["medina2025"], 14: ["esteva2021"], 15: ["conforti2025"], 16: ["willemink2020"], 17: ["holzinger2019"],
       18: ["litjens2017"], 19: ["chen2024"], 20: ["cabitza2017"], 21: ["medinabarahona2023"], 22: ["soto2022"],
       23: ["morapaz2020"], 24: ["riverarosero"], 25: ["bisong2019"], 26: ["paszke2019"], 27: ["timm"], 28: ["hochreiter1997"],
       29: ["cho2014"], 30: ["bahdanau2015"], 31: ["vaswani2017"], 32: ["dosovitskiy2021"], 33: ["shamshad2023"],
       34: ["schlemper2019"], 35: ["liu2021swin"], 36: ["woo2018"], 37: ["kim2022"], 38: ["salehi2023"], 39: ["metalr2023"],
       40: ["tjoa2021"], 41: ["vandervelden2022"], 42: ["salahuddin2022"], 43: ["hadjiiski2023"], 44: ["ramwala2024"],
       45: ["mongan2020", "tejani2024"], 46: ["varoquaux2022"], 47: ["kornblith2019"], 48: ["saporta2022"], 49: ["teng2022"],
       50: ["saporta2022"], 51: ["trevethan2017"], 52: ["grandini2020"], 53: ["fawcett2006"], 55: ["chicco2020"],
       56: ["wirth2000", "chapman2000"], 57: ["martinez2021"], 58: ["jordan2015"], 59: ["litjens2017"], 60: ["goodfellow2016"],
       61: ["bergstra2012"], 62: ["kohli2017"], 63: ["shorten2019"], 64: ["trojani2024"], 65: ["mali2021"], 66: ["barredo2020"],
       67: ["amann2020"], 68: ["maierhein2024"], 69: ["reinke2024"], 70: ["davenport2019"], 71: ["kelly2019"],
       72: ["roberts2021"], 73: ["yoon2024"], 74: ["goodfellow2016"], 75: ["goodfellow2016"], 76: ["lecun2015"],
       77: ["he2016", "huang2017"], 78: ["maierhein2024", "chicco2020"], 79: ["hendrycks2019"], 80: ["tharwat2021"],
       81: ["zech2018"], 82: ["castro2020"], 83: ["goodfellow2016"], 84: ["smith2018"], 85: ["hernandez2018"],
       86: ["creswell2018"], 87: ["hernandez2018"], 88: ["creswell2018"], 89: ["bunge2004"], 90: ["hernandez2018"],
       91: ["shadish2002"], 92: ["bossuyt2015"], 93: ["shadish2002"], 94: ["mongan2020"], 95: ["willemink2020"],
       96: ["oakden2020"], 97: ["park2018"], 98: ["willemink2020"], 99: ["willemink2020"], 100: ["oakden2020"],
       101: ["oakden2020"], 102: ["gebru2021"], 103: ["gebru2021"], 104: ["gebru2021"], 105: ["willemink2020"],
       106: ["paszke2019"]}
OVR = {93: {7: ["guia2026", "iofLatam"]}, 117: {7: ["willemink2020", "mali2021"]}, 337: {71: ["bergstra2012"]},
       340: {74: ["shorten2019"]}, 351: {80: ["pineau2021"]}, 348: {80: ["tharwat2021", "saito2015"]}}

# ====================================================================== textos nuevos (citas como ⟦k1,k2⟧)
E = {}
E[92] = ("La osteoporosis es reconocida como una de las enfermedades crónicas más relevantes en el ámbito de la salud pública "
         "debido a su progresión silenciosa y a las graves consecuencias funcionales y económicas que genera. Se caracteriza por la "
         "disminución de la densidad mineral ósea y el deterioro de la microarquitectura del hueso, lo que incrementa la "
         "susceptibilidad a fracturas por fragilidad. Afecta a cientos de millones de personas en el mundo y su prevalencia aumenta "
         "con el envejecimiento poblacional ⟦compston2019,sozen2017⟧: una revisión sistemática con metaanálisis estima una "
         "prevalencia mundial del 18,3 %, de 23,1 % en mujeres y de 11,7 % en hombres ⟦salari2021⟧. En Colombia, el registro "
         "nacional de salud reporta para 2012-2018 una prevalencia diagnosticada inferior a la esperada, lo que sus autores "
         "atribuyen al subdiagnóstico y al subregistro ⟦fernandez2021⟧, y la enfermedad se reconoce como una prioridad de salud "
         "pública asociada al envejecimiento ⟦cabrera2022⟧.")
E[94] = ("La consecuencia directa de esta detección tardía es el incremento en la incidencia de fracturas por fragilidad. Se "
         "estima que una de cada tres mujeres y uno de cada cinco hombres mayores de 50 años sufrirá una fractura osteoporótica a lo "
         "largo de su vida ⟦kanis2000⟧. Estas fracturas, especialmente las de cadera y columna, generan dolor crónico, "
         "discapacidad, dependencia funcional y un aumento considerable en la mortalidad durante el primer año posterior al evento "
         "⟦sing2023,nikitsina2024⟧. Además, representan una carga económica significativa: en América Latina, el costo de una "
         "fractura de cadera oscila entre 4 959 y 8 261 dólares por caso ⟦medina2025⟧, y la auditoría regional de la International "
         "Osteoporosis Foundation documenta brechas en la infraestructura diagnóstica de los países de la región ⟦iofLatam⟧. En "
         "Colombia, la guía de práctica clínica multidisciplinaria para la osteoporosis reconoce la limitada disponibilidad de la "
         "densitometría y contempla herramientas alternativas como FRAX ⟦guia2026⟧.")
E[114] = ("La osteoporosis representa un desafío creciente para los sistemas de salud debido a su alta prevalencia y a las "
          "consecuencias clínicas y sociales que genera. En Colombia, la prevalencia registrada es inferior a la esperada por el "
          "subdiagnóstico de la enfermedad ⟦fernandez2021⟧, y se estima que una de cada tres mujeres y uno de cada cinco hombres "
          "mayores de 50 años sufrirá una fractura osteoporótica en su vida ⟦kanis2000⟧. Estas fracturas, especialmente de cadera "
          "y columna, incrementan la mortalidad, generan discapacidad y dependencia funcional, y representan una carga significativa "
          "para las familias y para el sistema hospitalario ⟦sing2023,nikitsina2024⟧.")
E[123] = ("Además, se dispone de acceso a conjuntos de datos públicos de imágenes radiográficas, bibliografía científica "
          "actualizada, plataformas de desarrollo como Google Colab y equipos de cómputo del investigador con GPU (NVIDIA GeForce RTX "
          "3050 y AMD Radeon RX 9070 XT), que permiten ejecutar modelos de aprendizaje profundo sin requerir infraestructura física "
          "adicional. La institución educativa brinda acompañamiento metodológico y acceso a recursos bibliográficos y tecnológicos, "
          "lo que fortalece la ejecución del proyecto en sus diferentes etapas.")
E[124] = ('La pertinencia operativa se ve reforzada por la existencia de investigaciones locales en inteligencia artificial y generación de datasets sintéticos, que han demostrado la capacidad de la región para desarrollar soluciones tecnológicas aplicadas a distintos contextos ⟦medinabarahona2023,soto2022⟧. Asimismo, estudios sobre comparación de funciones kernel para predicción en sistemas energéticos evidencian experiencia en la evaluación de modelos y en la selección de metodologías de aprendizaje automático ⟦morapaz2020⟧. Estos antecedentes muestran que existe un entorno académico con competencias en el diseño de sistemas inteligentes y en la preparación de datos para entrenamiento de modelos, lo que respalda la capacidad operativa del presente proyecto. De igual forma, aportes metodológicos en innovación tecnológica y optimización de procesos en entornos educativos y productivos fortalecen la base operativa, al demostrar que se cuenta con experiencia en la integración de herramientas digitales y en la implementación de soluciones interdisciplinarias ⟦riverarosero⟧.')
E[129] = ("Por último, la integración de técnicas de inteligencia artificial explicable (XAI) se apoya en métodos ya establecidos "
          "como Grad-CAM y LIME ⟦selvaraju2017,ribeiro2016⟧, ampliamente documentados en la literatura sobre explicabilidad en "
          "medicina ⟦holzinger2019⟧. Esto permite implementar mecanismos de interpretabilidad sin necesidad de desarrollar "
          "soluciones desde cero, garantizando que los resultados puedan ser comprendidos y validados por profesionales de la salud. "
          "En conjunto, estos elementos aseguran que el proyecto pueda desarrollarse con eficiencia técnica, aprovechando "
          "herramientas de código abierto, recursos computacionales accesibles y conocimientos especializados del equipo investigador.")
E[133] = ("El acceso a bases de datos públicas de imágenes radiográficas elimina la necesidad de adquirir datasets comerciales, lo "
          "que reduce los costos de implementación y facilita la reproducibilidad de los resultados. En caso de requerir balanceo de "
          "datos por desigualdad en la cantidad de radiografías de distintas zonas anatómicas, se aplicarán técnicas de aumento "
          "controlado, que no implican costos adicionales y pueden ejecutarse con bibliotecas de código abierto como PyTorch y timm "
          "⟦paszke2019,timm⟧.")
E[138] = ('El proyecto se centra en el área de la inteligencia artificial aplicada al análisis de imágenes médicas, específicamente en la comparación entre modelos de Deep Learning y la interpretación clínica para la detección de hallazgos radiográficos asociados a osteoporosis. A partir de la revisión de los datasets públicos disponibles, el estudio se delimita a tres zonas anatómicas: rodilla, cadera y mandíbula. En rodilla se distingue entre casos normales y casos con baja masa ósea (osteopenia u osteoporosis); en cadera, entre casos normales y casos con fractura, consecuencia característica de la fragilidad ósea; y en mandíbula, entre panorámicas normales y panorámicas con lesión ósea, como la periodontitis apical o la reabsorción ósea. La mandíbula tiene carácter exploratorio, dado que los datasets públicos de panorámicas con casos normales confirmados son escasos. El desequilibrio entre clases y entre zonas se abordará con particiones estratificadas, muestreo ponderado durante el entrenamiento, aumento controlado de datos (traslación, rotación, ajuste de contraste, escalado) sin generación de datos sintéticos, y métricas adecuadas para datos desbalanceados. Las limitaciones de los datos, como la procedencia de las etiquetas o el sesgo asociado a la fuente de las imágenes, se documentarán y se considerarán en la interpretación de los resultados.')
E[97] = ('A esta limitación se suma la escasez de radiografías públicas con etiquetas de osteoporosis: los repositorios públicos de radiografías con etiquetas de osteoporosis u osteopenia se concentran en la rodilla, mientras que en cadera y mandíbula los datos disponibles registran hallazgos asociados, como las fracturas por fragilidad o las lesiones observadas en radiografías panorámicas, y no la densidad mineral ósea. Por ello, el análisis se orienta a la detección de hallazgos radiográficos que constituyen indicios de osteoporosis en cada región.')
E[83] = ('El estudio examina cómo los modelos de aprendizaje profundo pueden distinguir, en cada región, los casos normales de aquellos con hallazgos radiográficos que indican que la persona tiene o puede llegar a tener osteoporosis: baja masa ósea (osteopenia u osteoporosis) en rodilla, fracturas en cadera y lesiones óseas en radiografías panorámicas de mandíbula, y cómo su desempeño se compara con la interpretación de especialistas. Este enfoque se integra con la problemática sanitaria relacionada con la detección oportuna de una enfermedad de alto impacto en salud pública.')
E[145] = ("En Corea del Sur, en 2023, Hong et al. desarrollaron un modelo de Deep Learning para detectar fracturas vertebrales y "
          "osteoporosis a partir de radiografías laterales de columna. El estudio mostró que estas radiografías contienen información "
          "útil para estimar la presencia de osteoporosis definida por densitometría. Para la presente investigación es una evidencia "
          "de que las radiografías contienen información suficiente para el análisis automatizado, lo cual respalda el uso de modelos "
          "de IA ⟦hong2023⟧.")
E[148] = ("En Estados Unidos, en 2018, Zech et al. evaluaron un modelo de Deep Learning para detectar neumonía en radiografías de "
          "tórax de varios sistemas hospitalarios y encontraron que su desempeño disminuía al aplicarlo en hospitales distintos a "
          "los de entrenamiento, y que el modelo podía reconocer el hospital de origen de las imágenes. Este estudio aporta "
          "directamente a la presente investigación al mostrar que la procedencia de las imágenes puede convertirse en un atajo "
          "para el modelo, lo que fundamenta la armonización, la medición de la huella de origen y la validación externa ⟦zech2018⟧.")
E[150] = ("En Estados Unidos, en 2012, Link publicó una revisión del estado del arte en imagenología de la osteoporosis, que "
          "describe el papel de la radiografía convencional, la densitometría y las técnicas avanzadas, y destaca la utilidad de los "
          "hallazgos radiográficos, como las fracturas por fragilidad, en la evaluación de la enfermedad. Este estudio refuerza la "
          "pertinencia del uso de radiografías como insumo principal en la presente investigación ⟦link2012⟧.")
E[151] = ("En los Países Bajos, en 2017, Litjens et al. revisaron más de 300 trabajos sobre Deep Learning en el análisis de "
          "imágenes médicas y señalaron como desafíos principales la escasez de datos etiquetados, la heterogeneidad entre fuentes y "
          "la necesidad de validar los modelos fuera de los datos de entrenamiento. Este estudio sustenta la importancia del "
          "preprocesamiento, la armonización y la validación externa en la presente investigación ⟦litjens2017⟧.")
E[154] = ("En Colombia, en 2021, Fernández-Ávila et al. analizaron los datos del registro nacional de salud (SISPRO) entre 2012 y "
          "2018 para estimar la prevalencia de osteoporosis en la población adulta. El estudio encontró una prevalencia registrada "
          "menor que la proyectada, lo que los autores atribuyen al subdiagnóstico y al subregistro de la enfermedad. Este análisis "
          "justifica la necesidad de herramientas diagnósticas complementarias basadas en radiografías, especialmente en zonas donde "
          "la DXA es limitada ⟦fernandez2021⟧.")
E[155] = ("En Colombia, en 2022, Cabrera Guerra et al. publicaron un análisis sobre la osteoporosis como enfermedad crónica asociada "
          "al envejecimiento, resaltando su impacto económico y social en el sistema de salud colombiano. Aunque el estudio no aborda "
          "tecnologías de IA, aporta al contextualizar la relevancia del problema y la urgencia de mejorar la detección temprana para "
          "reducir fracturas por fragilidad ⟦cabrera2022⟧.")
E[156] = ("En 2021, la International Osteoporosis Foundation publicó la auditoría LATAM, con un capítulo dedicado a Colombia, que "
          "reúne datos de epidemiología de las fracturas por fragilidad, costos directos, infraestructura de atención, incluida la "
          "disponibilidad de densitometría, y políticas de salud del país. Este informe respalda la pertinencia de desarrollar "
          "soluciones tecnológicas accesibles que optimicen el diagnóstico en entornos con recursos limitados ⟦iofLatam⟧.")
E[162] = ("En Nariño, en 2023, Medina-Barahona, Mora-Paz et al. propusieron una arquitectura IoT orientada a la creación de "
          "prototipos para plataformas educativas y de investigación. Aunque no aborda la osteoporosis, este estudio demuestra la "
          "capacidad del entorno académico regional para desarrollar soluciones tecnológicas avanzadas, lo cual respalda la "
          "viabilidad de la presente investigación ⟦medinabarahona2023⟧.")
E[174] = "Fig. 1 Representación jerárquica en una red de aprendizaje profundo"
E[175] = "Nota: elaboración propia a partir de ⟦lecun2015⟧."
E[209] = "Fig. 2 Radiografías normales y con hallazgos asociados a osteoporosis en las tres regiones del estudio"
E[210] = ("Nota: elaboración propia con radiografías de los datasets del estudio (Mendeley fxjm8fb6mw, PelviXNet y "
          "Cluj-Napoca), usadas según sus licencias.")
E[265] = "Exactitud (accuracy)"
E[266] = ("Es una de las métricas más utilizadas para evaluar el desempeño general de un modelo de clasificación: indica la "
          "proporción de predicciones correctas respecto al total de casos evaluados, exactitud = (VP + VN) / (VP + VN + FP + FN), "
          "donde VP y VN son los verdaderos positivos y negativos, y FP y FN los falsos positivos y negativos. Su interpretación es "
          "intuitiva y permite comparar modelos de manera inicial bajo un criterio simple y ampliamente aceptado ⟦tharwat2021⟧.")
E[267] = ("Sin embargo, la exactitud puede resultar insuficiente cuando las clases están desbalanceadas, como ocurre "
          "frecuentemente en estudios de osteoporosis donde los casos positivos suelen ser menos frecuentes que los negativos. En "
          "estos escenarios, un modelo puede obtener una alta exactitud simplemente prediciendo siempre la clase mayoritaria, sin "
          "aportar valor clínico real.")
E[269] = ("Corresponde al promedio de la sensibilidad obtenida en cada clase; en un problema binario, exactitud balanceada = "
          "(sensibilidad + especificidad) / 2. A diferencia de la exactitud, no se ve favorecida por la clase mayoritaria: un modelo "
          "que siempre predice la clase más frecuente obtiene un valor de 0,5 en un problema binario, cualquiera que sea la "
          "proporción de cada clase. Por ello resulta adecuada para comparar modelos y regiones con distinta prevalencia de "
          "hallazgos ⟦grandini2020⟧.")
E[272] = ("Mide la capacidad del modelo para identificar correctamente los casos positivos: sensibilidad = VP / (VP + FN). En el "
          "ámbito clínico, esta métrica es fundamental porque refleja cuántos casos con hallazgos son detectados, evitando falsos "
          "negativos que podrían retrasar el diagnóstico y aumentar el riesgo de fracturas ⟦trevethan2017⟧. Una sensibilidad "
          "elevada es esencial en enfermedades donde la detección temprana tiene un impacto directo en la prevención y el tratamiento.")
E[273] = ("En investigaciones basadas en imágenes médicas, adquiere especial relevancia debido a la variabilidad en la "
          "presentación radiográfica de la osteoporosis y a la necesidad de identificar signos sutiles que pueden pasar "
          "desapercibidos. Modelos con baja sensibilidad pueden fallar en detectar fracturas incipientes o cambios estructurales "
          "relevantes, comprometiendo su utilidad clínica ⟦trevethan2017⟧.")
E[276] = ("Evalúa la capacidad del modelo para identificar correctamente los casos negativos: especificidad = VN / (VN + FP). En "
          "términos clínicos, representa la proporción de casos sin la condición que son clasificados adecuadamente, evitando falsos "
          "positivos que podrían conducir a evaluaciones adicionales o tratamientos innecesarios ⟦trevethan2017⟧.")
E[277] = ("En investigaciones basadas en imágenes médicas, la especificidad permite valorar la capacidad del modelo para "
          "distinguir estructuras óseas normales de aquellas que presentan signos de fragilidad o fracturas. Una especificidad "
          "elevada indica que el sistema no confunde variaciones anatómicas normales con patologías, lo cual es esencial para evitar "
          "sobrediagnósticos ⟦trevethan2017⟧.")
E[280] = ("Combina la precisión, VP / (VP + FP), es decir, la proporción de predicciones positivas que son correctas, y la "
          "sensibilidad en un único valor mediante su media armónica: F1 = 2 · precisión · sensibilidad / (precisión + "
          "sensibilidad). Resulta útil cuando las clases están desbalanceadas, porque evita interpretaciones engañosas que pueden "
          "surgir al analizar la precisión o la sensibilidad por separado ⟦chicco2020⟧.")
E[282] = "Fig. 3 Matriz de confusión y F1-score"
E[283] = "Nota: elaboración propia a partir de ⟦tharwat2021⟧."
E[289] = ("Es el área bajo la curva de precisión y sensibilidad (precision-recall), que relaciona la proporción de predicciones "
          "positivas correctas con la proporción de casos positivos detectados en todos los umbrales de decisión. A diferencia del "
          "AUC-ROC, su valor de referencia depende de la prevalencia de la clase positiva, lo que la hace más informativa cuando los "
          "casos positivos son minoritarios, como ocurre con las fracturas en las radiografías de cadera ⟦saito2015⟧.")
E[293] = ("En investigaciones basadas en imágenes médicas es especialmente relevante por la naturaleza desbalanceada de los "
          "datasets clínicos, donde los casos positivos suelen ser minoritarios. Permite evaluar de manera justa la capacidad del "
          "modelo para distinguir entre casos con y sin hallazgos, evitando interpretaciones sesgadas que pueden surgir con la "
          "exactitud o el F1-score ⟦chicco2020⟧.")
E[296] = ("La metodología CRISP-DM (Cross-Industry Standard Process for Data Mining) es un modelo estructurado que guía el "
          "desarrollo de proyectos de análisis de datos mediante seis fases iterativas: comprensión del negocio, comprensión de los "
          "datos, preparación de los datos, modelado, evaluación y despliegue. Su propósito es proporcionar un marco sistemático que "
          "permita organizar el proceso analítico desde la definición del problema hasta la implementación del modelo, garantizando "
          "coherencia metodológica y trazabilidad en cada etapa ⟦wirth2000,chapman2000,martinez2021⟧. En esta investigación, la "
          "comprensión del negocio corresponde al objetivo específico 1; la comprensión de los datos, la preparación y el modelado, "
          "al objetivo específico 2; la evaluación, al objetivo específico 3, y el despliegue, entendido como el análisis de "
          "explicabilidad de los modelos, al objetivo específico 4.")
E[298] = "Fig. 4 Metodología CRISP-DM y objetivos específicos del estudio"
E[299] = "Nota: elaboración propia a partir de ⟦chapman2000⟧."
E[326] = ("Métricas de evaluación del modelo: Las métricas de evaluación permiten cuantificar el rendimiento del modelo mediante "
          "indicadores como la exactitud, la sensibilidad y la especificidad ⟦maierhein2024⟧. Estas métricas son esenciales para "
          "comparar diferentes algoritmos y garantizar la validez de los resultados en imágenes médicas ⟦reinke2024⟧.")
E[328] = ("Confiabilidad clínica del sistema: Se refiere al grado en que el sistema mantiene un desempeño estable y consistente "
          "entre ejecuciones repetidas y ante variaciones controladas de la imagen de entrada, condición necesaria para que los "
          "profesionales de la salud confíen en sus resultados ⟦kelly2019⟧. La confianza depende además de la interpretabilidad del "
          "sistema, especialmente en aplicaciones de alto riesgo como la detección de osteoporosis ⟦amann2020⟧.")
E[335] = ("Modelo de análisis: Se evaluará implementando diferentes arquitecturas de Deep Learning publicadas y validadas, "
          "reutilizadas mediante aprendizaje por transferencia para la interpretación de imágenes médicas. Entre ellas se incluyen "
          "las Convolutional Neural Networks (CNN), ampliamente utilizadas para la extracción de características en imágenes "
          "radiológicas ⟦lecun2015⟧, como VGG y EfficientNet; arquitecturas como ResNet y DenseNet, que permiten entrenar redes "
          "profundas con mayor estabilidad y reducen los problemas de degradación del gradiente ⟦he2016,huang2017⟧; y arquitecturas "
          "basadas en Transformers, como Swin Transformer ⟦liu2021swin⟧. Los modelos se seleccionan mediante un proceso documentado "
          "de catálogo, filtro y evaluación empírica sobre los datos del estudio.")
E[339] = ('Representación de los datos: Se medirá mediante la organización estructurada de las radiografías en conjuntos de entrenamiento, validación y prueba, sin que una misma radiografía o paciente aparezca en más de un conjunto, y estratificados por clase y fuente. La unidad de análisis será la radiografía; cuando el repositorio incluya identificador de paciente, las particiones se formarán por paciente. Las etiquetas se expresan como un problema binario por región: normal frente a baja masa ósea (osteopenia u osteoporosis) en rodilla, normal frente a fractura en cadera y normal frente a lesión ósea en mandíbula ⟦willemink2020⟧.')
E[342] = ('Procesamiento y armonización de datos: El preprocesamiento se medirá comparando, con reglas fijadas antes de cada experimento, métodos de geometría (redimensionamiento, relleno, recorte al contenido y recorte a la región de interés) y de intensidad (reescala lineal, z-score por fuente, ecualización de histograma, CLAHE y normalización de Nyul-Udupa) ⟦willemink2020,trojani2024⟧. La reducción de ruido y la corrección de artefactos se incorporarán si el análisis exploratorio de los datos indica que contribuyen a las diferencias entre fuentes.')
E[343] = ("La armonización se evaluará mediante la reducción de la huella de origen, medida como la exactitud de una sonda lineal "
          "que intenta adivinar el dataset de procedencia de cada imagen a partir de sus representaciones, sin perder la señal "
          "diagnóstica ni los controles positivos; se complementa con la distancia entre las distribuciones de intensidad de las "
          "fuentes y la revisión visual de las imágenes armonizadas ⟦mali2021,zech2018,geirhos2020⟧.")
E[344] = ("Aplicación de técnicas de XAI: Se medirá mediante mapas de calor generados con Grad-CAM ⟦selvaraju2017⟧ y, de forma "
          "complementaria, con LIME ⟦ribeiro2016⟧, que destacan las regiones de la radiografía que influyen en la predicción del "
          "modelo. Antes de interpretarlos se aplicarán pruebas de cordura, que verifican que los mapas cambian al aleatorizar los "
          "pesos del modelo ⟦adebayo2018⟧.")
E[345] = ('La evaluación operativa será cuantitativa y cualitativa: en los datasets que incluyan anotaciones de las lesiones, como cajas delimitadoras, se medirá la proporción de la activación que cae dentro de la lesión anotada; en todas las regiones, uno o varios especialistas calificarán la plausibilidad clínica de una muestra de mapas en una escala de 1 a 5 ⟦saporta2022⟧.')
E[347] = ("Métricas de evaluación del modelo: El desempeño de los modelos se medirá con métricas generales, como la exactitud y el "
          "AUC-ROC, y con métricas adecuadas para datos desbalanceados, como la exactitud balanceada, la sensibilidad, la "
          "especificidad, el F1-score, el AUC-PR y el coeficiente de correlación de Matthews (MCC) ⟦maierhein2024,chicco2020⟧. Cada "
          "métrica se reporta con su intervalo de confianza del 95 %, calculado por bootstrap agrupado por radiografía o paciente "
          "⟦efron1993⟧. Se reportan además la calibración de las probabilidades (curva de calibración y puntuación de Brier) "
          "⟦vancalster2019⟧ y el umbral de decisión de cada región, elegido solo con la validación mediante el índice de Youden "
          "⟦youden1950⟧.")
E[351] = ("Asimismo, se analizará la reproducibilidad de los resultados mediante ejecuciones repetidas con distintas semillas y "
          "validación cruzada, verificando que el modelo mantenga un desempeño estable en métricas como la exactitud balanceada, la "
          "sensibilidad, la especificidad, el F1-score y el AUC-ROC. La reproducibilidad es un criterio fundamental para garantizar "
          "la confiabilidad de sistemas basados en Deep Learning en aplicaciones clínicas ⟦pineau2021⟧.")
E[353] = ('Capacidad de generalización del modelo: Se medirá evaluando su capacidad para mantener un rendimiento estable cuando se enfrenta a radiografías de otras fuentes o con condiciones no vistas durante el entrenamiento, mediante conjuntos de prueba externos procedentes de fuentes distintas a las de entrenamiento y el análisis del desempeño por subgrupos de fuente y de características de adquisición ⟦zech2018,yoon2024⟧.')
E[354] = ("Asimismo, se analizará el comportamiento del modelo frente a variaciones moderadas en la calidad de la imagen, como "
          "ruido, cambios de contraste o ligeras rotaciones, con el fin de determinar su robustez ante escenarios clínicos reales. "
          "La capacidad de generalizar bajo estas condiciones es un criterio fundamental para garantizar la aplicabilidad del modelo "
          "en entornos diversos y no controlados ⟦hendrycks2019,castro2020⟧.")
E[356] = ("Comportamiento del modelo en entrenamiento: Se medirá mediante el seguimiento de las curvas de pérdida de "
          "entrenamiento y de validación y de la exactitud de validación por época, lo que permite identificar sobreajuste, "
          "infraajuste o estancamiento del aprendizaje ⟦goodfellow2016⟧.")
E[357] = ("Asimismo, se evaluará la estabilidad del proceso de entrenamiento mediante la respuesta del modelo ante distintas tasas "
          "de aprendizaje y el conteo de pasos omitidos por inestabilidad numérica; el tamaño de lote se mantiene fijo para todos los "
          "modelos para asegurar una comparación equitativa entre arquitecturas ⟦smith2018⟧.")
E[361] = ("El conjunto de modelos de Deep Learning no es inferior a la interpretación de especialistas en la detección de "
          "hallazgos radiográficos asociados a osteoporosis en rodilla, cadera y mandíbula. El desenlace primario es el área bajo la "
          "curva ROC (AUC-ROC) de cada región en el conjunto de prueba interno, con un margen de no inferioridad de 0,05. Los "
          "desenlaces secundarios son la exactitud balanceada, la sensibilidad, la especificidad, el F1-score, el AUC-PR, el MCC y "
          "el desempeño en la prueba externa; la superioridad se evalúa solo si se demuestra la no inferioridad.")
E[364] = ("H0 (para cada región): la diferencia de AUC-ROC entre el modelo y los especialistas (modelo − especialistas) es menor o "
          "igual que −0,05; es decir, el modelo es inferior a los especialistas en más que el margen de no inferioridad.")
E[367] = ("H1 (para cada región): la diferencia de AUC-ROC (modelo − especialistas) es mayor que −0,05, de modo que el modelo no es "
          "inferior a los especialistas. La hipótesis se contrasta con el límite inferior del intervalo de confianza del 95 % de la "
          "diferencia ⟦delong1988,obuchowski1995⟧.")
E[372] = ("La investigación se fundamenta en la recolección y análisis de datos observables, el uso de métricas cuantitativas y la "
          "experimentación controlada, lo cual resulta coherente con el propósito del estudio: comparar el desempeño de modelos de "
          "Deep Learning frente a la interpretación clínica mediante indicadores como la exactitud balanceada, la sensibilidad, la "
          "especificidad, el F1-score y el AUC-ROC. La naturaleza cuantificable de estas métricas y la reproducibilidad de los "
          "experimentos se alinean con los principios del paradigma positivista, que privilegia la objetividad, la medición y la "
          "validación empírica ⟦creswell2018⟧.")
E[376] = ("El enfoque cuantitativo es pertinente para este estudio, dado que la comparación entre modelos de Deep Learning y la "
          "interpretación clínica se realiza a partir de métricas numéricas como la exactitud balanceada, la sensibilidad, la "
          "especificidad, el F1-score y el AUC-ROC. Estas métricas permiten evaluar de manera objetiva el desempeño diagnóstico y "
          "establecer diferencias entre los métodos analizados mediante pruebas estadísticas. Además, el uso de experimentación "
          "controlada y validación estadística se alinea con los principios del enfoque cuantitativo, que privilegia la medición, la "
          "objetividad y la replicabilidad de los resultados ⟦creswell2018⟧.")
E[380] = ("El método científico es pertinente para este estudio, ya que la comparación entre modelos de Deep Learning y la "
          "interpretación clínica requiere experimentos estructurados, métricas cuantitativas y la verificación estadística de "
          "diferencias entre los métodos evaluados. La secuencia metodológica se ajusta a los principios del método científico, que "
          "privilegia la medición objetiva, la replicabilidad y la contrastación sistemática de hipótesis ⟦hernandez2018⟧.")
E[382] = ("La presente investigación se clasifica como un estudio de exactitud diagnóstica de carácter retrospectivo, con un "
          "componente experimental computacional: se manipulan y controlan condiciones (preprocesamiento, armonización y "
          "configuración de los modelos) para evaluar su efecto sobre el desempeño, y se compara el desempeño diagnóstico de los "
          "modelos con el de especialistas sobre las mismas imágenes ⟦shadish2002,bossuyt2015⟧. Las conclusiones se refieren a "
          "diferencias de desempeño bajo condiciones controladas y no a relaciones causales de orden clínico. Los experimentos "
          "computacionales entrenan, validan y comparan modelos con métricas cuantitativas como la exactitud balanceada, la "
          "sensibilidad, la especificidad, el F1-score y el AUC-ROC.")
E[383] = ("Además, la investigación incorpora elementos descriptivos, al caracterizar las limitaciones de los métodos clínicos "
          "tradicionales y las propiedades de los datasets radiográficos, y componentes correlacionales, al analizar la relación "
          "entre las métricas de desempeño y las técnicas de preprocesamiento, armonización y explicabilidad aplicadas. El eje "
          "central del estudio es la comparación del desempeño de los modelos con la interpretación de especialistas mediante la "
          "contrastación de hipótesis ⟦bossuyt2015⟧.")
E[385] = ("El diseño de la investigación es experimental y comparativo, dado que se manipulan condiciones específicas como los "
          "procesos de preprocesamiento, armonización y configuración de modelos de Deep Learning con el fin de evaluar su efecto "
          "sobre el desempeño diagnóstico. En este tipo de diseño, el investigador controla las variables experimentales y compara "
          "los resultados obtenidos entre diferentes modelos y métodos, lo que permite determinar si existen diferencias "
          "significativas entre los enfoques evaluados ⟦shadish2002⟧.")
E[388] = ('La población de esta investigación está constituida por las radiografías de rodilla, cadera y mandíbula disponibles en los repositorios públicos seleccionados que cumplan las características técnicas necesarias para su análisis mediante modelos de Deep Learning. Esta población incluye casos normales y casos con hallazgos radiográficos asociados a osteoporosis ⟦willemink2020⟧. La unidad de análisis será la radiografía. Cuando un repositorio no incluya la edad de cada paciente, la condición de población adulta se tomará de la descripción del dataset y de la revisión de las imágenes, y se declarará como limitación.')
E[389] = ("Las zonas anatómicas se definieron a partir de la revisión de los datasets públicos disponibles: rodilla, con etiquetas "
          "de normalidad, osteopenia y osteoporosis; cadera, con etiquetas de fractura y normalidad; y mandíbula, con panorámicas "
          "normales y con lesión ósea. La definición de esta población se basa en criterios de calidad de imagen, formato, "
          "resolución, licencia y pertinencia clínica, y en la auditoría de cada repositorio ⟦oakden2020,gebru2021⟧.")
E[392] = ("La muestra incluye radiografías normales y radiografías con hallazgos asociados a osteoporosis en cada región. Dado que "
          "la proporción entre ambas clases no es igual en todas las regiones, el desbalance se aborda mediante particiones "
          "estratificadas, muestreo ponderado durante el entrenamiento y métricas adecuadas para datos desbalanceados "
          "⟦willemink2020⟧.")
E[394] = ('La recolección de la información se realizará mediante análisis documental y extracción sistemática de datos de repositorios públicos ⟦willemink2020,gebru2021⟧: se identificarán y descargarán los datasets que cumplan los criterios de inclusión (radiografía convencional 2D, población adulta, acceso público, licencia compatible y etiquetas útiles para la tarea) y se registrará para cada imagen su procedencia, su licencia y su etiqueta.')
E[395] = ('Sobre los datos descargados se aplicará una auditoría técnica a cada dataset: formato, resolución, legibilidad, duplicados exactos y casi idénticos (incluidas copias giradas o ampliadas), conflictos de etiqueta entre copias y fuga entre particiones. Las copias se reducirán a una sola imagen por radiografía y las radiografías con etiquetas contradictorias se excluirán completas. Cada decisión quedará registrada en un manifiesto y el corpus resultante se versionará con sumas de verificación SHA-256, de modo que pueda reconstruirse y verificarse ⟦oakden2020,northcutt2021⟧.')
E[397] = ('La validez de las técnicas de recolección se evalúa considerando su capacidad para garantizar que las radiografías obtenidas representen de manera adecuada el fenómeno investigado. Se asegurará la validez de contenido porque los datasets se seleccionarán con criterios explícitos de inclusión y exclusión y cada uno se auditará antes de usarlo, de modo que las radiografías correspondan a las regiones y hallazgos que se pretende estudiar ⟦oakden2020⟧.')
E[398] = ('En segundo lugar, la validez de constructo depende del estándar de referencia. En este estudio el estándar será la etiqueta asignada por cada repositorio y no una densitometría (DXA) de cada paciente, lo que constituye una amenaza a la validez: los datasets públicos pueden contener etiquetas contradictorias entre copias de una misma radiografía y factores de confusión, es decir, variables de adquisición asociadas a la clase. Para controlarla se excluirán los conflictos de etiqueta, se medirán los atajos (variables de adquisición que predicen la etiqueta sin mirar la lesión) y se usarán controles positivos ⟦geirhos2020,degrave2021⟧.')
E[399] = ('Finalmente, la validez de criterio se abordará contrastando las predicciones de los modelos con la interpretación independiente de especialistas sobre las mismas imágenes (objetivo específico 3) y con conjuntos de prueba externos de otras fuentes, que no intervendrán en ninguna decisión del entrenamiento ⟦bossuyt2015,park2018⟧.')
E[402] = ('La confiabilidad de las técnicas de recolección se garantizará con procedimientos automatizados y versionados: el código de auditoría, deduplicación, armonización y construcción del corpus se conservará en un repositorio con control de versiones, y cada versión del corpus tendrá sus sumas de verificación, de modo que el proceso produzca el mismo conjunto de datos en distintos momentos ⟦gebru2021⟧.')
E[403] = ('Asimismo, la estabilidad de los resultados se evaluará repitiendo los entrenamientos con varias semillas y mediante validación cruzada, y la concordancia entre especialistas se medirá con el coeficiente kappa, lo que permite distinguir la variabilidad del modelo de la variabilidad de la lectura humana ⟦pineau2021,cohen1960⟧.')
E[406] = ("Los instrumentos de recolección corresponden a herramientas digitales: los repositorios públicos (Zenodo, Mendeley "
          "Data, figshare y Kaggle) como fuente primaria de las imágenes y sus metadatos, y cuadernos de Python con bibliotecas de "
          "código abierto (PyTorch, timm y scikit-learn) para auditar, armonizar y documentar los datos ⟦paszke2019,timm⟧.")
E[407] = ("Para la comparación con especialistas se emplea un formulario de lectura en el que cada especialista, sin conocer la "
          "etiqueta ni la predicción del modelo y con las imágenes en orden aleatorio, registra para cada radiografía si presenta el "
          "hallazgo y su grado de confianza en una escala de 1 a 5; la escala permite construir curvas ROC de los lectores "
          "⟦obuchowski1995⟧.")

# Parrafos nuevos: (ancla, plantilla, texto). Se insertan en orden despues de la ancla.
INS = [
 (151, 151, "En Japón, en 2020, Yamamoto et al. entrenaron redes convolucionales con radiografías de cadera para clasificar "
            "osteoporosis definida por densitometría y mostraron que agregar variables clínicas del paciente mejora el desempeño de "
            "los modelos. Este estudio respalda el uso de radiografías de cadera y la comparación de varias arquitecturas en la "
            "presente investigación ⟦yamamoto2020⟧."),
 (151, 151, "En la India, en 2023, Wani y Arora clasificaron radiografías de rodilla en normal, osteopenia y osteoporosis mediante "
            "aprendizaje por transferencia con redes convolucionales preentrenadas. Este estudio muestra la viabilidad de detectar "
            "baja masa ósea en radiografías de rodilla, la región con etiquetas de osteoporosis en la presente investigación "
            "⟦wani2023⟧."),
 (151, 151, "En Corea del Sur, en 2019, Lee et al. desarrollaron un sistema de apoyo al diagnóstico basado en una red convolucional "
            "profunda para detectar osteoporosis en radiografías panorámicas dentales. Este estudio respalda la inclusión de la "
            "mandíbula y de las panorámicas como fuente de hallazgos asociados a la salud ósea en la presente investigación "
            "⟦lee2019dmfr⟧."),
 (156, 156, "En Colombia, en 2026, Altamar-Canales et al. publicaron la guía de práctica clínica multidisciplinaria para la "
            "osteoporosis en Colombia, que recomienda el tamizaje con densitometría en grupos de riesgo y contempla herramientas "
            "como FRAX cuando no se dispone de DXA. Esta guía evidencia, en el contexto nacional, la brecha de acceso a la "
            "densitometría que motiva la búsqueda de herramientas complementarias basadas en radiografías ⟦guia2026⟧."),
 (291, 289, "Es un coeficiente de correlación entre las clases reales y las predichas que usa las cuatro celdas de la matriz de "
            "confusión: MCC = (VP · VN − FP · FN) / √((VP + FP)(VP + FN)(VN + FP)(VN + FN)). Toma valores entre −1 y 1, donde 0 "
            "corresponde a un desempeño igual al azar y 1 a una clasificación perfecta ⟦chicco2020⟧."),
 (293, 288, "Calibración"),
 (293, 289, "Mide la concordancia entre las probabilidades que asigna el modelo y la frecuencia observada de hallazgos; se evalúa "
            "con curvas de calibración y la puntuación de Brier. Es necesaria cuando se fija un umbral de decisión sobre la "
            "probabilidad, porque un modelo con buena discriminación puede estar mal calibrado ⟦vancalster2019⟧."),
 (392, 392, "Para la comparación con especialistas se utiliza el conjunto de prueba interno o, si su tamaño excede la "
            "disponibilidad de los lectores, una submuestra estratificada por región, clase y fuente. El tamaño se fija para que el "
            "intervalo de confianza del 95 % de la diferencia de AUC-ROC tenga una amplitud compatible con el margen de no "
            "inferioridad, siguiendo los métodos para estudios con varios lectores ⟦obuchowski1995⟧."),
 (407, 405, "Plan de análisis estadístico"),
 (407, 407, "El análisis se fija antes de evaluar el conjunto de prueba. El desenlace primario es el AUC-ROC de cada región "
            "(rodilla, cadera y mandíbula) en el conjunto de prueba interno. Para comparar el modelo con los especialistas se usa la "
            "prueba de DeLong para curvas ROC correlacionadas ⟦delong1988⟧ o, con varios lectores, el método de Obuchowski-Rockette "
            "⟦obuchowski1995⟧, y se declara no inferioridad si el límite inferior del intervalo de confianza del 95 % de la "
            "diferencia (modelo − especialistas) supera −0,05."),
 (407, 407, "La sensibilidad y la especificidad del modelo y de los especialistas sobre las mismas imágenes se comparan con la prueba "
            "de McNemar para proporciones pareadas ⟦mcnemar1947⟧. Las métricas se reportan con intervalos de confianza del 95 % "
            "por bootstrap agrupado ⟦efron1993⟧. Como se comparan varias arquitecturas en las tres regiones, el modelo de referencia para "
            "la hipótesis se fija con la validación cruzada antes de mirar la prueba, y las demás comparaciones se reportan como "
            "secundarias con corrección de Holm ⟦holm1979⟧."),
 (407, 407, "Se reportan además la calibración ⟦vancalster2019⟧, el desempeño por subgrupos (fuente y características de adquisición), la robustez "
            "ante perturbaciones controladas de contraste, ruido y rotación ⟦hendrycks2019⟧, la prueba externa y dos líneas base: "
            "un modelo que solo usa el tamaño, el brillo y el contraste de la imagen, como control negativo del atajo, y un "
            "clasificador clásico sobre descriptores de textura. El umbral de decisión de cada región se elige con la validación "
            "(índice de Youden) ⟦youden1950⟧ y no se modifica después de evaluar la prueba."),
 (407, 405, "Diseño de la comparación con especialistas"),
 (407, 407, "Participan como mínimo un especialista por región y, idealmente, dos o tres: radiólogos para rodilla y cadera, y "
            "odontólogos o radiólogos orales y maxilofaciales para mandíbula. Cada especialista lee de forma independiente, sin "
            "conocer la etiqueta ni la predicción del modelo, las mismas imágenes del conjunto de evaluación, presentadas en orden "
            "aleatorio y con la misma armonización que recibe el modelo."),
 (407, 407, "Para cada imagen se registra si presenta el hallazgo y la confianza del especialista en una escala de 1 a 5. Con dos o "
            "más lectores se mide la concordancia entre ellos con el coeficiente kappa ⟦cohen1960⟧, lo que conecta con la "
            "variabilidad entre observadores caracterizada en el objetivo específico 1. El análisis y el reporte de esta comparación "
            "siguen la guía STARD 2015 para estudios de exactitud diagnóstica ⟦bossuyt2015⟧."),
 (407, 405, "Normas de reporte y disponibilidad de datos y código"),
 (407, 407, "El documento final se acompaña de las listas de verificación CLAIM 2024 para inteligencia artificial en imágenes "
            "médicas ⟦tejani2024⟧, TRIPOD+AI para modelos de predicción ⟦collins2024⟧ y STARD 2015 para la comparación diagnóstica "
            "⟦bossuyt2015⟧, cada una con la página donde se cumple cada ítem. Los datos se documentan con una ficha de dataset "
            "⟦gebru2021⟧ y los modelos con una ficha de modelo ⟦mitchell2019⟧."),
 (407, 407, "El código, los cuadernos, las fichas y las sumas de verificación del corpus se publican en un repositorio con control "
            "de versiones. Las imágenes no se redistribuyen en el repositorio: se obtienen de sus fuentes originales respetando sus "
            "licencias, incluidas las que restringen el uso a fines no comerciales, y el corpus armonizado puede reconstruirse con el "
            "código publicado."),
 (407, 405, "Consideraciones éticas"),
 (407, 407, "El estudio usa radiografías anonimizadas de repositorios públicos, sin intervención sobre pacientes ni acceso a datos "
            "que permitan identificarlos, por lo que se clasifica como investigación sin riesgo según la Resolución 8430 de 1993 "
            "del Ministerio de Salud de Colombia ⟦res8430⟧. La participación de los especialistas como lectores se realiza con "
            "consentimiento informado y se somete a la revisión del comité de ética de la Universidad CESMAG antes de iniciar las "
            "lecturas. Se respetan las licencias y condiciones de uso de cada dataset y se citan sus fuentes."),
 (416, 416, "Además del equipo de la tabla, el investigador dispone de un segundo computador (AMD Ryzen 5 9600X, 32 GB de RAM y GPU "
            "AMD Radeon RX 9070 XT de 16 GB), que se usará para los entrenamientos de mayor costo computacional."),
]
BORRAR = {157, 159}
FIGS = {173: ("fig1_deep_learning.png", 6.2), 208: ("fig2_hallazgos.png", 5.6), 281: ("fig3_f1.png", 6.0), 297: ("fig4_crispdm.png", 4.6)}

# ====================================================================== textos finales y numeracion
CIT = re.compile(r"\[\d+\](?:\s*,?\s*\[\d+\])*")


def mapear(i, texto):
    def rep(m):
        keys = []
        for n in re.findall(r"\[(\d+)\]", m.group(0)):
            n = int(n)
            for k in OVR.get(i, {}).get(n, MAP[n]):
                if k not in keys:
                    keys.append(k)
        return "⟦%s⟧" % ",".join(keys) if keys else ""
    return re.sub(r"\s*⟦⟧", "", CIT.sub(rep, texto))


final, orden = {}, []
for i in range(433):
    if i in BORRAR:
        continue
    t = P[i].text
    nuevo = E.get(i)
    if nuevo is None and CIT.search(t):
        nuevo = mapear(i, t.strip())
    if nuevo is not None:
        final[i] = nuevo
    orden.append(nuevo if nuevo is not None else "")
    for a, _, txt in INS:
        if a == i:
            orden.append(txt)
NUM = {}
for t in orden:
    for grupo in re.findall(r"⟦(.*?)⟧", t):
        for k in grupo.split(","):
            if k not in NUM:
                NUM[k] = len(NUM) + 1
faltan = [k for k in NUM if k not in MANUAL and k not in M]
assert not faltan, faltan


def render(t):
    return re.sub(r"⟦(.*?)⟧", lambda m: "".join("[%d]" % NUM[k] for k in m.group(1).split(",")), t)


# ====================================================================== control de cambios
def nid():
    _id[0] += 1
    return str(_id[0])


def marca(tag):
    e = OxmlElement(tag)
    e.set(qn("w:id"), nid())
    e.set(qn("w:author"), AUTOR)
    e.set(qn("w:date"), FECHA)
    return e


def run_nuevo(rpr, texto):
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = texto
    r.append(t)
    return r


def runs_vivos(p):
    return [r for r in p.iter(qn("w:r")) if r.getparent().tag not in (qn("w:del"), qn("w:ins"))]


def borrar_runs(runs):
    for r in runs:
        de = marca("w:del")
        r.addprevious(de)
        de.append(r)
        for t in r.findall(qn("w:t")):
            t.tag = qn("w:delText")


def reemplazar(p, texto):
    runs = [r for r in runs_vivos(p) if r.find(qn("w:drawing")) is None]
    plantilla = next((r for r in runs if "".join(t.text or "" for t in r.findall(qn("w:t"))).strip()), runs[0] if runs else None)
    rpr = plantilla.find(qn("w:rPr")) if plantilla is not None else None
    borrar_runs(runs)
    ins = marca("w:ins")
    ins.append(run_nuevo(rpr, texto))
    p.append(ins)


def marcar_parrafo(p, tag):
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    rpr_p = ppr.find(qn("w:rPr"))
    if rpr_p is None:
        rpr_p = OxmlElement("w:rPr")
        ppr.append(rpr_p)
    rpr_p.insert(0, marca(tag))


def eliminar(p):
    borrar_runs(runs_vivos(p))
    marcar_parrafo(p, "w:del")


ULT = {}


def insertar(ancla_i, plantilla_p, texto, ancla_el=None):
    nuevo = copy.deepcopy(plantilla_p)
    for c in list(nuevo):
        if c.tag != qn("w:pPr"):
            nuevo.remove(c)
    if nuevo.find(qn("w:pPr")) is None:
        nuevo.insert(0, OxmlElement("w:pPr"))
    marcar_parrafo(nuevo, "w:ins")
    rpr = next((r.find(qn("w:rPr")) for r in plantilla_p.iter(qn("w:r")) if r.find(qn("w:rPr")) is not None), None)
    ins = marca("w:ins")
    ins.append(run_nuevo(rpr, texto))
    nuevo.append(ins)
    ancla = ancla_el if ancla_el is not None else ULT.get(ancla_i, P[ancla_i]._p)
    ancla.addnext(nuevo)
    ULT[ancla_i] = nuevo
    return nuevo


# figuras: se borra la imagen anterior y se inserta la propia
for i, (archivo, ancho_fig) in FIGS.items():
    p = P[i]._p
    viejo = next(r for r in p.iter(qn("w:r")) if r.find(qn("w:drawing")) is not None)
    ext = viejo.find(".//" + qn("wp:extent"))
    ancho = int(ext.get("cx")) / 914400
    tmp = d.add_paragraph()
    tmp.add_run().add_picture(os.path.join(SP, "fig_prop", archivo), width=Inches(ancho_fig))
    run_img = tmp._p.find(qn("w:r"))
    tmp._p.getparent().remove(tmp._p)
    borrar_runs([viejo])
    ins = marca("w:ins")
    ins.append(run_img)
    p.append(ins)

for i, t in final.items():
    if render(t) != P[i].text.strip():
        reemplazar(P[i]._p, render(t))
for i in BORRAR:
    eliminar(P[i]._p)
plantillas = {k: P[k]._p for k in (151, 156, 288, 289, 392, 405, 407, 416)}
for a, pl, t in INS:
    insertar(a, plantillas[pl], render(t))

# bibliografia: se borran las referencias antiguas y se insertan las verificadas
refs_viejas = [p for p in P[434:] if re.match(r"^\[\d+\]", p.text.strip())]
plantilla_ref = copy.deepcopy(refs_viejas[0]._p)
for p in refs_viejas:
    eliminar(p._p)
ancla = P[433]._p
for k, n in sorted(NUM.items(), key=lambda x: x[1]):
    ancla = insertar(433, plantilla_ref, "[%d]\t%s" % (n, ref_texto(k)), ancla_el=ancla)
d.save(DEST)
json.dump({"numeracion": NUM, "referencias": {k: ref_texto(k) for k in NUM}}, open(os.path.join(SP, "v3_referencias.json"), "w",
          encoding="utf-8"), ensure_ascii=False, indent=1)
print("Párrafos reemplazados:", sum(1 for i, t in final.items()), "| insertados:", len(INS), "| eliminados:", len(BORRAR),
      "| referencias:", len(NUM))
