"""Bitacora OE2: completa la Actividad 13 (tercera iteracion, formacion del pipeline) con el corpus v3 por capas, la
validacion cruzada de las tres capas, la ampliacion de negativos de mandibula, la medicion de armonizacion comun y el
ajuste de la capa 3. Solo validacion cruzada; umbral fijo de 0,5. Inserta antes de la redaccion formal y renumera sus
Figuras 52-55 a 56-59. Las leyendas son texto (sin campos SEQ).
Uso: python a13_pipeline_bitacora.py <Bitacora_OE2.docx> <carpeta_datos> <carpeta_respaldo>
<carpeta_datos> tiene datos.json y figuras/ (generados con datos_pipeline.py)."""
import os, re, sys, json, shutil
import docx
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

sys.stdout.reconfigure(encoding="utf-8")
F, SP, RESP = sys.argv[1:4]
IMGDIR = "figuras"
shutil.copy(F, os.path.join(RESP, "Bitacora_OE2_respaldo_antes_pipeline.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Corpus v3 por capas") for p in d.paragraphs), "ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 55, N_FIG
exec(open(os.path.join(os.path.dirname(__file__), "..", "05_modelo_unificado_y_documentos", "a11_utils.py"),
          encoding="utf-8").read())
num[0] = 51  # las figuras nuevas van antes de la redaccion formal: 52-55
X = json.load(open(os.path.join(SP, "datos.json"), encoding="utf-8"))
NOMB = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
        "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI", "ensamble": "Ensamble"}
ARQ = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def n(x):
    return format(int(x), ",").replace(",", " ")


def I(text):
    p = d.add_paragraph(style="Normal")
    r = p.add_run("Interpretación. ")
    r.bold = True
    p.add_run(text)


def rk(capa, modelo):
    return next(r for r in X["ranking"] if r["capa"] == capa and r["modelo"] == modelo)


def aj(region, fuente, variante, modelo):
    return next(r for r in X["ajuste"] if r["region"] == region and r["fuente"] == fuente and r["variante"] == variante
                and r["modelo"] == modelo)


# ---------- renumerar 52-55 -> 56-59 en la redaccion formal (antes de insertar) ----------
idx_red = next(i for i, p in enumerate(d.paragraphs) if p.text.startswith("Redacción formal del objetivo específico 2"))
cambios = 0
for p in d.paragraphs[idx_red:]:
    for r in p.runs:
        nuevo = re.sub(r"(Figuras? )(5[2-5])\b", lambda m: m.group(1) + str(int(m.group(2)) + 4), r.text)
        if nuevo != r.text:
            assert "fldChar" not in r._r.xml and "instrText" not in r._r.xml
            cambios += 1
            r.text = nuevo
print("runs renumerados:", cambios)

# ---------- el procedimiento ya no se queda en el paso 1 ----------
proc = next(p for p in d.paragraphs if "En esta entrada registramos el paso 1." in p.text)
r = next(r for r in proc.runs if "En esta entrada registramos el paso 1." in r.text)
assert "fldChar" not in r._r.xml
r.text = r.text.replace("En esta entrada registramos el paso 1.", "Registramos primero el paso 1 y después los pasos 2 a 4, "
                        "con tres pruebas que hicimos para mejorar la capa 3.")

# ---------- datos ----------
c1 = {(f["region_pipeline"], f["etiqueta_capa1"]): f for f in X["c1"]}
c3 = {(f["region_pipeline"], f["hallazgo_capa3"]): f for f in X["c3"]}
EV, PR, PE = "entrenamiento + validación", "prueba", "prueba externa"
T = X["tiempos"]["modelos"]
SD = X["sd"]
AMP = {f["modelo"]: f for f in X["ampliada"]}
ARM = {f["receta"]: f for f in X["armon"]}

marca = len(d.element.body) - 1  # el ultimo elemento es sectPr

