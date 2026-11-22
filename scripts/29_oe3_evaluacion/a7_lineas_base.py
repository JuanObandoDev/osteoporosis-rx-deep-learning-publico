# OE3, Actividad 7: lineas base para la capa 3 de cada region, entrenadas solo con entrenamiento y validacion.
# (1) Control del atajo: tamano de la imagen y del contenido, brillo y contraste (6 variables).
# (2) Textura: GLCM (6 propiedades x 3 distancias, promedio de 4 angulos) y LBP uniforme (P=8,R=1 y P=16,R=2).
# Clasificadores: regresion logistica y random forest (decision del usuario: ambos). Hiperparametros elegidos con la
# exactitud balanceada de validacion; umbral de Youden elegido en validacion (como el pipeline eligio el suyo fuera de la
# prueba). Se evaluan en la prueba interna y externa con el protocolo del plan.
import json, os, sys
import numpy as np, pandas as pd
from PIL import Image
from joblib import Parallel, delayed
from skimage.feature import graycomatrix, graycoprops, local_binary_pattern
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_curve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metricas_oe3 import *  # noqa: F401,F403

LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
CACHE = os.path.join(SALIDA, "a7_caracteristicas.csv")
C = pd.read_csv(CORPUS, dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
C = C[C.hallazgo_capa3.notna() & C.etiqueta_capa2.isin(REGIONES3)].drop_duplicates("clave").reset_index(drop=True)
PROPS = ["contrast", "dissimilarity", "homogeneity", "energy", "correlation", "ASM"]


def caracteristicas(ruta):
    im = np.asarray(Image.open(os.path.join(LOCAL, ruta)).convert("L"))
    filas, cols = np.where(im.max(1) > 8)[0], np.where(im.max(0) > 8)[0]
    alto, ancho = (filas[-1] - filas[0] + 1, cols[-1] - cols[0] + 1) if len(filas) else (0, 0)
    contenido = im[im > 8] if (im > 8).any() else im.ravel()
    f = {"atajo_lado_imagen": im.shape[0], "atajo_alto_contenido": alto / im.shape[0], "atajo_ancho_contenido": ancho / im.shape[1],
         "atajo_aspecto": ancho / max(alto, 1), "atajo_brillo": float(contenido.mean()), "atajo_contraste": float(contenido.std())}
    x = np.asarray(Image.fromarray(im).resize((256, 256), Image.BILINEAR))
    g = graycomatrix((x // 8).astype(np.uint8), distances=[1, 2, 4], angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
                     levels=32, symmetric=True, normed=True)
    for p in PROPS:
        v = graycoprops(g, p).mean(1)
        for k, dd in enumerate((1, 2, 4)):
            f["tex_glcm_%s_d%d" % (p, dd)] = float(v[k])
    for P_, R_ in ((8, 1), (16, 2)):
        lbp = local_binary_pattern(x, P_, R_, method="uniform")
        h, _ = np.histogram(lbp, bins=P_ + 2, range=(0, P_ + 2), density=True)
        for k, v in enumerate(h):
            f["tex_lbp%d_%d" % (P_, k)] = float(v)
    return f


if os.path.exists(CACHE):
    F = pd.read_csv(CACHE)
else:
    F = pd.DataFrame(Parallel(n_jobs=8)(delayed(caracteristicas)(r) for r in C.ruta_armonizada))
    F.insert(0, "clave", C.clave)
    F.to_csv(CACHE, index=False)
X = C.merge(F, on="clave")
GRUPOS = {"atajo": [c for c in F.columns if c.startswith("atajo_")], "textura": [c for c in F.columns if c.startswith("tex_")]}
MODELOS = {"logistica": [make_pipeline(StandardScaler(), LogisticRegression(C=c, class_weight="balanced", max_iter=5000))
                         for c in (0.01, 0.1, 1, 10)],
           "random_forest": [RandomForestClassifier(n_estimators=500, max_depth=d, min_samples_leaf=h, class_weight="balanced",
                                                    random_state=2026, n_jobs=8) for d in (3, 6, None) for h in (1, 5)]}


def youden(y, s):
    fpr, tpr, u = roc_curve(y, s)
    return float(u[np.argmax(tpr - fpr)])


out, puntajes = {}, []
for r in REGIONES3:
    R = X[X.etiqueta_capa2 == r]
    tr, va = R[R.particion == "entrenamiento"], R[R.particion == "validacion"]
    for gname, cols in GRUPOS.items():
        for mname, cands in MODELOS.items():
            mejor = None
            for k, m in enumerate(cands):
                m.fit(tr[cols], tr.hallazgo_capa3.astype(int))
                sv = m.predict_proba(va[cols])[:, 1]
                yv = va.hallazgo_capa3.astype(int)
                u = youden(yv, sv)
                ba = binarias(yv, sv, u)["exactitud_balanceada"]
                if mejor is None or ba > mejor[0]:
                    mejor = (ba, k, u, m)
            ba, k, u, m = mejor
            m.fit(tr[cols], tr.hallazgo_capa3.astype(int))  # refit identico (semilla fija) para tener el modelo elegido
            res = {"hiperparametro": k, "umbral_validacion": u, "exactitud_bal_validacion": ba}
            for part in ("prueba", "prueba_externa"):
                T = R[R.particion == part]
                if len(T) == 0:
                    continue
                st = m.predict_proba(T[cols])[:, 1]
                puntajes.append(pd.DataFrame({"clave": T.clave, "modelo": "%s|%s|%s" % (r, gname, mname), "puntaje": st}))
                mm, f, _ = evaluar(T.hallazgo_capa3.astype(int), st, T.grupo_particion, u)
                res[part] = {"conteos": {q: mm[q] for q in ("tp", "fn", "tn", "fp")}, "metricas": f}
            out["%s|%s|%s" % (r, gname, mname)] = res
            p = res["prueba"]["metricas"]
            print(r, gname, mname, "k=%d u=%.3f" % (k, u), "sens", con_ic(p["sensibilidad"]), "esp", con_ic(p["especificidad"]),
                  "ba", con_ic(p["exactitud_balanceada"]), "auc", con_ic(p["auc_roc"]), flush=True)
# DeLong pareado frente al modelo de la capa 3 (mismas radiografias de la prueba interna)
Pz = pd.concat(puntajes)
Pz.to_csv(os.path.join(SALIDA, "a7_puntajes_prueba.csv"), index=False)
Dp = datos().set_index("clave")
for nombre, res in out.items():
    q = Pz[Pz.modelo == nombre].set_index("clave")
    q = q[Dp.loc[q.index, "particion"] == "prueba"]
    y = Dp.loc[q.index, "hallazgo_capa3"].astype(int).values
    dif, p = delong_pareado(y, Dp.loc[q.index, "p_capa3_region_real"].values, q.puntaje.values)
    res["delong_frente_a_capa3"] = {"diferencia_auc": dif, "p_bilateral": p}
    print(nombre, "AUC capa3 - linea base = %.3f, p = %.4f" % (dif, p))
guardar("a7_lineas_base.json", out)
