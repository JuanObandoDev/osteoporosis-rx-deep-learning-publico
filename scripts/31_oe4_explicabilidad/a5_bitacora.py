"""OE4: escribe la Actividad 5 en la Bitacora OE4 con los valores de resultados/oe4/localizacion/resumen_localizacion.json."""
import json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
J = json.load(open(os.path.join(OE4, "localizacion", "resumen_localizacion.json"), encoding="utf8"))
P = {p["region"]: p for p in J["principal"]}; Q = {(s["analisis"], s["region"], s["particion"], s["tecnica"], s["zona"]): s for s in J["secundarios"]}
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}; ZP = {"rodilla": "articulacion", "cadera": "articulacion", "mandibula": "lesion"}
TEC = {"gradcam": "Grad-CAM", "gradcam_pp": "Grad-CAM++", "lime": "LIME"}
n = lambda x, k=2: f"{x:.{k}f}".replace(".", ",").replace("-", "−")
pc = lambda x: n(100 * x, 1) + " %"
ic = lambda v, c="ic95", e=1, k=2: f"{n(v['valor'] * e, k)} ({n(v[c][0] * e, k)} a {n(v[c][1] * e, k)})"
s_ = lambda a, r, p="prueba", t="gradcam", z=None: Q[a, r, p, t, z or ZP[r]]
val = lambda r, k: P[r][k]["valor"]
assert [P[r]["decision"] for r in NOM] == ["mas que el azar", "no concluyente", "mas que el azar"]
fr = [f for f in J["fracturas_anotadas"] if f["tecnica"] == "gradcam"]; assert len(fr) == 4 and all(f["punto_maximo"] == 1 for f in fr)

b = U.Bitacora("oe4_a5")
T = "Actividad 5 — Localización"
assert not b.existe(T), "la Actividad 5 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Responder la pregunta principal de este objetivo: si los modelos miran la articulación (rodilla y cadera) o la lesión "
    "anotada (mandíbula) más de lo esperado por azar.")
b.B("Ajuste al plan.", "Anotamos la Enmienda 5 antes de medir. Precisa cómo se dibujan las zonas y cómo se calcula cada referencia. "
    "La muestra, las zonas y la decisión no cambian. Hasta ese momento solo habíamos visto los tres mapas de prueba de la Actividad 3.")
b.B("Procedimiento.", "Medimos qué proporción de la activación de Grad-CAM cae dentro de la zona, en las radiografías con hallazgo de la "
    "prueba interna. La comparamos con dos referencias. El área: un enriquecimiento de 1 equivale a repartir el calor por igual. El mapa "
    "de otra radiografía: controla que el modelo mire siempre el mismo lugar.")
b.B("Criterio.", "La activación se concentra más que por azar si supera las dos referencias, con intervalos del 98,3 % por ser tres "
    "regiones. Si supera solo una, el resultado es no concluyente.")
b.B("Comprobaciones.", "Una activación uniforme da un enriquecimiento de 1. Revisamos sobre las imágenes que las zonas caen en su sitio y "
    "repetimos el cálculo principal con otro código, que dio los mismos valores.")
b.B("Resultado principal.", "Se cumple en rodilla y en mandíbula. En cadera es no concluyente:")
DEC = {"mas que el azar": "Más que el azar", "no concluyente": "No concluyente", "sin evidencia": "Sin evidencia"}
b.tabla([["Región y zona", "n", "Activación en la zona", "Área", "Enriquecimiento (IC98,3)", "Diferencia con otro mapa, puntos (IC98,3)", "Decisión"]] +
        [[f"{NOM[r]}, {'lesión' if r == 'mandibula' else 'articulación'}", str(p["n"]), pc(val(r, "activacion")), pc(val(r, "area")), ic(p["enriquecimiento"], "ic98"),
          ic(p["diferencia_intercambiado"], "ic98", 100, 1), DEC[p["decision"]]] for r, p in P.items()], [1700, 500, 1100, 800, 1900, 2100, 1300])
b.figura("a5_localizacion.png", "Concentración de Grad-CAM en la zona de interés frente a las dos referencias. Barras: IC98,3. Línea "
         "punteada: azar. Marcador vacío: no la supera.",
         f"En rodilla y mandíbula el calor se concentra en la zona {n(val('rodilla', 'enriquecimiento'), 1)} y "
         f"{n(val('mandibula', 'enriquecimiento'), 1)} veces más que un reparto uniforme, y más que con el mapa de otra radiografía. En "
         "cadera supera al área, pero el mapa de otro paciente cae en la articulación en una proporción similar. Con 20 fracturas no "
         "podemos saber si el modelo sigue la anatomía de cada paciente o mira un lugar parecido en todas.")
b.B("Magnitud.", f"Superar al azar no equivale a localizar bien. En rodilla, el {pc(val('rodilla', 'activacion'))} de la activación cae en la "
    f"articulación; en mandíbula, solo el {pc(val('mandibula', 'activacion'))} cae en la lesión, que ocupa el {pc(val('mandibula', 'area'))} "
    f"de la imagen. El punto más activo queda en la zona, o a una celda de ella, en el {pc(val('rodilla', 'punto_maximo'))} de las rodillas "
    f"(por azar, {pc(val('rodilla', 'punto_azar'))}) y en el {pc(val('mandibula', 'punto_maximo'))} de las mandíbulas (por azar, "
    f"{pc(val('mandibula', 'punto_azar'))}).")
