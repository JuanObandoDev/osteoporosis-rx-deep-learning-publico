"""OE4: escribe la Actividad 6 en la Bitacora OE4 con los valores de resultados/oe4/atajos_fidelidad."""
import json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
J = json.load(open(os.path.join(OE4, "atajos_fidelidad", "resumen_atajos_fidelidad.json"), encoding="utf8"))
F = {(f["region"], f["particion"], f["tecnica"]): f for f in J["fidelidad"] if f["hallazgo"] == 1}
Q = {(f["region"], f["tecnica"], f["hallazgo"], f["dataset"]): f for f in J["fuera_hueso"]}
C = {(c["region"], c["tecnica"], c["hallazgo"], c["comparacion"]): c for c in J["comparaciones"]}
H = {(h["region"], h["grupo"]): h for h in J["tapar_hueso"]}
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}; PA = {"prueba": "interna", "prueba_externa": "externa"}
n = lambda x, k=2: f"{x:.{k}f}".replace(".", ",").replace("-", "−")
pc = lambda x: n(100 * x, 1) + " %"
ic = lambda v, k=2: f"{n(v[0], k)} ({n(v[1], k)} a {n(v[2], k)})"
# afirmaciones del texto
assert all(f["mediana"]["dif_azar"][1] > 0 and f["mediana"]["dif_control"][1] > 0 and f["sin_inestables"]["fiel"] for f in F.values())
assert [k for k, f in F.items() if not f["fiel"]] == [("mandibula", "prueba", t) for t in ("gradcam", "gradcam_pp", "lime")]
assert sum(f["inestables"] for k, f in F.items() if k[2] == "gradcam") == 1
hc, hi, he = H["cadera", "prueba"], H["rodilla", "prueba"], H["rodilla", "prueba_externa"]
hp = H["cadera", "pelvixnet_cadera"]["predice_hallazgo"]["logit_sin_hueso"]; assert hp == [1.0, 1.0]
mi = F["mandibula", "prueba", "gradcam"]

b = U.Bitacora("oe4_a6")
T = "Actividad 6 — Atajos y fidelidad"
assert not b.existe(T), "la Actividad 6 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Responder dos preguntas: si lo que señalan los mapas de verdad influye en la predicción (fidelidad) y si los modelos se "
    "apoyan en algo que no es el hueso (atajos).")
b.B("Ajuste al plan.", "Anotamos la Enmienda 6 antes de medir. Precisa cómo se eligen las zonas al azar, agrega un control y añade un análisis "
    "exploratorio que tapa el hueso. De la Actividad 5 ya conocíamos el calor fuera del hueso en las radiografías con hallazgo.")
b.B("Fidelidad.", "Tapamos con la media de la imagen el 10 % más activo de cada mapa y medimos cuánto baja la evidencia de hallazgo (la "
    "diferencia de logits). Lo comparamos con 10 zonas al azar de la misma forma y tamaño, y con otras 10 que cambian la imagen en una "
    "cantidad similar, porque tapar fondo negro altera menos que tapar hueso. Resultados de Grad-CAM en radiografías con hallazgo:")
b.tabla([["Región y prueba", "n", "Zona activa", "Al azar", "Al azar, cambio similar", "Diferencia con el azar, mediana (IC95)", "Pasan a normal: activa / azar"]] +
        [[f"{NOM[r]}, {PA[p]}", str(f["n"]), n(f["mediana"]["caida_activa"][0]), n(f["mediana"]["caida_azar"][0]), n(f["mediana"]["caida_control"][0]), ic(f["mediana"]["dif_azar"]),
          f"{pc(f['cambia_activa'])} / {pc(f['cambia_azar'])}"] for (r, p, t), f in F.items() if t == "gradcam"], [1700, 500, 900, 900, 1300, 2300, 1800])
b.figura("a6_fidelidad.png", "Caída de la evidencia de hallazgo al tapar el 10 % de la imagen, en la prueba interna. Medianas con IC95.",
         "Tapar lo que señalan los mapas baja la evidencia mucho más que tapar otras zonas, en las tres regiones y con las tres técnicas. Los "
         f"mapas señalan zonas que el modelo sí usa. En cadera la predicción casi nunca cambia a normal ({pc(F['cadera', 'prueba', 'gradcam']['cambia_activa'])}), "
         "porque el modelo queda muy por encima de su umbral.")
b.B("Una radiografía inestable.", "La lectura fijada en el plan usa la media, y con ella la fidelidad no se cumple en la mandíbula interna. La causa es "
    "una sola radiografía de 113: en ella la salida del modelo se dispara con cambios mínimos (de cientos a miles, cuando en las demás no pasa de 20). "
    f"No la excluimos. Sin ella, la diferencia media es {ic(mi['sin_inestables']['dif_azar'])}; con ella, la mediana es {ic(mi['mediana']['dif_azar'])}. En la prueba "
    "externa la lectura se cumple con todas. El modelo la clasifica como normal y tiene lesión. No cambia el resultado de la Actividad 5 "
    "(enriquecimiento de 2,98 con ella y 3,01 sin ella).")
