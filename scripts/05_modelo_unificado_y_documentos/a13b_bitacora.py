"""Bitacora OE2: seccion 'Actividad 13 — segunda iteracion: modelo unificado', al final del documento."""
import sys, os, json, glob, shutil
import numpy as np
import pandas as pd
import docx
from PIL import Image
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def balanced_accuracy_score(y, p):
    y, p = np.asarray(y), np.asarray(p)
    return float(np.mean([(p[y == k] == k).mean() for k in np.unique(y)]))

sys.stdout.reconfigure(encoding="utf-8")
F = "Bitacora_OE2.docx"
SP = os.path.dirname(os.path.abspath(__file__))
UNI = r"G:/Mi unidad/tesis_modelos/unificado"
AN = os.path.join(UNI, "analisis")
assert not os.path.exists("~$" + F[2:]) and not os.path.exists("~$" + F), "la bitacora esta abierta en Word"
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_A13b.docx"))
d = docx.Document(F)
assert not any(p.text.startswith("Actividad 13 — segunda iteración") for p in d.paragraphs), "ya existe"
N_FIG = sum(1 for p in d.paragraphs if p.text.startswith("Figura "))
assert N_FIG == 35, N_FIG
exec(open(os.path.join(SP, "a11_utils.py"), encoding="utf-8").read())


def figura(ruta, pie, ancho_max=6.4, alto_max=7.6):
    num[0] += 1
    w, h = Image.open(ruta).size
    ancho = min(ancho_max, alto_max * w / h)
    pi = d.add_paragraph()
    pi.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pi.paragraph_format.keep_with_next = True
    pi.paragraph_format.space_before = Pt(8)
    pi.add_run().add_picture(ruta, width=Inches(ancho))
    pc = d.add_paragraph()
    pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pc.paragraph_format.space_after = Pt(10)
    r1 = pc.add_run("Figura %d. " % num[0]); r1.bold = True; r1.font.size = Pt(9)
    r2 = pc.add_run(pie); r2.italic = True; r2.font.size = Pt(9)
    return num[0]


def c(x, k=3):
    return ("%.*f" % (k, x)).replace(".", ",")


def rango(v, k=3):
    return "%s a %s" % (c(min(v), k), c(max(v), k))


def pct(x):
    return "%d %%" % round(100 * x)


ORDEN = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMBRE = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
          "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI"}
REG = ["rodilla", "cadera", "mandibula"]
NOMR = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}

FP = pd.read_csv(os.path.join(AN, "metricas_por_pliegue.csv"))
U = pd.read_csv(os.path.join(AN, "umbrales_por_region.csv"))
FV = pd.read_csv(os.path.join(AN, "umbrales_comprobacion_finales.csv"))
BR = pd.read_csv(os.path.join(AN, "brecha.csv")).set_index("modelo")
TI = pd.read_csv(os.path.join(AN, "tiempos.csv")).set_index("modelo")
UMB = json.load(open(os.path.join(UNI, "umbrales.json"), encoding="utf-8"))["umbrales"]
M = FP.groupby("modelo").agg(["mean", "std"])
u_ = lambda m, r: U[(U.modelo == m) & (U.region == r)].iloc[0]

# ---------- exactitud balanceada de 5 clases con el umbral adoptado (misma regla que umbralUnificado) ----------
C2 = pd.read_csv(r"G:/Mi unidad/tesis_corpus/v2/corpus_v2.csv", dtype=str)
INFO = C2.set_index(C2["dataset"] + "::" + C2["path"])
CL = ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]
HALL = {"rodilla": [1, 2], "cadera": [3], "mandibula": [4]}
ba5 = {m: ([], []) for m in ORDEN}
regiones_ok = []
for f in sorted(glob.glob(os.path.join(UNI, "cv", "pred__cv__*.npz"))):
    m = os.path.basename(f).split("__")[2]
    z = np.load(f, allow_pickle=True)
    p, reg = z["proba"], INFO.loc[z["claves"], "region"].values
    y = INFO.loc[z["claves"], "clase_unificada"].map(CL.index).values
    for j, umb in enumerate(({r: 0.5 for r in REG}, UMB[m])):
        pred = np.zeros(len(y), dtype=int)
        for r, cl in HALL.items():
            i = reg == r
            pred[i] = np.where(1 - p[i, 0] >= umb[r], np.array(cl)[p[i][:, cl].argmax(1)], 0)
        ba5[m][j].append(balanced_accuracy_score(y, pred))
