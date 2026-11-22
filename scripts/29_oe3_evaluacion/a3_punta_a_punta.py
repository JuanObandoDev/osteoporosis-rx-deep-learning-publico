# OE3, Actividad 3: pipeline de punta a punta en la prueba interna, comparado con la capa 3 sola (region real).
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import datos, guardar, SALIDA, con_ic
from punta_a_punta import evaluar_pap

D = datos()
I = D[D["particion"] == "prueba"]
out, dest = evaluar_pap(I)
a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))["capa3"]
out["capa3_sola"] = {r: {k: a2[r]["youden"]["metricas"][k] for k in ("sensibilidad", "especificidad", "exactitud_balanceada")}
                     for r in a2}
tiempos = os.path.join(SALIDA, "a3_tiempos.json")
if os.path.exists(tiempos):
    out["tiempos"] = json.load(open(tiempos, encoding="utf-8"))
guardar("a3_punta_a_punta.json", out)
I.assign(destino_final=dest.values).to_csv(os.path.join(SALIDA, "a3_destinos_prueba.csv"), index=False,
                                           columns=["clave", "etiqueta_capa1", "etiqueta_capa2", "hallazgo_capa3", "destino_final"])
print(json.dumps(out["destinos"], indent=0, ensure_ascii=False))
print("anomalias detenidas", con_ic(out["anomalias_detenidas"]), out["anomalias_que_llegan"])
print("otra rechazada", con_ic(out["otra_region_rechazada"]))
for r, v in out["regiones"].items():
    print(r, "sens", con_ic(v["sensibilidad"]), "esp", con_ic(v["especificidad"]), "| sola", con_ic(out["capa3_sola"][r]["sensibilidad"]),
          con_ic(out["capa3_sola"][r]["especificidad"]), "| sin resultado", con_ic(v["sin_resultado"]), v["sin_resultado_detalle"],
          v["tp"], v["fn"], v["tn"], v["fp"])
