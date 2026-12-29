"""OE4: escribe la Actividad 8 en la Bitacora OE4 con los valores de resultados/oe4."""
import csv, json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
N = json.load(open(os.path.join(OE4, "mapas_normal", "resumen_mapas_normal.json"), encoding="utf8"))
X = json.load(open(os.path.join(RAIZ, "app", "frontend", "src", "contenido", "explicabilidad.json"), encoding="utf8"))
I = json.load(open(os.path.join(OE4, "mapas_normal", "comprobacion_interfaz.json"), encoding="utf8"))["diferencia_relativa_maxima"]
C = {(c["region"], c["tecnica"]): c for c in N["cordura"] if c["etapa"] == 6}; F = {(f["region"], f["tecnica"]): f for f in N["fidelidad"]}
C1 = {(c["region"], c["tecnica"]): c for c in N["cordura"] if c["etapa"] == 1}; E = {e["region"]: e for e in N["estabilidad_lime"]}
REG = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}; TEC = {"gradcam": "Grad-CAM", "gradcam_pp": "Grad-CAM++", "lime": "LIME"}
n = lambda x, k=2: f"{x:.{k}f}".replace(".", ",").replace("-", "−")
pc = lambda x: n(100 * x, 1) + " %"
ic = lambda v, k=2: f"{n(v[0], k)} ({n(v[1], k)} a {n(v[2], k)})"
FI = [d for d in csv.DictReader(open(os.path.join(OE4, "mapas_normal", "fidelidad.csv"), encoding="utf8")) if d["region"] == "mandibula" and d["tecnica"] == "gradcam"]
con_lesion = sum(d["hallazgo"] == "1" for d in FI); assert len(FI) == F["mandibula", "gradcam"]["n"]
# afirmaciones del texto
assert all(c["decision"] == "pasa" and c["originales_vacios"] == 0 for c in C.values()) and all(f["fiel"] and f["vacios"] == 0 for f in F.values())
assert all(max(v for k, v in d.items() if not isinstance(v, bool)) < 1e-6 and all(v for v in d.values() if isinstance(v, bool)) for d in I.values())
assert min(C1[r, "gradcam_pp"]["spearman_abs"][0] for r in ("cadera", "mandibula")) > .8

b = U.Bitacora("oe4_a8")
T = "Actividad 8 — Síntesis y despliegue"
assert not b.existe(T), "la Actividad 8 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Reunir los resultados por región y llevar los mapas a la interfaz. La plausibilidad clínica (Actividad 7) sigue pendiente, así que el "
    "objetivo todavía no se cierra.")
b.B("Ajuste al plan.", "La interfaz debe explicar el resultado que dio el modelo, también cuando es «sin hallazgo». Hasta ahora solo habíamos evaluado los "
    "mapas de hallazgo. Anotamos la Enmienda 7 antes de medir los de la clase normal: las mismas técnicas y la misma salida con el signo contrario.")
b.B("Mapas de la clase normal.", "Repetimos la prueba de cordura con la muestra de la Actividad 3 y la fidelidad en las radiografías que el modelo clasifica "
    f"como normales ({F['rodilla', 'gradcam']['n']} de rodilla, {F['cadera', 'gradcam']['n']} de cadera y {F['mandibula', 'gradcam']['n']} de mandíbula, internas y externas):")
b.tabla([["Región y técnica", "Cordura: |Spearman| (IC95)", "Zona activa", "Al azar", "Diferencia con el azar, mediana (IC95)", "Pasan a hallazgo: activa / azar"]] +
        [[f"{REG[r]}, {TEC[t]}", ic(C[r, t]["spearman_abs"]), n(F[r, t]["mediana"]["caida_activa"][0]), n(F[r, t]["mediana"]["caida_azar"][0]), ic(F[r, t]["mediana"]["dif_azar"]),
          f"{pc(F[r, t]['cambia_activa'])} / {pc(F[r, t]['cambia_azar'])}"] for r in REG for t in TEC], [2100, 1900, 900, 800, 2000, 1800])