B5 = {m: (np.mean(a), np.mean(b)) for m, (a, b) in ba5.items()}
n_cv = FP.groupby("modelo").size()
assert (n_cv == 5).all()

# ---------- conteos ----------
cuentas = {r: U[(U.modelo == "resnet50") & (U.region == r)].iloc[0] for r in REG}
H("Actividad 13 — segunda iteración: modelo unificado", 2)
B("Propósito. ", "Entrenar cada una de las seis arquitecturas seleccionadas como una sola red que aprende las tres regiones juntas, "
  "con cinco clases, y evaluarla con validación cruzada antes de la Actividad 14.")
B("Motivo. ", "Con un modelo por tarea (primera iteración), cada arquitectura queda repartida en cinco modelos que no se pueden "
  "comparar con una sola medida. El modelo unificado permite evaluar cada arquitectura con una sola matriz de confusión sobre el "
  "corpus armonizado completo y comparar las seis en las mismas condiciones. La validación cruzada mide, además, cuánto varía el "
  "resultado según qué imágenes quedan para validar, y las curvas de pérdida de entrenamiento y de validación muestran la brecha "
  "entre ambas (sobreajuste). Se registran también los tiempos de entrenamiento y de predicción. La decisión se anotó como "
  "actualización al final de la Actividad 11.")
B("Diseño. ", "Cada imagen se clasifica en una de cinco clases (columna clase_unificada del corpus v2): normal, osteopenia, "
  "osteoporosis, fractura o lesión. La clase normal es común a las tres regiones. El grado KL (Kaggle/OAI) no entra al modelo "
  "unificado: se conserva como control positivo de la validez del método.")
tabla(["Región", "Clases", "Datasets", "Entrenamiento + validación", "Prueba externa"], [
    ["Rodilla", "Normal, osteopenia, osteoporosis", "Zenodo 20053147", "%d normales y %d con baja masa ósea" % (cuentas["rodilla"].n_normales, cuentas["rodilla"].n_hallazgos), "Mendeley fxjm8fb6mw"],
    ["Cadera", "Normal, fractura", "FracAtlas y PelviXNet", "%d normales y %d fracturas" % (cuentas["cadera"].n_normales, cuentas["cadera"].n_hallazgos), "—"],
    ["Mandíbula", "Normal, lesión", "Cluj-Napoca (Zenodo 15487430)", "%d normales y %d con lesión" % (cuentas["mandibula"].n_normales, cuentas["mandibula"].n_hallazgos), "Otras clínicas del mismo dataset"],
], [1300, 2000, 2000, 2400, 1700], size=9)
B("Procedimiento. ", "Notebook modeloUnificado, ejecutado en la segunda PC (RX 9070 XT) con el módulo entrenamiento.py y el protocolo "
  "de la Actividad 12 (tasa de aprendizaje y épocas por arquitectura). El aumento de cada imagen sigue la política de su región "
  "(Actividad 8) y el muestreo se equilibra por clase y, dentro de cada clase, por fuente. Se hicieron dos partes: (1) validación "
  "cruzada de 5 pliegues sobre entrenamiento + validación, repartidos por grupo de partición (sin fuga) y estratificados por clase "
  "y fuente, con una semilla por pliegue (2026 a 2030); cada imagen se predice una vez, en el pliegue en que queda afuera; (2) un "
  "modelo final por arquitectura y semilla (42, 43 y 44), entrenado con el entrenamiento y monitoreado con la validación, del que "
  "se guardan los pesos y las probabilidades de validación, prueba y prueba externa. La prueba no se usó en esta actividad. El "
  "notebook resultadosUnificado analiza la validación cruzada y umbralUnificado decide el umbral de decisión por región; ambos "
  "corren sin GPU.")

H("Resultados", 3)
B("Ejecución. ", "Las 48 corridas (30 de validación cruzada y 18 modelos finales) terminaron sin errores en unas 6 horas y 40 minutos; "
  "los 18 pesos finales quedaron guardados.")
