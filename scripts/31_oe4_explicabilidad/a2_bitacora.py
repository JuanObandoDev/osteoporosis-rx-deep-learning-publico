"""OE4: escribe la Actividad 2 en la Bitacora OE4 con los valores de los archivos de resultados."""
import json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
J = lambda *p: json.load(open(os.path.join(OE4, *p), encoding="utf8"))
D, Z, C, S, M = J("consistencia_marcado.json")["resumen"], J("zonas_congeladas.json"), J("cajas_mandibula_congeladas.json"), \
    J("lime_validacion", "seleccion.json"), J("mapas", "resumen_mapas.json")
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
n = lambda x, k=3: f"{x:.{k}f}".replace(".", ",")
R = M["regiones"]; el = S["elegida"]
G = {(g["segmentos"], g["relleno"]): g for g in S["por_combinacion"]}
P = {(g["segmentos"], g["relleno"], g["region"]): g for g in S["por_region"]}
e = G[el["segmentos"], el["relleno"]]; pe = lambda r: P[el["segmentos"], el["relleno"], r]
otra = G[50, "negro"]
assert (el["segmentos"], el["relleno"]) == (50, "media") and sum(v["radiografias"] for v in R.values()) == 621
ci, cx = C["resumen"]["prueba"], C["resumen"]["prueba_externa"]
vac = {t: sum(v["mapas_vacios"][t] for v in R.values()) for t in ("gradcam", "gradcam_pp", "lime")}

b = U.Bitacora("oe4_a2")
T = "Actividad 2 — Zonas de interés y generación de los mapas"
assert not b.existe(T), "la Actividad 2 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Dejar listos los dos elementos que comparamos en las actividades siguientes: las zonas de interés de cada "
    "radiografía de prueba y los mapas de las tres técnicas. Respetamos el orden del plan: primero congelamos las zonas, después "
    "elegimos los parámetros de LIME solo con validación y al final generamos los mapas de prueba.")
b.B("Ajustes al plan.", "Anotamos dos enmiendas antes de generar los mapas. La primera marca aparte la región trocantérica de la "
    "cadera, solo para un análisis de sensibilidad, y reparte por fuente la muestra de revisión. La segunda precisa detalles de "
    "LIME que el plan no fijaba. Ninguna cambia el desenlace principal.")
b.B("Marcado de cadera y rodilla.", "Marcamos el hueso y la articulación en las 386 radiografías de prueba, con asistencia de "
    "inteligencia artificial, con nombres neutros y sin ver etiquetas ni predicciones. Repetimos el marcado en 30 para medir su "
    f"consistencia: el Dice medio de la articulación es {n(D['cadera_articulacion']['media'])} en cadera y "
    f"{n(D['rodilla_articulacion']['media'])} en rodilla. Revisamos 30 radiografías con las zonas dibujadas y las "
    f"{Z['revision']['bien']} quedaron como «bien».")
b.B("Lesiones de mandíbula.", "Pasamos las cajas de reabsorción ósea y periodontitis apical del dataset al recorte que recibe el "
    "modelo. Las 235 imágenes reprocesadas son idénticas, píxel a píxel, a las del corpus. La lesión se ve en "
    f"{ci['lesion_visible']} de {ci['con_hallazgo']} radiografías internas con hallazgo y en {cx['lesion_visible']} de "
    f"{cx['con_hallazgo']} externas, y ocupa una mediana del {n(100 * ci['mediana_area'], 1)} % y del "
    f"{n(100 * cx['mediana_area'], 1)} % de la imagen. Revisamos ocho ejemplos y el caso cuya lesión queda fuera del recorte.")
b.figura("a2_zonas.png", "Zonas de interés de cada región. Verde: hueso; rojo: articulación; naranja en cadera: región "
         "trocantérica (solo sensibilidad); recuadros en mandíbula: lesiones anotadas en el dataset.",
         "Las zonas son la referencia contra la que medimos los mapas. En rodilla y cadera son anatómicas y aproximadas; en "
         "mandíbula son las lesiones que anotó el dataset, mucho más pequeñas. Por eso acertar dentro de la zona no exige lo mismo "
         "en las tres regiones y las analizamos por separado.")
b.B("Congelado.", f"Guardamos las zonas y las cajas con su huella SHA-256 ({Z['sha256_marcas'][:16]}… y "
    f"{C['sha256_radiografias'][:16]}…) antes de generar los mapas, para que no se puedan ajustar después de verlos.")
b.B("Elección de los parámetros de LIME.", "Probamos 50, 100 y 200 segmentos con relleno de la media de la imagen o negro, en 10 "
    "radiografías de validación por región (5 normales y 5 con hallazgo) y 3 semillas: 540 explicaciones de 1 000 muestras. "
    "Elegimos la combinación con mayor coincidencia entre semillas (Jaccard de los 5 segmentos principales) y, si la diferencia es "
    "menor de 0,02, la de mejor ajuste R²:")
b.tabla([["Segmentos", "Relleno", "Jaccard", "Jaccard por azar", "R²"]] +
        [[f"{s}" + (" (elegida)" if (s, r) == (el["segmentos"], el["relleno"]) else ""), "Media" if r == "media" else "Negro",
          n(g["jaccard"]), n(g["azar"]), n(g["r2"])] for (s, r), g in sorted(G.items())])