# ================= 1. Corpus v3 por capas =================
H("Corpus v3 por capas", 3)
B("Qué cambia. ", "El corpus v3 suma a las radiografías del modelo unificado las fuentes nuevas y le da a cada placa la "
  "etiqueta de cada capa: válida o anomalía (capa 1); rodilla, cadera, mandíbula u otra región (capa 2), y normal o "
  "hallazgo dentro de su región (capa 3). Las particiones son las del corpus anterior y las placas nuevas se reparten por "
  "grupo (paciente o grupo de copias), así que ninguna placa de prueba se usa para entrenar ni para elegir modelos.")
B("Entrada de cada capa. ", "Las capas 1 y 2 todavía no saben la región, así que todas las placas entran con la misma "
  "armonización (G0 + I0) en un cuadrado de 512 píxeles. La capa 3 usa la armonización de su región elegida en la "
  "Actividad 8: G0 + I0 en rodilla y cadera, y G3 + I1 en mandíbula.")
Pn("Placas por capa y partición (entrenamiento y validación forman los pliegues de la validación cruzada; la prueba y la "
   "prueba externa siguen cerradas):")
filas = []
for reg, nom in (("rodilla", "Rodilla"), ("cadera", "Cadera"), ("mandibula", "Mandíbula"), ("otra", "Otra región")):
    v, a = c1[(reg, "valida")], c1[(reg, "anomalia")]
    h = c3.get((reg, "1")); o = c3.get((reg, "0"))
    filas.append([nom, n(v[EV]), n(a[EV]), n(o[EV]) if o else "—", n(h[EV]) if h else "—",
                  "%s / %s" % (n(v[PR] + a[PR]), n(v[PE] + a[PE]))])
filas.append(["Total", n(sum(c1[(r_, "valida")][EV] for r_ in ("rodilla", "cadera", "mandibula", "otra"))),
              n(sum(c1[(r_, "anomalia")][EV] for r_ in ("rodilla", "cadera", "mandibula", "otra"))),
              n(sum(f[EV] for f in X["c3"] if f["hallazgo_capa3"] == "0")),
              n(sum(f[EV] for f in X["c3"] if f["hallazgo_capa3"] == "1")),
              "%s / %s" % (n(sum(f[PR] for f in X["c1"])), n(sum(f[PE] for f in X["c1"])))])
tabla(["Región", "Válidas (capas 1 y 2)", "Anomalías (capa 1)", "Normales (capa 3)", "Hallazgos (capa 3)",
       "Prueba / prueba externa"], filas, [1500, 1500, 1400, 1400, 1400, 2100], size=9, negritas=(4,))
B("Fuentes de la capa 3. ", "En entrenamiento y validación la rodilla viene solo de Zenodo (431 normales y 603 "
  "hallazgos) y la mandíbula solo de Cluj-Napoca (52 normales y 611 con lesión ósea). La cadera mezcla dos fuentes con "
  "proporciones opuestas: FracAtlas aporta 192 normales y 19 fracturas, y PelviXNet 36 normales y 74 fracturas.")

# ================= 2. Entrenamiento y validación cruzada de las tres capas =================
H("Entrenamiento de las tres capas", 3)
B("Protocolo. ", "Las seis arquitecturas de la Actividad 10 con la tasa de aprendizaje y las épocas de la Actividad 12, "
  "pesos de muestreo por clase y fuente (y por región en la capa 1) y el aumento de datos de la Actividad 8. Una capa por "
  "notebook (capa1Anomalia, capa2Region y capa3Hallazgo), corridos en la RX 9070 XT en el orden 3, 2 y 1.")
B("Validación cruzada. ", "Cinco pliegues por grupo sobre entrenamiento y validación, estratificados por clase y fuente, "
  "con semillas 2026 a 2030. Reunimos las predicciones fuera de pliegue de los cinco pliegues y medimos con el umbral fijo "
  "de 0,5. Con esto comparamos arquitecturas; la elección final de cada capa queda para la revisión de los resultados.")
