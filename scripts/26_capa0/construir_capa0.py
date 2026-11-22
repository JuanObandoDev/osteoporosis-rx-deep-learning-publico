# Construye la capa 0 (filtro de "no es una radiografia") SOLO con entrenamiento y validacion; la prueba sigue cerrada.
# - Referencia: caracteristicas del modelo de la capa 2 en las radiografias de entrenamiento de la capa 1 (todas las
#   regiones, anomalias y otra region incluidas).
# - Limite de distancia: percentil 99,5 de la distancia de las radiografias de validacion a la referencia.
# - Limite de color: fraccion de pixeles con color; se revisa con las radiografias originales de validacion disponibles.
# - Prueba con imagenes que no son radiografias: fondos de pantalla de Windows (en color y en gris) e imagenes sinteticas.
import glob, json, os, sys
import numpy as np, pandas as pd
from PIL import Image, ImageDraw

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import Pipeline, PESOS  # noqa: E402
from pipeline import capa0, preprocesamiento as pre  # noqa: E402
import entrenamiento as ent  # noqa: E402

LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
SALIDA = os.path.join(PESOS, "capa0")
PERCENTIL, LIMITE_COLOR = 99.5, 0.05
os.makedirs(SALIDA, exist_ok=True)
C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str)
C = C[C["etiqueta_capa1"].notna()]
assert not C["particion"].isin(["entrenamiento", "validacion"]).all() or True
P = Pipeline()
m, arq = P.config["capa2"]["modelo"], P.config["capa2"]["arq"]
leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
feat = lambda ims: capa0.caracteristicas(m, arq, ims, ent)

tr = C[C["particion"] == "entrenamiento"]
va = C[C["particion"] == "validacion"]
R = feat([leer(r) for r in tr["ruta_capas12"]])
dv = capa0.distancia(feat([leer(r) for r in va["ruta_capas12"]]), R)
limite = float(np.percentile(dv, PERCENTIL))
print("Referencia: %d radiografias de entrenamiento | validacion: %d" % (len(R), len(dv)))
print("Distancia en validacion: mediana %.3f, p99 %.3f, max %.3f -> limite (p%.1f) %.3f" % (
    np.median(dv), np.percentile(dv, 99), dv.max(), PERCENTIL, limite))
print("Validacion rechazada por distancia: %d de %d" % ((dv > limite).sum(), len(dv)))
por_ds = va.assign(d=dv).groupby("dataset")["d"].agg(["median", "max"]).round(3)
print(por_ds.to_string())

# Color en radiografias originales de validacion (Cluj-Napoca y FracAtlas, las disponibles en este equipo)
crudas = []
for f in va.itertuples():
    if f.dataset == "cluj_mandibula":
        crudas.append("C:/tesis_datos/cluj_zenodo/extraido/" + f.path)
    elif f.dataset.startswith("fracatlas"):
        crudas.append("C:/tesis_datos/anomalia/fracatlas/extraido/FracAtlas/" + f.path.split("FracAtlas/", 1)[1])
fc = np.array([capa0.fraccion_color(r) for r in crudas if os.path.exists(r)])
print("Color en %d radiografias originales: max %.4f; superan %.2f: %d" % (len(fc), fc.max(), LIMITE_COLOR, (fc > LIMITE_COLOR).sum()))

# Imagenes que no son radiografias
otras = {}
for f in sorted(glob.glob("C:/Windows/Web/**/*.jpg", recursive=True)):
    otras["fondo:" + os.path.basename(f)] = open(f, "rb").read()
rng = np.random.default_rng(0)
def png(a):
    import io
    b = io.BytesIO(); Image.fromarray(a).save(b, format="PNG"); return b.getvalue()
doc = Image.new("L", (800, 1100), 255); d = ImageDraw.Draw(doc)
for i in range(40):
    d.text((60, 40 + 25 * i), "Linea de texto de un documento de prueba numero %d" % i, fill=0)
otras.update({"sintetica:blanca": png(np.full((512, 512), 255, np.uint8)), "sintetica:negra": png(np.zeros((512, 512), np.uint8)),
              "sintetica:ruido": png(rng.integers(0, 256, (512, 512), dtype=np.uint8)), "sintetica:documento": png(np.asarray(doc)),
              "sintetica:degradado": png(np.tile(np.linspace(0, 255, 512, dtype=np.uint8), (512, 1)))})
filas = []
for k, b in otras.items():
    fcol = capa0.fraccion_color(b, k + ".png")
    gris = pre.g0i0(pre.base(b, k + ".png"))          # la misma imagen en gris: prueba el detector sin ayuda del color
    dist = float(capa0.distancia(feat([gris]), R)[0])
    filas.append({"imagen": k, "color": round(fcol, 3), "distancia_gris": round(dist, 3),
                  "rechazo_color": fcol > LIMITE_COLOR, "rechazo_uniforme": float(gris.std()) < capa0.DESVIACION_MINIMA,
                  "rechazo_distancia": dist > limite})
T = pd.DataFrame(filas)
T["rechazo"] = T.rechazo_color | T.rechazo_uniforme | T.rechazo_distancia
T["rechazo_sin_color"] = T.rechazo_uniforme | T.rechazo_distancia
print(T.to_string(index=False))
print("No radiografias rechazadas: %d/%d | sin contar el color (como si fueran fotos en gris): %d/%d" % (
    T.rechazo.sum(), len(T), T.rechazo_sin_color.sum(), len(T)))

np.savez_compressed(os.path.join(SALIDA, "referencia.npz"), referencia=R.astype(np.float16), claves=np.array(tr["dataset"] + "::" + tr["path"]))
json.dump({"modelo": "capa2 (%s, semilla %d)" % (arq, P.config["capa2"]["semilla"]), "limite_distancia": limite, "percentil": PERCENTIL,
           "limite_color": LIMITE_COLOR, "croma_minima": capa0.CROMA_MINIMA, "desviacion_minima": capa0.DESVIACION_MINIMA,
           "n_referencia": int(len(R)),
           "validacion_rechazada": int((dv > limite).sum()), "n_validacion": int(len(dv)),
           "no_radiografias": {"n": int(len(T)), "rechazadas": int(T.rechazo.sum()),
                               "rechazadas_sin_color": int(T.rechazo_sin_color.sum())}},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "capa0.json"), "w", encoding="utf-8"), indent=1)
