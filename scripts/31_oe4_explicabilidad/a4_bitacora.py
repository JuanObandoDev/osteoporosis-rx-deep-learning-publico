"""OE4: escribe la Actividad 4 en la Bitacora OE4 con los valores de resultados/oe4/estabilidad/resumen_estabilidad.json."""
import json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
R = json.load(open(os.path.join(OE4, "estabilidad", "resumen_estabilidad.json"), encoding="utf8"))
E = {f["region"]: f for f in R["estabilidad_lime"]}
A = {(f["region"], f["particion"], f["par"]): f for f in R["acuerdo"]}
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
PAR = {"gradcam|gradcam_pp": "Grad-CAM y Grad-CAM++", "gradcam|lime": "Grad-CAM y LIME", "gradcam_pp|lime": "Grad-CAM++ y LIME"}
n = lambda x, k=3: f"{x:.{k}f}".replace(".", ",").replace("-", "−")
ic = lambda v: f"{n(v[0])} ({n(v[1])}–{n(v[2])})"
m = lambda r, p: n(A[r, "prueba", p]["spearman"][0])
assert all(f["diferencia"][1] > 0 for f in A.values())          # todo acuerdo supera al de otra radiografia
assert all(f["jaccard"][1] > .6 and f["hallazgo"] > f["normal"] for f in E.values())
assert [E[r]["por_debajo_0_5"] for r in NOM] == [3, 2, 0]

b = U.Bitacora("oe4_a4")
T = "Actividad 4 — Estabilidad y acuerdo entre técnicas"
assert not b.existe(T), "la Actividad 4 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Responder dos preguntas: si LIME señala las mismas zonas al repetirlo y si las tres técnicas señalan zonas "
    "parecidas en la misma radiografía.")
b.B("Ajuste al plan.", "Anotamos la Enmienda 4 antes de medir. Precisa la muestra, las semillas y la referencia del acuerdo. Las dos "
    "medidas son descriptivas: no tienen un umbral para aprobar.")
b.B("Estabilidad de LIME.", "Repetimos LIME con 5 semillas (2026 a 2030) en las 30 radiografías por región de las pruebas de cordura. "
    "Medimos con Jaccard cuánto coinciden los 5 segmentos principales a favor del hallazgo. Al repetir la semilla 2026 obtuvimos "
    "exactamente los mismos pesos de los mapas ya guardados.")
b.tabla([["Región", "Jaccard, media (IC95)", "Por azar", "Mínimo", "Normales", "Con hallazgo"]] +
        [[NOM[r], ic(f["jaccard"]), n(f["azar"]), n(f["jaccard_min"]), n(f["normal"]), n(f["hallazgo"])] for r, f in E.items()],
        [1400, 2600, 1100, 1100, 1300, 1500])
b.figura("a4_estabilidad_lime.png", "Coincidencia de LIME entre 5 semillas, por radiografía y región.",
         "LIME repite la mayoría de las zonas y queda muy por encima del azar. En promedio, "
         f"{n(E['rodilla']['comunes_a_las_5_media'], 1)}, {n(E['cadera']['comunes_a_las_5_media'], 1)} y "
         f"{n(E['mandibula']['comunes_a_las_5_media'], 1)} de los 5 segmentos aparecen en las cinco repeticiones en rodilla, cadera y "
         "mandíbula. Es más estable en las radiografías con hallazgo. En 3 de rodilla y 2 de cadera la coincidencia es menor de 0,5, así "
         "que un mapa individual de LIME puede variar.")
b.B("Acuerdo entre técnicas.", "Comparamos los mapas con la correlación de Spearman en las 621 radiografías de prueba. Como un modelo "
    "puede mirar siempre el mismo lugar, comparamos también cada mapa con el de la otra técnica en otra radiografía. Esa es la referencia.")
b.tabla([["Comparación", "Región", "Prueba", "Misma radiografía, mediana (IC95)", "Otra radiografía", "Comparadas"]] +
        [[PAR[p], NOM[r], "Interna" if c == "prueba" else "Externa", ic(f["spearman"]), n(f["otra"]),
          f"{f['radiografias'] - f['sin_comparar']} de {f['radiografias']}"]
         for p in PAR for r in NOM for c in ("prueba", "prueba_externa") if (r, c, p) in A for f in [A[r, c, p]]],
        [2300, 1200, 1000, 2500, 1100, 1300])
b.figura("a4_acuerdo.png", "Acuerdo entre técnicas en la prueba interna, en la misma radiografía y en otra.",
         "Todas las parejas se parecen más en la misma radiografía que en otra. Grad-CAM y LIME, que calculan el mapa de formas muy "
         f"distintas, tienen un acuerdo moderado ({m('rodilla', 'gradcam|lime')} en rodilla, {m('cadera', 'gradcam|lime')} en cadera y "
         f"{m('mandibula', 'gradcam|lime')} en mandíbula). En cadera, Grad-CAM++ y LIME casi no coinciden "
         f"({m('cadera', 'gradcam_pp|lime')}). La prueba externa de rodilla y mandíbula da valores similares.")
b.B("Lectura de Grad-CAM++.", f"En rodilla casi repite a Grad-CAM ({m('rodilla', 'gradcam|gradcam_pp')}), así que no aporta una segunda "
    "opinión. Las dos técnicas comparten casi todo el cálculo, por lo que su acuerdo no confirma el resultado. En cadera es donde más se "
    f"separan ({m('cadera', 'gradcam|gradcam_pp')}), en línea con la alerta de la Actividad 3.")
b.B("Limitaciones.", "El acuerdo y la estabilidad no indican que la zona sea la correcta. Un acuerdo moderado significa que las técnicas "
    "difieren en parte de la imagen; también influye que LIME trabaja con segmentos grandes. En cadera hay solo 54 radiografías y los "
    "intervalos son más anchos. En rodilla interna no se comparan las radiografías con mapa vacío: 12 con Grad-CAM y 7 con Grad-CAM++ "
    "frente a LIME.")
b.B("Decisión.", "Mantenemos Grad-CAM como técnica principal y LIME como segunda opinión. Grad-CAM++ queda como complemento. Los mapas "
    "individuales de LIME se leen con cautela.")
b.B("Qué sigue.", "La Actividad 5 mide si los mapas señalan la articulación o la lesión más de lo esperado por azar.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a4_*.py) y resultados/oe4/estabilidad.")
b.guardar()
