# OE3: metricas, IC95 por remuestreo agrupado, Wilson, DeLong y no inferioridad, segun documentos/oe3/plan_analisis_OE3.json
import json, os
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score, average_precision_score, roc_curve, precision_recall_curve

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAN = json.load(open(os.path.join(RAIZ, "documentos", "oe3", "plan_analisis_OE3.json"), encoding="utf-8"))
B = PLAN["remuestreo"]["replicas"]
SEMILLA = PLAN["remuestreo"]["semilla"]
WILSON_N = PLAN["remuestreo"]["wilson_si_clase_menor_que"]
MARGEN = PLAN["no_inferioridad"]["margen"]
UMBRAL = {c["posicion"].lower().replace("í", "i"): c["umbral"] for c in PLAN["configuracion"]}
REGIONES3 = ["rodilla", "cadera", "mandibula"]
SALIDA = os.path.join(RAIZ, "resultados", "oe3")
CORPUS = "C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv"


def datos():
    """Predicciones de prueba unidas con las etiquetas del corpus (una fila por radiografia)."""
    P = pd.read_csv(os.path.join(SALIDA, "predicciones_prueba.csv"))
    C = pd.read_csv(CORPUS, dtype=str)
    C["clave"] = C["dataset"] + "::" + C["path"]
    C = C.drop_duplicates("clave")[["clave", "dataset", "grupo_particion", "etiqueta_capa1", "tipo_anomalia",
                                    "etiqueta_capa2", "region_pipeline", "etiqueta_capa3", "hallazgo_capa3",
                                    "ruta_capas12", "ruta_armonizada", "path"]]
    D = P.merge(C, on="clave", how="left", validate="1:1")
    assert D["grupo_particion"].notna().all()
    D["hallazgo_capa3"] = pd.to_numeric(D["hallazgo_capa3"])
    return D


def binarias(y, s, u):
    """Metricas de una decision binaria s >= u frente a y (1 = clase positiva)."""
    y = np.asarray(y, int)
    s = np.asarray(s, float)
    yp = (s >= u).astype(int)
    tp, fn = int(((yp == 1) & (y == 1)).sum()), int(((yp == 0) & (y == 1)).sum())
    tn, fp = int(((yp == 0) & (y == 0)).sum()), int(((yp == 1) & (y == 0)).sum())
    div = lambda a, b: a / b if b else np.nan
    sens, esp = div(tp, tp + fn), div(tn, tn + fp)
    ppv, npv = div(tp, tp + fp), div(tn, tn + fn)
    f1p = div(2 * tp, 2 * tp + fp + fn)
    f1n = div(2 * tn, 2 * tn + fn + fp)
    den = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    dos = len(np.unique(y)) == 2
    return {"n": len(y), "positivos": int(y.sum()), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
            "sensibilidad": sens, "especificidad": esp, "vpp": ppv, "vpn": npv,
            "exactitud": div(tp + tn, len(y)), "exactitud_balanceada": np.nanmean([sens, esp]),
            "f1_macro": np.nanmean([f1p, f1n]), "mcc": (tp * tn - fp * fn) / den if den else 0.0,
            "auc_roc": roc_auc_score(y, s) if dos else np.nan,
            "auc_pr": average_precision_score(y, s) if dos else np.nan}


METRICAS = ["sensibilidad", "especificidad", "exactitud", "exactitud_balanceada", "f1_macro", "mcc", "auc_roc", "auc_pr"]


def replicas(y, s, g, u, B=B, semilla=SEMILLA, metricas=METRICAS):
    """Matriz de replicas (B x metricas) remuestreando grupos de particion con reemplazo."""
    y, s, g = np.asarray(y, int), np.asarray(s, float), np.asarray(g)
    ug, inv = np.unique(g, return_inverse=True)
    idx_por_g = [np.where(inv == k)[0] for k in range(len(ug))]
    rng = np.random.default_rng(semilla)
    R = np.full((B, len(metricas)), np.nan)
    for b in range(B):
        sel = np.concatenate([idx_por_g[k] for k in rng.integers(0, len(ug), len(ug))])
        m = binarias(y[sel], s[sel], u)
        R[b] = [m[k] for k in metricas]
    return pd.DataFrame(R, columns=metricas)


def wilson(k, n, z=1.959964):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def _delong_var(y, s):
    y, s = np.asarray(y, int), np.asarray(s, float)
    pos, neg = s[y == 1], s[y == 0]
    m, n = len(pos), len(neg)
    psi = (pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])
    v10, v01 = psi.mean(1), psi.mean(0)
    auc = psi.mean()
    return auc, np.var(v10, ddof=1) / m + np.var(v01, ddof=1) / n, v10, v01


def delong_ic(y, s):
    auc, var, _, _ = _delong_var(y, s)
    if not np.isfinite(var) or var <= 0:
        return auc, (np.nan, np.nan)
    se = np.sqrt(var)
    # IC en escala logit para mantenerlo en [0, 1]
    if 0 < auc < 1:
        lg, sel = np.log(auc / (1 - auc)), se / (auc * (1 - auc))
        lo, hi = lg - 1.959964 * sel, lg + 1.959964 * sel
        return auc, (1 / (1 + np.exp(-lo)), 1 / (1 + np.exp(-hi)))
    return auc, (np.nan, np.nan)


