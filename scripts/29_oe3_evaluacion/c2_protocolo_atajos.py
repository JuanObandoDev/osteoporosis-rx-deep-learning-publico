# Analisis complementario 2: protocolo de reporte de huella de la fuente y atajos, aplicado a las tres regiones.
# Reune indicadores ya medidos (OE2 A6, OE3 A4, A6 y A7) en una sola tabla con criterios de alerta. Los criterios se
# definen en este analisis (despues de ver los resultados), asi que el protocolo es descriptivo: no cambia ninguna
# decision del pipeline ni ningun veredicto.
import csv, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import SALIDA

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
LEVES = ["contraste_-0.2", "contraste_0.2", "brillo_-0.2", "brillo_0.2", "ruido_5", "rotacion_-5", "rotacion_5"]
CRIT = {"huella": 0.90, "atajo_margen": 0.10, "caida_externa": 0.10, "caida_perturbacion": 0.10}

a2 = json.load(open(os.path.join(SALIDA, "a2_capas.json"), encoding="utf-8"))
a4 = json.load(open(os.path.join(SALIDA, "a4_externa.json"), encoding="utf-8"))
a6 = json.load(open(os.path.join(SALIDA, "a6_robustez.json"), encoding="utf-8"))["perturbaciones"]
a7 = json.load(open(os.path.join(SALIDA, "a7_lineas_base.json"), encoding="utf-8"))
huella = {f["region"]: f for f in csv.DictReader(open(os.path.join(RAIZ, "resultados", "tesis_clustering_cache",
                                                                    "armonizacion_seleccion.csv"), encoding="utf-8"))}


def mejor(region, familia):
    cand = [(v["prueba"]["metricas"]["auc_roc"]["valor"], v["delong_frente_a_capa3"]["p_bilateral"], k.split("|")[2])
            for k, v in a7.items() if k.startswith(region + "|" + familia + "|")]
    return max(cand)


res = {"criterios": CRIT, "perturbaciones_leves": LEVES, "regiones": {}}
for r in NOM:
    auc = a2["capa3"][r]["youden"]["metricas"]["auc_roc"]["valor"]
    at_auc, at_p, at_mod = mejor(r, "atajo")
    tx_auc, tx_p, tx_mod = mejor(r, "textura")
    base = a6["base_0"]
    caidas = {k: max(base[r + "_sens"] - a6[k][r + "_sens"], base[r + "_esp"] - a6[k][r + "_esp"]) for k in LEVES if k in a6}
    peor = max(caidas, key=caidas.get)
    d = {"auc_modelo": auc,
         "huella_fuente": float(huella[r]["huella_media_elegida"]),
         "receta": huella[r]["geometria"] + "+" + huella[r]["intensidad"],
         "atajo": {"auc": at_auc, "p_delong": at_p, "modelo": at_mod, "margen": auc - at_auc},
         "textura": {"auc": tx_auc, "p_delong": tx_p, "modelo": tx_mod},
         "perturbacion": {"peor": peor, "caida": caidas[peor]}}
    if r in a4["capa3"]:
        ext = a4["capa3"][r]["youden"]["metricas"]["auc_roc"]["valor"]
        d["externa"] = {"tipo": "prueba externa", "auc": ext, "caida": auc - ext}
    else:   # cadera no tiene prueba externa: se mira la especificidad por fuente dentro de la prueba interna
        f = a4["cadera_por_fuente"]
        esp = {k: v["youden"]["especificidad"] for k, v in f.items()}
        d["externa"] = {"tipo": "por fuente (sin prueba externa)", "especificidad_por_fuente": esp,
                        "caida": max(esp.values()) - min(esp.values())}
    d["alertas"] = {
        "huella": d["huella_fuente"] >= CRIT["huella"],
        "atajo": d["atajo"]["margen"] < CRIT["atajo_margen"] or d["atajo"]["p_delong"] >= 0.05,
        "generalizacion": d["externa"]["caida"] >= CRIT["caida_externa"],
        "perturbacion": d["perturbacion"]["caida"] >= CRIT["caida_perturbacion"],
    }
    res["regiones"][r] = d
json.dump(res, open(os.path.join(SALIDA, "c2_protocolo_atajos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# Figura: AUC del modelo frente a las lineas base que no ven (o no aprenden) el hueso, y a la prueba externa
fig, ax = plt.subplots(figsize=(10, 4.6))
x = np.arange(len(NOM))
series = [("Modelo (prueba interna)", [res["regiones"][r]["auc_modelo"] for r in NOM], "#1747c9"),
          ("Atajo: 6 rasgos globales", [res["regiones"][r]["atajo"]["auc"] for r in NOM], "#9c4505"),
          ("Textura GLCM+LBP", [res["regiones"][r]["textura"]["auc"] for r in NOM], "#7aa6e8"),
          ("Modelo (prueba externa)", [res["regiones"][r]["externa"].get("auc", np.nan) for r in NOM], "#126346")]
w = 0.2
for k, (nombre, vals, color) in enumerate(series):
    pos = x + (k - 1.5) * w
    ax.bar(pos, vals, w, label=nombre, color=color)
    for p, v in zip(pos, vals):
        ax.text(p, (0.52 if np.isnan(v) else v + 0.01), "sin\nexterna" if np.isnan(v) else "%.2f" % v,
                ha="center", fontsize=9)
ax.axhline(0.5, color="#555", lw=1, ls=":")
ax.set_ylim(0.3, 1.05)
ax.set_xticks(x, [NOM[r] for r in NOM], fontsize=12)
ax.set_ylabel("AUC-ROC", fontsize=11)
ax.legend(fontsize=9, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
ax.grid(axis="y", alpha=.3)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "figuras", "c2_protocolo_atajos.png"), dpi=200)
print(json.dumps(res, ensure_ascii=False, indent=1))
