"""OE4: escribe la Actividad 3 en la Bitacora OE4 con los valores de resultados/oe4/cordura/resumen_cordura.json."""
import json, os, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
import bitacora_oe3 as U  # noqa: E402
OE4 = os.path.join(RAIZ, "resultados", "oe4")
U.ARCHIVO, U.FIG = os.path.join(RAIZ, "documentos", "bitacoras", "Bitacora_OE4.docx"), os.path.join(OE4, "figuras")
R = {(f["tecnica"], f["region"], f["etapa"]): f for f in json.load(open(os.path.join(OE4, "cordura", "resumen_cordura.json"), encoding="utf8"))["por_etapa"]}
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
TEC = {"gradcam": "Grad-CAM", "gradcam_pp": "Grad-CAM++", "lime": "LIME"}
n = lambda x, k=3: f"{x:.{k}f}".replace(".", ",")
v = lambda t, r, e: n(R[t, r, e]["spearman_abs_mediana"])
assert all(R[t, r, 6]["decision"] == "pasa" for t in TEC for r in NOM)
assert all(R["gradcam_pp", r, 1]["spearman_abs_mediana"] > .9 for r in ("cadera", "mandibula"))

b = U.Bitacora("oe4_a3")
T = "Actividad 3 — Pruebas de cordura"
assert not b.existe(T), "la Actividad 3 ya esta en la bitacora"
b.H(T)
b.B("Propósito.", "Comprobar que los mapas dependen de lo que aprendió cada modelo. Si un mapa queda casi igual al reemplazar los "
    "pesos entrenados por valores al azar, solo refleja la imagen y no explica al modelo.")
b.B("Ajuste al plan.", "Anotamos la Enmienda 3 antes de las pruebas. Precisa la muestra, las etapas, el tipo de pesos al azar y el "
    "manejo de los mapas vacíos. Los mapas de prueba ya estaban generados, pero no los habíamos visto ni medido. El criterio no cambia.")
b.B("Procedimiento.", "Aleatorizamos cada modelo en seis etapas acumuladas, de la salida a la entrada: primero la cabeza y después los "
    "bloques. En la sexta no queda ningún peso entrenado. Repetimos con 3 semillas en 30 radiografías por región de la prueba interna "
    "(15 normales y 15 con hallazgo; en mandíbula 10 y 20, porque solo hay 10 normales) y en 10 para LIME. Comparamos cada mapa con el "
    "original mediante la correlación de Spearman y SSIM.")
b.B("Criterio.", "Una técnica pasa en una región si, en la sexta etapa, el límite superior del IC95 de la mediana del Spearman absoluto "
    "es menor de 0,5. Si más del 20 % de las comparaciones no se puede hacer por mapas vacíos, el resultado es no concluyente.")
b.B("Comprobaciones previas.", "Con radiografías de validación confirmamos que los modelos con todos los pesos al azar no dan mapas "
    "vacíos. En EfficientNet su salida es tan pequeña que se pierde en 16 bits, así que en cadera y mandíbula calculamos LIME en 32 "
    "bits, que coincide con 64.")
b.B("Resultado.", "Las tres técnicas pasan en las tres regiones:")
b.tabla([["Técnica", "Región", "Spearman absoluto, mediana (IC95)", "SSIM", "Sin comparar", "Decisión"]] +
        [[TEC[t], NOM[r], f"{n(f['spearman_abs_mediana'])} ({n(f['ic95'][0])}–{n(f['ic95'][1])})", n(f["ssim_mediana"]),
          n(100 * f["sin_comparar"], 1) + " %", f["decision"].capitalize()] for t in TEC for r in NOM for f in [R[t, r, 6]]],
        [1500, 1400, 2900, 900, 1300, 1000])
b.figura("a3_cascada.png", "Parecido entre el mapa original y el del modelo con pesos al azar, por etapa. Barras: IC95. Marcador vacío: "
         "más del 20 % de las comparaciones no se puede hacer.",
         "Con todo el modelo al azar, los mapas se parecen poco a los originales: dependen de lo aprendido. En rodilla la caída es menor "
         "y los intervalos son más anchos; en una etapa intermedia, el de Grad-CAM supera 0,5, aunque esa etapa no decide. La quinta "
         f"etapa de rodilla no se interpreta, porque el {n(100 * R['gradcam', 'rodilla', 5]['sin_comparar'], 0)} % de las comparaciones "
         "de Grad-CAM y de Grad-CAM++ queda sin mapa.")
b.B("Alerta sobre Grad-CAM++.", "En cadera y mandíbula, al aleatorizar solo la cabeza, que es la capa que separa normal de hallazgo, el "
    f"mapa casi no cambia ({v('gradcam_pp', 'cadera', 1)} y {v('gradcam_pp', 'mandibula', 1)}), mientras que Grad-CAM sí cambia "
    f"({v('gradcam', 'cadera', 1)} y {v('gradcam', 'mandibula', 1)}). Pasa el criterio, pero en esas regiones muestra sobre todo qué "
    "estructuras activan al modelo y no por qué se inclina por el hallazgo. Lo usamos solo como complemento y con esa advertencia.")
b.figura("a3_ejemplos.png", "Mapas del modelo entrenado y del modelo con todos los pesos al azar (semilla 2026), en una radiografía de "
         "prueba con hallazgo por región.",
         "Elegimos por regla la radiografía con el parecido mediano de Grad-CAM entre las de LIME, no por su aspecto. Las zonas señaladas "
         "cambian al perder los pesos entrenados. Son tres casos y no permiten concluir si los modelos miran la zona correcta.")
b.B("Limitaciones.", "Pasar la prueba es necesario, pero no suficiente: indica que el mapa depende del modelo, no que señale la zona "
    "correcta. LIME se evalúa en solo 10 radiografías por región y conserva los mismos segmentos antes y después, lo que puede elevar "
    "algo el parecido.")
b.B("Decisión.", "Interpretamos las tres técnicas en las actividades siguientes, con Grad-CAM como principal.")
b.B("Qué sigue.", "La Actividad 4 mide la estabilidad de LIME y el acuerdo entre las técnicas.")
b.B("Archivos.", "scripts/31_oe4_explicabilidad (a3_*.py) y resultados/oe4/cordura.")
b.guardar()