b.figura("a5_ejemplos.png", "Mejor caso, caso mediano y peor caso de cada región según el enriquecimiento de Grad-CAM. Contorno celeste: zona de "
         "interés.",
         "Elegimos los casos por regla, no por su aspecto. El calor es amplio y rebasa la zona incluso en los mejores casos. En los peores "
         "cae fuera: en la pierna, en el muslo o en otra parte de la mandíbula.")
b.B("Rodilla y cadera por zona anatómica.", "Activación de Grad-CAM y, entre paréntesis, el área de cada zona:")
z3 = lambda r, z: (lambda s: f"{pc(s['activacion']['valor'])} ({pc(s['area']['valor'])})")(s_("total" if z == "articulacion" else "zona", r, z=z))
b.tabla([["Región", "Articulación", "Resto del hueso", "Fuera del hueso"]] + [[NOM[r]] + [z3(r, z) for z in ("articulacion", "resto_hueso", "fuera_hueso")]
        for r in ("rodilla", "cadera")], [1500, 2400, 2400, 2400])
b.P("Cerca de la mitad de la activación cae fuera del hueso en las dos regiones, aunque menos de lo que corresponde a su área. Esa parte se "
    "estudia en la Actividad 6.")
b.B("Análisis secundarios.", "Son descriptivos, con IC95 y sin decisión:")
F = [("Rodilla, osteopenia", s_("osteopenia", "rodilla")), ("Rodilla, osteoporosis", s_("osteoporosis", "rodilla")), ("Rodilla, prueba externa", s_("total", "rodilla", "prueba_externa")),
     ("Rodilla, LIME", s_("total", "rodilla", t="lime")), ("Cadera, LIME", s_("total", "cadera", t="lime")),
     ("Cadera, articulación y región trocantérica", s_("zona", "cadera", z="articulacion_trocanter")),
     ("Mandíbula, prueba externa", s_("total", "mandibula", "prueba_externa")), ("Mandíbula, reabsorción ósea", s_("zona", "mandibula", z="reabsorcion")),
     ("Mandíbula, periodontitis apical", s_("zona", "mandibula", z="periapical")), ("Mandíbula, aciertos", s_("aciertos", "mandibula")),
     ("Mandíbula, errores", s_("errores", "mandibula")), ("Mandíbula, LIME", s_("total", "mandibula", t="lime"))]
b.tabla([["Análisis", "n", "Enriquecimiento (IC95)", "Diferencia con otro mapa, puntos (IC95)"]] +
        [[a, str(s["n"]), ic(s["enriquecimiento"]), ic(s["diferencia_intercambiado"], e=100, k=1)] for a, s in F], [3400, 600, 2300, 2900])
sup = [s for k, s in Q.items() if k[0] == "total" and k[1] != "cadera"]; assert len(sup) == 12 and all(s["enriquecimiento"]["ic95"][0] > 1 and s["diferencia_intercambiado"]["ic95"][0] > 0 for s in sup)
b.B("Lectura.", "El resultado de rodilla y de mandíbula se repite en la prueba externa y con las otras dos técnicas. En cadera, ampliar la "
    "zona a la región trocantérica no cambia la conclusión. En mandíbula, los errores muestran un enriquecimiento algo menor que los aciertos, "
    "pero los intervalos se cruzan.")
b.B("Fracturas anotadas.", "En las cuatro fracturas de FracAtlas, el punto más activo de Grad-CAM cae sobre la fractura o a una celda de ella, "
    f"con enriquecimientos de {n(min(f['enriquecimiento'] for f in fr), 1)} a {n(max(f['enriquecimiento'] for f in fr), 1)}. Son solo cuatro casos "
    "de tres grupos y no permiten generalizar.")
b.B("Limitaciones.", "En rodilla no hay lesión que localizar: mirar la articulación es plausible, pero no prueba que el modelo mida la baja masa "
    "ósea. Las placas tienen fondo negro, lo que favorece el enriquecimiento frente al área; la segunda referencia y la comparación con el resto "
    "del hueso lo compensan en parte. Las zonas se marcaron con asistencia de inteligencia artificial, sin especialista. Cadera tiene solo 20 "
    "fracturas; en las cuatro anotadas, la fractura queda total o mayormente fuera de la articulación. Cada celda de Grad-CAM es mayor que muchas lesiones de mandíbula.")
b.B("Conclusión.", "El modelo de rodilla mira la articulación y el de mandíbula se acerca a la lesión más que por azar, pero ninguno la delimita. "
    "Los mapas orientan sobre la zona que influye y no sirven para señalar una lesión.")
b.B("Qué sigue.", "La Actividad 6 estudia el calor fuera del hueso y si tapar la zona más activa cambia la predicción.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a5_*.py) y resultados/oe4/localizacion.")
b.guardar()