B("Modelos finales. ", "Por arquitectura entrenamos tres modelos con todo entrenamiento y validación (semillas 42, 43 y "
  "44). Guardamos sus pesos para el pipeline y sus probabilidades de prueba para el objetivo específico 3, sin calcular "
  "métricas de prueba.")
H("Resultados", 3)
Pn("Exactitud balanceada de la validación cruzada por arquitectura (en la capa 2, media de la sensibilidad de las cuatro "
   "regiones):")
cols = ["capa1", "capa2", "capa3_rodilla", "capa3_cadera", "capa3_cadera_pelvixnet", "capa3_mandibula"]
filas = []
for a in ARQ + ["ensamble"]:
    filas.append([NOMB[a]] + [c(rk(k, a)["bal"]) for k in cols])
tabla(["Arquitectura", "Capa 1: anomalía", "Capa 2: región", "Capa 3: rodilla", "Capa 3: cadera", "Cadera, solo PelviXNet",
       "Capa 3: mandíbula"], filas, [1700, 1250, 1250, 1250, 1250, 1300, 1300], size=9, negritas=(6,))
Pn("Las tres mejores arquitecturas de cada capa según la exactitud balanceada, con la sensibilidad y la especificidad "
   "(en la capa 2, la sensibilidad de la región con menos aciertos):")
top = []
for k, nom in (("capa1", "Capa 1: anomalía"), ("capa2", "Capa 2: región"), ("capa3_rodilla", "Capa 3: rodilla"),
               ("capa3_cadera", "Capa 3: cadera"), ("capa3_mandibula", "Capa 3: mandíbula")):
    rr = sorted([rk(k, a) for a in ARQ], key=lambda r_: (-r_["bal"], -r_["auc"]))[:3]
    if k == "capa2":
        det = ["%s (%s; mín. %s)" % (NOMB[r_["modelo"]], c(r_["bal"]), c(min(r_["rec_rodilla"], r_["rec_cadera"],
               r_["rec_mandibula"], r_["rec_otra"]))) for r_ in rr]
    else:
        det = ["%s (%s; %s / %s)" % (NOMB[r_["modelo"]], c(r_["bal"]), c(r_["sens"]), c(r_["esp"])) for r_ in rr]
    top.append([nom] + det)
tabla(["Capa", "Primera", "Segunda", "Tercera"], top, [1700, 2600, 2550, 2550], size=8.5)

figura("p_exactitud_capas.png", "Exactitud balanceada de la validación cruzada por capa y arquitectura (predicciones "
       "fuera de pliegue, umbral 0,5); la barra de error es la desviación estándar entre los cinco pliegues. Fuente: "
       "capa1Anomalia, capa2Region y capa3Hallazgo.", 6.5)
I("Las capas 1 y 2 funcionan casi sin error: la anomalía se separa con %s a %s y la región con %s a %s, y las seis "
  "arquitecturas quedan a menos de 0,04 entre sí. La dificultad está en la capa 3. Rodilla y cadera quedan entre 0,82 y "
  "0,90, y mandíbula entre %s y %s. En cadera y mandíbula la barra de error es amplia porque cada pliegue tiene pocas "
  "normales (unas 45 en cadera y 10 en mandíbula), así que una diferencia de 0,01 o 0,02 entre arquitecturas no las "
  "ordena. Swin-T está entre las tres primeras en todas las capas y es la primera en las tres regiones de la capa 3." % (
      c(min(rk("capa1", a)["bal"] for a in ARQ)), c(max(rk("capa1", a)["bal"] for a in ARQ)),
      c(min(rk("capa2", a)["bal"] for a in ARQ)), c(max(rk("capa2", a)["bal"] for a in ARQ)),
      c(min(rk("capa3_mandibula", a)["bal"] for a in ARQ)), c(max(rk("capa3_mandibula", a)["bal"] for a in ARQ))))

figura("p_sens_esp_capa3.png", "Sensibilidad frente a 1 − especificidad de la capa 3 con el umbral 0,5, por región y "
       "arquitectura; la estrella es el promedio de las seis. Fuente: capa3Hallazgo.", 6.5)
