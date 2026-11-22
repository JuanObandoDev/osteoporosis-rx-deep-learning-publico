"""Segunda ronda sobre los notebooks de analisis exploratorio de rodilla:
grupos confirmados por correlacion, sonda de procedencia, IC95 y z, variantes de entrada OAI
y muestra de imagenes por cluster."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD_SONDAS = r'''## PREGUNTA C — Sondas lineales: senal diagnostica y huella de adquisicion

El clustering agrupa por la **mayor fuente de variacion** de los embeddings, que casi nunca es
una etiqueta sutil. Por eso un ARI bajo no prueba que la etiqueta no este en la imagen: solo
dice que no es lo que mas domina. Una **sonda lineal** (regresion logistica sobre los embeddings
congelados, sin entrenar la red) mide directamente si la informacion **esta presente**.

Todas las sondas usan validacion cruzada de 5 folds **agrupada por duplicados**: los grupos
confirmados por correlacion de pixeles en la auditoria (o el hash, si la auditoria no los trae),
de modo que dos copias de la misma radiografia nunca quedan una en entrenamiento y otra en
prueba. Se **excluyen las imagenes con etiquetas en conflicto** (la misma radiografia con dos
clases).

| Sonda | Entrada | Que predice | Que responde |
|---|---|---|---|
| **Senal** | embeddings | la etiqueta del dataset | la etiqueta se puede leer en la imagen? |
| **Atajo** | estadisticas de adquisicion (brillo, contraste, percentiles, tamano) | la etiqueta | la etiqueta se puede adivinar **sin mirar la anatomia**? |
| **Procedencia** | formato y convencion de nombre del archivo | la etiqueta | las clases vienen de fuentes o procesos distintos? |
| **Huella** | embeddings | particion de origen y tamano original | la imagen delata como fue adquirida o armada? |

Cada resultado trae su **intervalo de confianza del 95 %** (remuestreo por grupos) y, en la
sonda de senal sin armonizar, la comparacion con un **modelo nulo** (etiquetas permutadas):
`z_nulo` dice a cuantos desvios del nulo queda el resultado real.

Como leerlas:

- **Senal cerca del azar**: no hay senal lineal de la etiqueta. En el dataset de control
  positivo eso acusa al pipeline, no a los datos.
- **Atajo o procedencia casi tan buenos como la senal**: la etiqueta esta mezclada con la
  adquisicion o con el origen de los archivos. Un modelo entrenado sobre estos datos puede
  aprender eso en vez de la enfermedad.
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
N_PERM_SONDA = 10          # permutaciones para el modelo nulo (sonda de senal sin armonizar); con 10, el p minimo es 1/11 = 0.09
N_BOOT_IC = 200            # remuestreos por grupos para el intervalo de confianza del 95 %
MARGEN_ATAJO = 0.05        # si el atajo queda a menos de esto de la senal, la etiqueta esta mezclada con la adquisicion

NOMBRE_DS = globals().get("DS", {}).get("nombre", "Knee Osteoporosis (Zenodo 20053147)")
DATASET_ID = globals().get("DATASET", "zenodo_rodilla")
ES_CONTROL = globals().get("DS", {}).get("es_control", False)
ORDEN_CLASES = {str(c): i for i, c in enumerate(CLASSES)}   # las etiquetas son ordinales
SONDAS_CSV = os.path.join(CACHE_DIR, "sondas__%s.csv" % DATASET_ID)

GRUPOS = df_index[COL_GRUPO].astype(str).values
SIN_CONFLICTO = ~df_index["conflicto_clase"].values
COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto"]
            if c in df_index.columns and df_index[c].nunique() > 1]
print("Grupos para la validacion cruzada: %s (%d grupos en %d imagenes)"
      % (COL_GRUPO, len(set(GRUPOS)), len(GRUPOS)))


def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    """IC95 de la exactitud balanceada remuestreando GRUPOS (no imagenes sueltas)."""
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


def evaluar_sonda(X, y, grupos, seed=SEED, con_ic=True):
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
    if con_ic:
        res["IC95_inf"], res["IC95_sup"] = ic_por_grupos(y, pred, grupos)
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


def modelo_nulo(X, y, grupos, real, n_perm=N_PERM_SONDA, seed=SEED):
    """Resultado con etiquetas permutadas: valor p, media, desvio y z del resultado real."""
    rng = np.random.default_rng(seed)
    nulos = []
    for _ in range(n_perm):
        r = evaluar_sonda(X, rng.permutation(np.asarray(y)), grupos, con_ic=False)
        if r is not None:
            nulos.append(r["Exactitud_balanceada"])
    if not nulos:
        return {}
    mu, sd = float(np.mean(nulos)), float(np.std(nulos))
    return {"p_permutacion": (1 + sum(v >= real for v in nulos)) / (1 + len(nulos)),
            "Nulo_media": mu, "Nulo_std": sd, "z_nulo": (real - mu) / sd if sd > 0 else np.nan}


filas_sonda = []

# --- 1) Sonda de ATAJO: la etiqueta desde las estadisticas de adquisicion, sin la imagen ---
if COLS_ADQ:
    r = evaluar_sonda(df_index.loc[SIN_CONFLICTO, COLS_ADQ].values.astype(float),
                      Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        filas_sonda.append({"Sonda": "atajo", "Objetivo": "clase", "Modelo": "estadisticas de adquisicion",
                            "Armonizacion": "-", **r})
print("Variables de adquisicion usadas en la sonda de atajo:", COLS_ADQ or "ninguna")

# --- 2) Sonda de PROCEDENCIA: la etiqueta desde el formato y la convencion de nombre del archivo ---
PROC = pd.DataFrame(index=df_index.index)
PROC["formato"] = df_index["archivo"].astype(str).str.rsplit(".", n=1).str[-1]
if "familia_nombre" in df_index.columns:
    PROC["familia_nombre"] = df_index["familia_nombre"].astype(str)
PROC = PROC.loc[:, PROC.nunique() > 1]
if PROC.shape[1]:
    Xproc = pd.get_dummies(PROC.astype(str)).values.astype(float)
    r = evaluar_sonda(Xproc[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        filas_sonda.append({"Sonda": "procedencia", "Objetivo": "clase",
                            "Modelo": "formato y nombre de archivo", "Armonizacion": "-", **r})
print("Variables de procedencia usadas:", list(PROC.columns) or "ninguna (todos los archivos iguales)")

# --- Objetivos de la sonda de HUELLA ---
HUELLAS = {}
if "split" in df_index.columns:
    HUELLAS["particion"] = df_index["split"].astype(str).values
if "alto" in df_index.columns and "ancho" in df_index.columns:
    HUELLAS["tamano_original"] = (df_index["alto"].astype(int).astype(str) + "x"
                                  + df_index["ancho"].astype(int).astype(str)).values

for (model_name, method), X in tqdm(sorted(EMBEDDINGS.items()), desc="Sondas"):
    Xl = l2(X)
    # --- 3) Sonda de SENAL ---
    r = evaluar_sonda(Xl[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO])
    if r:
        if method == "identity" and N_PERM_SONDA > 0:
            r.update(modelo_nulo(Xl[SIN_CONFLICTO], Y_TRUE[SIN_CONFLICTO], GRUPOS[SIN_CONFLICTO],
                                 r["Exactitud_balanceada"]))
        filas_sonda.append({"Sonda": "senal", "Objetivo": "clase", "Modelo": model_name,
                            "Armonizacion": method, **r})
    # --- 4) Sonda de HUELLA ---
    for objetivo, yh in HUELLAS.items():
        r = evaluar_sonda(Xl, yh, GRUPOS)
        if r:
            filas_sonda.append({"Sonda": "huella", "Objetivo": objetivo, "Modelo": model_name,
                                "Armonizacion": method, **r})

df_sondas = pd.DataFrame(filas_sonda)
df_sondas.insert(0, "dataset", DATASET_ID)
df_sondas.insert(1, "grupos_cv", COL_GRUPO)
df_sondas.to_csv(SONDAS_CSV, index=False)

cols_s = [c for c in ["Sonda", "Objetivo", "Modelo", "Armonizacion", "n", "Azar",
                      "Exactitud_balanceada", "IC95_inf", "IC95_sup", "AUC_macro",
                      "Kappa_cuadratico", "z_nulo"]
          if c in df_sondas.columns]
print("\nResultados de las sondas (exactitud balanceada: Azar = 1 / numero de clases):\n")
with pd.option_context("display.width", 250, "display.max_columns", 30):
    print(df_sondas[cols_s].round(3).to_string(index=False))
print("\nGuardado en:", SONDAS_CSV)'''

CODE_VEREDICTO = r'''# ---------- Lectura de las sondas sobre la linea base (sin armonizar) ----------
def _ic(r):
    return "[%.3f, %.3f]" % (r["IC95_inf"], r["IC95_sup"]) if pd.notna(r.get("IC95_inf")) else ""


def _supera_azar(r):
    """El IC95 entero queda por encima del azar (o, sin IC, al menos 0.05 por encima)."""
    if pd.notna(r.get("IC95_inf")):
        return r["IC95_inf"] > r["Azar"]
    return r["Exactitud_balanceada"] > r["Azar"] + 0.05


if len(df_sondas):
    base = df_sondas[df_sondas["Armonizacion"].isin(["identity", "-"])]
    senal = base[base["Sonda"] == "senal"].sort_values("Exactitud_balanceada", ascending=False)

    print("=" * 72)
    print("LECTURA DE LAS SONDAS — linea base sin armonizar")
    print("=" * 72)
    if len(senal):
        s = senal.iloc[0]
        print("Senal  (%s): exactitud balanceada %.3f %s | azar %.3f | AUC %.3f"
              % (s["Modelo"], s["Exactitud_balanceada"], _ic(s), s["Azar"], s["AUC_macro"]))
        if pd.notna(s.get("z_nulo")):
            print("        modelo nulo: media %.3f, desvio %.3f -> el real queda a %.1f desvios"
                  % (s["Nulo_media"], s["Nulo_std"], s["z_nulo"]))
        if _supera_azar(s):
            print("  -> La etiqueta SI se puede leer linealmente en los embeddings.")
        else:
            print("  -> No hay senal lineal clara de la etiqueta.")
            if ES_CONTROL:
                print("     Este es el CONTROL POSITIVO: si aca no aparece, el problema es del pipeline.")
    for tipo, texto in [("atajo", "solo adquisicion"), ("procedencia", "solo formato y nombre de archivo")]:
        a = base[base["Sonda"] == tipo]
        if not len(a) or not len(senal):
            continue
        a = a.iloc[0]
        print("%-11s (%s): exactitud balanceada %.3f %s"
              % (tipo.capitalize(), texto, a["Exactitud_balanceada"], _ic(a)))
        if _supera_azar(a) and a["Exactitud_balanceada"] >= senal.iloc[0]["Exactitud_balanceada"] - MARGEN_ATAJO:
            print("  -> ALERTA: la etiqueta se adivina casi igual SIN mirar la anatomia.")
        elif _supera_azar(a):
            print("  -> Predice algo de la etiqueta, pero menos que la imagen: hay mezcla parcial.")
        else:
            print("  -> No predice la etiqueta.")
    for _, h in base[base["Sonda"] == "huella"].iterrows():
        print("Huella (%s, %s): exactitud balanceada %.3f %s | azar %.3f%s"
              % (h["Objetivo"], h["Modelo"], h["Exactitud_balanceada"], _ic(h), h["Azar"],
                 "  <- la imagen lo delata" if _supera_azar(h) else ""))
    print("=" * 72)

    plot = df_sondas[df_sondas["Sonda"].isin(["senal", "huella"])].copy()
    plot["Sonda_objetivo"] = plot["Sonda"] + ": " + plot["Objetivo"]
    g = sns.catplot(data=plot, x="Armonizacion", y="Exactitud_balanceada", hue="Modelo",
                    col="Sonda_objetivo", kind="bar", height=3.6, aspect=1.3, sharey=True)
    for ax, (_, sub) in zip(g.axes.flat, plot.groupby("Sonda_objetivo", sort=False)):
        ax.axhline(sub["Azar"].iloc[0], color="gray", ls=":", label="azar")
    for tipo, color in [("atajo", "red"), ("procedencia", "purple")]:
        a = base[base["Sonda"] == tipo]
        if len(a):
            g.axes.flat[0].axhline(a.iloc[0]["Exactitud_balanceada"], color=color, ls="--", label=tipo)
    g.axes.flat[0].legend(fontsize=8)
    g.set(ylim=(0, 1))
    g.figure.suptitle("Sondas lineales: exactitud balanceada por modelo y armonizacion", y=1.03)
    plt.show()'''

CODE_MUESTRA = r'''# ---------- Como se ven los clusters: ejemplos de cada uno ----------
# Si un cluster no se explica por ninguna variable medida, mirar las imagenes es la forma
# directa de saber que lo separa (lateralidad, encuadre, marcas, placas de otro tipo...).
N_EJEMPLOS_CLUSTER = 8
if labels_best is None:
    print("No hay particion para mostrar.")
elif CACHE_ONLY:
    print("[CACHE_ONLY] Sin imagenes: la muestra por cluster se ve en la corrida completa.")
else:
    rng_c = np.random.default_rng(SEED)
    clus = sorted(set(labels_best) - {-1})
    fig, axes = plt.subplots(len(clus), N_EJEMPLOS_CLUSTER,
                             figsize=(1.8 * N_EJEMPLOS_CLUSTER, 2.1 * len(clus)), squeeze=False)
    for fi, c in enumerate(clus):
        idx = np.where(labels_best == c)[0]
        sel = rng_c.choice(idx, min(N_EJEMPLOS_CLUSTER, len(idx)), replace=False)
        for co in range(N_EJEMPLOS_CLUSTER):
            ax = axes[fi][co]
            ax.axis("off")
            if co < len(sel):
                ax.imshow(load_gray(PATHS[sel[co]]), cmap="gray")
                ax.set_title("cluster %d | %s" % (c, Y_TRUE[sel[co]]), fontsize=7)
    plt.suptitle("Ejemplos al azar de cada cluster (%s / %s, k=%d)" % (key[0], key[1], kb), fontsize=11)
    plt.tight_layout(); plt.show()'''

DEDUP_OLD = '''_clases_por_hash = df_index.groupby("hash_canonico")["clase"].nunique()
HASH_CONFLICTO = set(_clases_por_hash[_clases_por_hash > 1].index)
df_index["conflicto_clase"] = df_index["hash_canonico"].isin(HASH_CONFLICTO)
print("Imagenes en grupos con etiquetas en conflicto: %d (%d grupos)"
      % (int(df_index["conflicto_clase"].sum()), len(HASH_CONFLICTO)))'''
DEDUP_NEW = '''# Si la auditoria trae grupos confirmados por correlacion de pixeles, se usan esos: son mas
# precisos que el hash, que en recortes muy parecidos junta radiografias distintas y deja pasar
# copias con un recorte o un brillo levemente distinto.
COL_GRUPO = "grupo_dup_confirmado" if "grupo_dup_confirmado" in df_index.columns else "hash_canonico"
_clases_por_grupo = df_index.groupby(COL_GRUPO)["clase"].nunique()
GRUPOS_CONFLICTO = set(_clases_por_grupo[_clases_por_grupo > 1].index)
df_index["conflicto_clase"] = df_index[COL_GRUPO].isin(GRUPOS_CONFLICTO)
print("Grupos de duplicados usados: %s" % COL_GRUPO)
print("Imagenes en grupos con etiquetas en conflicto: %d (%d grupos)"
      % (int(df_index["conflicto_clase"].sum()), len(GRUPOS_CONFLICTO)))'''

CFG_OLD = "OAI_INPUT_SIZE = 1024    # bajarlo a 512 acelera unas 4x, pero aleja la entrada de lo que el modelo vio\n"
CFG_NEW = CFG_OLD + '''
# Variantes EXTRA de entrada del ResNet34-OAI (diagnostico del control positivo). Cada una se
# extrae solo sin armonizar y se guarda en su propio archivo de cache.
#   ("nativo", lado): el preprocesado del repositorio original (denizlab/oai-xray-tkr-klg):
#       recorte de intensidad a los percentiles 5-99, normalizacion de contraste global por
#       imagen, redimensionar a `lado`, recorte central de 896/1024 del lado y 3 canales,
#       SIN normalizacion ImageNet. La variante base de arriba usa ImageNet a OAI_INPUT_SIZE.
OAI_VARIANTES_EXTRA = %s
'''

MODELS_OLD = '''            MODELS["ResNet34-OAI-Knee"] = {"model": m, "kind": "oai", "size": OAI_INPUT_SIZE}
'''
MODELS_NEW = MODELS_OLD + '''            for _prep, _lado in OAI_VARIANTES_EXTRA:
                MODELS["ResNet34-OAI-Knee-%s%d" % (_prep, _lado)] = {
                    "model": m, "kind": "oai_" + _prep, "size": _lado, "solo_identity": True}
'''

LOOP_OLD = '        methods = HARMONIZATIONS_OAI if info["kind"] == "oai" else HARMONIZATIONS\n'
LOOP_NEW = ('        methods = (["identity"] if info.get("solo_identity") else\n'
            '                   HARMONIZATIONS_OAI if info["kind"] == "oai" else HARMONIZATIONS)\n')

DSET_OLD = '''        arr8 = harmonize(arr, self.method, GLOBAL_STATS, NYUL_REF)
        img = Image.fromarray(arr8, mode="L").resize((self.size, self.size), Image.BILINEAR)
'''
DSET_NEW = '''        arr8 = harmonize(arr, self.method, GLOBAL_STATS, NYUL_REF)
        if self.kind == "oai_nativo":
            return preprocesado_oai_nativo(arr8, self.size), i
        img = Image.fromarray(arr8, mode="L").resize((self.size, self.size), Image.BILINEAR)
'''
CLASS_OLD = "class XRayDataset(Dataset):\n"
CLASS_NEW = '''def preprocesado_oai_nativo(arr8, lado):
    """Entrada como la del repositorio original del ResNet34-OAI (denizlab/oai-xray-tkr-klg):
    percentiles 5-99, normalizacion de contraste global, recorte central 896/1024, 3 canales."""
    a = arr8.astype(np.float64)
    lo, hi = np.percentile(a, [5, 99])
    a = np.clip(a, lo, hi)
    a = a - a.mean()
    a = a / max(np.sqrt(10.0 + (a ** 2).mean()), 1e-8)
    a = np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((lado, lado), Image.BILINEAR),
                   dtype=np.float32)
    c = int(round(lado * 896 / 1024))
    o = (lado - c) // 2
    a = a[o:o + c, o:o + c]
    return torch.from_numpy(np.repeat(a[None], 3, axis=0).copy())

class XRayDataset(Dataset):
'''
EXTR_OLD = '        if kind == "oai":\n            f = model(xb)'
EXTR_NEW = '        if kind.startswith("oai"):\n            f = model(xb)'


def to_lines(text):
    lines = text.split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


def new_cell(kind, text):
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(text)}
    if kind == "code":
        c["execution_count"] = None
        c["outputs"] = []
    return c


def one(cells, pred, label):
    hits = [k for k, c in enumerate(cells) if pred("".join(c["source"]))]
    if len(hits) != 1:
        raise RuntimeError("%s: %d coincidencias" % (label, len(hits)))
    return hits[0]


def replace_in(cells, old, new, label):
    k = one(cells, lambda s: old in s, label)
    cells[k]["source"] = to_lines("".join(cells[k]["source"]).replace(old, new, 1))


def set_cell(cells, k, text, kind):
    cells[k]["source"] = to_lines(text)
    if kind == "code":
        cells[k]["outputs"] = []
        cells[k]["execution_count"] = None


EXTRAS = {1: "[]   # ej. [(\"nativo\", 1024)]; en Kaggle (notebook 3) se prueban", 2: "[]   # ej. [(\"nativo\", 1024)]; en Kaggle (notebook 3) se prueban",
          3: '[("nativo", 1024), ("nativo", 512)]'}

for i in (1, 2, 3):
    f = "analisisExploratorioDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "OAI_VARIANTES_EXTRA" in raw:
        print(f, "ya actualizado; se omite")
        continue
    nb = json.loads(raw)
    cells = nb["cells"]
    if i == 1:
        replace_in(cells, 'INDEX_CSV_NAME = "indice_auditado.csv"',
                   'INDEX_CSV_NAME = "indice_auditado__zenodo_rodilla.csv"', "indice")
    replace_in(cells, CFG_OLD, CFG_NEW % EXTRAS[i], "config OAI")
    replace_in(cells, DEDUP_OLD, DEDUP_NEW, "conflictos")
    replace_in(cells, MODELS_OLD, MODELS_NEW, "modelos")
    replace_in(cells, LOOP_OLD, LOOP_NEW, "loop embeddings")
    replace_in(cells, CLASS_OLD, CLASS_NEW, "clase dataset")
    replace_in(cells, DSET_OLD, DSET_NEW, "getitem")
    replace_in(cells, EXTR_OLD, EXTR_NEW, "extract")
    k = one(cells, lambda s: s.startswith("## PREGUNTA C"), "md sondas")
    set_cell(cells, k, MD_SONDAS, "markdown")
    set_cell(cells, k + 1, CODE_SONDAS, "code")
    set_cell(cells, k + 2, CODE_VEREDICTO, "code")
    k = one(cells, lambda s: "labels_best = fn(Xb)" in s, "crosstab")
    cells[k + 1:k + 1] = [new_cell("code", CODE_MUESTRA)]
    sangria = 2 if raw.startswith('{\n  "') else 1
    out = json.dumps(nb, indent=sangria, ensure_ascii=False)
    if raw.endswith("\n"):
        out += "\n"
    open(f, "w", encoding="utf-8", newline="\n").write(out)
    print(f, "actualizado:", len(cells), "celdas")