def delong_pareado(y, s1, s2):
    """Prueba de DeLong para dos AUC sobre las mismas radiografias. Devuelve (diferencia, p bilateral)."""
    a1, _, v10a, v01a = _delong_var(y, s1)
    a2, _, v10b, v01b = _delong_var(y, s2)
    m, n = len(v10a), len(v01a)
    s10, s01 = np.cov(np.vstack([v10a, v10b])), np.cov(np.vstack([v01a, v01b]))
    var = (s10[0, 0] + s10[1, 1] - 2 * s10[0, 1]) / m + (s01[0, 0] + s01[1, 1] - 2 * s01[0, 1]) / n
    if var <= 0:
        return a1 - a2, np.nan
    z = (a1 - a2) / np.sqrt(var)
    return a1 - a2, 2 * stats.norm.sf(abs(z))


def evaluar(y, s, g, u, B=B):
    """Punto e IC95 de cada metrica. Sensibilidad/especificidad con Wilson si la clase tiene < WILSON_N radiografias.
    AUC-ROC con DeLong. Devuelve (dict de filas, replicas)."""
    y = np.asarray(y, int)
    m = binarias(y, s, u)
    R = replicas(y, s, g, u, B=B)
    filas = {}
    for k in METRICAS:
        lo, hi = np.nanpercentile(R[k], [2.5, 97.5]) if R[k].notna().any() else (np.nan, np.nan)
        metodo = "remuestreo"
        if k == "sensibilidad" and m["positivos"] < WILSON_N:
            (lo, hi), metodo = wilson(m["tp"], m["tp"] + m["fn"]), "wilson"
        if k == "especificidad" and (m["n"] - m["positivos"]) < WILSON_N:
            (lo, hi), metodo = wilson(m["tn"], m["tn"] + m["fp"]), "wilson"
        if k == "auc_roc" and np.isfinite(m["auc_roc"]):
            _, (lo, hi) = delong_ic(y, s)
            metodo = "delong"
        filas[k] = {"valor": m[k], "ic_inf": lo, "ic_sup": hi, "metodo": metodo}
    return m, filas, R


def no_inferioridad(valor_ic, R_metrica, ref, margen=MARGEN):
    lim = ref - margen
    lo, hi = valor_ic["ic_inf"], valor_ic["ic_sup"]
    veredicto = "no inferior" if lo > lim else ("inferior" if hi < lim else "no concluyente")
    p = float(np.mean(np.asarray(R_metrica) <= lim))
    return {"referencia": ref, "limite": lim, "veredicto": veredicto, "p_unilateral": p}


def holm(ps):
    """Valores p ajustados por Holm (orden conservado)."""
    ps = np.asarray(ps, float)
    o = np.argsort(ps)
    aj = np.empty_like(ps)
    acum = 0.0
    for r, i in enumerate(o):
        acum = max(acum, min(1.0, (len(ps) - r) * ps[i]))
        aj[i] = acum
    return aj


def coma(x, k=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    return ("%.*f" % (k, x)).replace(".", ",")


def con_ic(f, k=3):
    return "%s (%s–%s)" % (coma(f["valor"], k), coma(f["ic_inf"], k), coma(f["ic_sup"], k))


def prop_ic(x, g, B=B, semilla=SEMILLA):
    """Proporcion de aciertos (x booleano) con IC95 por remuestreo de grupos; Wilson si n < WILSON_N."""
    x, g = np.asarray(x, float), np.asarray(g)
    if len(x) == 0:
        return {"valor": np.nan, "ic_inf": np.nan, "ic_sup": np.nan, "metodo": "-", "k": 0, "n": 0}
    k, n = int(x.sum()), len(x)
    if n < WILSON_N:
        lo, hi = wilson(k, n)
        return {"valor": k / n, "ic_inf": lo, "ic_sup": hi, "metodo": "wilson", "k": k, "n": n}
    ug, inv = np.unique(g, return_inverse=True)
    suma = np.bincount(inv, weights=x, minlength=len(ug))
    cuenta = np.bincount(inv, minlength=len(ug))
    rng = np.random.default_rng(semilla)
    sel = rng.integers(0, len(ug), (B, len(ug)))
    R = suma[sel].sum(1) / cuenta[sel].sum(1)
    lo, hi = np.percentile(R, [2.5, 97.5])
    return {"valor": k / n, "ic_inf": lo, "ic_sup": hi, "metodo": "remuestreo", "k": k, "n": n}


def guardar(nombre, obj):
    os.makedirs(SALIDA, exist_ok=True)
    conv = lambda o: (None if isinstance(o, float) and not np.isfinite(o) else
                      float(o) if isinstance(o, (np.floating,)) else int(o) if isinstance(o, np.integer) else str(o))
    json.dump(obj, open(os.path.join(SALIDA, nombre), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=conv)
