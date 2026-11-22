"""Agrega la Actividad 12 a Bitacora_OE2.docx."""
import sys, os, json, shutil, docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
IMGDIR = "a12img"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_A12.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 12") for p in d.paragraphs), "La Actividad 12 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 28, N_FIG
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())

A12 = r"G:/Mi unidad/tesis_modelos/a12"
RA = pd.read_csv(os.path.join(A12, "expA_resultados.csv"))
DA = pd.read_csv(os.path.join(A12, "expA_decision.csv")).set_index("condicion")
RB = pd.read_csv(os.path.join(A12, "expB_resultados.csv"))
PROTO = json.load(open(os.path.join(A12, "protocolo_a12.json"), encoding="utf-8"))
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def tasa(lr):
    return "1e-4" if abs(lr - 1e-4) < 1e-9 else "3e-5"


H("Actividad 12 — Protocolo de entrenamiento", 2)
B("Propósito. ", "Fijar, antes de entrenar los modelos definitivos, cómo se entrena cada uno: lo que ya venía de las "
  "actividades anteriores y lo que faltaba decidir, el aumento de datos en rodilla y la tasa de aprendizaje y el número "
  "de épocas de cada modelo. Solo se usa la validación; la prueba y la prueba externa quedan para la evaluación.")
B("Procedimiento. ", "El código de entrenamiento se reunió en el módulo entrenamiento.py, el mismo que usará la "
  "Actividad 13, para que el protocolo aprobado sea exactamente el que se aplica. Con el notebook protocoloEntrenamiento "
  "se corrieron dos experimentos sobre la osteoporosis, con un modelo por tarea (Actividad 11), en la GPU local "
  "(RTX 3050 de 6 GB) en unas 5,5 horas.")
B("Parte ya fijada. ", "Imagen armonizada en un cuadrado de 512 píxeles con relleno; normalización de ImageNet, salvo el "
  "ResNet34-OAI, que recibe el preprocesado de su repositorio original (recorte de 448 píxeles); solo se reemplaza la última "
  "capa, con una cabeza lineal y dropout de 0,2 (en VGG19-BN, sobre el promedio global de la última capa convolucional); "
  "AdamW con calentamiento y coseno, la cabeza con diez veces la tasa del backbone y decaimiento de 1e-4; precisión mixta "
  "con la protección contra desbordes de la Actividad 11; lotes de 8 imágenes; muestreo con los pesos del corpus; aumento "
  "suave en cadera y moderado en mandíbula (Actividad 8); se reporta la última época, sin elegir la mejor.")
B("Exp. A — Aumento en rodilla. ", "Pendiente desde la Actividad 8, donde se evaluó con modelos congelados. Tres "
  "condiciones: sin aumento, suave sin espejo y suave con espejo (giro de ±5°, escala y desplazamiento de ±5 %, brillo y "
  "contraste de ±5 %, gamma de 0,95 a 1,05). ResNet50 y EfficientNet-B3, semillas 42 y 43, 15 épocas, tasa 1e-4. Regla, "
  "fijada antes de correr: se mantiene sin aumento salvo que otra condición mejore la osteoporosis en más de 0,02 (promedio "
  "sobre modelos y semillas) con un IC95 pareado que no alcance a sin aumento.")
B("Exp. B — Tasa de aprendizaje y épocas. ", "Los seis modelos, tasas del backbone de 1e-4 y 3e-5, 25 épocas, semilla 42, "
  "con el aumento de rodilla elegido en el Exp. A. Regla por modelo: la tasa con mayor exactitud media en las últimas cinco "
  "épocas (premia la estabilidad, no un pico); las épocas, la primera en que la curva suavizada (media móvil de tres épocas) "
  "llega a 0,01 de su máximo, redondeada hacia arriba a múltiplo de 5 y con un mínimo de 15.")

H("Resultados", 3)
Pn("Exp. A — exactitud balanceada de osteoporosis en validación:")
filas = []
for arq in ("resnet50", "efficientnet_b3"):
    for s in (42, 43):
        u = RA[(RA.modelo == arq) & (RA.semilla == s)].set_index("condicion")["exactitud"]
        filas.append(["%s, semilla %d" % (NOMBRE[arq], s), c(u["sin"]), c(u["suave_sin_espejo"]), c(u["suave"])])
filas.append(["Diferencia media frente a sin aumento [IC95]", "—",
              "%s [%s; %s]" % (c(DA.loc["suave_sin_espejo", "diferencia"]), c(DA.loc["suave_sin_espejo", "ic_inf"]), c(DA.loc["suave_sin_espejo", "ic_sup"])),
              "+%s [%s; %s]" % (c(DA.loc["suave", "diferencia"]), c(DA.loc["suave", "ic_inf"]), c(DA.loc["suave", "ic_sup"]))])