b.B("Resultado.", "Las tres técnicas pasan la cordura en las tres regiones (límite superior menor de 0,5) y tapar lo que señalan baja la evidencia de normal más "
    "que tapar zonas al azar. Ningún mapa quedó vacío. LIME repite sus zonas principales con un Jaccard medio de "
    f"{n(E['rodilla']['jaccard_media'])} en rodilla, {n(E['cadera']['jaccard_media'])} en cadera y {n(E['mandibula']['jaccard_media'])} en mandíbula.")
b.B("Precaución.", f"Grad-CAM++ conserva la debilidad de la Actividad 3: en cadera y mandíbula casi no cambia si solo se aleatoriza la última capa "
    f"({n(C1['cadera', 'gradcam_pp']['spearman_abs'][0])} y {n(C1['mandibula', 'gradcam_pp']['spearman_abs'][0])}). En mandíbula, {con_lesion} de las {F['mandibula', 'gradcam']['n']} clasificadas como normales tienen lesión: sus "
    "mapas explican un error del modelo.")
b.B("Síntesis por región.", "Resultados de Grad-CAM, la técnica principal:")
L = lambda r: X[r]["localizacion"]; con = lambda r: f"{n(L(r)['enriquecimiento']['v'])} ({n(L(r)['enriquecimiento']['lo'])} a {n(L(r)['enriquecimiento']['hi'])})"
fi = lambda r: f"Sí: {n(X[r]['fidelidad']['gradcam']['activa'])} frente a {n(X[r]['fidelidad']['gradcam']['azar'])} al azar"
h = X["hueso_tapado"]
b.tabla([["Pregunta", "Rodilla", "Cadera", "Mandíbula"],
         ["¿Depende del modelo?", "Sí", "Sí", "Sí"],
         ["¿Mira la zona esperada más que el azar?", f"Sí, la articulación: {con('rodilla')}", f"No concluyente: {con('cadera')}", f"Sí, la lesión: {con('mandibula')}"],
         ["¿Influye lo que señala?", fi("rodilla"), fi("cadera"), fi("mandibula") + ", con una radiografía inestable"],
         ["¿Hay atajos?", f"Indicios en la fuente interna: AUC {n(h['rodilla']['sin_hueso'], 3)} con el hueso tapado", f"Sí, en parte: AUC {n(h['cadera']['sin_hueso'], 3)} con el hueso tapado", "No se pudo evaluar"],
         ["Cómo leer el mapa", "Muestra las zonas que más influyeron. No mide la densidad ósea.", "El modelo también usa información de fuera del hueso. Se interpreta con cautela.", "Orienta sobre la zona que influyó. No marca la lesión."]], [1900, 2500, 2500, 2500])
b.B("Mapas en la interfaz.", "Mostramos Grad-CAM como técnica principal, LIME como segunda opinión y Grad-CAM++ como variante, uno a la vez y en las tres regiones, "
    "porque las tres pasaron la cordura para ambas clases. Cada mapa explica el resultado que dio el modelo y lleva la frase «Cómo leer este mapa» de su región. El "
    "calor fuera del hueso se deja visible. La pestaña «Explicabilidad» de Resultados resume el método, las cifras y las limitaciones.")
b.B("Comprobación.", "En 10 radiografías de prueba por región (3 en LIME), los mapas de la interfaz son iguales a los del estudio. Agregar los mapas no cambia modelos, "
    "umbrales ni resultados.")
b.B("Limitaciones.", "No medimos si los mapas de normal caen en una zona esperada, porque una radiografía normal no tiene lesión que señalar. El marcado de las zonas "
    "tuvo asistencia de inteligencia artificial y no lo revisó un especialista. En cadera hay 20 fracturas en la prueba. Un mapa fiel describe al modelo, no "
    "demuestra que tenga razón.")
b.B("Conclusión.", "Los mapas dependen del modelo y señalan zonas que influyen en su respuesta. En rodilla y mandíbula se concentran en la zona esperada más que el azar; en "
    "cadera no es concluyente y hay un atajo parcial. Sirven para examinar al modelo, no para diagnosticar ni para ubicar lesiones.")
b.B("Pendiente.", "La Actividad 7: que uno o varios especialistas califiquen una muestra de mapas.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a8_*.py), resultados/oe4/mapas_normal y src/pipeline/mapa_calor.py.")
b.guardar()
