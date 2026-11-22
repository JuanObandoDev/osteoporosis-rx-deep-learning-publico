# OE3, Actividad 6: robustez ante perturbaciones (cada capa y punta a punta) y reproducibilidad entre semillas (prueba
# interna, RTX 3050) y entre pliegues (validacion cruzada del OE2, TORRE). Descriptivo, sin pruebas de hipotesis.
import glob, json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403
from punta_a_punta import evaluar_pap

A6 = os.path.join(SALIDA, "a6")
FIG = os.path.join(SALIDA, "figuras")
C0 = json.load(open(os.path.join(RAIZ, "scripts", "26_capa0", "capa0.json"), encoding="utf-8"))
REG4 = ["rodilla", "cadera", "mandibula", "otra"]
D = datos()
I = D[D.particion == "prueba"].set_index("clave")
idx = json.load(open(os.path.join(A6, "indices.json"), encoding="utf-8"))
I = I.loc[idx["claves"]].reset_index()


def medir(z, umbrales=None, con_capa0=True):
    """Metricas por capa y de punta a punta a partir de un archivo de probabilidades."""
    umbrales = umbrales or UMBRAL
    T = I.copy()
    # La referencia de la capa 0 usa la capa 2 semilla 44: con otra semilla no aplica (se omiten capa 0 y punta a punta)
    motivo = np.full(len(T), "") if not con_capa0 else np.where(z["desviacion"] < C0["desviacion_minima"], "uniforme",
                      np.where(z["distancia"] > C0["limite_distancia"], "fuera_de_lo_conocido", ""))
    T["p_capa1_anomalia"] = z["p1"]
    T["region_predicha"] = np.array(REG4)[z["p2"].argmax(1)]
    p3 = np.full(len(T), np.nan)
    for r in REGIONES3:
        p3[idx["indices_capa3"][r]] = z["p3_" + r]
    T["p_capa3_region_real"] = p3
    T["destino"] = np.where(motivo != "", "no_radiografia", np.where(T.p_capa1_anomalia >= umbrales["capa 1"], "anomalia",
                            np.where(T.region_predicha == "otra", "region_no_disponible", "resultado")))
    y1 = (T.etiqueta_capa1 == "anomalia").astype(int)
    m1 = binarias(y1, T.p_capa1_anomalia, umbrales["capa 1"])
    V = T[T.etiqueta_capa1 == "valida"]
    out = {**({"capa0_rechazadas_reales": int((motivo != "").sum())} if con_capa0 else {}), "capa1_sens": m1["sensibilidad"], "capa1_esp": m1["especificidad"],
           "capa2_exactitud": float((V.region_predicha == V.etiqueta_capa2).mean())}
    for r in REGIONES3:
        S = V[(V.etiqueta_capa2 == r) & V.hallazgo_capa3.notna()]
        m = binarias(S.hallazgo_capa3.astype(int), S.p_capa3_region_real, umbrales[r])
        out["%s_sens" % r], out["%s_esp" % r], out["%s_auc" % r] = m["sensibilidad"], m["especificidad"], m["auc_roc"]
    if con_capa0:
        pap, _ = evaluar_pap(T)
        for r in REGIONES3:
            out["%s_pap_sens" % r] = pap["regiones"][r]["sensibilidad"]["valor"]
            out["%s_pap_esp" % r] = pap["regiones"][r]["especificidad"]["valor"]
    return out


# ---------- Perturbaciones ----------
NOMBRES = ["base_0", "contraste_-0.2", "contraste_0.2", "brillo_-0.2", "brillo_0.2", "ruido_5", "ruido_10", "rotacion_-5",
           "rotacion_5"]
pert = {n: medir(np.load(os.path.join(A6, "perturbacion__%s.npz" % n))) for n in NOMBRES}
# Control: la condicion base debe reproducir las predicciones de prueba originales
orig = pd.read_csv(os.path.join(SALIDA, "predicciones_prueba.csv")).set_index("clave").loc[idx["claves"]]
zb = np.load(os.path.join(A6, "perturbacion__base_0.npz"))
control = {"max_dif_p1": float(np.abs(zb["p1"] - orig.p_capa1_anomalia.values).max())}
P = pd.DataFrame(pert).T
Pd = P - P.loc["base_0"]