b.B("Calor fuera del hueso.", "Proporción de la activación de Grad-CAM fuera del hueso, por fuente y clase:")
DS = [("rodilla", "zenodo_rodilla", "Rodilla, Zenodo (interna)"), ("rodilla", "mendeley_rodilla", "Rodilla, Mendeley (externa)"), ("cadera", "fracatlas_cadera", "Cadera, FracAtlas"), ("cadera", "pelvixnet_cadera", "Cadera, PelviXNet")]
cel = lambda q: f"{pc(q['activacion'][0])} ({n(100 * q['activacion'][1], 1)} a {n(100 * q['activacion'][2], 1)}); n = {q['n']}"
b.tabla([["Fuente", "Normales (IC95)", "Con hallazgo (IC95)"]] + [[t, cel(Q[r, "gradcam", 0, d]), cel(Q[r, "gradcam", 1, d])] for r, d, t in DS], [2900, 3100, 3100])
c1, c0 = C["rodilla", "gradcam", 1, "mendeley_rodilla menos zenodo_rodilla"], C["cadera", "gradcam", 1, "pelvixnet_cadera menos fracatlas_cadera"]
assert c1["activacion"][1] < 0 < c1["activacion"][2] and c0["activacion"][1] < 0 < c0["activacion"][2]
b.P("En las radiografías con hallazgo, la proporción es similar entre fuentes. En las normales hay más calor fuera del hueso en Zenodo y en "
    "FracAtlas, y en 12 normales de Zenodo el mapa está vacío. Entre errores y aciertos de rodilla las diferencias cambian de sentido según la "
    "fuente y la clase, así que no muestran un patrón. En cadera no comparamos errores, porque hay muy pocos en cada fuente. El calor por sí solo no "
    "basta para confirmar ni descartar un atajo.")
b.B("Qué pasa si se tapa el hueso.", "Es un análisis exploratorio. Medimos el AUC del modelo con la imagen completa, solo con el hueso visible y "
    "con todo el hueso tapado:")
b.figura("a6_tapar_hueso.png", "AUC al tapar el hueso o todo lo demás. Barras: IC95. Línea punteada: azar.",
         f"En cadera el modelo separa las clases casi igual sin ver el hueso (AUC {ic(hc['auc_sin_hueso'], 3)}) que con la imagen completa "
         f"({n(hc['auc_original'][0], 3)}). Con el hueso tapado, llama fractura a todas las radiografías de PelviXNet, normales incluidas. Es la "
         "evidencia más directa del atajo por fuente que ya había aparecido en el OE3.")
b.B("Lectura en rodilla.", f"Sin el hueso, el AUC interno baja de {n(hi['auc_original'][0], 3)} a {n(hi['auc_sin_hueso'][0], 3)}, pero sigue por encima del azar: el resto "
    f"de la imagen también contiene información de la clase en Zenodo. En la prueba externa esa información no sirve ({n(he['auc_sin_hueso'][0], 3)}) y el "
    f"modelo rinde igual solo con el hueso ({n(he['auc_solo_hueso'][0], 3)}) que con la imagen completa ({n(he['auc_original'][0], 3)}). Es compatible con un atajo parcial "
    "propio de Zenodo, que podría explicar parte de la caída externa. Para predecir hallazgo el modelo sí necesita el hueso: al taparlo casi no lo predice.")
b.B("Limitaciones.", "Las imágenes tapadas son artificiales y el modelo no las vio en el entrenamiento. La silueta tapada conserva la forma del hueso, "
    "así que tapar no elimina toda la información. En cadera hay 20 fracturas y solo 4 son de FracAtlas. En mandíbula no hay zonas de hueso "
    "marcadas y no se pudo hacer este análisis. Que un mapa sea fiel significa que describe al modelo, no que el modelo tenga razón.")
b.B("Conclusión.", "Los mapas son fieles: señalan zonas que cambian la predicción. En cadera el modelo se apoya en parte en un atajo por la fuente, y su "
    "buen desempeño no debe interpretarse solo como reconocimiento de la fractura. En rodilla hay indicios de un atajo parcial en la fuente interna.")
b.B("Qué sigue.", "La Actividad 7, la plausibilidad clínica, está pendiente hasta conseguir especialistas. Se puede avanzar con la síntesis de la Actividad 8.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a6_*.py) y resultados/oe4/atajos_fidelidad.")
b.guardar()
