# Registro de la Actividad 4 (prueba externa y generalizacion) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, UMBRAL, coma, con_ic
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a4_externa.json"), encoding="utf-8"))
NOM = {"rodilla": "Rodilla", "mandibula": "Mandíbula"}
kn = lambda x: "%d/%d" % (x["k"], x["n"])
c3, dif, pap = o["capa3"], o["diferencia"], o["punta_a_punta"]

b = Bitacora("a4")
assert not b.existe("Actividad 4 — Prueba externa y generalización")
b.H("Actividad 4 — Prueba externa y generalización")
b.B("Propósito.", "Medir si el pipeline mantiene su desempeño con radiografías de otras instituciones: rodilla de Mendeley "
    "(fxjm8fb6mw) y panorámicas de otras clínicas de Cluj-Napoca. Ninguna se usó para entrenar ni para fijar umbrales. "
    "También revisamos subgrupos de la prueba interna.")
b.B("Capas 1 y 2 en la prueba externa.", "La capa 1 detecta las 2 anomalías (placas de rodilla con metal) y acepta %s "
    "radiografías válidas. La capa 2 acierta la región en las %d radiografías válidas (150 de rodilla y 112 de mandíbula)." % (
        kn(o["capa1"]["validas_aceptadas"]), o["capa2"]["exactitud"]["n"]))
filas = [["Región y prueba", "Normal / hallazgo", "Sensibilidad", "Especificidad", "Exactitud bal.", "AUC-ROC"]]
a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"]
for r in ("rodilla", "mandibula"):
    for et, x in (("interna", a2[r]["youden"]), ("externa", c3[r]["youden"])):
        f, c = x["metricas"], x["conteos"]
        filas.append(["%s, %s" % (NOM[r], et), "%d / %d" % (c["n"] - c["positivos"], c["positivos"]),
                      con_ic(f["sensibilidad"]), con_ic(f["especificidad"]), con_ic(f["exactitud_balanceada"]), con_ic(f["auc_roc"])])
b.B("Capa 3 en la prueba externa.", "Con la región real y el umbral de Youden. La especificidad de mandíbula usa el "
    "intervalo de Wilson, porque la prueba externa solo tiene 5 panorámicas normales.")
b.tabla(filas, [1900, 1300, 1500, 1500, 1500, 1300], size=8)
b.figura("a4_interna_vs_externa.png", "Capa 3 con el umbral de Youden en la prueba interna y en la externa, con IC95.",
         "El desempeño cae en las dos regiones al cambiar de institución. En rodilla la caída es clara: la especificidad "
         "baja de 0,787 a 0,333 y el AUC-ROC de 0,907 a 0,653, y ningún IC95 de la diferencia incluye el cero. El modelo de "
         "rodilla aprendió rasgos propios de las placas de Zenodo que no se trasladan a Mendeley, lo que coincide con el "
         "atajo detectado en el OE2. En mandíbula la sensibilidad baja de 0,796 a 0,673; la especificidad (1 de 5 normales) "
         "no permite concluir nada.", ancho=5.8)
filas = [["Región", "Sensibilidad (IC95 de la diferencia)", "Especificidad", "Exactitud bal.", "AUC-ROC"]]
for r in ("rodilla", "mandibula"):
    d = dif[r]
    filas.append([NOM[r]] + ["%s (%s a %s)" % (coma(d[k]["diferencia"]), coma(d[k]["ic_inf"]), coma(d[k]["ic_sup"]))
                             for k in ("sensibilidad", "especificidad", "exactitud_balanceada", "auc_roc")])
b.B("Diferencia externa menos interna.", "Restamos réplica a réplica los remuestreos de las dos pruebas, que son "
    "independientes:")
b.tabla(filas, [1400, 2000, 1900, 1900, 1800], size=8)
b.B("Umbral 0,5 en la prueba externa.", "En rodilla da casi lo mismo que Youden (sensibilidad %s, especificidad %s). En "
    "mandíbula vuelve a marcar hallazgo en las 5 normales." % (
        coma(c3["rodilla"]["0_5"]["metricas"]["sensibilidad"]["valor"]), coma(c3["rodilla"]["0_5"]["metricas"]["especificidad"]["valor"])))
pr, pm = pap["regiones"]["rodilla"], pap["regiones"]["mandibula"]
b.B("Punta a punta en la prueba externa.", "Rodilla: sensibilidad %s y especificidad %s. Dos placas se quedan sin resultado: "
    "una la rechaza la capa 0 y otra la capa 1. Mandíbula: igual que la capa 3 sola (sensibilidad %s, especificidad %s), "
    "porque las capas previas no se equivocan." % (con_ic(pr["sensibilidad"]), con_ic(pr["especificidad"]),
                                                    con_ic(pm["sensibilidad"]), con_ic(pm["especificidad"])))
cf = o["cadera_por_fuente"]
fa, pe = cf["fracatlas_cadera"]["youden"], cf["pelvixnet_cadera"]["youden"]
b.B("Subgrupo: cadera por fuente (prueba interna).", "FracAtlas tiene 26 normales y 4 fracturas; PelviXNet, 8 normales y 16 "
    "fracturas. Con Youden: FracAtlas detecta %d de %d fracturas y acepta %d de %d normales; PelviXNet detecta %d de %d "
    "fracturas, pero solo acepta %d de %d normales. Casi todos los falsos positivos de cadera (6 de 7) son de PelviXNet. "
    "Con 0,5, PelviXNet acepta %d de %d normales. Es descriptivo por el tamaño. Sugiere que el modelo asocia a PelviXNet, "
    "la fuente con más fracturas, con la clase fractura: es el mismo tipo de atajo por fuente que vimos en el OE2." % (
        fa["tp"], fa["tp"] + fa["fn"], fa["tn"], fa["tn"] + fa["fp"], pe["tp"], pe["tp"] + pe["fn"], pe["tn"], pe["tn"] + pe["fp"],
        cf["pelvixnet_cadera"]["0_5"]["tn"], cf["pelvixnet_cadera"]["0_5"]["tn"] + cf["pelvixnet_cadera"]["0_5"]["fp"]))
an = o["anomalias_por_fuente"]
txt = "; ".join("%s %d/%d" % (k.replace("_", " "), v["detectadas"], v["n"]) for k, v in an.items())
b.B("Subgrupo: anomalías por fuente.", "Anomalías detectadas por la capa 1, sumando las dos pruebas: %s. Las únicas "
    "anomalías que se escapan son de FracAtlas cadera." % txt)
b.B("Limitación: rodilla bilateral frente a una rodilla.", "Habíamos fijado la regla «ancho/alto del contenido mayor que 1,3 = "
    "bilateral», con revisión a ojo de una muestra. La revisión la descarta: las proyecciones laterales de una rodilla "
    "también son anchas, y muchas placas AP con dos rodillas tienen una relación entre 0,9 y 1,25. Además, muchas placas "
    "de Zenodo son recortes rotados de la misma placa, y en miniatura no se distingue con seguridad si hay una o dos "
    "rodillas. No calculamos el subgrupo y lo declaramos como limitación (decisión del 17 de noviembre de 2026): el "
    "efecto del tipo de placa sobre el atajo de rodilla queda sin medir en el OE3.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a4_externa.py y a4_aspecto_rodilla.py (regla descartada, con su muestra en "
    "resultados/oe3/figuras/a4_muestra_tipo_placa.png); resultados en resultados/oe3/a4_externa.json.")
b.guardar()
