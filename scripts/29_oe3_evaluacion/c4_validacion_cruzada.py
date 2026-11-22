# Analisis complementario 4 (secundario): no inferioridad con las predicciones fuera de pliegue de la validacion cruzada
# del OE2 (5 pliegues, entrenamiento + validacion), con la arquitectura elegida de cada region. No es el modelo final
# (cada pliegue es un modelo distinto) y el umbral de Youden se fijo con estas mismas predicciones, asi que con Youden la
# estimacion es optimista; por eso se reporta tambien con 0,5. No usa la prueba.
import glob, json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import CORPUS, PLAN, SALIDA, UMBRAL, evaluar, no_inferioridad

CV = "G:/Mi unidad/tesis_modelos/pipeline/capa3"
ARQ = {"rodilla": "swin_t", "cadera": "efficientnet_b3", "mandibula": "efficientnet_b3"}
NOM = {"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}
a8 = json.load(open(os.path.join(SALIDA, "a8_literatura.json"), encoding="utf-8"))
pot = json.load(open(os.path.join(SALIDA, "c1_potencia.json"), encoding="utf-8"))["regiones"]

C = pd.read_csv(CORPUS, dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
C = C.drop_duplicates("clave").set_index("clave")

res = {"arquitecturas": ARQ, "regiones": {}}
for r in NOM:
    partes = []
    for f in sorted(glob.glob(os.path.join(CV, r, "cv", "pred__cv__%s__%s__p*.npz" % (r, ARQ[r])))):
        z = np.load(f, allow_pickle=True)
        partes.append(pd.DataFrame({"clave": z["claves"], "p": z["proba"][:, 1], "pliegue": os.path.basename(f)[-6:-4]}))
    P = pd.concat(partes).drop_duplicates("clave")
    P = P.join(C[["hallazgo_capa3", "grupo_particion", "particion"]], on="clave")
    assert P.hallazgo_capa3.notna().all(), r
    assert not P.particion.isin(["prueba", "prueba_externa"]).any(), "la validacion cruzada no debe tocar la prueba"
    y = P.hallazgo_capa3.astype(float).astype(int).values
    out = {"n": int(len(P)), "hallazgos": int(y.sum()), "normales": int((y == 0).sum()), "pliegues": int(P.pliegue.nunique())}
    for nombre, u in (("youden", UMBRAL[r]), ("0_5", 0.5)):
        _, m, R = evaluar(y, P.p.values, P.grupo_particion.values, u)
        ver = {k: no_inferioridad(m[k], R[k], a8["capa3"][r][k]["referencia"]) for k in ("sensibilidad", "especificidad")}
        v = [ver[k]["veredicto"] for k in ver]
        out[nombre] = {"umbral": u, "metricas": m, "no_inferioridad": ver,
                       "region": "no inferior" if all(x == "no inferior" for x in v) else ("inferior" if "inferior" in v else "no concluyente")}
    res["regiones"][r] = out
json.dump(res, open(os.path.join(SALIDA, "c4_validacion_cruzada.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=float)

# Figura: IC95 de sensibilidad y especificidad en la prueba (A8) y en la validacion cruzada, frente al limite
fig, ejes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, met in zip(ejes, ("sensibilidad", "especificidad")):
    for k, r in enumerate(NOM):
        lim = a8["capa3"][r][met]["limite"]
        ax.plot([lim, lim], [k - 0.4, k + 0.4], color="#c0392b", ls="--", lw=1.3)
        ax.plot([a8["capa3"][r][met]["referencia"]] * 2, [k - 0.4, k + 0.4], color="#222", lw=1.3)
        filas = [("Prueba interna", a8["capa3"][r][met], "#1747c9", 0.22),
                 ("CV, Youden (optimista)", res["regiones"][r]["youden"]["metricas"][met], "#7aa6e8", 0),
                 ("CV, 0,5", res["regiones"][r]["0_5"]["metricas"][met], "#126346", -0.22)]
        for nombre, x, color, dy in filas:
            ax.errorbar(x["valor"], k + dy, xerr=[[x["valor"] - x["ic_inf"]], [x["ic_sup"] - x["valor"]]], fmt="o",
                        color=color, capsize=3, label=nombre if k == 0 else None)
    ax.set_yticks(range(3), [NOM[r] for r in NOM], fontsize=11)
    ax.set_title(met.capitalize(), fontsize=12)
    ax.set_xlim(0, 1.02)
    ax.grid(axis="x", alpha=.3)
h, l = ejes[0].get_legend_handles_labels()
h += [plt.Line2D([], [], color="#222"), plt.Line2D([], [], color="#c0392b", ls="--")]
l += ["Especialistas (literatura)", "Límite de no inferioridad"]
fig.legend(h, l, fontsize=9, loc="lower center", ncol=5, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(os.path.join(SALIDA, "figuras", "c4_validacion_cruzada.png"), dpi=200)
for r, o in res["regiones"].items():
    print(r, o["n"], o["hallazgos"], o["normales"], o["pliegues"])
    for nm in ("youden", "0_5"):
        m = o[nm]["metricas"]
        print("  ", nm, {k: "%.3f [%.3f-%.3f]" % (m[k]["valor"], m[k]["ic_inf"], m[k]["ic_sup"]) for k in ("sensibilidad", "especificidad", "auc_roc")},
              {k: v["veredicto"] for k, v in o[nm]["no_inferioridad"].items()}, o[nm]["region"])