Pn("Validación cruzada — media de los 5 pliegues (exactitud balanceada con su desviación entre pliegues). Las columnas de región "
   "miden la detección de hallazgo frente a normal dentro de cada región, con umbral 0,5:")
filas = []
for m in ORDEN:
    filas.append([NOMBRE[m], c(M.loc[m, ("exactitud", "mean")]),
                  "%s ± %s" % (c(M.loc[m, ("exactitud_balanceada", "mean")]), c(M.loc[m, ("exactitud_balanceada", "std")])),
                  c(M.loc[m, ("f1_macro", "mean")]), c(M.loc[m, ("mcc", "mean")]), c(M.loc[m, ("auc_macro", "mean")])] +
                 [c(M.loc[m, ("%s_exactitud_balanceada" % r, "mean")]) for r in REG])
tabla(["Modelo", "Exactitud", "Exactitud balanceada", "F1 macro", "MCC", "AUC", "Rodilla", "Cadera", "Mandíbula"], filas,
      [1500, 950, 1400, 900, 800, 800, 900, 900, 1050], size=8.5)
ba = M[("exactitud_balanceada", "mean")]
B("Cinco clases. ", "Las seis arquitecturas quedan cerca: exactitud balanceada de %s, F1 macro de %s y MCC de %s, con AUC de %s en "
  "todas. Swin-T tiene la exactitud balanceada más alta (%s) y EfficientNet-B3 el mejor F1 macro y MCC (%s y %s); ResNet34-OAI "
  "queda último en las tres medidas. La desviación entre pliegues (%s) es del mismo orden que las diferencias entre modelos." % (
      rango(ba), rango(M[("f1_macro", "mean")]), rango(M[("mcc", "mean")]), rango(M[("auc_macro", "mean")], 2),
      c(ba["swin_t"]), c(M.loc["efficientnet_b3", ("f1_macro", "mean")]), c(M.loc["efficientnet_b3", ("mcc", "mean")]),
      rango(M[("exactitud_balanceada", "std")], 3)))
B("Por región. ", "En rodilla y cadera la detección es parecida en todas las arquitecturas (%s y %s). En mandíbula queda entre %s: "
  "los modelos detectan casi todas las lesiones pero casi ningún caso normal, con el umbral 0,5." % (
      rango(M[("rodilla_exactitud_balanceada", "mean")]), rango(M[("cadera_exactitud_balanceada", "mean")]),
      rango(M[("mandibula_exactitud_balanceada", "mean")])))
f = figura(os.path.join(AN, "unificado_cajas.png"), "Validación cruzada del modelo unificado: exactitud balanceada, F1 macro y MCC "
           "de cinco clases y exactitud balanceada por región, por modelo (puntos: pliegues; rombo: media; círculos sin relleno: "
           "pliegues atípicos según 1,5 veces el rango intercuartil). Fuente: resultadosUnificado.", alto_max=7.0)
mand_sd = M[("mandibula_exactitud_balanceada", "std")]
amp_mand = FP.groupby("modelo")["mandibula_exactitud_balanceada"].agg(lambda v: v.max() - v.min()).max()
B("Variabilidad entre pliegues. ", "En cinco clases las cajas son estrechas (desviación de %s) y en la exactitud balanceada solo "
  "ResNet34-OAI tiene un pliegue atípico. En las regiones la variación crece porque cada pliegue tiene pocos casos de cada una: en cadera hay pliegues atípicos "
  "en EfficientNet-B3, Swin-T y ResNet34-OAI, y en mandíbula, con unos 10 normales por pliegue, la exactitud balanceada varía hasta "
  "%s entre pliegues de un mismo modelo (desviación de %s). Por eso las diferencias entre arquitecturas dentro de una región no "
  "son concluyentes con la validación cruzada (Figura %d)." % (
      rango(M[("exactitud_balanceada", "std")]), c(amp_mand, 2), rango(mand_sd), f))
f = figura(os.path.join(AN, "unificado_confusion.png"), "Matriz de confusión de cinco clases por modelo, con todas las predicciones "
           "fuera de pliegue de la validación cruzada (casos; entre paréntesis, porcentaje de cada clase real). La clase normal reúne "
           "los casos normales de las tres regiones. Fuente: resultadosUnificado.")
