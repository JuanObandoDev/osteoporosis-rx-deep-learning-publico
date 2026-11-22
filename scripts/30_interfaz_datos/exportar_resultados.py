# Exporta a la interfaz (app/frontend/src/contenido/resultados.json) un resumen de los resultados del OE2 (validacion
# cruzada) y del OE3 (prueba, actividades 2 a 8). Solo lee resultados ya calculados; no calcula nada nuevo sobre la prueba.
import glob, json, os, sys
import numpy as np, pandas as pd
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "29_oe3_evaluacion"))
from metricas_oe3 import binarias, UMBRAL, CORPUS  # noqa: E402

R = os.path.join(RAIZ, "resultados", "oe3")
L = lambda f: json.load(open(os.path.join(R, f), encoding="utf-8"))
a2, a3, a4, a5, a6, a7, a8 = (L(f) for f in ("a2_capas.json", "a3_punta_a_punta.json", "a4_externa.json", "a5_calibracion.json",
                                             "a6_robustez.json", "a7_lineas_base.json", "a8_literatura.json"))
red = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 4)
ic = lambda f: {"v": red(f["valor"]), "lo": red(f["ic_inf"]), "hi": red(f["ic_sup"])}
REG = ["rodilla", "cadera", "mandibula"]

# ---------- OE2: validacion cruzada agrupada (predicciones fuera de pliegue de TORRE) ----------
G = "G:/Mi unidad/tesis_modelos/pipeline/"
C = pd.read_csv(CORPUS, dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
Cc = C.drop_duplicates("clave").set_index("clave")
FU = {"capa1": ("capa1/cv/pred__cv__efficientnet_b3__p%d.npz", "etiqueta_capa1"),
      "capa2": ("capa2/cv/pred__cv__resnet34_oai__p%d.npz", "etiqueta_capa2"),
      "rodilla": ("capa3/rodilla/cv/pred__cv__rodilla__swin_t__p%d.npz", "hallazgo_capa3"),
      "cadera": ("capa3/cadera/cv/pred__cv__cadera__efficientnet_b3__p%d.npz", "hallazgo_capa3"),
      "mandibula": ("capa3/mandibula/cv/pred__cv__mandibula__efficientnet_b3__p%d.npz", "hallazgo_capa3")}
oe2 = {}
for pos, (pat, col) in FU.items():
    claves, P = [], []
    for k in range(5):
        z = np.load(G + pat % k, allow_pickle=True)
        claves += list(z["claves"]); P.append(z["proba"])
    P = np.concatenate(P)
    et = Cc.loc[claves, col].values
    if pos == "capa2":
        reg4 = np.array(["rodilla", "cadera", "mandibula", "otra"])
        ok = reg4[P.argmax(1)] == et
        oe2[pos] = {"n": len(ok), "exactitud": red(ok.mean()),
                    "exactitud_balanceada": red(np.mean([ok[et == r].mean() for r in reg4]))}
        continue
    y = (et == "anomalia").astype(int) if pos == "capa1" else et.astype(int)
    m = binarias(y, P[:, 1], UMBRAL["capa 1"] if pos == "capa1" else UMBRAL[pos])
    oe2[pos] = {k: (red(m[k]) if isinstance(m[k], float) else m[k]) for k in
                ("n", "positivos", "sensibilidad", "especificidad", "exactitud_balanceada", "f1_macro", "mcc", "auc_roc", "auc_pr")}

# ---------- Datos: radiografias por fuente y particion (con etiqueta de alguna capa) ----------
D = C[C.etiqueta_capa1.notna() | C.hallazgo_capa3.notna()].drop_duplicates("clave")
datos = D.groupby(["dataset", "particion"]).size().unstack(fill_value=0).reset_index().to_dict("records")
capa3 = D[D.hallazgo_capa3.notna()].groupby(["etiqueta_capa2", "particion", "hallazgo_capa3"]).size().unstack(fill_value=0)
capa3 = [{"region": r, "particion": p, "normal": int(v.get("0", 0)), "hallazgo": int(v.get("1", 0))} for (r, p), v in capa3.iterrows()]

# ---------- OE3 ----------
oe3 = {
    "capa1": {"sens": ic(a2["capa1"]["global"]["sensibilidad"]), "esp": ic(a2["capa1"]["global"]["especificidad"]),
              "anomalias": a2["capa1"]["conteos"]["positivos"], "validas": a2["capa1"]["conteos"]["n"] - a2["capa1"]["conteos"]["positivos"],
              "por_tipo": {t: [v["k"], v["n"]] for t, v in a2["capa1"]["por_tipo"].items()}},
    "capa2": {"exactitud": ic(a2["capa2"]["exactitud"]), "por_region": {r: [v["k"], v["n"]] for r, v in a2["capa2"]["sensibilidad_por_region"].items()},
              "confusion": a2["capa2"]["confusion"]},
    "capa3": {r: {u: {"conteos": {k: a2["capa3"][r][u]["conteos"][k] for k in ("tp", "fn", "tn", "fp")},
                      "umbral": red(a2["capa3"][r][u]["umbral"]),
                      **{k: ic(a2["capa3"][r][u]["metricas"][k]) for k in ("sensibilidad", "especificidad", "exactitud_balanceada", "auc_roc")},
                      "f1_macro": red(a2["capa3"][r][u]["metricas"]["f1_macro"]["valor"]), "mcc": red(a2["capa3"][r][u]["metricas"]["mcc"]["valor"]),
                      "auc_pr": red(a2["capa3"][r][u]["metricas"]["auc_pr"]["valor"])} for u in ("youden", "0_5")} for r in REG},
    "punta_a_punta": {r: {"sens": ic(a3["regiones"][r]["sensibilidad"]), "esp": ic(a3["regiones"][r]["especificidad"]),
                          "sin_resultado": [a3["regiones"][r]["sin_resultado"]["k"], a3["regiones"][r]["sin_resultado"]["n"]]} for r in REG},
    "anomalias_detenidas": ic(a3["anomalias_detenidas"]), "otra_rechazada": ic(a3["otra_region_rechazada"]),
    "tiempos": {k: round(v["mediana_ms"]) for k, v in a3["tiempos"].items()},
    "externa": {r: {"sens": ic(a4["capa3"][r]["youden"]["metricas"]["sensibilidad"]), "esp": ic(a4["capa3"][r]["youden"]["metricas"]["especificidad"]),
                    "auc": ic(a4["capa3"][r]["youden"]["metricas"]["auc_roc"]),
                    "n": [a4["capa3"][r]["youden"]["conteos"]["n"] - a4["capa3"][r]["youden"]["conteos"]["positivos"], a4["capa3"][r]["youden"]["conteos"]["positivos"]]}
                for r in ("rodilla", "mandibula")},
    "cadera_por_fuente": {ds.split("_")[0]: {k: v["youden"][k] for k in ("tp", "fn", "tn", "fp")} for ds, v in a4["cadera_por_fuente"].items()},
    "calibracion": {p: {"brier": red(v["brier"]), "ece": red(v["ece"]), "brier_platt": red(v["brier_platt"]), "ece_platt": red(v["ece_platt"])}
                    for p, v in a5.items()},
    "robustez": {n: {k: red(v) for k, v in m.items()} for n, m in a6["perturbaciones"].items()},
    "lineas_base": {k: {"auc": ic(v["prueba"]["metricas"]["auc_roc"]), "p_delong": red(v["delong_frente_a_capa3"]["p_bilateral"])}
                    for k, v in a7.items()},
    "literatura": {r: {m: {"ref": a8["capa3"][r][m]["referencia"], "limite": red(a8["capa3"][r][m]["limite"]),
                           "veredicto": a8["capa3"][r][m]["veredicto"]} for m in ("sensibilidad", "especificidad")} | {"region": a8["capa3"][r]["region"]}
                   for r in REG},
}
# Capa 0: radiografias reales rechazadas (prueba interna y externa), validacion y no radiografias (scripts/26_capa0)
c0 = json.load(open(os.path.join(RAIZ, "scripts", "26_capa0", "capa0.json"), encoding="utf-8"))
di, de = a3["destinos"]["no_radiografia"], a4["punta_a_punta"]["destinos"]["no_radiografia"]
oe3["capa0"] = {"interna": [sum(di.values()), 674], "interna_detalle": di, "externa": [sum(de.values()), 264],
                "validacion": [c0["validacion_rechazada"], c0["n_validacion"]],
                "no_radiografias": [c0["no_radiografias"]["rechazadas"], c0["no_radiografias"]["n"], c0["no_radiografias"]["rechazadas_sin_color"]],
                "limite_distancia": red(c0["limite_distancia"])}
oe3["literatura"]["cadera"]["sensibilidad"]["veredicto_wilson"] = a8["capa3"]["cadera"]["sensibilidad"]["wilson"]["veredicto"]
salida = os.path.join(RAIZ, "app", "frontend", "src", "contenido")
os.makedirs(salida, exist_ok=True)
json.dump({"oe2": oe2, "oe3": oe3, "datos": datos, "capa3_por_particion": capa3}, open(os.path.join(salida, "resultados.json"), "w", encoding="utf-8"),
          ensure_ascii=False, separators=(",", ":"))
print(json.dumps(oe2, ensure_ascii=False)); print(datos[:3]); print(os.path.getsize(os.path.join(salida, "resultados.json")))
