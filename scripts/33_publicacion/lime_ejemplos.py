"""Deja calculado el LIME de las radiografias de ejemplo de rodilla y cadera, para que en linea aparezca al instante.

Usa la GPU y la configuracion evaluada en el OE4. Se busca por la huella del archivo y guarda el mapa
de las dos respuestas, porque sin GPU un caso pegado al limite puede quedar del otro lado. No incluye mandibula: sus ejemplos no se publican.
Uso: lime_ejemplos.py            calcula app/backend/lime_ejemplos.json
     lime_ejemplos.py comprobar  sin GPU, cuenta los ejemplos que reciben otra respuesta que con GPU
"""
import glob, hashlib, json, os, sys
MODO = sys.argv[1] if len(sys.argv) > 1 else "calcular"
if MODO == "comprobar":
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline  # noqa: E402
from pipeline import mapa_calor as mc  # noqa: E402
import numpy as np  # noqa: E402

E = os.path.join(RAIZ, "app", "frontend", "public", "ejemplos")
SALIDA = os.path.join(RAIZ, "app", "backend", "lime_ejemplos.json")
P, out = Pipeline(), {}
previo = json.load(open(SALIDA, encoding="utf-8")) if MODO == "comprobar" else {}
distintos = 0
for f in sorted(x for r in ("rodilla", "cadera") for c in ("", "banco") for x in glob.glob(os.path.join(E, c, r + "_*.png"))):
    datos = open(f, "rb").read()
    h, x = hashlib.sha256(datos).hexdigest(), P.analizar(datos, "x.png")
    if x["estado"] != "resultado":
        print("sin resultado:", os.path.basename(f), x["estado"]); continue
    clase = [x["region"], bool(x["hallazgo"])]
    if MODO == "comprobar":
        if previo[h]["clase"] != clase:
            distintos += 1; print("CAMBIA", os.path.basename(f), previo[h]["clase"], clase)
    elif h not in out:
        m, (cuadro, caja) = P.config[x["region"]], mc.entrada_capa3(datos, "x.png", x["region"])
        seg, w = mc.pesos_lime(m["modelo"], m["arq"], cuadro, caja)
        out[h] = {"clase": clase, "calores": {n: mc._pintar(np.maximum(s * w, 0)[seg], False) for n, s in (("hallazgo", 1), ("normal", -1))}}
if MODO == "comprobar":
    print(len(previo), "ejemplos;", distintos, "con otra respuesta sin GPU")
else:
    json.dump(out, open(SALIDA, "w", encoding="utf-8"))
    print(len(out), "ejemplos,", round(os.path.getsize(SALIDA) / 1e6, 2), "MB;", sum(c is None for v in out.values() for c in v["calores"].values()), "mapas sin evidencia")