ent_reg = M[("confusiones_entre_regiones", "mean")]
B("Matriz de cinco clases. ", "Los modelos casi no confunden regiones: una radiografía de rodilla no se clasifica como fractura ni "
  "como lesión, ni al revés (a lo sumo %s %% de las predicciones de un modelo). Los errores están dentro de cada región: casos normales de rodilla "
  "clasificados como osteoporosis (10 %% a 15 %% de los normales), osteoporosis clasificada como normal (4 %% a 13 %%), fracturas no "
  "detectadas (15 %% a 26 %%) y lesiones clasificadas como normal (1 %% a 4 %%). Osteopenia se reconoce en 89 %% a 95 %% de los casos, "
  "coherente con el hallazgo de la Actividad 3 de que en Zenodo la osteopenia son casi siempre placas de las dos rodillas, de "
  "aspecto distinto a las demás clases (Figura %d)." % (c(100 * ent_reg.max(), 1), f))
Pn("Detección por región (predicciones fuera de pliegue reunidas, umbral 0,5): sensibilidad / especificidad, y AUC-ROC:")
filas = []
for m in ORDEN:
    filas.append([NOMBRE[m]] + ["%s / %s" % (c(u_(m, r).sens_05, 2), c(u_(m, r).esp_05, 2)) for r in REG] +
                 [c(u_(m, r).auc_roc, 2) for r in REG])
tabla(["Modelo", "Rodilla (sens. / espec.)", "Cadera (sens. / espec.)", "Mandíbula (sens. / espec.)", "AUC rodilla", "AUC cadera",
       "AUC mandíbula"], filas, [1500, 1500, 1500, 1600, 1000, 1000, 1100], size=8.5)
f = figura(os.path.join(AN, "unificado_confusion_region_05.png"), "Matrices de confusión por región del modelo unificado, con umbral "
           "0,5 (hallazgo frente a normal dentro de cada región; predicciones fuera de pliegue de la validación cruzada; casos y, entre "
           "paréntesis, porcentaje de cada clase real). Fuente: umbralUnificado.")
esp_m = [u_(m, "mandibula").esp_05 for m in ORDEN]
B("Matrices por región. ", "En rodilla se escapan pocos casos con baja masa ósea (3 %% a 9 %%) y se clasifican como baja masa ósea "
  "entre 20 %% y 29 %% de los normales; Swin-T es el extremo, con la sensibilidad más alta (%s) y la especificidad más baja (%s). En "
  "cadera se escapan entre 15 %% y 26 %% de las fracturas y se marcan como fractura entre 8 %% y 14 %% de los normales. En mandíbula se "
  "reconocen solo entre %s y %s de los 52 normales (Figura %d). Frente a la primera iteración (Figura 32), la rodilla queda parecida "
  "con algo más de sensibilidad y menos especificidad, y la cadera, ahora con FracAtlas y PelviXNet juntas, detecta más fracturas "
  "que FracAtlas sola (25 %% a 44 %% no detectadas) a cambio de algunos falsos positivos más. La comparación es orientativa: la "
  "primera iteración se midió en la validación y esta en la validación cruzada." % (
      c(u_("swin_t", "rodilla").sens_05, 2), c(u_("swin_t", "rodilla").esp_05, 2), pct(min(esp_m)), pct(max(esp_m)), f))
f = figura(os.path.join(AN, "unificado_curvas.png"), "Pérdida de entrenamiento y de validación por época del modelo unificado, una "
           "gráfica por modelo (media de los 5 pliegues; franja: mínimo y máximo entre pliegues; área sombreada: brecha; línea "
           "discontinua: época con la menor pérdida de validación). Fuente: resultadosUnificado.", alto_max=7.0)
