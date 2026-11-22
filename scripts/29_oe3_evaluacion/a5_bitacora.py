# Registro de la Actividad 5 (calibracion y estabilidad del umbral) en la Bitacora OE3.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA, coma
from bitacora_oe3 import Bitacora

o = json.load(open(os.path.join(SALIDA, "a5_calibracion.json"), encoding="utf-8"))
NOM = {"capa1": "Capa 1 (anomalía)", "rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
b = Bitacora("a5")
assert not b.existe("Actividad 5 — Calibración y estabilidad del umbral")
b.H("Actividad 5 — Calibración y estabilidad del umbral")
b.B("Propósito.", "Saber si las probabilidades del modelo se pueden leer como probabilidades reales, y si los umbrales de "
    "Youden, que en cadera y mandíbula quedaron en los extremos (0,10 y 0,997), se sostienen fuera de los datos con que se "
    "fijaron.")
b.B("Cómo.", "Calculamos con el módulo src/pipeline, en la RTX 3050, las probabilidades de la partición de validación con "
    "los mismos modelos finales. En la prueba interna medimos la puntuación de Brier, el error de calibración esperado "
    "(ECE, 10 tramos) y las curvas de confiabilidad. Como análisis secundario ajustamos una recalibración de Platt (regresión "
    "logística sobre el logit de la probabilidad) solo con la validación, y la aplicamos a la prueba sin elegir nada con "
    "ella.")
filas = [["Posición", "Sensibilidad val. → prueba", "Especificidad val. → prueba", "Brier", "ECE", "Brier con Platt", "ECE con Platt"]]
for pos, v in o.items():
    filas.append([NOM[pos], "%s → %s" % (coma(v["validacion"]["sensibilidad"]), coma(v["prueba"]["sensibilidad"])),
                  "%s → %s" % (coma(v["validacion"]["especificidad"]), coma(v["prueba"]["especificidad"])),
                  coma(v["brier"]), coma(v["ece"]), coma(v["brier_platt"]), coma(v["ece_platt"])])
b.tabla(filas, [1600, 1500, 1500, 1100, 1100, 1100, 1100], size=8)
b.B("Estabilidad del umbral.", "Las sensibilidades de prueba son casi iguales a las de validación en las cuatro posiciones. "
    "La especificidad baja en rodilla (0,840 a 0,787) y en cadera (0,925 a 0,794). En cadera pasan el umbral 0,10 3 "
    "de 40 normales de validación y 7 de 34 de prueba; 6 de esas 7 son de PelviXNet (Actividad 4). En mandíbula la especificidad apenas cambia (0,444 a "
    "0,500), pero se basa en 9 y 10 normales. Hay un problema distinto: el %s de las probabilidades de prueba de mandíbula "
    "está a menos de 0,02 del umbral 0,9968. El modelo da casi a todo una probabilidad cercana a 1, y el umbral separa "
    "diferencias mínimas, así que pequeñas variaciones numéricas cambian decisiones." % (
        ("%.0f %%" % (100 * o["mandibula"]["fraccion_cerca_del_umbral"]))))
b.figura("a5_calibracion.png", "Curvas de confiabilidad en la prueba interna (10 tramos) antes y después de la recalibración "
         "de Platt ajustada con la validación. La diagonal es la calibración perfecta.",
         "La capa 1 está bien calibrada (Brier 0,005). En rodilla y mandíbula Platt reduce el ECE (0,102 a 0,060 y 0,091 a "
         "0,035), así que sus probabilidades originales exageran la confianza. En cadera Platt no mejora, porque la "
         "validación tiene pocas radiografías y otra mezcla de fuentes. Ninguna probabilidad del pipeline debe mostrarse "
         "como porcentaje de riesgo sin recalibrar; eso confirma la decisión de la interfaz de mostrar un puntaje sin "
         "porcentaje.", ancho=6.4)
filas = [["Región", "Umbral de Youden equivalente tras Platt", "Sensibilidad con Platt y 0,5", "Especificidad con Platt y 0,5"]]
for pos in ("rodilla", "cadera", "mandibula"):
    v = o[pos]
    filas.append([NOM[pos], coma(v["platt"]["umbral_equivalente"]), coma(v["platt_0_5_prueba"]["sensibilidad"]),
                  coma(v["platt_0_5_prueba"]["especificidad"])])
b.B("Decisiones con probabilidades recalibradas.", "Platt es una transformación creciente: aplicar Youden a las "
    "probabilidades recalibradas da exactamente las mismas decisiones, solo que el umbral se mueve a un valor más central "
    "(por ejemplo, 0,9968 pasa a 0,908 en mandíbula). Lo que sí cambia las decisiones es usar 0,5 sobre las probabilidades "
    "recalibradas:")
b.tabla(filas, [1600, 2600, 2400, 2400], size=8)
b.B("Lectura.", "Con Platt y 0,5, rodilla queda como con Youden (sensibilidad 0,963, especificidad 0,760) y cadera queda "
    "entre Youden y 0,5 sin recalibrar. En mandíbula Platt y 0,5 vuelve a marcar hallazgo en todas las normales: con una "
    "prevalencia de 92 %, una probabilidad calibrada de lesión supera casi siempre 0,5. En mandíbula la decisión depende "
    "del umbral, no de la calibración. Ninguno de estos resultados cambia el análisis principal.")
b.B("Archivos.", "scripts/29_oe3_evaluacion/a5_probabilidades_validacion.py (GPU) y a5_calibracion.py; resultados en "
    "resultados/oe3/a5_calibracion.json y a5_probabilidades_validacion.csv.")
b.guardar()
