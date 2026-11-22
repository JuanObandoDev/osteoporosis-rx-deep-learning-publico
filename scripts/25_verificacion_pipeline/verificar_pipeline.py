# Verifica el modulo src/pipeline SOLO con la particion de validacion (la prueba sigue cerrada).
# (A) Desde las imagenes armonizadas del corpus: las probabilidades deben coincidir con las guardadas de cada modelo final.
# (B) Desde las radiografias originales (Cluj-Napoca y FracAtlas): el preprocesamiento debe reproducir las imagenes
#     armonizadas del corpus, y el pipeline completo debe dar las mismas probabilidades.
import os, sys, time, json
import numpy as np, pandas as pd
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline, PESOS  # noqa: E402
from pipeline import preprocesamiento as pre  # noqa: E402

LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
CRUDO = {"cluj_mandibula": "C:/tesis_datos/cluj_zenodo/extraido",
         "fracatlas": "C:/tesis_datos/anomalia/fracatlas/extraido"}
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
V = C[C["particion"] == "validacion"].drop_duplicates("clave").set_index("clave")
assert (V["particion"] == "validacion").all()

t0 = time.time()
P = Pipeline()
print("Modelos cargados en %.1f s" % (time.time() - t0))
leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
FINAL = {"capa1": "capa1/final/pred__final__%s__s%d.npz", "capa2": "capa2/final/pred__final__%s__s%d.npz"}
for r in ("rodilla", "cadera", "mandibula"):
    FINAL[r] = "capa3/%s/final/pred__final__%s__%%s__s%%d.npz" % (r, r)
INFORME = {}

print("\n(A) Desde las imagenes armonizadas del corpus")
for pos in ("capa1", "capa2", "rodilla", "cadera", "mandibula"):
    c = P.config[pos]
    z = np.load(os.path.join(PESOS, FINAL[pos] % (c["arq"], c["semilla"])), allow_pickle=True)
    claves = list(z["claves"])
    col = "ruta_capas12" if pos in ("capa1", "capa2") else "ruta_armonizada"
    guard = z["proba"]
    nueva = P.probabilidades(pos, [leer(V.loc[k, col]) for k in claves])
    dif = np.abs(nueva - guard).max()
    if pos == "capa2":
        igual = (nueva.argmax(1) == guard.argmax(1)).mean()
    else:
        u = c["umbral"]
        igual = ((nueva[:, 1] >= u) == (guard[:, 1] >= u)).mean()
    INFORME["A_" + pos] = {"n": len(claves), "dif_max": float(dif), "decisiones_iguales": float(igual)}
    print("  %-10s n=%4d | diferencia maxima de probabilidad %.2e | decisiones iguales %.1f %%" % (pos, len(claves), dif, 100 * igual))

print("\n(B) Desde las radiografias originales")
def crudo(k):
    f = V.loc[k]
    if f["dataset"] == "cluj_mandibula":
        return os.path.join(CRUDO["cluj_mandibula"], f["path"])
    if f["dataset"].startswith("fracatlas"):
        return os.path.join(CRUDO["fracatlas"], "FracAtlas", f["path"].split("FracAtlas/", 1)[1])
    return None

for ds in ("cluj_mandibula", "fracatlas_cadera", "fracatlas_mano", "fracatlas_hombro", "fracatlas_pierna"):
    S = V[(V["dataset"] == ds) & V["etiqueta_capa1"].notna()]
    rutas = [crudo(k) for k in S.index]
    ok = [os.path.exists(r) for r in rutas]
    if not all(ok):
        print("  %-17s faltan %d originales (p. ej. %s)" % (ds, ok.count(False), rutas[ok.index(False)]))
    d12, d3, n = [], [], 0
    for k, r, e in zip(S.index, rutas, ok):
        if not e:
            continue
        b = pre.base(r)
        x12, ref12 = pre.g0i0(b), leer(V.loc[k, "ruta_capas12"])
        d12.append(np.abs(x12.astype(int) - ref12.astype(int)).max() if x12.shape == ref12.shape else 999)
        if ds == "cluj_mandibula" and isinstance(V.loc[k, "hallazgo_capa3"], str):
            x3, ref3 = pre.mandibula_g3i1(b), leer(V.loc[k, "ruta_armonizada"])
            d3.append(np.abs(x3.astype(int) - ref3.astype(int)).max() if x3.shape == ref3.shape else 999)
        n += 1
    d12 = np.array(d12)
    msg = "  %-17s n=%3d | capas 1-2: pixeles identicos en %d/%d (diferencia maxima %d)" % (ds, n, (d12 == 0).sum(), n, d12.max() if n else -1)
    if d3:
        d3 = np.array(d3)
        msg += " | capa 3: identicos en %d/%d (diferencia maxima %d)" % ((d3 == 0).sum(), len(d3), d3.max())
    print(msg)
    INFORME["B_" + ds] = {"n": n, "capas12_identicas": int((d12 == 0).sum()), "capas12_dif_max": int(d12.max()) if n else None,
                          **({"capa3_identicas": int((d3 == 0).sum()), "capa3_dif_max": int(d3.max())} if len(d3) else {})}

print("\nPipeline completo desde el original (mandibula de validacion)")
S = V[(V["dataset"] == "cluj_mandibula") & V["hallazgo_capa3"].notna()]
c = P.config["mandibula"]
z = np.load(os.path.join(PESOS, FINAL["mandibula"] % (c["arq"], c["semilla"])), allow_pickle=True)
guard = dict(zip(z["claves"], z["proba"][:, 1]))
estados, dif, tiempos = {}, [], []
for k in S.index:
    t = time.time()
    r = P.analizar(crudo(k))
    tiempos.append(time.time() - t)
    estados[r["estado"] if r["estado"] != "resultado" else r["region"]] = estados.get(r["estado"] if r["estado"] != "resultado" else r["region"], 0) + 1
    if r.get("region") == "mandibula":
        dif.append(abs(r["probabilidad"] - guard[k]))
print("  destinos:", estados)
print("  diferencia maxima de probabilidad en la capa 3: %.2e (en %d placas)" % (max(dif), len(dif)))
print("  tiempo por radiografia: mediana %.0f ms" % (1000 * np.median(tiempos[1:])))
INFORME["pipeline_mandibula"] = {"destinos": estados, "dif_max_capa3": float(max(dif)), "ms_mediana": float(1000 * np.median(tiempos[1:]))}
json.dump(INFORME, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verificacion.json"), "w", encoding="utf-8"), indent=1)