I("Cuanto más arriba y a la izquierda, mejor. En rodilla y en cadera con todas las fuentes, los modelos se agrupan con "
  "sensibilidad de 0,80 a 0,94 y especificidad de 0,78 a 0,93. Al mirar solo PelviXNet, la especificidad de cadera baja "
  "a %s a %s: casi todas las normales de cadera son de FracAtlas, y las 36 de PelviXNet, la fuente con más fracturas, son "
  "las que el modelo confunde. En mandíbula todos los modelos marcan casi todo como lesión (sensibilidad de %s a %s, "
  "especificidad de %s a %s): con 52 normales frente a 611 lesiones, el umbral 0,5 queda corrido hacia la clase "
  "mayoritaria aunque el AUC-ROC sea de %s a %s." % (
      c(min(rk("capa3_cadera_pelvixnet", a)["esp"] for a in ARQ)), c(max(rk("capa3_cadera_pelvixnet", a)["esp"] for a in ARQ)),
      c(min(rk("capa3_mandibula", a)["sens"] for a in ARQ)), c(max(rk("capa3_mandibula", a)["sens"] for a in ARQ)),
      c(min(rk("capa3_mandibula", a)["esp"] for a in ARQ)), c(max(rk("capa3_mandibula", a)["esp"] for a in ARQ)),
      c(min(rk("capa3_mandibula", a)["auc"] for a in ARQ)), c(max(rk("capa3_mandibula", a)["auc"] for a in ARQ))))

Pn("Costo por arquitectura (predicción y memoria medidas en la RTX 3050 con %d imágenes; entrenamiento, media de los "
   "pliegues en la RX 9070 XT):" % X["tiempos"]["n_med"])
filas = [[NOMB[a], c(T[a]["ms_img_prediccion"], 1), c(T[a]["gb_memoria"], 1), c(SD["capa1"][a]["min"], 1),
          c(SD["capa2"][a]["min"], 1), c(SD["capa3_rodilla"][a]["min"] + SD["capa3_cadera"][a]["min"]
                                         + SD["capa3_mandibula"][a]["min"], 1)] for a in ARQ]
tabla(["Arquitectura", "Predicción (ms por imagen)", "Memoria (GB)", "Entrenar capa 1 (min)", "Entrenar capa 2 (min)",
       "Entrenar capa 3, tres regiones (min)"], filas, [1700, 1600, 1200, 1500, 1500, 1800], size=9)

# ================= 3. Negativos ampliados en mandíbula =================
H("Prueba 1: más normales en mandíbula", 3)
B("Pregunta. ", "La capa 3 de mandíbula tiene 52 normales frente a 611 lesiones. ¿Mejora si le damos más normales?")
B("Datos agregados. ", "Tomamos 322 placas de Cluj-Napoca sin lesión ósea que el corpus v3 no incluía "
  "(tesis_corpus/v3_ext_mandibula, sin modificar el corpus v3). En mandíbula, normal significa sin periodontitis apical "
  "ni reabsorción ósea; la placa puede tener caries, dientes impactados, fragmentos radiculares o restauraciones, porque "
  "el modelo no evalúa esas condiciones. Sumamos solo las 231 de entrenamiento y validación (190 y 41); las 40 de prueba "
  "y las 51 de prueba externa no se usan.")
B("Procedimiento. ", "Notebook capa3MandibulaAmpliada: la misma validación cruzada de la capa 3 con las seis "
  "arquitecturas. Para comparar con la corrida anterior medimos sobre las mismas 663 placas originales; las 231 agregadas "
  "se miden aparte.")
Pn("Resultado en las 663 placas originales (umbral 0,5 para sensibilidad y especificidad):")
filas = [[NOMB[a], c(AMP[a]["auc_ref"]), c(AMP[a]["auc_amp"]), "%s / %s" % (c(AMP[a]["sens_ref"]), c(AMP[a]["esp_ref"])),
          "%s / %s" % (c(AMP[a]["sens_amp"]), c(AMP[a]["esp_amp"])), c(AMP[a]["esp_agregadas"])] for a in ARQ + ["ensamble"]]