# ---------- Semillas (prueba interna, 3050) ----------
sem = {s: medir(np.load(os.path.join(A6, "semilla__%d.npz" % s)), con_capa0=False) for s in (42, 43, 44)}
S = pd.DataFrame(sem).T

# ---------- Pliegues (validacion cruzada del OE2) ----------
G = "G:/Mi unidad/tesis_modelos/pipeline/"
Cc = pd.read_csv(CORPUS, dtype=str)
Cc["clave"] = Cc["dataset"] + "::" + Cc["path"]
Cc = Cc.drop_duplicates("clave").set_index("clave")
pl = {}
fuentes = {"capa1": (G + "capa1/cv/pred__cv__efficientnet_b3__p%d.npz", "etiqueta_capa1"),
           "capa2": (G + "capa2/cv/pred__cv__resnet34_oai__p%d.npz", "etiqueta_capa2"),
           "rodilla": (G + "capa3/rodilla/cv/pred__cv__rodilla__swin_t__p%d.npz", "hallazgo_capa3"),
           "cadera": (G + "capa3/cadera/cv/pred__cv__cadera__efficientnet_b3__p%d.npz", "hallazgo_capa3"),
           "mandibula": (G + "capa3/mandibula/cv/pred__cv__mandibula__efficientnet_b3__p%d.npz", "hallazgo_capa3")}
for pos, (patron, col) in fuentes.items():
    filas = []
    for k in range(5):
        z = np.load(patron % k, allow_pickle=True)
        et = Cc.loc[z["claves"], col].values
        if pos == "capa2":
            filas.append({"exactitud": float((np.array(REG4)[z["proba"].argmax(1)] == et).mean())})
            continue
        y = (et == "anomalia").astype(int) if pos == "capa1" else et.astype(int)
        m = binarias(y, z["proba"][:, 1], UMBRAL["capa 1"] if pos == "capa1" else UMBRAL[pos])
        filas.append({"sensibilidad": m["sensibilidad"], "especificidad": m["especificidad"], "auc": m["auc_roc"]})
    pl[pos] = filas

guardar("a6_robustez.json", {"perturbaciones": P.to_dict("index"), "cambio": Pd.to_dict("index"), "control": control,
                              "semillas": S.to_dict("index"), "pliegues": pl})

# ---------- Figura: cambio de sensibilidad y especificidad de la capa 3 por perturbacion ----------
ETQ = {"contraste_-0.2": "Contraste −20 %", "contraste_0.2": "Contraste +20 %", "brillo_-0.2": "Brillo −20 %",
       "brillo_0.2": "Brillo +20 %", "ruido_5": "Ruido σ 5", "ruido_10": "Ruido σ 10", "rotacion_-5": "Rotación −5°",
       "rotacion_5": "Rotación +5°"}
fig, ax = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
y = np.arange(len(ETQ))
for a, r in zip(ax, REGIONES3):
    a.barh(y - 0.2, [Pd.loc[n, "%s_pap_sens" % r] for n in ETQ], 0.38, color="#1f5f8b", label="Sensibilidad")
    a.barh(y + 0.2, [Pd.loc[n, "%s_pap_esp" % r] for n in ETQ], 0.38, color="#c47a2c", label="Especificidad")
    a.axvline(0, color="black", lw=0.8)
    a.set_title({"rodilla": "Rodilla", "cadera": "Cadera", "mandibula": "Mandíbula"}[r])
    a.set_xlabel("Cambio frente a la imagen original")
ax[0].set_yticks(y, list(ETQ.values())); ax[0].invert_yaxis(); ax[0].legend(fontsize=7, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "a6_robustez.png"), dpi=200); plt.close(fig)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
print(control)
print(P.round(3).T)
print(S.round(3).T)
for pos, f in pl.items():
    print(pos, pd.DataFrame(f).round(3).agg(["min", "max", "mean"]).to_dict())
