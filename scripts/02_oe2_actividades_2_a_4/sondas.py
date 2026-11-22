"""Agrega la PREGUNTA C (sondas lineales) a los notebooks de analisis exploratorio de rodilla."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD_SONDAS = r'''## PREGUNTA C — Sondas lineales: senal diagnostica y huella de adquisicion

El clustering agrupa por la **mayor fuente de variacion** de los embeddings, que casi nunca es
una etiqueta sutil. Por eso un ARI bajo no prueba que la etiqueta no este en la imagen: solo
dice que no es lo que mas domina. Una **sonda lineal** (regresion logistica sobre los embeddings
congelados, sin entrenar la red) mide directamente si la informacion **esta presente**.

Se hacen tres sondas, todas con validacion cruzada de 5 folds **agrupada por hash canonico**
(dos copias de la misma radiografia nunca quedan una en entrenamiento y otra en prueba) y
**excluyendo las imagenes con etiquetas en conflicto** detectadas en la auditoria:

| Sonda | Entrada | Que predice | Que responde |
|---|---|---|---|
| **Senal** | embeddings | la etiqueta del dataset | la etiqueta se puede leer en la imagen? |
| **Atajo** | solo estadisticas de adquisicion (brillo, contraste, percentiles, tamano) | la etiqueta del dataset | la etiqueta se puede adivinar **sin mirar la anatomia**? |
| **Huella** | embeddings | particion de origen y tamano original | la imagen delata como fue adquirida o armada? |

Como leerlas:

- **Senal cerca del azar**: no hay senal lineal de la etiqueta. En el dataset de control
  positivo eso acusa al pipeline, no a los datos.
- **Atajo casi tan bueno como la senal**: la etiqueta esta mezclada con la adquisicion. Un
  modelo entrenado sobre estos datos puede aprender el equipo en vez de la enfermedad.
- **Huella alta**: la imagen trae firma de adquisicion. Es lo que la armonizacion debe reducir
  **sin bajar la senal**; ese es el criterio con el que se comparan los metodos de armonizacion
  en la Fase 2.

La linea base de esta actividad es la fila `identity` (sin armonizar). Las filas de los demas
metodos quedan guardadas para la comparacion de la Fase 2.'''

CODE_SONDAS = r'''# ============================================================
# PREGUNTA C — Sondas lineales
# ============================================================
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, cohen_kappa_score

N_FOLDS_SONDA = 5
C_SONDA = 0.1              # regularizacion L2 (C chico = mas regularizacion; hay mas dimensiones que imagenes)
MIN_POR_CLASE_SONDA = 10   # una categoria con menos ejemplos no se puede evaluar en 5 folds
N_PERM_SONDA = 10          # permutaciones de la etiqueta para el valor p (solo sonda de senal, sin armonizar)
MARGEN_ATAJO = 0.05        # si el atajo queda a menos de esto de la senal, la etiqueta esta mezclada con la adquisicion

NOMBRE_DS = globals().get("DS", {}).get("nombre", "Knee Osteoporosis (Zenodo 20053147)")
DATASET_ID = globals().get("DATASET", "zenodo_rodilla")
ES_CONTROL = globals().get("DS", {}).get("es_control", False)
ORDEN_CLASES = {str(c): i for i, c in enumerate(CLASSES)}   # las etiquetas son ordinales
SONDAS_CSV = os.path.join(CACHE_DIR, "sondas__%s.csv" % DATASET_ID)

GRUPOS = df_index["hash_canonico"].astype(str).values
SIN_CONFLICTO = ~df_index["conflicto_clase"].values
COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto"]
            if c in df_index.columns and df_index[c].nunique() > 1]


def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def evaluar_sonda(X, y, grupos, seed=SEED):
    """Regresion logistica con validacion cruzada agrupada. Metricas fuera de fold."""
    y = np.asarray(y).astype(str)
    grupos = np.asarray(grupos)
    clases, cuentas = np.unique(y, return_counts=True)
    ok = np.isin(y, clases[cuentas >= MIN_POR_CLASE_SONDA])
    X, y, grupos = X[ok], y[ok], grupos[ok]
    clases = np.unique(y)
    if len(clases) < 2:
        return None
    cv = StratifiedGroupKFold(n_splits=N_FOLDS_SONDA, shuffle=True, random_state=seed)
    proba = np.zeros((len(y), len(clases)))
    for tr, te in cv.split(X, y, grupos):
        modelo = make_pipeline(StandardScaler(),
                               LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        modelo.fit(X[tr], y[tr])
        cols = [int(np.where(clases == c)[0][0]) for c in modelo.classes_]
        proba[np.ix_(te, cols)] = modelo.predict_proba(X[te])
    pred = clases[proba.argmax(axis=1)]
    res = {"n": int(len(y)), "n_clases": int(len(clases)), "Azar": 1.0 / len(clases),
           "Exactitud_balanceada": float(balanced_accuracy_score(y, pred))}
    try:
        if len(clases) == 2:
            res["AUC_macro"] = float(roc_auc_score((y == clases[1]).astype(int), proba[:, 1]))
        else:
            res["AUC_macro"] = float(roc_auc_score(y, proba, multi_class="ovr",
                                                   average="macro", labels=clases))
    except ValueError:
        res["AUC_macro"] = np.nan
    if all(c in ORDEN_CLASES for c in clases):
        res["Kappa_cuadratico"] = float(cohen_kappa_score(
            [ORDEN_CLASES[c] for c in y], [ORDEN_CLASES[c] for c in pred], weights="quadratic"))
    return res


def valor_p_permutacion(X, y, grupos, real, n_perm=N_PERM_SONDA, seed=SEED):
    """Fraccion de permutaciones de la etiqueta que igualan o superan el resultado real."""
    rng = np.random.default_rng(seed)
    nulos = []
    for _ in range(n_perm):
        r = evaluar_sonda(X, rng.permutation(np.asarray(y)), grupos)
        if r is not None:
            nulos.append(r["Exactitud_balanceada"])
    if not nulos:
        return np.nan, np.nan
    return (1 + sum(v >= real for v in nulos)) / (1 + len(nulos)), float(np.mean(nulos))


filas_sonda = []

# --- 1) Sonda de ATAJO: la etiqueta desde las estadisticas de adquisicion, sin la imagen ---
if COLS_ADQ:
    r = evaluar_sonda(df_index.loc[SIN_CONFLICTO, COLS_ADQ].values.astype(float),
                      Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        filas_sonda.append({"Sonda": "atajo", "Objetivo": "clase", "Modelo": "estadisticas de adquisicion",
                            "Armonizacion": "-", **r})
print("Variables de adquisicion usadas en la sonda de atajo:", COLS_ADQ or "ninguna")

# --- Objetivos de la sonda de HUELLA ---
HUELLAS = {}
if "split" in df_index.columns:
    HUELLAS["particion"] = df_index["split"].astype(str).values
if "alto" in df_index.columns and "ancho" in df_index.columns:
    HUELLAS["tamano_original"] = (df_index["alto"].astype(int).astype(str) + "x"
                                  + df_index["ancho"].astype(int).astype(str)).values

for (model_name, method), X in tqdm(sorted(EMBEDDINGS.items()), desc="Sondas"):
    Xl = l2(X)
    # --- 2) Sonda de SENAL ---
    r = evaluar_sonda(Xl[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        if method == "identity" and N_PERM_SONDA > 0:
            r["p_permutacion"], r["Nulo_media"] = valor_p_permutacion(
                Xl[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO], r["Exactitud_balanceada"])
        filas_sonda.append({"Sonda": "senal", "Objetivo": "clase", "Modelo": model_name,
                            "Armonizacion": method, **r})
    # --- 3) Sonda de HUELLA ---
    for objetivo, yh in HUELLAS.items():
        r = evaluar_sonda(Xl, yh, GRUPOS)
        if r:
            filas_sonda.append({"Sonda": "huella", "Objetivo": objetivo, "Modelo": model_name,
                                "Armonizacion": method, **r})

df_sondas = pd.DataFrame(filas_sonda)
df_sondas.insert(0, "dataset", DATASET_ID)
df_sondas.to_csv(SONDAS_CSV, index=False)

cols_s = [c for c in ["Sonda", "Objetivo", "Modelo", "Armonizacion", "n", "Azar",
                      "Exactitud_balanceada", "AUC_macro", "Kappa_cuadratico", "p_permutacion"]
          if c in df_sondas.columns]
print("\nResultados de las sondas (exactitud balanceada: Azar = 1 / numero de clases):\n")
print(df_sondas[cols_s].round(3).to_string(index=False))
print("\nGuardado en:", SONDAS_CSV)'''

CODE_VEREDICTO = r'''# ---------- Lectura de las sondas sobre la linea base (sin armonizar) ----------
if len(df_sondas):
    base = df_sondas[df_sondas["Armonizacion"].isin(["identity", "-"])]
    senal = base[base["Sonda"] == "senal"].sort_values("Exactitud_balanceada", ascending=False)
    atajo = base[base["Sonda"] == "atajo"]

    print("=" * 64)
    print("LECTURA DE LAS SONDAS — linea base sin armonizar")
    print("=" * 64)
    if len(senal):
        s = senal.iloc[0]
        print("Senal  (%s): exactitud balanceada %.3f | azar %.3f | AUC %.3f"
              % (s["Modelo"], s["Exactitud_balanceada"], s["Azar"], s["AUC_macro"]))
        if "p_permutacion" in s and pd.notna(s.get("p_permutacion")):
            print("        valor p por permutacion = %.3f" % s["p_permutacion"])
        hay_senal = (s["Exactitud_balanceada"] > s["Azar"] + 0.05
                     and (pd.isna(s.get("p_permutacion")) or s["p_permutacion"] <= 0.1))
        if hay_senal:
            print("  -> La etiqueta SI se puede leer linealmente en los embeddings.")
        else:
            print("  -> No hay senal lineal clara de la etiqueta.")
            if ES_CONTROL:
                print("     Este es el CONTROL POSITIVO: si aca no aparece, el problema es del pipeline.")
    if len(atajo) and len(senal):
        a = atajo.iloc[0]
        print("Atajo  (solo adquisicion): exactitud balanceada %.3f" % a["Exactitud_balanceada"])
        if a["Exactitud_balanceada"] > a["Azar"] + 0.05 and \
                a["Exactitud_balanceada"] >= senal.iloc[0]["Exactitud_balanceada"] - MARGEN_ATAJO:
            print("  -> ALERTA: la etiqueta se adivina casi igual SIN mirar la anatomia.")
            print("     La etiqueta esta mezclada con la adquisicion: riesgo de aprender el equipo.")
        elif a["Exactitud_balanceada"] > a["Azar"] + 0.05:
            print("  -> La adquisicion predice algo de la etiqueta, pero menos que la imagen.")
        else:
            print("  -> La adquisicion no predice la etiqueta.")
    for _, h in base[base["Sonda"] == "huella"].iterrows():
        print("Huella (%s, %s): exactitud balanceada %.3f | azar %.3f"
              % (h["Objetivo"], h["Modelo"], h["Exactitud_balanceada"], h["Azar"]))
    print("=" * 64)

    plot = df_sondas[df_sondas["Sonda"] != "atajo"].copy()
    plot["Sonda_objetivo"] = plot["Sonda"] + ": " + plot["Objetivo"]
    g = sns.catplot(data=plot, x="Armonizacion", y="Exactitud_balanceada", hue="Modelo",
                    col="Sonda_objetivo", kind="bar", height=3.6, aspect=1.2, sharey=True)
    for ax, (_, sub) in zip(g.axes.flat, plot.groupby("Sonda_objetivo", sort=False)):
        ax.axhline(sub["Azar"].iloc[0], color="gray", ls=":", label="azar")
    if len(atajo):
        g.axes.flat[0].axhline(atajo.iloc[0]["Exactitud_balanceada"], color="red", ls="--",
                               label="atajo (solo adquisicion)")
        g.axes.flat[0].legend(fontsize=8)
    g.set(ylim=(0, 1))
    g.figure.suptitle("Sondas lineales: exactitud balanceada por modelo y armonizacion", y=1.03)
    plt.show()'''

DEDUP_OLD = "# ---------- Deduplicacion ----------\nn_antes = len(df_index)\n"
DEDUP_NEW = ('''# ---------- Conflictos de etiqueta (Actividad 2) ----------
# Grupos de copias con etiquetas DISTINTAS. La deduplicacion conserva una sola copia con
# una de sus etiquetas (la primera del archivo); esas imagenes se marcan para excluirlas
# de las sondas lineales, porque su etiqueta no es confiable.
_clases_por_hash = df_index.groupby("hash_canonico")["clase"].nunique()
HASH_CONFLICTO = set(_clases_por_hash[_clases_por_hash > 1].index)
df_index["conflicto_clase"] = df_index["hash_canonico"].isin(HASH_CONFLICTO)
print("Imagenes en grupos con etiquetas en conflicto: %d (%d grupos)"
      % (int(df_index["conflicto_clase"].sum()), len(HASH_CONFLICTO)))

''' + DEDUP_OLD)

VEREDICTO_OLD = '    if peor["NMI"] > nmi_clase:\n'
VEREDICTO_NEW = ('''    NMI_MINIMO_CONFUSOR = 0.02   # por debajo, la relacion es despreciable
    if max(peor["NMI"], nmi_clase) < NMI_MINIMO_CONFUSOR:
        print("\\nVEREDICTO: ninguna variable explica los clusters (todas con NMI < %.2f)."
              % NMI_MINIMO_CONFUSOR)
        print("  Los clusters no reflejan ni el diagnostico ni la adquisicion medida.")
    elif peor["NMI"] > nmi_clase:
''')

CONCL_OLD = 'print("\\n" + "=" * 70)\nprint("Tabla completa guardada en resultados_clustering.csv")'
CONCL_NEW = ('''print("\\n6) SONDAS LINEALES (linea base sin armonizar)")
if "df_sondas" in globals() and len(df_sondas):
    _b = df_sondas[df_sondas["Armonizacion"].isin(["identity", "-"])]
    for _, _r in _b.iterrows():
        print("   %-6s %-16s %-28s exactitud bal. %.3f (azar %.3f)"
              % (_r["Sonda"], _r["Objetivo"], _r["Modelo"], _r["Exactitud_balanceada"], _r["Azar"]))
    print("   Tabla completa (todas las armonizaciones) en", SONDAS_CSV)

''' + CONCL_OLD)

TITLE_OLD = " — clustering\n"
TITLE_NEW = " — senal diagnostica y confusores\n"
OBJ_OLD = "esa subestructura es real o un artefacto de adquisicion.\n"
OBJ_NEW = ("esa subestructura es real o un artefacto de adquisicion. Ademas, con **sondas lineales**\n"
           "(Pregunta C) se mide directamente si la etiqueta y la adquisicion se pueden leer en los\n"
           "embeddings.\n")


def to_lines(text):
    lines = text.split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


def new_cell(kind, text):
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(text)}
    if kind == "code":
        c["execution_count"] = None
        c["outputs"] = []
    return c


def replace_once(cells, old, new, label):
    hits = [c for c in cells if old in "".join(c["source"])]
    if len(hits) != 1:
        raise RuntimeError("%s: se esperaba 1 celda con el ancla, hay %d" % (label, len(hits)))
    c = hits[0]
    c["source"] = to_lines("".join(c["source"]).replace(old, new, 1))


for i in (1, 2, 3):
    f = "analisisExploratorioDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "PREGUNTA C" in raw:
        print(f, "ya tiene las sondas; se omite")
        continue
    nb = json.loads(raw)
    cells = nb["cells"]
    replace_once(cells, TITLE_OLD, TITLE_NEW, "titulo")
    replace_once(cells, OBJ_OLD, OBJ_NEW, "objetivo")
    replace_once(cells, DEDUP_OLD, DEDUP_NEW, "dedup")
    replace_once(cells, VEREDICTO_OLD, VEREDICTO_NEW, "veredicto")
    replace_once(cells, CONCL_OLD, CONCL_NEW, "conclusiones")
    pos = [k for k, c in enumerate(cells)
           if "".join(c["source"]).startswith("## Visualizacion del espacio de embeddings")]
    if len(pos) != 1:
        raise RuntimeError("ancla de visualizacion no encontrada en " + f)
    cells[pos[0]:pos[0]] = [new_cell("markdown", MD_SONDAS), new_cell("code", CODE_SONDAS),
                            new_cell("code", CODE_VEREDICTO)]
    out = json.dumps(nb, indent=1, ensure_ascii=False)
    if raw.endswith("\n"):
        out += "\n"
    open(f, "w", encoding="utf-8", newline="\n").write(out)
    print(f, "actualizado:", len(cells), "celdas")