tabla(["Arquitectura", "AUC-ROC antes", "AUC-ROC con más normales", "Sens. / esp. antes", "Sens. / esp. con más normales",
       "Esp. en las agregadas"], filas, [1700, 1300, 1600, 1600, 1800, 1400], size=9, negritas=(6,))
B("Resultado. ", "El AUC-ROC baja en las seis arquitecturas (el promedio de las seis, de %s a %s). La especificidad con "
  "el umbral 0,5 sube (de %s a %s) y la sensibilidad baja (de %s a %s), pero eso es el efecto de cambiar la proporción de "
  "clases: el modelo se vuelve menos propenso a decir lesión, no distingue mejor. Lo medimos con el AUC-ROC porque no "
  "depende del umbral." % (c(AMP["ensamble"]["auc_ref"]), c(AMP["ensamble"]["auc_amp"]), c(AMP["ensamble"]["esp_ref"]),
                            c(AMP["ensamble"]["esp_amp"]), c(AMP["ensamble"]["sens_ref"]), c(AMP["ensamble"]["sens_amp"])))
B("Decisión. ", "Descartamos la ampliación y mantenemos el corpus v3: con más normales el modelo no separa mejor las "
  "lesiones de las normales originales. No comprobamos la causa; una posibilidad es que las normales agregadas no se "
  "parezcan a las originales.")

# ================= 4. Armonización común entre regiones =================
H("Prueba 2: armonización común entre regiones", 3)
B("Pregunta. ", "La Actividad 6 eligió la armonización dentro de cada región. Si las tres regiones usaran la misma receta "
  "de intensidad, ¿se conserva la señal diagnóstica y baja la diferencia entre regiones y fuentes?")
B("Recetas. ", "I0 (reescala lineal por imagen), I2 (ecualización de histograma sobre el contenido), I4c (Nyúl-Udupa con "
  "una sola escala para las tres regiones, ajustada con entrenamiento) e I5 (z-score por imagen recortado a ±3). Las "
  "recetas C usan la placa completa en todas las regiones; las M conservan el recorte dental G3 en la capa 3 de "
  "mandíbula. Ninguna necesita conocer la fuente de la placa.")
B("Procedimiento. ", "Notebook armonizacionComun, sin entrenar modelos y sin usar la prueba: sondas lineales sobre "
  "DenseNet121-XRay y ResNet34-OAI congelados, como en la Actividad 6, para la señal de hallazgo por región y fuente, la "
  "anomalía (capa 1), la región (capa 2) y la huella de fuente, más la distancia de Wasserstein entre las intensidades de "
  "las regiones y de las fuentes.")
B("Regla fijada antes de medir. ", "Una receta es admisible si ninguna señal ni control baja más de 0,02 frente a la "
  "receta actual, salvo que su IC95 alcance todavía el valor actual. Entre las admisibles gana la de menor huella. Si "
  "ninguna es admisible, se mantiene la actual.")
filas = []
for k in ("actual", "C_I0", "C_I2", "C_I4c", "C_I5", "M_I2", "M_I4c", "M_I5"):
    f = ARM[k]
    caida = "Referencia" if k == "actual" else (f["caidas"].split(";")[0].replace("hallazgo ", "").replace(" / ", ", ")
                                                .replace("cluj_mandibula", "mandíbula").replace("zenodo_rodilla", "rodilla")
                                                .replace("capa 1: anomalia", "anomalía").replace("->", "→").replace(".", ","))
    filas.append([k if k != "actual" else "Actual", c(f["huella_media"]), c(f["dist_regiones"], 1), c(f["dist_fuentes"], 1),
                  "—" if k == "actual" else "No", caida])