tabla(["Modelo", "Sin aumento", "Suave sin espejo", "Suave con espejo"], filas, [3300, 1800, 2100, 2100], size=9, negritas=(4,))
B("Rodilla sin aumento. ", "El aumento suave con espejo mejora la osteoporosis en las cuatro corridas, pero poco: +0,016 en "
  "promedio, con un IC95 que incluye el cero, por debajo del margen de 0,02. Sin espejo no cambia nada (−0,001). Se mantiene "
  "sin aumento, como en la Actividad 8.")
Pn("Exp. B — exactitud balanceada de osteoporosis en validación con cada tasa (media de las últimas cinco épocas) y "
   "protocolo elegido:")
filas, neg = [], []
for arq in PROTO["modelos"]:
    u = RB[RB.modelo == arq].set_index("lr")
    p = PROTO["modelos"][arq]
    filas.append([NOMBRE[arq], c(u.loc[1e-4, "media_ult5"]) if 1e-4 in u.index else "", c(u.loc[3e-5, "media_ult5"]),
                  tasa(p["lr"]), "%d (meseta en la %d)" % (p["epocas"], p["epoca_meseta"]),
                  c(u.loc[p["lr"], "minutos"] / 25 * p["epocas"], 0).replace(",0", "")])
tabla(["Modelo", "Tasa 1e-4", "Tasa 3e-5", "Tasa elegida", "Épocas", "Minutos estimados por corrida"], filas,
      [1900, 1300, 1300, 1400, 2000, 1400], size=9)
B("Tasa. ", "Cinco modelos rinden mejor con 1e-4; Swin-T, el único transformer, con 3e-5 (0,841 frente a 0,821), como es "
  "habitual en esta familia. En VGG19-BN las dos tasas quedan prácticamente empatadas (0,826 y 0,825).")
B("Épocas. ", "ResNet50, DenseNet121, Swin-T y ResNet34-OAI alcanzan su meseta antes de la época 15 y quedan en el mínimo de "
  "15; VGG19-BN y EfficientNet-B3, que mejoran más despacio, en 20.")
B("Nivel alcanzado. ", "Con su protocolo, los seis modelos se estabilizan entre 0,826 y 0,863 de exactitud balanceada en la "
  "osteoporosis; las diferencias entre ellos son pequeñas frente a la variación entre épocas y semillas.")
figura("a12_expA.png", "Exp. A: exactitud balanceada de osteoporosis en validación (IC95) por condición de aumento, modelo y "
       "semilla. Fuente: protocoloEntrenamiento.", 6.3)
figura("a12_expB.png", "Exp. B: exactitud de osteoporosis en validación por época con cada tasa de aprendizaje (línea "
       "gruesa: media móvil de tres épocas; línea discontinua: épocas elegidas). Fuente: protocoloEntrenamiento.", 6.5)
Pn("Protocolo para la Actividad 13 (protocolo_a12.json):")
tabla(["Elemento", "Valor"], [
    ["Entrada", "Cuadrado de 512 píxeles con relleno; ImageNet (ResNet34-OAI: preprocesado nativo, recorte de 448)"],
    ["Optimización", "AdamW; calentamiento lineal (5 % de los pasos, máximo 200) y coseno; cabeza con 10 veces la tasa; "
                     "decaimiento 1e-4; lotes de 8; precisión mixta con protección contra desbordes"],
    ["Tasa y épocas", "; ".join("%s %s / %d" % (NOMBRE[a], tasa(p["lr"]), p["epocas"]) for a, p in PROTO["modelos"].items())],
    ["Aumento", "Rodilla sin aumento; cadera suave; mandíbula moderada"],
    ["Muestreo y selección", "Pesos de muestreo del corpus; se reporta la última época"],
    ["Semillas", "42, 43 y 44 (osteoporosis, cadera y mandíbula); 42 (grado KL)"],
], [2300, 7000], size=9)

H("Observaciones", 3)
B("Espejo en rodilla. ", "Con modelos ajustados, el espejo izquierda-derecha, si acaso, ayuda: es la única condición con una "
  "tendencia favorable. En la Actividad 8, con modelos congelados, el espejo había bajado el grado KL; un modelo que se "
  "ajusta aprende a reconocer las rodillas espejadas. La mejora es menor que el margen fijado y la decisión se mantiene.")
B("Uso de la validación. ", "La tasa y las épocas se eligieron con la validación, por lo que la exactitud de validación de "
  "los modelos finales es algo optimista. La evaluación de la Actividad 14 y la del OE3 se hacen con la prueba y la prueba "
  "externa, que no se usaron en ninguna decisión.")
B("Duración del entrenamiento. ", "Al elegir menos épocas que las 25 del experimento, el coseno de la tasa se recorre más "
  "rápido. La regla toma la meseta de la curva de 25 épocas como aproximación; las curvas de la Actividad 13 permitirán "
  "comprobar que los modelos llegan a la misma zona de rendimiento.")
B("Estabilidad. ", "En las 24 corridas no se omitió ningún paso por desbordes de la precisión mixta.")
d.save(F)
print("Actividad 12 agregada | figuras:", num[0], "| imagenes en el documento:", len(docx.Document(F).inline_shapes))