B("Curvas de aprendizaje. ", "En todas las arquitecturas la pérdida de entrenamiento baja casi a cero (%s en la última época), "
  "mientras que la de validación se estabiliza entre 0,5 y 0,6 después de las primeras 3 a 6 épocas: la brecha final es de %s. Hay "
  "sobreajuste, pero la pérdida de validación no vuelve a subir de forma marcada: en ResNet50, DenseNet121, VGG19-BN y ResNet34-OAI "
  "su mínimo está en las épocas 12 a 13, y en EfficientNet-B3 y Swin-T en las épocas 3 y 5, con una diferencia de %s y %s entre ese "
  "mínimo y la última época. Swin-T, con la tasa más baja (3e-5), es el que menos memoriza el entrenamiento (pérdida final %s) y "
  "tiene la menor brecha (%s) (Figura %d)." % (
      rango(BR["perdida_entrenamiento_final"], 2), rango(BR["brecha_final"], 2),
      c(BR.loc["efficientnet_b3", "val_perdida_final"] - BR.loc["efficientnet_b3", "val_perdida_min"], 2),
      c(BR.loc["swin_t", "val_perdida_final"] - BR.loc["swin_t", "val_perdida_min"], 2),
      c(BR.loc["swin_t", "perdida_entrenamiento_final"], 2), c(BR.loc["swin_t", "brecha_final"], 2), f))
Pn("Tiempos en la RX 9070 XT (promedio de los 5 pliegues) y pérdidas:")
filas = []
for m in ORDEN:
    filas.append([NOMBRE[m], "%d" % TI.loc[m, "epocas"], "%s ± %s" % (c(TI.loc[m, "min_entrenamiento"], 1), c(TI.loc[m, "min_entrenamiento_sd"], 1)),
                  c(TI.loc[m, "ms_por_imagen"], 2), "%d" % BR.loc[m, "epoca_min_val_perdida"], c(BR.loc[m, "val_perdida_min"], 2),
                  c(BR.loc[m, "brecha_final"], 2)])
tabla(["Modelo", "Épocas", "Minutos de entrenamiento", "ms por imagen (predicción)", "Época de menor pérdida de validación",
       "Menor pérdida de validación", "Brecha final"], filas, [1500, 800, 1400, 1300, 1600, 1400, 1100], size=8.5)
B("Costo. ", "ResNet34-OAI es el más rápido en entrenar y en predecir (%s minutos y %s ms por imagen); VGG19-BN y EfficientNet-B3, "
  "con 20 épocas, los más lentos (%s y %s minutos). EfficientNet-B3 y Swin-T son los más lentos en predecir (%s y %s ms por imagen). "
  "En todos los casos, predecir una radiografía toma menos de 5 ms en esta GPU." % (
      c(TI.loc["resnet34_oai", "min_entrenamiento"], 1), c(TI.loc["resnet34_oai", "ms_por_imagen"], 2),
      c(TI.loc["vgg19_bn", "min_entrenamiento"], 1), c(TI.loc["efficientnet_b3", "min_entrenamiento"], 1),
      c(TI.loc["efficientnet_b3", "ms_por_imagen"], 2), c(TI.loc["swin_t", "ms_por_imagen"], 2)))

f = figura(os.path.join(AN, "unificado_roc_umbral.png"), "Curvas ROC por región del modelo unificado (validación cruzada, fuera de "
           "pliegue). El círculo marca el umbral 0,5 y la estrella el umbral adoptado; en rodilla y cadera ambos coinciden. Fuente: "
           "umbralUnificado.", alto_max=6.5)
auc = lambda r: [u_(m, r).auc_roc for m in ORDEN]
B("Curvas ROC. ", "La capacidad de separar hallazgo de normal es alta en rodilla (AUC de %s) y cadera (%s) y menor en mandíbula (%s), "
  "y en cada región las curvas de los seis modelos casi se superponen: la diferencia entre regiones es mayor que entre "
  "arquitecturas. En rodilla y cadera el umbral 0,5 cae cerca del codo de la curva, el punto de mejor equilibrio. En mandíbula, en "
  "cambio, cae en el extremo superior derecho (sensibilidad cerca de 1 y especificidad baja): el modelo ordena los casos razonablemente "
  "bien, pero el corte en 0,5 no le sirve. Esto motivó revisar el umbral de decisión (Figura %d)." % (
      rango(auc("rodilla"), 2), rango(auc("cadera"), 2), rango(auc("mandibula"), 2), f))