tabla(["Receta", "Huella media", "Distancia entre regiones", "Distancia entre fuentes", "Admisible",
       "Primera señal que cae más de 0,02"], filas, [1100, 1100, 1300, 1300, 1000, 3600], size=8.5, negritas=(0,))
figura("p_armonizacion_mosaico.png", "La misma placa de cada fuente con las recetas comunes C_I0, C_I2, C_I4c y C_I5, y "
       "con M_I2 en mandíbula (recorte dental). Fuente: armonizacionComun.", 6.0)
I("La ecualización (I2) y Nyúl-Udupa (I4c) igualan el brillo de las regiones: la distancia entre regiones baja de %s a "
  "cerca de 1,4 y la de fuentes de %s a 2 a 3,5. Pero la huella de fuente no cambia (%s con la receta actual y %s con "
  "las comunes), y cada receta común hace caer alguna señal: casi siempre la lesión de mandíbula, que pierde entre 0,05 y "
  "0,08, y en algunas la rodilla o la anomalía. Que todas se vean parecidas no quita lo que delata a la fuente y sí "
  "quita parte del detalle que necesita la mandíbula. Ninguna receta es admisible y mantenemos la armonización actual." % (
      c(ARM["actual"]["dist_regiones"], 1), c(ARM["actual"]["dist_fuentes"], 1), c(ARM["actual"]["huella_media"]),
      c(ARM["C_I2"]["huella_media"])))

# ================= 5. Ajuste de la capa 3 =================
H("Prueba 3: ajuste de la capa 3 en cadera y mandíbula", 3)
B("Pregunta. ", "La capa 3 es la que limita el pipeline, sobre todo por la especificidad en cadera (PelviXNet) y en "
  "mandíbula. ¿Mejora con regularización o con más resolución, sin cambiar los datos?")
B("Variantes. ", "Una lista cerrada fijada antes de correr: reg (suavizado de etiquetas 0,1, mixup con alfa 0,2 y weight "
  "decay 0,01, a 512 píxeles) en cadera y mandíbula; res (768 píxeles) y res_reg (768 píxeles con la regularización) solo "
  "en cadera, porque PelviXNet está armonizada a 1 024 píxeles y Cluj a 615, y subir mandíbula exigiría otra "
  "armonización.")
B("Procedimiento. ", "Notebook capa3Ajuste: las seis arquitecturas, los mismos pliegues y semillas de la capa 3 para "
  "comparar de forma pareada, 120 corridas solo de validación cruzada en la RX 9070 XT. Una corrida (EfficientNet-B3, "
  "pliegue 0) se cortó por un error de la librería de convoluciones de la GPU y la volvimos a lanzar sin cambios.")
filas = []
for v, nom in (("referencia", "Referencia"), ("reg", "reg"), ("res", "res (768)"), ("res_reg", "res_reg (768)")):
    fila = [nom]
    for r_, f_ in (("cadera", "todas"), ("cadera", "pelvixnet"), ("mandibula", "todas")):
        try:
            e = aj(r_, f_, v, "ensamble"); s = aj(r_, f_, v, "swin_t")
            fila += [c(e["auc"]), "%s / %s" % (c(s["sens_05"]), c(s["esp_05"]))]
        except StopIteration:
            fila += ["—", "—"]
    filas.append(fila)
tabla(["Variante", "Cadera: AUC promedio", "Cadera: Swin-T sens. / esp.", "PelviXNet: AUC promedio",
       "PelviXNet: Swin-T sens. / esp.", "Mandíbula: AUC promedio", "Mandíbula: Swin-T sens. / esp."], filas,
      [1300, 1200, 1450, 1250, 1450, 1250, 1450], size=8.5, negritas=(0,))
figura("p_ajuste_auc.png", "AUC-ROC de la validación cruzada por variante y arquitectura en cadera (todas las fuentes y "
       "solo PelviXNet) y en mandíbula; la estrella es el promedio de las seis. Fuente: capa3Ajuste.", 6.5)
