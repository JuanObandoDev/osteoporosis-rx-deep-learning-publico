# Registro del analisis complementario 5: referencia de rodilla en la propia region (C28, enmienda 1 del plan).
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, PLAN, coma, con_ic
from bitacora_oe3 import Bitacora

a8 = json.load(open(os.path.join(SALIDA, "a8_literatura.json"), encoding="utf-8"))
c4 = json.load(open(os.path.join(SALIDA, "c4_validacion_cruzada.json"), encoding="utf-8"))["regiones"]["rodilla"]
pot = json.load(open(os.path.join(SALIDA, "c1_potencia.json"), encoding="utf-8"))["regiones"]["rodilla"]
ref = PLAN["no_inferioridad"]["referencias"]["rodilla"]
k3, kp = a8["capa3"]["rodilla"], a8["punta_a_punta"]["rodilla"]

b = Bitacora("c5")
T = "Análisis complementario 5 — Referencia de especialistas en radiografía de rodilla (enmienda 1 del plan)"
assert not b.existe(T)
b.H(T)
b.B("Propósito.", "En la Actividad 8 la rodilla se comparó con lectores de radiografía de columna (C25), porque la búsqueda "
    "del OE1 no encontró estudios de especialistas en radiografía de rodilla, y por eso su resultado era descriptivo. "
    "Buscamos de nuevo una referencia de la propia región para poder decir si la rodilla es no inferior, no concluyente o "
    "inferior frente a especialistas que leen rodillas.")
b.B("Fuente.", "Xie et al. (2024) [C28]: seis radiólogos (tres júnior, con menos de 5 años de experiencia, y tres sénior, "
    "con más de 10) clasifican radiografías anteroposteriores de rodilla en normal, osteopenia y osteoporosis frente a la "
    "densitometría (DXA de cuello femoral y lumbar; ultrasonido cuantitativo en las imágenes del repositorio de Wani y Arora, "
    "el mismo de nuestra prueba externa). En la cohorte 1 cada lector lee 282 radiografías (79 normales y 203 con baja "
    "masa ósea) y el artículo publica su matriz de confusión (tablas 1 a 3). Agrupando osteopenia y osteoporosis como "
    "hallazgo, calculamos la sensibilidad y la especificidad binarias de los seis lectores juntos, que pasan a ser la "
    "referencia principal, y de los tres sénior, como referencia secundaria. La bitácora del OE1 queda actualizada con "
    "esta fuente.")
b.B("Enmienda y momento.", "El cambio queda registrado como enmienda 1 del plan (documentos/oe3/plan_analisis_OE3.md, "
    "sección 7, y plan_analisis_OE3.json). Lo hacemos después de conocer los resultados de la prueba, así que lo "
    "declaramos como tal. No cambia ningún modelo, umbral ni dato, el margen sigue en 0,05 y la rodilla sigue fuera de la "
    "corrección de Holm. Con la referencia anterior el veredicto ya era no inferior, y la nueva es más exigente en "
    "especificidad (%s frente a 0,36), así que el cambio no favorece al modelo." % coma(ref["principal"]["esp"]))
filas = [["Referencia", "Sens. de referencia", "Espec. de referencia", "Capa 3: veredicto (sens. / espec.)"],
         ["C28, seis radiólogos (principal)", coma(ref["principal"]["sens"]), coma(ref["principal"]["esp"]),
          "%s (%s / %s)" % (k3["region"], k3["sensibilidad"]["veredicto"], k3["especificidad"]["veredicto"])]]
for s in a8["secundarias"]["rodilla"]:
    nom = {"C28 senior": "C28, tres radiólogos sénior", "C25 convencional": "C25, columna convencional (antes principal)",
           "C25 digital": "C25, columna digital"}[s["fuente"]]
    filas.append([nom, coma(s["sensibilidad"]["referencia"]), coma(s["especificidad"]["referencia"]),
                  "%s / %s" % (s["sensibilidad"]["veredicto"], s["especificidad"]["veredicto"])])
