"""Crea sintesisComparativaDatasets.ipynb (OE2, Fase 1, Actividad 4)."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD0 = r'''# Sintesis comparativa entre datasets y regiones

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 4 — Sintesis comparativa
entre datasets y regiones.**

Junta en una sola vista lo que dejaron las auditorias (Actividad 2) y los analisis exploratorios
(Actividad 3) de los nueve datasets, y completa dos comparaciones que faltaban:

1. **Tabla de auditoria** por dataset: imagenes, radiografias distintas, conflictos de etiqueta,
   fuga entre particiones, tamanos y tipo de etiqueta.
2. **Tabla del analisis exploratorio** por dataset, sin armonizar: senal, atajo, procedencia o
   contenido, control positivo y huella, en una misma escala (ganancia sobre el azar).
3. **Huella de origen en rodilla**: de cual de los tres datasets de rodilla viene cada imagen
   (cadera y mandibula ya la tienen en sus notebooks conjuntos).
4. **Duplicados entre datasets de una misma region**: imagenes casi identicas en dos datasets
   distintos, comparando sus embeddings. Sirve, por ejemplo, para comprobar si Zenodo contiene
   imagenes de Mendeley fxjm8fb6mw.
5. **Sintesis por region** y un CSV final.

No necesita GPU ni imagenes: lee de Drive el indice auditado, la tabla comparativa, las tablas de
sondas y los embeddings que dejaron los notebooks anteriores.'''

CFG = r'''# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, glob
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score

SEED = 42
REGIONES = {
    "rodilla": ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl"],
    "cadera": ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"],
    "mandibula": ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"],
}
NOMBRE_CORTO = {"zenodo_rodilla": "Zenodo", "mendeley_rodilla": "Mendeley-rod", "kaggle_rodilla_kl": "Kaggle",
                "fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley-cad", "pelvixnet_cadera": "PelviXNet",
                "mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan", "dentex_mandibula": "DENTEX"}
ETIQUETA = {"zenodo_rodilla": "osteoporosis (3 clases)", "mendeley_rodilla": "osteoporosis (3 clases)",
            "kaggle_rodilla_kl": "grado KL (5)", "fracatlas_cadera": "fractura (2)", "mendeley_cadera": "sin etiqueta",
            "pelvixnet_cadera": "fractura (3)", "mendeley_mandibula_seg": "sin etiqueta",
            "mendeley_panoramica": "sin etiqueta", "dentex_mandibula": "diagnosticos dentales"}
SIN_PREFIJO = {"zenodo_rodilla"}                    # sus caches no llevan el nombre del dataset adelante
SPLITS_EXCLUIDOS = {"kaggle_rodilla_kl": ["auto_test"]}   # copia redundante de test
MODELOS_ORIGEN = ["DenseNet121-XRay", "ResNet34-OAI-Knee-nativo512"]
MODELO_DUPLICADOS = "DenseNet121-XRay"
UMBRALES_SIMILITUD = [0.99, 0.995, 0.999]           # similitud coseno entre embeddings
TAG, DEDUP = "full", "dedup"
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200

USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
print("Cache:", CACHE_DIR)'''

LOAD = r'''# ---------- Datos de las actividades anteriores ----------
def leer_indice(ds):
    p = os.path.join(CACHE_DIR, "indice_auditado__%s.csv" % ds)
    return pd.read_csv(p, dtype={"hash_canonico": str, "hash_exacto": str, "clase": str, "split": str,
                                 "paciente_id": str}) if os.path.exists(p) else None


def leer_embeddings(ds, modelo, metodo="identity"):
    """(X, paths) del cache del analisis exploratorio, o None si no existe."""
    nombre = ("%s__%s__%s__%s.npz" % (modelo, metodo, TAG, DEDUP) if ds in SIN_PREFIJO
              else "%s__%s__%s__%s__%s.npz" % (ds, modelo, metodo, TAG, DEDUP))
    p = os.path.join(CACHE_DIR, nombre)
    if not os.path.exists(p):
        return None
    d = np.load(p, allow_pickle=True)
    return d["X"], [str(x) for x in d["paths"]]


TODOS = [ds for dss in REGIONES.values() for ds in dss]
REGION_DE = {ds: reg for reg, dss in REGIONES.items() for ds in dss}
INDICES = {ds: leer_indice(ds) for ds in TODOS}
COMP = pd.read_csv(os.path.join(CACHE_DIR, "auditoria_comparativa.csv")).set_index("dataset")
archivos = sorted(glob.glob(os.path.join(CACHE_DIR, "sondas__*.csv")))
SONDAS = pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True) if archivos else pd.DataFrame()
print("Indices encontrados:", [NOMBRE_CORTO[d] for d in TODOS if INDICES[d] is not None])
print("Faltan indices de:", [NOMBRE_CORTO[d] for d in TODOS if INDICES[d] is None] or "ninguno")
print("Tablas de sondas:", [os.path.basename(a) for a in archivos])'''

T1 = r'''# ---------- 1) Auditoria por dataset ----------
filas = []
for ds in TODOS:
    idx, c = INDICES[ds], (COMP.loc[ds] if ds in COMP.index else pd.Series(dtype=object))
    f = {"region": REGION_DE[ds], "dataset": NOMBRE_CORTO[ds], "etiqueta": ETIQUETA[ds],
         "imagenes": int(c.get("n_imagenes", len(idx) if idx is not None else 0))}
    if idx is not None and "paciente_id" in idx.columns and idx["paciente_id"].notna().all():
        prin = idx[~idx["split"].astype(str).isin(SPLITS_EXCLUIDOS.get(ds, []))]
        f["distintas"] = "%d rodillas / %d pacientes" % (prin.groupby(["paciente_id", "lado"]).ngroups, prin["paciente_id"].nunique())
        f["conflictos_etiqueta"] = int((prin.groupby(["paciente_id", "lado"])["clase"].nunique() > 1).sum())
        f["fuga_entre_particiones"] = "%d pacientes" % int((prin.groupby("paciente_id")["split"].nunique() > 1).sum())
    else:
        f["distintas"] = int(c["n_unicas_confirmadas"]) if pd.notna(c.get("n_unicas_confirmadas")) else "-"
        cc = c.get("grupos_confirmados_cruzan_clases")
        f["conflictos_etiqueta"] = "-" if ETIQUETA[ds] == "sin etiqueta" or pd.isna(cc) else int(cc)
        cs = c.get("grupos_confirmados_cruzan_splits")
        hay_part = idx is not None and idx["split"].astype(str).nunique() > 1
        f["fuga_entre_particiones"] = ("%d grupos" % int(cs)) if hay_part and pd.notna(cs) else "sin particion"
    f["tamanos"] = int(c["n_tamanos"]) if pd.notna(c.get("n_tamanos")) else "-"
    f["tamano_mas_comun"] = c.get("tamano_mas_comun", "-")
    filas.append(f)
T_AUD = pd.DataFrame(filas)
with pd.option_context("display.width", 250, "display.max_colwidth", 40):
    print(T_AUD.to_string(index=False))'''

T2 = r'''# ---------- 2) Analisis exploratorio por dataset (sin armonizar) ----------
def ganancia(e, azar):
    return (e - azar) / (1 - azar)


def mejor(sub):
    """Fila con la mayor exactitud balanceada, o None."""
    return None if sub is None or not len(sub) else sub.sort_values("Exactitud_balanceada", ascending=False).iloc[0]


def texto(r):
    if r is None:
        return "-"
    ic = "" if pd.isna(r.get("IC95_inf")) else " [%.2f-%.2f]" % (r["IC95_inf"], r["IC95_sup"])
    return "%.3f%s (azar %.2f)" % (r["Exactitud_balanceada"], ic, r["Azar"])


base = SONDAS[SONDAS["Armonizacion"].isin(["identity", "-"])] if len(SONDAS) else SONDAS
filas, filas_num = [], []
for ds in TODOS:
    s = base[base["dataset"] == ds] if len(base) else base
    if not len(s):
        continue
    senal = mejor(s[s["Sonda"] == "senal"])
    atajo = mejor(s[s["Sonda"] == "atajo"])
    proc = mejor(s[s["Sonda"].isin(["procedencia", "contenido"])])
    ctrl = mejor(s[s["Sonda"] == "control"])
    huella = mejor(s[s["Sonda"] == "huella"])
    filas.append({"region": REGION_DE[ds], "dataset": NOMBRE_CORTO[ds],
                  "senal": (texto(senal) + " · " + str(senal["Objetivo"]) if senal is not None and senal["Objetivo"] != "clase" else texto(senal)),
                  "atajo": texto(atajo), "procedencia_o_contenido": texto(proc),
                  "control_positivo": (texto(ctrl) + " · " + str(ctrl["Objetivo"])) if ctrl is not None else "-",
                  "huella_dentro": (texto(huella) + " · " + str(huella["Objetivo"])) if huella is not None else "-"})
    num = {"dataset": NOMBRE_CORTO[ds]}
    for nombre, r in [("senal", senal), ("atajo", atajo), ("procedencia/contenido", proc), ("control", ctrl), ("huella dentro", huella)]:
        num[nombre] = ganancia(r["Exactitud_balanceada"], r["Azar"]) if r is not None else np.nan
    filas_num.append(num)
T_EXP = pd.DataFrame(filas)
G_EXP = pd.DataFrame(filas_num).set_index("dataset")
with pd.option_context("display.width", 300, "display.max_colwidth", 60):
    print(T_EXP.to_string(index=False))'''

FUNCS = r'''# ---------- Sonda lineal (la misma de los notebooks de analisis) ----------
def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    orden = np.argsort(inv, kind="stable")
    miembros = np.split(orden, np.cumsum(np.bincount(inv))[:-1])
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in rng.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return (float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))) if vals else (np.nan, np.nan)


def sonda(X, y, grupos, seed=SEED):
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    pred = np.empty(len(y), dtype=object)
    cv = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    for tr, te in cv.split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
    pred = pred.astype(str)
    lo, hi = ic_por_grupos(y, pred, grupos)
    return {"n": len(y), "n_clases": len(np.unique(y)), "Azar": 1.0 / len(np.unique(y)),
            "Exactitud_balanceada": float(balanced_accuracy_score(y, pred)), "IC95_inf": lo, "IC95_sup": hi}


def juntar_region(region, modelo, metodo="identity"):
    """Embeddings de los datasets de una region con su dataset, grupo (paciente o duplicado) y metadatos."""
    Xs, ys, gs, metas = [], [], [], []
    for ds in REGIONES[region]:
        e = leer_embeddings(ds, modelo, metodo)
        idx = INDICES[ds]
        if e is None or idx is None:
            return None
        X, paths = e
        meta = idx.drop_duplicates("path").set_index("path").reindex(paths)
        dentro = ~meta["split"].astype(str).isin(SPLITS_EXCLUIDOS.get(ds, [])).values
        col = "paciente_id" if "paciente_id" in meta.columns and meta["paciente_id"].notna().all() else "grupo_dup_confirmado"
        Xs.append(l2(X)[dentro])
        ys += [ds] * int(dentro.sum())
        gs += ["%s|%s" % (ds, g) for g in meta[col].values[dentro]]
        metas.append(meta[dentro].assign(dataset=ds))
    return np.vstack(Xs), np.array(ys), np.array(gs), pd.concat(metas)'''

ORIGEN = r'''# ---------- 3) Huella de origen en rodilla: de cual dataset viene cada imagen ----------
filas = []
for modelo in MODELOS_ORIGEN:
    r = juntar_region("rodilla", modelo)
    if r is None:
        print("Sin embeddings de %s en los tres datasets de rodilla." % modelo)
        continue
    X, y, g, meta = r
    filas.append({"Sonda": "huella", "Objetivo": "dataset_origen", "Modelo": modelo, "Armonizacion": "identity", **sonda(X, y, g)})
if filas:
    cols = [c for c in ["alto", "ancho", "aspecto", "brillo_medio", "contraste_std", "p01", "p99"] if c in meta.columns]
    filas.append({"Sonda": "atajo", "Objetivo": "dataset_origen", "Modelo": "estadisticas de adquisicion",
                  "Armonizacion": "-", **sonda(meta[cols].values.astype(float), y, g)})
    ci = [c for c in ["brillo_medio", "contraste_std", "p01", "p99"] if c in meta.columns]
    filas.append({"Sonda": "atajo", "Objetivo": "dataset_origen (solo intensidad)", "Modelo": "brillo, contraste y percentiles",
                  "Armonizacion": "-", **sonda(meta[ci].values.astype(float), y, g)})
    ORIGEN_ROD = pd.DataFrame(filas)
    ORIGEN_ROD.insert(0, "dataset", "rodilla_conjunto")
    ORIGEN_ROD.to_csv(os.path.join(CACHE_DIR, "sondas__rodilla_conjunto.csv"), index=False)
    print("Imagenes por dataset:", pd.Series(y).map(NOMBRE_CORTO).value_counts().to_dict())
    print(ORIGEN_ROD[["Sonda", "Objetivo", "Modelo", "n", "Azar", "Exactitud_balanceada", "IC95_inf", "IC95_sup"]].round(3).to_string(index=False))
    print("\nGuardado en sondas__rodilla_conjunto.csv (lo lee tambien registroSeleccionModelos.ipynb).")
    print("Nota: las imagenes de Zenodo y Kaggle vienen recortadas a 224 x 224 y las de Mendeley son placas")
    print("completas, asi que en rodilla la huella de origen mezcla equipo, recorte y procesamiento.")'''

DUP = r'''# ---------- 4) Duplicados ENTRE datasets de una misma region (por embeddings) ----------
# Dos imagenes casi identicas tienen embeddings casi identicos (similitud coseno cerca de 1). Como
# referencia se muestra la similitud con el vecino mas parecido DENTRO del mismo dataset (ya sin
# duplicados confirmados): un par entre datasets por encima de esa referencia es sospechoso.
DUP_FILAS, DUP_PARES = [], []
for region, dss in REGIONES.items():
    E = {ds: leer_embeddings(ds, MODELO_DUPLICADOS) for ds in dss}
    if any(v is None for v in E.values()):
        print("%s: faltan embeddings de %s; se omite." % (region, MODELO_DUPLICADOS))
        continue
    Z = {ds: l2(E[ds][0]) for ds in dss}
    for ds in dss:
        S = Z[ds] @ Z[ds].T
        np.fill_diagonal(S, -1)
        nn = S.max(axis=1)
        print("%-13s similitud con su vecino mas parecido DENTRO del dataset: mediana %.3f, p99 %.4f"
              % (NOMBRE_CORTO[ds], np.median(nn), np.quantile(nn, 0.99)))
    for i, a in enumerate(dss):
        for b in dss[i + 1:]:
            S = Z[a] @ Z[b].T
            for u in UMBRALES_SIMILITUD:
                DUP_FILAS.append({"region": region, "dataset_a": NOMBRE_CORTO[a], "dataset_b": NOMBRE_CORTO[b],
                                  "similitud_minima": u,
                                  "imagenes_de_a_con_gemela_en_b": "%d de %d" % (int((S.max(axis=1) >= u).sum()), S.shape[0]),
                                  "imagenes_de_b_con_gemela_en_a": "%d de %d" % (int((S.max(axis=0) >= u).sum()), S.shape[1]),
                                  "similitud_maxima_del_par": round(float(S.max()), 4)})
            ii, jj = np.unravel_index(np.argsort(S, axis=None)[::-1][:10], S.shape)
            for x, z in zip(ii, jj):
                DUP_PARES.append({"region": region, "similitud": round(float(S[x, z]), 4),
                                  "imagen_a": E[a][1][x], "imagen_b": E[b][1][z]})
T_DUP = pd.DataFrame(DUP_FILAS)
if len(T_DUP):
    print("\nImagenes con una 'gemela' (embedding casi igual) en otro dataset de la misma region:")
    with pd.option_context("display.width", 250):
        print(T_DUP.to_string(index=False))
    print("\nOjo: con embeddings, una similitud alta es un INDICIO, no una prueba. Las radiografias de una misma")
    print("region se parecen mucho entre si (ver la referencia DENTRO de cada dataset). Un par solo es")
    print("sospechoso si supera claramente esa referencia; la confirmacion requiere comparar los pixeles.")

# Zenodo frente a Mendeley rodilla, separado por la convencion de nombre de Zenodo
ez, em = leer_embeddings("zenodo_rodilla", MODELO_DUPLICADOS), leer_embeddings("mendeley_rodilla", MODELO_DUPLICADOS)
iz = INDICES["zenodo_rodilla"]
if ez is not None and em is not None and iz is not None and "familia_nombre" in iz.columns:
    sim = (l2(ez[0]) @ l2(em[0]).T).max(axis=1)
    fam = iz.drop_duplicates("path").set_index("path").reindex(ez[1])["familia_nombre"].values
    print("\nZenodo frente a Mendeley rodilla: similitud con la imagen de Mendeley mas parecida, por convencion de nombre")
    print(pd.DataFrame({"familia": fam, "sim": sim}).groupby("familia")["sim"].describe(percentiles=[.5, .9]).round(4).to_string())
pd.DataFrame(DUP_PARES).to_csv(os.path.join(CACHE_DIR, "sintesis_pares_entre_datasets.csv"), index=False)
print("\nLos 10 pares mas parecidos de cada combinacion quedan en sintesis_pares_entre_datasets.csv para revisarlos a mano.")'''

T3 = r'''# ---------- 5) Sintesis por region ----------
huella_entre = {}
for reg in REGIONES:
    h = SONDAS[(SONDAS["dataset"] == "%s_conjunto" % reg) & (SONDAS["Sonda"] == "huella")] if len(SONDAS) else pd.DataFrame()
    if reg == "rodilla" and "ORIGEN_ROD" in globals():
        h = ORIGEN_ROD[ORIGEN_ROD["Sonda"] == "huella"]
    h = h[h["Armonizacion"] == "identity"] if len(h) else h
    huella_entre[reg] = float(h["Exactitud_balanceada"].max()) if len(h) else np.nan
filas = []
for reg, dss in REGIONES.items():
    t = T_AUD[T_AUD["region"] == reg]
    filas.append({"region": reg,
                  "datasets_con_etiqueta_de_osteoporosis": int(t["etiqueta"].str.contains("osteoporosis").sum()),
                  "imagenes": int(t["imagenes"].sum()),
                  "huella_de_origen_entre_datasets": round(huella_entre[reg], 3) if pd.notna(huella_entre[reg]) else "-",
                  "datasets_con_senal_sobre_azar": int(sum(
                      1 for ds in dss if len(base) and len(base[(base["dataset"] == ds) & (base["Sonda"] == "senal")
                                                              & (base["IC95_inf"] > base["Azar"])])))})
T_REG = pd.DataFrame(filas)
print(T_REG.to_string(index=False))

G = G_EXP.copy()
for reg, dss in REGIONES.items():
    for ds in dss:
        if NOMBRE_CORTO[ds] in G.index:
            G.loc[NOMBRE_CORTO[ds], "huella entre datasets"] = (huella_entre[reg] - 1 / 3) / (1 - 1 / 3) if pd.notna(huella_entre[reg]) else np.nan
plt.figure(figsize=(9, 5.5))
sns.heatmap(G, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, cbar_kws={"label": "ganancia sobre el azar"})
plt.title("Sintesis sin armonizar: ganancia sobre el azar (0 = azar, 1 = perfecto)")
plt.ylabel(""); plt.tight_layout(); plt.show()

T_AUD.to_csv(os.path.join(CACHE_DIR, "sintesis_auditoria.csv"), index=False)
T_EXP.to_csv(os.path.join(CACHE_DIR, "sintesis_exploratorio.csv"), index=False)
T_REG.to_csv(os.path.join(CACHE_DIR, "sintesis_regiones.csv"), index=False)
if len(T_DUP):
    T_DUP.to_csv(os.path.join(CACHE_DIR, "sintesis_duplicados_entre_datasets.csv"), index=False)
print("Tablas guardadas en", CACHE_DIR, ": sintesis_auditoria, sintesis_exploratorio, sintesis_regiones y sintesis_duplicados_entre_datasets")'''


def cell(kind, text):
    L = text.split("\n")
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": [l + "\n" for l in L[:-1]] + [L[-1]]}
    if kind == "code":
        c["execution_count"], c["outputs"] = None, []
    return c


nb = {"cells": [cell("markdown", MD0), cell("code", CFG), cell("code", LOAD),
                cell("markdown", "## 1. Auditoria por dataset"), cell("code", T1),
                cell("markdown", "## 2. Analisis exploratorio por dataset (sin armonizar)"), cell("code", T2),
                cell("code", FUNCS),
                cell("markdown", "## 3. Huella de origen en rodilla"), cell("code", ORIGEN),
                cell("markdown", "## 4. Duplicados entre datasets de una misma region"), cell("code", DUP),
                cell("markdown", "## 5. Sintesis por region"), cell("code", T3)],
      "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
open("sintesisComparativaDatasets.ipynb", "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print("sintesisComparativaDatasets.ipynb creado")