B("Umbral de decisión por región. ", "Se revisó con la validación cruzada, sin mirar la prueba. Dentro de la región de la radiografía, "
  "la probabilidad de hallazgo es 1 − p(normal), y si alcanza el umbral, la clase es el hallazgo más probable de esa región. La "
  "región se toma de la radiografía (la parte del cuerpo examinada, siempre conocida) y no se deduce de las probabilidades: como la "
  "clase normal es común a las tres regiones, en los casos normales la región deducida acierta solo entre 66 % y 97 % según el "
  "modelo y el pliegue. El umbral se elige con el índice de Youden (el que maximiza sensibilidad + especificidad). Para medir la ganancia sin "
  "sesgo, se elige con cuatro pliegues y se mide en el quinto, rotando, con IC95 por bootstrap estratificado. Regla: se adopta el "
  "umbral nuevo si la ganancia media en exactitud balanceada es de al menos 0,02 (el mismo margen de las actividades anteriores); "
  "si no, queda 0,5.")
Pn("Ganancia en exactitud balanceada del umbral de Youden frente a 0,5 (elegido con 4 pliegues, medido en el quinto; IC95):")
filas = []
for m in ORDEN:
    filas.append([NOMBRE[m]] + ["%s [%s; %s]" % (c(u_(m, r).ganancia_fuera), c(u_(m, r).ic_inf), c(u_(m, r).ic_sup)) for r in REG] +
                 ["%s" % c(UMB[m]["mandibula"], 4)])
tabla(["Modelo", "Rodilla", "Cadera", "Mandíbula", "Umbral adoptado en mandíbula"], filas, [1500, 2000, 2000, 2000, 1800], size=8.5)
f = figura(os.path.join(AN, "unificado_ganancia_umbral.png"), "Ganancia en exactitud balanceada del umbral de Youden frente a 0,5, "
           "por modelo y región (elegido con cuatro pliegues y medido en el quinto; barras: IC95 por bootstrap; línea discontinua: "
           "ganancia mínima de 0,02). Fuente: umbralUnificado.", alto_max=6.0)
gm = [u_(m, "mandibula").ganancia_fuera for m in ORDEN]
B("Decisión del umbral. ", "Solo la mandíbula cumple la regla, en los seis modelos (ganancia de %s); en rodilla (%s) y cadera (%s) "
  "ninguna arquitectura llega a 0,02 y el umbral queda en 0,5. En mandíbula, el IC95 de Swin-T incluye el cero, pero su ganancia "
  "media cumple la regla. El umbral adoptado en mandíbula queda muy cerca de 1 (%s): el caso se considera normal solo si p(normal) "
  "es al menos de 0,0002 a 0,004, porque el modelo aprendió a dar muy poca probabilidad al normal de mandíbula, la clase con menos "
  "casos (Figura %d)." % (
      rango(gm, 2), rango([u_(m, "rodilla").ganancia_fuera for m in ORDEN]), rango([u_(m, "cadera").ganancia_fuera for m in ORDEN]),
      rango([UMB[m]["mandibula"] for m in ORDEN], 4), f))
f2 = figura(os.path.join(AN, "unificado_confusion_region_umbral.png"), "Matrices de confusión por región del modelo unificado con el "
            "umbral adoptado (0,5 en rodilla y cadera; el de Youden en mandíbula; predicciones fuera de pliegue de la validación "
            "cruzada). Fuente: umbralUnificado.")
FVm = FV[FV.region == "mandibula"].groupby("modelo")[["ba_05", "ba_umbral"]].mean()
Pn("Mandíbula con el umbral adoptado: validación cruzada (umbral elegido con todos los pliegues, por eso optimista) y validación de "
   "los modelos finales (media de las tres semillas; 9 normales, informativa):")
filas = []
for m in ORDEN:
    x = u_(m, "mandibula")
    filas.append([NOMBRE[m], "%s / %s" % (c(x.sens_05, 2), c(x.esp_05, 2)), "%s / %s" % (c(x.sens_youden, 2), c(x.esp_youden, 2)),
                  "%s → %s" % (c(x.ba_05), c(x.ba_youden_en_muestra)), "%s → %s" % (c(FVm.loc[m, "ba_05"]), c(FVm.loc[m, "ba_umbral"])),
                  "%s → %s" % (c(B5[m][0]), c(B5[m][1]))])
