# OE3, Actividad 11: registro comparativo final (sin lectores propios) y resumen de las listas de verificacion.
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma, con_ic
from bitacora_oe3 import Bitacora, RAIZ

L = lambda n: json.load(open(os.path.join(SALIDA, n), encoding="utf-8"))
a2, a3, a4, a7, a8 = L("a2_capas.json"), L("a3_punta_a_punta.json"), L("a4_externa.json"), L("a7_lineas_base.json"), L("a8_literatura.json")
capa0 = json.load(open(os.path.join(RAIZ, "app", "frontend", "src", "contenido", "resultados.json"), encoding="utf-8"))["oe3"]["capa0"]
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
REF = {"rodilla": "C25 (columna)", "cadera": "C18", "mandibula": "C21"}


def v(x):
    return coma(x["valor"]) if isinstance(x, dict) else coma(x)


def mejor_base(r, fam):
    c = [(x["prueba"]["metricas"]["auc_roc"]["valor"], x["prueba"]["metricas"]) for k, x in a7.items()
         if k.startswith(r + "|" + fam + "|")]
    return max(c, key=lambda t: t[0])[1]


b = Bitacora("a11")
T = "Actividad 11 — Registro comparativo del OE3"
assert not b.existe(T)
b.quitar("Pendiente. (1) Actividades 9 y 10")
b.H(T)
b.B("Propósito.", "Reunir en una sola tabla los resultados del OE3 (capas, pipeline completo, prueba interna y externa, "
    "líneas base y especialistas de la literatura) y revisar qué tanto cumple el estudio las guías de reporte CLAIM 2024, "
    "TRIPOD+AI y STARD 2015. La hacemos sin los lectores propios, porque las actividades 9 y 10 siguen en pausa; cuando "
    "haya lectura se agregan su fila y los ítems de las listas que dependen de ella, sin rehacer lo demás.")

b.P("Tabla comparativa por región (capa 3, umbral de Youden del OE2; sensibilidad y especificidad con IC95):")
filas = [["Región", "Fuente del resultado", "Sensibilidad", "Especificidad", "AUC-ROC", "Exactitud bal."]]
for r in NOM:
    c3 = a2["capa3"][r]["youden"]["metricas"]
    filas.append([NOM[r], "Capa 3, prueba interna", con_ic(c3["sensibilidad"]), con_ic(c3["especificidad"]),
                  con_ic(c3["auc_roc"]), v(c3["exactitud_balanceada"])])
    p = a3["regiones"][r]
    filas.append(["", "Pipeline completo, prueba interna", con_ic(p["sensibilidad"]), con_ic(p["especificidad"]), "—",
                  v(p["exactitud_balanceada"])])
    if r in a4["capa3"]:
        e = a4["capa3"][r]["youden"]["metricas"]
        filas.append(["", "Capa 3, prueba externa", con_ic(e["sensibilidad"]), con_ic(e["especificidad"]),
                      con_ic(e["auc_roc"]), v(e["exactitud_balanceada"])])
        pe = a4["punta_a_punta"]["regiones"][r]
        filas.append(["", "Pipeline completo, prueba externa", con_ic(pe["sensibilidad"]), con_ic(pe["especificidad"]), "—",
                      v(pe["exactitud_balanceada"])])
    else:
        filas.append(["", "Prueba externa", "Sin datos", "Sin datos", "—", "—"])
    for fam, nom in (("atajo", "Línea base: atajo (6 rasgos)"), ("textura", "Línea base: textura GLCM+LBP")):
        m = mejor_base(r, fam)
        filas.append(["", nom, v(m["sensibilidad"]), v(m["especificidad"]), con_ic(m["auc_roc"]), v(m["exactitud_balanceada"])])
    s = a8["capa3"][r]
    filas.append(["", "Especialistas, literatura %s" % REF[r], coma(s["sensibilidad"]["referencia"]),
                  coma(s["especificidad"]["referencia"]), "—", "—"])
    filas.append(["", "Veredicto de no inferioridad (A8)", s["sensibilidad"]["veredicto"], s["especificidad"]["veredicto"], "—", s["region"]])
    filas.append(["", "Lectores propios (A9–A10)", "Pendiente", "Pendiente", "Pendiente", "Pendiente"])
b.tabla(filas, [1000, 2400, 1500, 1500, 1500, 1100], size=7)

