"""Agrega la Actividad 13 a Bitacora_OE2.docx."""
import sys, os, json, shutil, docx
import pandas as pd
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = sys.argv[1]
IMGDIR = "a13img"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_A13.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 13") for p in d.paragraphs), "La Actividad 13 ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 30, N_FIG
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())

R = pd.read_csv(r"G:/Mi unidad/tesis_modelos/a13/a13_resultados_validacion.csv")
assert len(R) == 78 and set(R["pc"]) == {"TORRE"}
PROTO = json.load(open(r"G:/Mi unidad/tesis_modelos/a12/protocolo_a12.json", encoding="utf-8"))["modelos"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
ORDEN = list(PROTO)
ACC = pd.read_csv(os.path.join(SP, IMGDIR, "a13_exactitud.csv"))
DEN = pd.read_csv(os.path.join(SP, IMGDIR, "a13_dentex_diagnostico.csv"))
TIE = pd.read_csv(os.path.join(SP, IMGDIR, "a13_tiempos.csv"))


def acc(t, a):
    return ACC[(ACC.tarea == t) & (ACC.modelo == a)]["exactitud_simple"].mean()


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def ms(u, col):
    return "%s ± %s" % (c(u[col].mean()), c(u[col].std(), 3)) if len(u) > 1 else c(u[col].mean())


H("Actividad 13 — Entrenamiento y ajuste fino", 2)
B("Propósito. ", "Entrenar los seis modelos seleccionados en las tres regiones, con el protocolo de la Actividad 12 y las tareas "
  "binarias definidas en la nota anterior, y dejar guardadas sus predicciones para la evaluación.")
B("Procedimiento. ", "Notebook entrenamientoModelos, que usa el mismo módulo entrenamiento.py de la Actividad 12 y lee el protocolo "
  "desde protocolo_a12.json. Se entrenó un modelo por tarea, modelo y semilla sobre el corpus v1, en la segunda PC del "
  "investigador (GPU AMD Radeon RX 9070 XT de 16 GB, PyTorch con ROCm), después de verificar con el notebook verificacionGPU que "
  "el código y el protocolo funcionan igual que en la PC principal. Con ROCm se desactivó la búsqueda automática de algoritmos "
  "de convolución (cudnn.benchmark), que bloqueaba la GPU; el resto del protocolo no cambió.")
tabla(["Tarea", "Imágenes", "Clases (positiva al final)", "Semillas", "Corridas"], [
    ["Rodilla — baja masa ósea vs. normal", "Zenodo y Mendeley", "Normal / osteopenia u osteoporosis", "42, 43, 44", "18"],
    ["Cadera (FracAtlas) — fractura vs. sin fractura", "FracAtlas", "Sin fractura / fractura", "42, 43, 44", "18"],
    ["Cadera (PelviXNet) — fractura vs. normal", "PelviXNet", "Normal / fractura de cadera o pelvis", "42, 43, 44", "18"],
    ["Mandíbula (DENTEX) — diagnósticos dentales (exploratoria)", "DENTEX", "Caries, caries profunda, lesión periapical, diente retenido (multietiqueta)", "42, 43, 44", "18"],
    ["Rodilla (Kaggle/OAI) — grado KL (control positivo)", "Kaggle (OAI)", "Grados 0 a 4", "42", "6"],
], [2900, 1500, 2700, 1200, 1000], size=8.5)
Pn("Cada tarea se nombra por la región, el dataset de donde vienen las imágenes (entre paréntesis) y lo que detecta el modelo. "
   "FracAtlas y PelviXNet son dos datasets de cadera: ambas tareas detectan fractura frente a normal, pero se entrenan por separado.")
B("Detalles. ", "FracAtlas y PelviXNet se entrenaron por separado, porque sus proporciones de fractura son muy distintas y un "
  "modelo conjunto podría aprender la fuente. En las tareas binarias, los pesos de muestreo se recalcularon para las clases "
  "agrupadas, por clase y fuente. El grado KL usa todo su entrenamiento en cada época. De cada corrida se guardaron la historia "
  "por época, las métricas de validación, las probabilidades de validación, prueba y prueba externa (esta última solo en "
  "rodilla) y los pesos del modelo. Las métricas de prueba no se calcularon en esta actividad. El notebook "
  "resultadosEntrenamiento analiza después esos resultados de validación (exactitud, matrices de confusión, curvas, DENTEX por "
  "diagnóstico y costo) sin reentrenar.")

H("Resultados", 3)
B("Ejecución. ", "Las 78 corridas terminaron sin errores en unas 5 horas, sin pasos omitidos por desbordes de la precisión mixta.")
Pn("Tareas binarias — métricas de validación (promedio de las tres semillas; la exactitud balanceada con su desviación). "
   "Exactitud: proporción total de aciertos; exactitud balanceada: promedio de sensibilidad y especificidad; umbral 0,5:")
filas = []
for t, nom in (("osteoporosis_bin", "Rodilla — baja masa ósea vs. normal"), ("fracatlas", "Cadera (FracAtlas) — fractura vs. sin fractura"),
               ("pelvixnet_bin", "Cadera (PelviXNet) — fractura vs. normal")):
    for a in ORDEN:
        u = R[(R.tarea == t) & (R.modelo == a)]
        filas.append([nom if a == ORDEN[0] else "", NOMBRE[a], c(acc(t, a)), ms(u, "exactitud"), c(u["sensibilidad"].mean()),
                      c(u["especificidad"].mean()), c(u["f1"].mean()), c(u["auc"].mean()), c(u["auc_pr"].mean()), c(u["mcc"].mean())])
tabla(["Tarea", "Modelo", "Exactitud", "Exactitud balanceada", "Sensib.", "Especif.", "F1", "AUC-ROC", "AUC-PR", "MCC"], filas,
      [1350, 1350, 800, 1400, 700, 700, 650, 750, 750, 750], size=7.5)
Pn("Mandíbula (DENTEX) — diagnósticos dentales (promedio de los cuatro diagnósticos) y Rodilla (Kaggle/OAI) — grado KL "
   "(control) — métricas de validación:")
filas = []
for a in ORDEN:
    u, k = R[(R.tarea == "dental") & (R.modelo == a)], R[(R.tarea == "kl") & (R.modelo == a)]
    filas.append([NOMBRE[a], c(acc("dental", a)), ms(u, "exactitud"), c(u["auc"].mean()), c(acc("kl", a)),
                  c(k["exactitud"].mean()), c(k["auc"].mean())])
tabla(["Modelo", "Mandíbula: exactitud", "Mandíbula: exactitud balanceada", "Mandíbula: AUC", "Grado KL: exactitud",
       "Grado KL: exactitud balanceada", "Grado KL: AUC"], filas, [1600, 1150, 1750, 1000, 1100, 1450, 1250], size=8)
Pn("Mandíbula (DENTEX) — cada diagnóstico por separado: exactitud balanceada / AUC de validación (promedio de las tres semillas):")
filas = []
DG = [("Caries", "Caries"), ("Deep Caries", "Caries profunda"), ("Periapical Lesion", "Lesión periapical"), ("Impacted", "Diente retenido")]
for a in ORDEN:
    fila = [NOMBRE[a]]
    for dg, _ in DG:
        u = DEN[(DEN.modelo == a) & (DEN.diagnostico == dg)]
        fila.append("%s / %s" % (c(u["exactitud_balanceada"].mean()), c(u["auc"].mean())))
    filas.append(fila)
prev = DEN.groupby("diagnostico")["prevalencia"].first()
filas.append(["Prevalencia"] + [c(prev[dg], 2) for dg, _ in DG])
tabla(["Modelo"] + [n for _, n in DG], filas, [1900, 1850, 1850, 1850, 1850], size=8.5, negritas=(len(filas) - 1,))
o = R[R.tarea == "osteoporosis_bin"].groupby("modelo")["exactitud"].mean()
f = R[R.tarea == "fracatlas"].groupby("modelo")["exactitud"].mean()
p = R[R.tarea == "pelvixnet_bin"].groupby("modelo")["exactitud"].mean()
B("Rodilla. ", "Los seis modelos quedan muy parejos: exactitud balanceada de %s a %s, con sensibilidad de 0,86 a 0,91 y "
  "especificidad de 0,80 a 0,83. La desviación entre semillas (0,01 a 0,02) es del mismo orden que las diferencias entre "
  "modelos." % (c(o.min()), c(o.max())))
B("Cadera. ", "En FracAtlas, DenseNet121 y ResNet50 alcanzan %s, con AUC-PR de 0,91 a 0,92 frente a una prevalencia de fracturas "
  "de 0,23; Swin-T tiene la especificidad más alta (0,99) pero detecta solo 56 %% de las fracturas. En PelviXNet (24 imágenes de "
  "validación) los resultados van de %s a %s y varían mucho entre semillas; ResNet50 detecta casi todas las fracturas "
  "(sensibilidad 0,98) a costa de pocos normales (especificidad 0,33)." % (c(f.max()), c(p.min()), c(p.max())))
B("Mandíbula y control. ", "En DENTEX la exactitud balanceada promedio queda entre 0,62 y 0,66, por encima del azar pero baja, "
  "coherente con su carácter exploratorio. Por diagnóstico, el diente retenido se reconoce bien (exactitud balanceada de 0,78 a "
  "0,90, AUC de 0,86 a 0,96), mientras que la caries queda prácticamente en el azar (0,49 a 0,56): está en el 87 % de las "
  "panorámicas, por lo que casi no hay casos sin caries para aprender. En el grado KL todos los modelos superan con claridad el "
  "azar (0,20), entre 0,65 y 0,69.")
B("Exactitud frente a exactitud balanceada. ", "En las tareas desbalanceadas la exactitud simple es más alta que la balanceada: en "
  "FracAtlas llega a 0,93 frente a 0,87, y en DENTEX a 0,76 frente a 0,66, porque el modelo acierta sobre todo en la clase "
  "mayoritaria. En rodilla, con clases más parejas, ambas coinciden (0,83 a 0,87). Por eso la comparación se basa en la "
  "exactitud balanceada y en las métricas por clase.")
figura("a13_validacion.png", "Exactitud balanceada de validación por tarea y modelo (puntos: semillas; línea: media). "
       "Fuente: resultadosEntrenamiento.", 6.5)
figura("a13_confusion.png", "Matrices de confusión en validación de las tareas binarias (casos por semilla, promedio de las tres; "
       "entre paréntesis, porcentaje de cada clase real). Fuente: resultadosEntrenamiento.", 6.5)
B("Matrices de confusión. ", "En rodilla, los errores se reparten entre ambas clases: entre 9 % y 14 % de los casos con baja masa "
  "ósea se clasifican como normales y entre 17 % y 20 % de los normales como baja masa ósea. En FracAtlas casi no hay falsos "
  "positivos (1 % a 8 % de los casos sin fractura), y el error está en las fracturas no detectadas (25 % a 44 %). En PelviXNet, "
  "ResNet50 y VGG19-BN detectan casi todas las fracturas pero clasifican como fractura muchos casos normales (67 % y 42 %).")
figura("a13_curvas.png", "Curvas de entrenamiento: pérdida de entrenamiento (arriba) y exactitud balanceada de validación "
       "(abajo) por época, promedio de las semillas. Fuente: resultadosEntrenamiento.", 6.6)
B("Curvas de entrenamiento. ", "La pérdida de entrenamiento baja de forma sostenida en todos los modelos y llega casi a cero en "
  "rodilla, FracAtlas y el grado KL, mientras que la exactitud de validación se estabiliza antes: los modelos alcanzan su nivel "
  "en las primeras 10 épocas y después siguen ajustando el entrenamiento sin mejorar la validación. Swin-T, con la tasa más "
  "baja (3e-5, elegida en rodilla), no termina de bajar la pérdida en PelviXNet y DENTEX: en esas tareas chicas 15 épocas le "
  "quedan cortas.")
Pn("Costo de entrenamiento — minutos por corrida en la RX 9070 XT (promedio de las semillas):")
tm = TIE.groupby(["modelo", "tarea"])["minutos"].mean().unstack()
filas = []
for a in ORDEN:
    tot = TIE[TIE.modelo == a]["minutos"].sum()
    filas.append([NOMBRE[a], "%d" % PROTO[a]["epocas"]] + [c(tm.loc[a, t], 1) for t in
                 ("osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl")] + [c(tot, 0)])
filas.append(["Total", ""] + [c(TIE[TIE.tarea == t]["minutos"].sum(), 0) for t in
             ("osteoporosis_bin", "fracatlas", "pelvixnet_bin", "dental", "kl")] + [c(TIE["minutos"].sum(), 0)])
tabla(["Modelo", "Épocas", "Rodilla", "FracAtlas", "PelviXNet", "DENTEX", "Grado KL", "Total (todas las corridas)"], filas,
      [1700, 800, 1000, 1000, 1000, 1000, 1100, 1700], size=8.5, negritas=(len(filas) - 1,))
B("Costo. ", "VGG19-BN y EfficientNet-B3 son los más costosos (unos 6,6 minutos por modelo de rodilla y más de 35 en el grado KL); "
  "ResNet34-OAI, el más liviano (1,2 y 8,1 minutos). El grado KL concentra cerca de la mitad del tiempo total. En la RTX 3050 de la "
  "PC principal el mismo entrenamiento habría tomado unas tres veces más.")

H("Observaciones", 3)
B("Validación optimista. ", "La tasa de aprendizaje y las épocas se eligieron con esta misma validación (Actividad 12), y las "
  "validaciones de cadera son muy chicas (52 y 24 imágenes), así que estas cifras orientan pero no comparan formalmente los modelos. "
  "La comparación se hace en la Actividad 14 con la prueba y la prueba externa, que no se usaron en ninguna decisión.")
B("Umbral. ", "Las métricas dependientes del umbral (sensibilidad, especificidad, F1, MCC) usan 0,5. Casos como ResNet50 en "
  "PelviXNet muestran que el umbral cambia mucho el equilibrio entre sensibilidad y especificidad; el AUC-ROC y el AUC-PR no "
  "dependen de él.")
B("Posibles ajustes antes de la Actividad 14. ", "Dos puntos que podrían ajustarse con la validación antes de evaluar en la "
  "prueba: el umbral de decisión (hoy 0,5 en todas las tareas) y más épocas para Swin-T en las tareas chicas de cadera y "
  "mandíbula. Quedan por decidir antes de la Actividad 14; una vez evaluada la prueba no deben ajustarse.")
B("Hardware. ", "Todos los modelos se entrenaron en la misma GPU, de modo que la comparación entre ellos no depende del equipo. "
  "Cada resultado registra la GPU usada.")
B("Pesos. ", "Los pesos de los 78 modelos quedan guardados para la evaluación (Actividad 14) y para la explicabilidad (XAI) del OE3.")
d.save(F)
print("Actividad 13 agregada | figuras:", num[0])