b.tabla(filas, [3000, 1500, 1500, 3000], size=8)
b.P("Modelo de rodilla en la prueba interna (capa 3, umbral de Youden): sensibilidad %s y especificidad %s. Límite de no "
    "inferioridad con C28: %s en sensibilidad y %s en especificidad."
    % (con_ic(k3["sensibilidad"]), con_ic(k3["especificidad"]), coma(k3["sensibilidad"]["limite"]), coma(k3["especificidad"]["limite"])))
b.figura("a8_no_inferioridad.png", "Sensibilidad y especificidad (IC95) de la capa 3 sola y del pipeline de punta a punta en la "
         "prueba interna, frente a la referencia de cada región y su límite de no inferioridad; rodilla ya con C28.",
         "En rodilla el intervalo de la capa 3 queda entero por encima del límite en las dos métricas, también frente a los "
         "tres sénior. De punta a punta, la sensibilidad sigue siendo no inferior, pero el intervalo de la especificidad "
         "(%s) cruza el límite de %s, porque las rodillas normales que las capas previas rechazan cuentan como falsos "
         "positivos. Cadera y mandíbula no cambian." % (con_ic(kp["especificidad"]), coma(kp["especificidad"]["limite"])), ancho=6.4)
b.B("Resultado.", "Rodilla (capa 3, desenlace primario): no inferior en sensibilidad y especificidad frente a "
    "especialistas que leen radiografías de rodilla, y ya no solo de forma descriptiva respecto de otra región; sigue "
    "fuera de Holm por la enmienda. De punta a punta: sensibilidad no inferior y especificidad no concluyente (antes, no "
    "inferior frente a la columna). Con la validación cruzada del OE2 (análisis complementario 4) la rodilla sigue no "
    "inferior en las dos métricas con Youden (%s / %s)."
    % (c4["youden"]["no_inferioridad"]["sensibilidad"]["veredicto"], c4["youden"]["no_inferioridad"]["especificidad"]["veredicto"]))
b.B("Potencia.", "Con la nueva referencia, si el modelo fuera igual a los radiólogos harían falta unas %d rodillas con "
    "hallazgo y %d normales para demostrar no inferioridad frente a un valor fijo (análisis complementario 1, recalculado); "
    "la prueba tiene %d y %d. El resultado no inferior se obtiene porque el modelo supera a la referencia con margen, no "
    "porque la prueba tenga potencia para detectar diferencias pequeñas."
    % (pot["sensibilidad"]["n_si_igual_a_referencia"], pot["especificidad"]["n_si_igual_a_referencia"],
       pot["sensibilidad"]["n_actual"], pot["especificidad"]["n_actual"]))
b.B("Cautelas.", "(1) Los lectores de C28 clasificaron en tres clases; el binario lo calculamos nosotros y puede no ser lo "
    "que habrían respondido a una pregunta de dos clases. (2) El estándar de referencia de C28 mezcla DXA y ultrasonido "
    "cuantitativo, y el de nuestro corpus de rodilla viene de las etiquetas de cada repositorio. (3) Los lectores leyeron "
    "otras imágenes que el modelo; la comparación formal sigue necesitando lectores propios sobre la misma prueba "
    "(actividades 9 y 10).")
b.B("Archivos.", "documentos/oe3/plan_analisis_OE3.md (sección 7) y plan_analisis_OE3.json (enmiendas); "
    "scripts/29_oe3_evaluacion/a8_literatura.py, c1_potencia.py y c4_validacion_cruzada.py vueltos a correr; resultados en "
    "resultados/oe3/a8_literatura.json, c1_potencia.json y c4_validacion_cruzada.json; bitácora del OE1 (rodilla, "
    "tablas de desempeño y ficha de extracción, fuente C28).")
b.guardar()