b.P("Capas de control del pipeline (prueba interna y externa):")
c1i, c1e = a2["capa1"]["global"], a4["capa1"]
filas = [["Capa", "Qué se mide", "Prueba interna", "Prueba externa"],
         ["Capa 0", "Radiografías reales rechazadas", "%d de %d" % tuple(capa0["interna"]), "%d de %d" % tuple(capa0["externa"])],
         ["Capa 0", "No radiografías rechazadas (conjunto aparte)", "%d de %d" % tuple(capa0["no_radiografias"][:2]), "—"],
         ["Capa 1", "Anomalías detectadas (sensibilidad)", con_ic(c1i["sensibilidad"]), con_ic(c1e["anomalias_detectadas"])],
         ["Capa 1", "Válidas aceptadas (especificidad)", con_ic(c1i["especificidad"]), con_ic(c1e["validas_aceptadas"])],
         ["Capa 2", "Región correcta (exactitud)", con_ic(a2["capa2"]["exactitud"]), con_ic(a4["capa2"]["exactitud"])],
         ["Pipeline", "Anomalías detenidas antes de la capa 3", con_ic(a3["anomalias_detenidas"]), con_ic(a4["punta_a_punta"]["anomalias_detenidas"])]]
b.tabla(filas, [1100, 3300, 2300, 2300], size=8)
b.B("Lectura de la tabla.", "Las capas de control funcionan dentro y fuera de la institución, y el pipeline completo "
    "cuesta poco frente a la capa 3 sola (en rodilla la sensibilidad baja de 0,935 a 0,897). En la capa 3, rodilla y "
    "cadera discriminan bien en la prueba interna, pero rodilla cae en la prueba externa y en cadera el atajo casi iguala "
    "al modelo (análisis complementario 2). Mandíbula es la región más débil. Frente a la literatura, rodilla es no "
    "inferior solo de forma descriptiva (la referencia es de columna), cadera es no concluyente y mandíbula es inferior en "
    "sensibilidad; el análisis complementario 1 muestra que la prueba no tiene tamaño para demostrar no inferioridad en "
    "ninguna región. La capa 1 externa solo tuvo 2 anomalías.")

# Resumen de las listas de verificacion (se cuentan los estados del archivo Markdown)
md = open(os.path.join(RAIZ, "documentos", "oe3", "listas_verificacion_OE3.md"), encoding="utf-8").read()
ESTADOS = ["Cumplido", "Parcial", "Pendiente A9–A10", "OE4", "No disponible", "Documento final"]
filas = [["Guía", "Ítems o secciones"] + ESTADOS]
for guia, titulo in (("STARD 2015", "## STARD 2015"), ("CLAIM 2024", "## CLAIM 2024"), ("TRIPOD+AI", "## TRIPOD+AI")):
    bloque = md.split(titulo, 1)[1].split("\n## ", 1)[0]
    estados = Counter(f.strip().split("|")[-2].strip() for f in bloque.splitlines()
                      if f.startswith("|") and not f.startswith("|---") and not re.match(r"\|\s*(Ítem|Sección)\s*\|", f))
    filas.append([guia, sum(estados.values())] + [estados.get(e, 0) for e in ESTADOS])
b.tabla(filas, [1300, 1000, 1000, 900, 1100, 800, 1100, 1100], size=8)
b.B("Listas de verificación.", "Las tres listas, ítem por ítem, con el lugar donde se cumple cada uno, están en "
    "documentos/oe3/listas_verificacion_OE3.md. STARD 2015 va con su numeración oficial; CLAIM 2024 y TRIPOD+AI van por "
    "sección, y su numeración exacta debe verificarse contra las listas oficiales antes del documento final. La mayoría de "
    "los ítems ya está cubierta por las bitácoras del OE2 y del OE3. Los parciales vienen sobre todo de los datos públicos "
    "(sin fechas, demografía ni densitometría), de que el estudio no tiene registro externo y de que falta dibujar el "
    "diagrama de flujo.")
b.B("Pendientes que dejan las listas.", "(1) Lectores propios y aval de ética para ellos (actividades 9 y 10, en pausa). "
    "(2) Explicabilidad validada (OE4). (3) Diagrama de flujo del pipeline con los destinos de la Actividad 3. "
    "(4) Registro externo del estudio. (5) Verificar la numeración de CLAIM 2024 y TRIPOD+AI.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a11_bitacora.py; documentos/oe3/listas_verificacion_OE3.md; los resultados "
    "vienen de resultados/oe3 (a2 a a8 y c1 a c3).")
b.guardar()