tabla(["Modelo", "Sens. / espec. con 0,5", "Sens. / espec. con el umbral", "Exactitud balanceada (validación cruzada)",
       "Exactitud balanceada (modelos finales)", "Exactitud balanceada de 5 clases"], filas, [1500, 1400, 1500, 1700, 1700, 1500], size=8.5)
sens_y = [u_(m, "mandibula").sens_youden for m in ORDEN]
esp_y = [u_(m, "mandibula").esp_youden for m in ORDEN]
B("Efecto en mandíbula. ", "Con el umbral adoptado, la especificidad pasa de %s a %s y la sensibilidad baja de %s a %s: el modelo deja "
  "de clasificar casi todo como lesión, a cambio de dejar pasar más lesiones (Figura %d). En la validación de los modelos finales, que "
  "son otros pesos y no se usaron para elegir el umbral, la exactitud balanceada de mandíbula mejora en cinco de los seis modelos; en "
  "ResNet34-OAI baja (%s → %s), señal de que un umbral tan cerca de 1 es sensible a pequeños cambios de calibración entre modelos. La "
  "exactitud balanceada de cinco clases baja (%s con 0,5 y %s con el umbral), porque la lesión de mandíbula pesa un quinto de esa "
  "medida, mientras que los 52 normales de mandíbula son una parte chica de todos los normales: el umbral mejora la detección por "
  "región, que es la tarea del estudio, y castiga la medida global de cinco clases. En la Actividad 14 se informarán ambas." % (
      rango([u_(m, "mandibula").esp_05 for m in ORDEN], 2), rango(esp_y, 2), rango([u_(m, "mandibula").sens_05 for m in ORDEN], 2),
      rango(sens_y, 2), f2, c(FVm.loc["resnet34_oai", "ba_05"]), c(FVm.loc["resnet34_oai", "ba_umbral"]),
      rango([B5[m][0] for m in ORDEN]), rango([B5[m][1] for m in ORDEN])))
B("Épocas. ", "Se mantienen las del protocolo de la Actividad 12. Solo EfficientNet-B3 y Swin-T alcanzan antes su menor pérdida de "
  "validación, y después de ese punto la pérdida de validación sube poco y la exactitud no cae; acortar el entrenamiento obligaría a "
  "reentrenar sin una mejora clara.")
B("Resultado guardado. ", "Los umbrales por modelo y región quedan en tesis_modelos/unificado/umbrales.json; la Actividad 14 los "
  "aplica sin cambios a la prueba y a la prueba externa.")

H("Observaciones", 3)
B("Arquitecturas parejas. ", "Con validación cruzada, las seis arquitecturas quedan dentro de unos 0,04 de exactitud balanceada, del "
  "orden de la variación entre pliegues; ninguna se separa con claridad. La comparación formal se hace en la Actividad 14, con la "
  "prueba y la prueba externa.")
B("Validación cruzada frente a validación sola. ", "Cada imagen se predijo cuando no formaba parte del entrenamiento y con cinco "
  "particiones distintas, lo que da una estimación menos dependiente de una sola partición que la de la primera iteración. Aun así, "
  "el protocolo (tasas y épocas) se eligió con la validación en la Actividad 12, y el umbral de mandíbula con esta misma validación "
  "cruzada.")
B("Mandíbula. ", "La limitación está en los datos: 52 panorámicas normales en entrenamiento + validación. El umbral corrige el "
  "desequilibrio entre sensibilidad y especificidad, pero queda muy cerca de 1 y su IC es ancho; no reemplaza tener más casos normales.")
B("Sobreajuste. ", "Todas las arquitecturas memorizan el entrenamiento (pérdida casi cero) sin que la validación empeore; es "
  "esperable con ajuste fino completo y corpus chicos. La explicabilidad (OE4) ayudará a ver si lo aprendido corresponde a hallazgos "
  "óseos o a atajos de adquisición.")
B("Regiones separadas. ", "El modelo casi no confunde regiones, de modo que aprender las tres juntas no mezcla los hallazgos; los "
  "errores son los de cada tarea por separado.")
d.save(F)
print("Listo | figuras:", num[0])