b.figura("a2_lime_validacion.png", "Coincidencia de LIME entre semillas en validación, por región, número de segmentos y relleno.",
         f"Con 50 segmentos LIME repite mejor las zonas que señala. Los dos rellenos empatan ({n(e['jaccard'])} y "
         f"{n(otra['jaccard'])}) y el R² decide por la media ({n(e['r2'])} frente a {n(otra['r2'])}). Con menos segmentos es más "
         "fácil coincidir, pero la coincidencia supera de lejos la esperada por azar. Esto mide estabilidad: no indica que las "
         "zonas señaladas sean clínicamente correctas.")
b.B("Diferencias entre regiones.", "Con la combinación elegida, el R² de validación es "
    f"{n(pe('rodilla')['r2'])} en rodilla, {n(pe('cadera')['r2'])} en cadera y {n(pe('mandibula')['r2'])} en mandíbula. LIME resume "
    "peor al modelo de mandíbula, y además cada segmento ocupa cerca del 2 % de la imagen, más que la lesión interna mediana. En esa "
    "región sus mapas ubican con poca precisión.")
b.B("Comprobación de las técnicas.", "Antes de usar la prueba verificamos el cálculo con validación. Las explicaciones de LIME, "
    "cuyas perturbaciones armamos en la GPU, son idénticas a las del paquete original en una radiografía por región con los dos "
    "rellenos. Grad-CAM coincide con el cálculo clásico de CAM y sus valores reconstruyen la salida del modelo.")
b.B("Grad-CAM++ en estos modelos.", "Los tres modelos terminan en un promedio global y una capa lineal, de modo que el gradiente es "
    "igual en todas las posiciones del mapa. En consecuencia, Grad-CAM equivale a CAM, y Grad-CAM++ no pondera por posición: solo "
    "cambia el peso de cada canal y descarta los que restan evidencia. Es una explicación complementaria menos independiente de lo "
    "que su nombre sugiere, y lo tenemos en cuenta al comparar las técnicas.")
b.figura("a2_tecnicas_validacion.png", "Las tres técnicas en la primera radiografía con hallazgo de la muestra de validación de cada "
         "región. Más rojo indica más evidencia a favor del hallazgo.",
         "Mostramos radiografías de validación, no de prueba, porque los mapas de prueba no se interpretan hasta pasar las pruebas de "
         "cordura. Grad-CAM y Grad-CAM++ dan manchas suaves, porque parten de una rejilla de 16 × 16; LIME señala segmentos con borde "
         "definido. Son ejemplos elegidos por orden, no por su aspecto, y no permiten concluir cómo se comporta cada modelo.")
b.B("Mapas de prueba.", "Generamos los mapas de las tres técnicas en las 621 radiografías de prueba, siempre para la clase hallazgo:")
b.tabla([["Región", "Interna", "Externa", "Mapas vacíos (Grad-CAM / Grad-CAM++ / LIME)", "R² de LIME, mediana"]] +
        [[NOM[r], R[r]["por_particion"]["prueba"], R[r]["por_particion"].get("prueba_externa", "—"),
          " / ".join(str(R[r]["mapas_vacios"][t]) for t in vac), n(R[r]["lime_r2_mediana"])] for r in NOM], [1500, 1200, 1200, 3300, 1800])
dif = max(v["dif_max_probabilidad_oe3"] for v in R.values())
med = max(v["dif_mediana_probabilidad_oe3"] for v in R.values())
cru = {r: R[r]["cruzan_umbral_fp32_oe3"] for r in NOM}
vr = R["rodilla"]["vacios_gradcam"]
assert cru["rodilla"] == 0 and vac["lime"] == 0 and vr["con_hallazgo"] == 0 and vr["p_max"] < 1e-5
assert all(R[r]["mapas_vacios"][t] == 0 for r in ("cadera", "mandibula") for t in vac)
b.B("Control.", "Están las 621 radiografías en las tres técnicas y cada mapa suma 1 dentro de la imagen, sin el relleno negro, salvo "
    f"los vacíos. Los {vac['gradcam']} mapas vacíos de Grad-CAM son de radiografías normales de rodilla con probabilidad de hallazgo "
    "casi nula: no hay evidencia a favor que mostrar.")
b.B("Precisión numérica.", "Calculamos Grad-CAM y Grad-CAM++ en 32 bits, para que los gradientes sean estables, mientras que el objetivo "
    f"específico 3 usó 16 bits. La probabilidad cambia poco (mediana de la diferencia menor de {n(max(med, 0.0005), 4)} en cada región), "
    f"pero llega a {n(dif, 2)} en un caso, y {cru['cadera']} radiografías de cadera y {cru['mandibula']} de mandíbula quedan al otro lado "
    "del umbral. Para separar aciertos y errores usamos siempre las decisiones del objetivo específico 3.")
b.B("Limitaciones.", "El marcado de cadera y rodilla no lo revisa un especialista, y el segundo marcado lo hace la misma asistencia "
    "de inteligencia artificial, así que el Dice mide repetibilidad y no acuerdo entre personas. Aunque los nombres son neutros, "
    "algunas fracturas y la fuente se reconocen a la vista. En la muestra de validación de cadera, 4 de las 5 normales son de "
    "FracAtlas y 4 de las 5 fracturas son de PelviXNet; salió así en el sorteo y no la cambiamos.")
b.B("Qué sigue.", "Todavía no medimos ni interpretamos los mapas. La Actividad 3 aplica las pruebas de cordura.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a2_*.py) y resultados/oe4 (zonas_congeladas.json, cajas_mandibula_congeladas.json, "
    "lime_validacion y mapas).")
b.guardar()
