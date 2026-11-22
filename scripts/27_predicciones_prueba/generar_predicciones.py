# OE3, paso 2 del plan de analisis: genera las predicciones de prueba del pipeline con src/pipeline en un solo equipo.
# NO calcula ni imprime metricas: solo guarda probabilidades y destinos por radiografia. Las etiquetas no se cruzan aqui.
# Requisito: el plan (documentos/oe3/plan_analisis_OE3.*) ya versionado; se registran su commit y su hash.
import hashlib, json, os, subprocess, sys, time
import numpy as np, pandas as pd, torch
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline, PESOS, REGIONES  # noqa: E402
from pipeline import capa0  # noqa: E402
import entrenamiento as ent  # noqa: E402

LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
SALIDA_DRIVE = os.path.join(PESOS, "oe3_prueba")
SALIDA_REPO = os.path.join(RAIZ, "resultados", "oe3")
PLAN = [os.path.join(RAIZ, "documentos", "oe3", "plan_analisis_OE3." + e) for e in ("md", "json")]
os.makedirs(SALIDA_DRIVE, exist_ok=True)
os.makedirs(SALIDA_REPO, exist_ok=True)

# El plan debe estar versionado y sin cambios locales
git = lambda *a: subprocess.run(["git", "-C", RAIZ, *a], capture_output=True, text=True).stdout.strip()
assert git("status", "--porcelain", "--", *PLAN) == "", "el plan tiene cambios sin versionar"
commit_plan = git("log", "-1", "--format=%H", "--", *PLAN)
assert commit_plan, "el plan no esta en git"

C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
T = C[C["particion"].isin(["prueba", "prueba_externa"]) & C["etiqueta_capa1"].notna()].drop_duplicates("clave").reset_index(drop=True)
faltan = [r for r in pd.concat([T["ruta_capas12"], T["ruta_armonizada"]]).dropna().unique() if not os.path.exists(os.path.join(LOCAL, r))]
assert not faltan, "faltan %d imagenes (p. ej. %s)" % (len(faltan), faltan[0])

t0 = time.time()
P = Pipeline()
c0 = P.capa0
assert c0 is not None, "falta la capa 0"
leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
x12 = [leer(r) for r in T["ruta_capas12"]]

# Capa 0 (sin la revision de color: las imagenes del corpus ya estan en gris)
desv = np.array([float(x.std()) for x in x12])
m2 = P.config["capa2"]
dist = capa0.distancia(capa0.caracteristicas(m2["modelo"], m2["arq"], x12, ent), c0["referencia"])
motivo = np.where(desv < c0["desviacion_minima"], "uniforme", np.where(dist > c0["limite_distancia"], "fuera_de_lo_conocido", ""))

# Capas 1 y 2 sobre todas las radiografias
p1 = P.probabilidades("capa1", x12)[:, 1]
p2 = P.probabilidades("capa2", x12)
region_pred = np.array(REGIONES)[p2.argmax(1)]

# Capa 3 con la region real (desenlace primario): solo radiografias con etiqueta de capa 3
p3 = np.full(len(T), np.nan)
for r in ("rodilla", "cadera", "mandibula"):
    i = np.where(T["hallazgo_capa3"].notna() & (T["etiqueta_capa2"] == r))[0]
    if len(i):
        p3[i] = P.probabilidades(r, [leer(x) for x in T["ruta_armonizada"].iloc[i]])[:, 1]
# Capa 3 de la region predicha cuando coincide con la real (punta a punta; si no coincide, es error por la regla del plan)
destino = np.where(motivo != "", "no_radiografia", np.where(p1 >= P.config["capa1"]["umbral"], "anomalia",
                   np.where(region_pred == "otra", "region_no_disponible", "resultado")))

D = pd.DataFrame({"clave": T["clave"], "particion": T["particion"], "capa0_motivo": motivo, "capa0_desviacion": desv,
                  "capa0_distancia": dist, "p_capa1_anomalia": p1, **{"p_capa2_" + r: p2[:, k] for k, r in enumerate(REGIONES)},
                  "region_predicha": region_pred, "p_capa3_region_real": p3, "destino": destino})
for d in (SALIDA_DRIVE, SALIDA_REPO):
    D.to_csv(os.path.join(d, "predicciones_prueba.csv"), index=False)
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
meta = {"fecha": time.strftime("%Y-%m-%d %H:%M"), "n": int(len(D)), "por_particion": D["particion"].value_counts().to_dict(),
        "commit_plan": commit_plan, "sha256_plan": {os.path.basename(f): sha(f) for f in PLAN},
        "commit_codigo": git("rev-parse", "HEAD"), "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "torch": torch.__version__, "configuracion": {k: {"arq": v["arq"], "semilla": v["semilla"], "umbral": v["umbral"]} for k, v in P.config.items()},
        "capa0": {k: c0[k] for k in ("limite_distancia", "desviacion_minima")}, "color_capa0": "no aplicado (imagenes del corpus en gris)",
        "minutos": round((time.time() - t0) / 60, 2), "sha256_csv": sha(os.path.join(SALIDA_REPO, "predicciones_prueba.csv"))}
for d in (SALIDA_DRIVE, SALIDA_REPO):
    json.dump(meta, open(os.path.join(d, "predicciones_prueba.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# Solo conteos de control, sin etiquetas ni metricas
print("Predicciones guardadas: %d radiografias %s en %.1f min" % (len(D), meta["por_particion"], meta["minutos"]))
print("Con probabilidad de capa 3 (region real): %d" % np.isfinite(p3).sum())
print("Plan:", commit_plan[:7], "| codigo:", meta["commit_codigo"][:7], "|", meta["gpu"])