I("Subir a 768 píxeles empeora casi todas las arquitecturas en cadera (promedio de %s a %s, y en PelviXNet de %s a %s), "
  "con o sin regularización. La regularización a 512 deja la cadera prácticamente igual (%s con todas las fuentes y %s "
  "en PelviXNet); algunas arquitecturas suben en PelviXNet (ResNet34-OAI de %s a %s, VGG19-BN de %s a %s) y otras bajan, "
  "y con 36 normales cada normal mueve casi 3 puntos de especificidad, así que no distinguimos esas diferencias del azar. "
  "En mandíbula la regularización baja el promedio de %s a %s. Ninguna variante supera a la referencia: mantenemos la "
  "configuración de la capa 3." % (
      c(aj("cadera", "todas", "referencia", "ensamble")["auc"]), c(aj("cadera", "todas", "res", "ensamble")["auc"]),
      c(aj("cadera", "pelvixnet", "referencia", "ensamble")["auc"]), c(aj("cadera", "pelvixnet", "res", "ensamble")["auc"]),
      c(aj("cadera", "todas", "reg", "ensamble")["auc"]), c(aj("cadera", "pelvixnet", "reg", "ensamble")["auc"]),
      c(aj("cadera", "pelvixnet", "referencia", "resnet34_oai")["auc"]), c(aj("cadera", "pelvixnet", "reg", "resnet34_oai")["auc"]),
      c(aj("cadera", "pelvixnet", "referencia", "vgg19_bn")["auc"]), c(aj("cadera", "pelvixnet", "reg", "vgg19_bn")["auc"]),
      c(aj("mandibula", "todas", "referencia", "ensamble")["auc"]), c(aj("mandibula", "todas", "reg", "ensamble")["auc"])))

# ================= Observaciones =================
H("Observaciones", 3)
B("Capas 1 y 2 resueltas. ", "La anomalía y la región se reconocen con exactitud balanceada de 0,92 a 0,99 con cualquier "
  "arquitectura; las dos primeras capas casi no restan desempeño al pipeline.")
B("Swin-T, la más estable. ", "Está entre las tres primeras en todas las capas y es la primera en las cuatro mediciones "
  "de la capa 3. El promedio de las seis arquitecturas mejora poco a la mejor (en rodilla de 0,868 a 0,877) y cuesta "
  "seis veces más.")
B("El límite está en los datos. ", "Las tres pruebas para mejorar la capa 3 (más normales, otra armonización y otros "
  "hiperparámetros) no superan a la configuración de referencia. Lo que limita es la composición del corpus: pocas "
  "normales en mandíbula y, en cadera, normales que vienen casi todas de una fuente y fracturas de otra, con la fuente "
  "todavía reconocible en la imagen.")
B("Mandíbula. ", "Con el umbral 0,5 la especificidad queda entre 0,04 y 0,25 aunque el AUC-ROC llegue a 0,80: el modelo "
  "ordena las placas mejor que el azar, pero el umbral fijo no separa bien las dos clases con esta proporción.")
B("Pruebas descartadas. ", "Registramos las tres pruebas aunque no mejoran: muestran que la configuración de referencia "
  "no se eligió por falta de alternativas.")
B("Prueba cerrada. ", "Todas las cifras son de validación cruzada. Las probabilidades de prueba de los modelos finales "
  "están guardadas y se evalúan en el objetivo específico 3.")

# ---------- mover la seccion antes de la redaccion formal ----------
body = d.element.body
nuevos = list(body)[marca:-1]
red = next(p for p in d.paragraphs if p.text.startswith("Redacción formal del objetivo específico 2"))
for el in nuevos:
    red._p.addprevious(el)
d.save(F)

d = docx.Document(F)
figs = [int(m.group(1)) for p in d.paragraphs for m in [re.match(r"Figura (\d+)\. ", p.text)] if m]
assert figs == list(range(1, 60)), figs
print("elementos movidos:", len(nuevos), "| figuras:", figs[-9:])
