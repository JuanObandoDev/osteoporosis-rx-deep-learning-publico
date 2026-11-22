# Registra en la Bitacora OE2 el pipeline formado: Youden en la capa 3, comparacion en rodilla y cadera, semillas y
# configuracion final. Calcula las tablas desde las predicciones guardadas (validacion cruzada y particion de validacion).
# Uso: python pipeline_bitacora.py <Bitacora_OE2.docx> <respaldo.docx>
import copy, glob, os, sys, json
import numpy as np, pandas as pd, docx
from docx.table import Table
from docx.text.paragraph import Paragraph
from sklearn.metrics import matthews_corrcoef, f1_score, roc_curve, recall_score

RUTA, RESPALDO = sys.argv[1], sys.argv[2]
P = "G:/Mi unidad/tesis_modelos/pipeline/"
C = pd.read_csv("G:/Mi unidad/tesis_corpus/v3/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]


def etiquetas(col, cl):
    return C[C[col].notna()].drop_duplicates("clave").set_index("clave")[col].map({c: i for i, c in enumerate(cl)})


ARQ = {"swin_t": "Swin-T", "efficientnet_b3": "EfficientNet-B3", "resnet50": "ResNet50", "densenet121": "DenseNet121",
       "vgg19_bn": "VGG19-BN", "resnet34_oai": "ResNet34-OAI"}


def youden(y, p):
    f, t, u = roc_curve(y, p)
    return float(np.clip(u, 0, 1)[np.argmax(t - f)])


def met(y, c):
    r = recall_score(y, c, average=None)
    base = [r.mean(), f1_score(y, c, average="macro"), matthews_corrcoef(y, c)]
    return base + ([r[1], r[0]] if len(r) == 2 else [r.min(), None])


def fmt(v):
    return "\u2014" if v is None else ("%.3f" % v).replace(".", ",")


# --- Youden cruzado en rodilla y cadera (igual que en mandibula, scripts/23)
y3 = etiquetas("hallazgo_capa3", ["0", "1"])
FILAS_Y, UMB = [], {}
for reg in ("rodilla", "cadera"):
    res = []
    for a in ARQ:
        D = []
        archivos = sorted(x for x in glob.glob(P + "capa3/%s/cv/pred__cv__*.npz" % reg) if "__" + a + "__" in os.path.basename(x))
        for k, f in enumerate(archivos):
            z = np.load(f, allow_pickle=True)
            D.append(pd.DataFrame({"p": z["proba"][:, 1], "pl": k}, index=z["claves"]))
        D = pd.concat(D)
        y = y3.loc[D.index].astype(int).values
        p, pl = D.p.values, D.pl.values
        c, ts = np.zeros(len(y), int), []
        for k in np.unique(pl):
            t = youden(y[pl != k], p[pl != k])
            ts.append(t)
            c[pl == k] = p[pl == k] >= t
        UMB[(reg, a)] = float(np.median(ts))
        res.append((met(y, (p >= .5).astype(int)), met(y, c), float(np.median(ts)), a))
    res.sort(key=lambda r: -r[0][0])
    for m05, my, t, a in res:
        FILAS_Y.append(["%s \u2014 %s" % (reg.capitalize(), ARQ[a]), "0,5"] + [fmt(v) for v in m05])
        FILAS_Y.append(["", "Youden (%s)" % fmt(t)] + [fmt(v) for v in my])
D = []
for k, f in enumerate(sorted(x for x in glob.glob(P + "capa3/mandibula/cv/pred__cv__*.npz") if "__efficientnet_b3__" in os.path.basename(x))):
    z = np.load(f, allow_pickle=True)
    D.append(pd.DataFrame({"p": z["proba"][:, 1], "pl": k}, index=z["claves"]))
D = pd.concat(D)
y, p, pl = y3.loc[D.index].astype(int).values, D.p.values, D.pl.values
UMB[("mandibula", "efficientnet_b3")] = float(np.median([youden(y[pl != k], p[pl != k]) for k in np.unique(pl)]))

# --- Semillas en la particion de validacion (los modelos finales se entrenaron solo con entrenamiento)
CL2 = ["rodilla", "cadera", "mandibula", "otra"]
POS = [("Capa 1", "EfficientNet-B3", "capa1/final/pred__final__efficientnet_b3__s%d.npz",
        etiquetas("etiqueta_capa1", ["valida", "anomalia"]), 0.5),
       ("Capa 2", "ResNet34-OAI", "capa2/final/pred__final__resnet34_oai__s%d.npz", etiquetas("etiqueta_capa2", CL2), None),
       ("Rodilla", "Swin-T", "capa3/rodilla/final/pred__final__rodilla__swin_t__s%d.npz", y3, UMB[("rodilla", "swin_t")]),
       ("Cadera", "EfficientNet-B3", "capa3/cadera/final/pred__final__cadera__efficientnet_b3__s%d.npz", y3,
        UMB[("cadera", "efficientnet_b3")]),
       ("Mandíbula", "EfficientNet-B3", "capa3/mandibula/final/pred__final__mandibula__efficientnet_b3__s%d.npz", y3,
        UMB[("mandibula", "efficientnet_b3")])]
FILAS_S, CONF, JS = [], [], []
for pos, arq, f, lab, t in POS:
    mejor = None
    for s in (42, 43, 44):
        z = np.load(P + f % s, allow_pickle=True)
        y = lab.loc[list(z["claves"])].astype(int).values
        pr = z["proba"]
        c = pr.argmax(1) if t is None else (pr[:, 1] >= t).astype(int)
        m = met(y, c)
        FILAS_S.append([pos if s == 42 else "", str(s)] + [fmt(v) for v in m])
        if mejor is None or m[0] > mejor[0]:
            mejor = (m[0], s)
    if t is None:
        um = "Clase más probable"
    elif t == 0.5:
        um = "0,5"
    else:
        um = "Youden (%s)" % ("%.4f" % t).replace(".", ",")
    CONF.append([pos, arq, str(mejor[1]), um])
    JS.append({"posicion": pos, "arquitectura": arq, "semilla": mejor[1], "umbral": t})
print(CONF)
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pipeline_formado.json"), "w", encoding="utf-8") as fh:
    json.dump(JS, fh, ensure_ascii=False, indent=1)

# --- Documento
d = docx.Document(RUTA)
d.save(RESPALDO)
B = list(d.element.body.iterchildren())


def par(pref):
    return [e for e in B if e.tag.endswith('}p') and Paragraph(e, d).text.startswith(pref)]


def cambiar(pref, viejo, nuevo):
    e = par(pref)
    assert len(e) == 1, pref
    assert not e[0].xpath('.//w:fldChar|.//w:instrText'), pref
    r = Paragraph(e[0], d).runs[-1]
    assert viejo in r.text, pref
    r.text = r.text.replace(viejo, nuevo)


cambiar("Validación cruzada. Cinco pliegues", "la elección final de cada capa queda para la revisión de los resultados.",
        "la elección final de cada capa está en «Pipeline formado».")
cambiar("Interpretación. El umbral de Youden no cambia",
        "Registramos esta comparación sin cambiar la configuración de referencia, que sigue con el umbral 0,5.",
        "La decisión sobre el umbral está en «Pipeline formado».")

H = [e for e in B if e.tag.endswith('}p') and Paragraph(e, d).text == "Observaciones"
     and Paragraph(e, d).style.name.startswith("Heading")][-1]
VI = par("Prueba cerrada. Todas las cifras")[0]
NO = par("Placas por capa y partición")[0]
T7 = [e for e in B if e.tag.endswith('}tbl') and len(Table(e, d).columns) == 7][0]
T4 = [e for e in B if e.tag.endswith('}tbl') and len(Table(e, d).columns) == 4 and Table(e, d).rows[0].cells[0].text == "Capa"][0]


def poner(p, t):
    rs = p.runs
    if not rs:
        p.add_run(t)
        return
    rs[0].text = t
    for r in rs[1:]:
        r._r.getparent().remove(r._r)


def titulo(t):
    e = copy.deepcopy(H)
    poner(Paragraph(e, d), t)
    return e


def normal(t):
    e = copy.deepcopy(NO)
    poner(Paragraph(e, d), t)
    return e


def vineta(et, t):
    e = copy.deepcopy(VI)
    rs = Paragraph(e, d).runs
    assert rs[0].bold and len(rs) >= 2
    rs[0].text = et + " "
    rs[1].text = t
    for r in rs[2:]:
        r._r.getparent().remove(r._r)
    return e


def tabla(base, filas):
    e = copy.deepcopy(base)
    trs = e.xpath('./w:tr')
    for tr in trs[2:]:
        e.remove(tr)
    for _ in range(len(filas) - 2):
        e.append(copy.deepcopy(trs[1]))
    T = Table(e, d)
    assert len(T.columns) == len(filas[0])
    for fila, datos in zip(T.rows, filas):
        for c, t in zip(fila.cells, datos):
            poner(c.paragraphs[0], t)
    return e


M = ["Exactitud balanceada", "F1 macro", "MCC", "Sensibilidad", "Especificidad"]
nuevos = [
    titulo("Pipeline formado"),
    vineta("Por qué aplicamos Youden.", "Con el umbral 0,5, los modelos de la capa 3 se inclinan hacia la clase con más "
           "ejemplos. En mandíbula, con 611 lesiones y 52 normales, el modelo marca casi todo como lesión: especificidad "
           "de 0,25 o menos."),
    vineta("Qué hace.", "Elige el punto de corte que mejor equilibra la sensibilidad y la especificidad, es decir, el que "
           "hace máxima la suma de ambas. No cambia el modelo ni requiere reentrenar; solo cambia a partir de qué "
           "probabilidad decimos «hallazgo»."),
    vineta("Cómo lo calculamos.", "Con las probabilidades de la validación cruzada probamos todos los cortes posibles y "
           "nos quedamos con el que da la mayor sensibilidad + especificidad − 1. Para no medir el resultado con los "
           "mismos datos que eligieron el umbral, el umbral de cada pliegue se calcula con los otros cuatro. El umbral "
           "del pipeline es la mediana de los cinco, y lo fijamos antes de abrir la prueba."),
    normal("Rodilla y cadera con el umbral 0,5 y con el umbral de Youden, calculado igual que en mandíbula (validación "
           "cruzada; entre paréntesis, la mediana de los umbrales de los cinco pliegues):"),
    tabla(T7, [["Región y arquitectura", "Umbral"] + M] + FILAS_Y),
    vineta("Regla única en la capa 3.", "Aplicamos Youden en las tres regiones. En rodilla los umbrales quedan cerca de "
           "0,5 y el resultado casi no cambia; en cadera, EfficientNet-B3 pasa de 0,876 a 0,908 de exactitud balanceada "
           "y de 0,817 a 0,903 de sensibilidad, y en mandíbula de 0,562 a 0,738. Una regla igual para las tres regiones "
           "es más fácil de justificar que elegir el umbral región por región."),
    vineta("Elección de los modelos.", "En cada capa y región elegimos la arquitectura con la validación cruzada, "
           "mirando a la vez exactitud balanceada, F1 macro, MCC, sensibilidad y especificidad, y en la capa 3 con el "
           "umbral de Youden. En la capa 1 pesa más la sensibilidad, porque una anomalía no detectada llega a la capa 3."),
    vineta("Elección de la semilla.", "Cada arquitectura tiene tres modelos finales (semillas 42, 43 y 44), entrenados "
           "solo con la partición de entrenamiento. Los comparamos en la partición de validación, que no usaron para "
           "entrenar, y elegimos el de mayor exactitud balanceada."),
    normal("Modelos finales elegidos, por semilla, en la partición de validación (capa 3 con el umbral de Youden; en la "
           "capa 2, la sensibilidad de la región con menos aciertos):"),
    tabla(T7, [["Posición", "Semilla"] + M] + FILAS_S),
    normal("Configuración del pipeline, fijada antes de abrir la prueba:"),
    tabla(T4, [["Posición", "Arquitectura", "Semilla", "Umbral"]] + CONF),
    vineta("Umbrales en los extremos.", "En cadera (0,10) y mandíbula (0,997) los modelos dan probabilidades casi "
           "siempre cercanas a 0 o a 1, así que el mejor corte queda en un extremo. Ahí un cambio pequeño en las "
           "probabilidades cambia muchas decisiones, y el umbral, calculado con los modelos de la validación cruzada, "
           "puede no comportarse igual en el modelo final: en cadera, con la semilla 42, el mismo umbral baja la "
           "exactitud balanceada de 0,906 a 0,838. Lo declaramos como limitación; la sensibilidad y la especificidad de "
           "la prueba pueden alejarse de las de validación."),
    vineta("Validación pequeña.", "La partición de validación tiene 16 fracturas de cadera y 9 normales de mandíbula, así "
           "que parte de la diferencia entre semillas es ruido."),
    vineta("Sin cambios después de la prueba.", "La configuración queda fija antes de abrir la prueba. Si se cambia algo "
           "después de verla, lo reportamos como análisis posterior y no como el resultado principal."),
]
ancla = VI
for e in nuevos:
    ancla.addnext(e)
    ancla = e
d.save(RUTA)
print("ok", len(nuevos))
