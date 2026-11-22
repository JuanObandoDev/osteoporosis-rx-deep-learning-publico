"""Genera analisisExploratorioDatasetMandibula1-3.ipynb a partir del notebook de cadera 2 (plantilla
generica sin etiqueta, ya validada), con la descarga de cada auditoria de mandibula y las sondas por
diagnostico de DENTEX."""
import json, sys, copy, uuid, re
sys.stdout.reconfigure(encoding="utf-8")

T = json.load(open("analisisExploratorioDatasetCadera2.ipynb", encoding="utf-8"))


def src(c):
    return "".join(c["source"])


def to_lines(text):
    L = text.split("\n")
    return [l + "\n" for l in L[:-1]] + [L[-1]]


def find(cells, pred, label):
    k = [n for n, c in enumerate(cells) if pred(src(c))]
    assert len(k) == 1, (label, len(k))
    return k[0]


def rep(cells, old, new, label):
    k = find(cells, lambda s: old in s, label)
    cells[k]["source"] = to_lines(src(cells[k]).replace(old, new, 1))


def descarga_de_auditoria(i):
    """Codigo de descarga y extraccion de la auditoria i, hasta antes de indexar."""
    nb = json.load(open("auditoriaDatasetMandibula%d.ipynb" % i, encoding="utf-8"))
    s = [src(c) for c in nb["cells"] if src(c).startswith("IMG_EXT = (")][0]
    return s[:s.index("mostrar_arbol(DATA_DIR")].rstrip()


INFO = {
    1: dict(dataset="mendeley_mandibula_seg",
            fuente="**Panoramic Dental X-rays With Segmented Mandibles, Mendeley Data hxt48yk462 (CC BY-NC 3.0)**",
            etiqueta="ninguna (`sin_etiqueta`): segmentacion de la mandibula por dos odontologos.",
            mide="""- Sin etiqueta no hay sonda de senal. Se mide la **huella de adquisicion**: si la imagen delata
  su tamano original (96 tamanos distintos) y si los clusters siguen al brillo, al tamano o al formato."""),
    2: dict(dataset="mendeley_panoramica",
            fuente="**Panoramic Dental Xray Dataset, Mendeley Data 73n3kz2k4k (CC BY 4.0)**",
            etiqueta="ninguna (`sin_etiqueta`): anotacion de dientes.",
            mide="""- La ficha declara **dos equipos** (Orthoralix 9200 y Dentio III) y el dataset viene en **partes**
  con tamanos distintos (1309x2888, 1464x2964 y copias reescaladas a 512x1024). La sonda de
  **huella** predice la parte y el tamano original: es lo mas cercano a una variable de equipo que
  hay en los datasets del proyecto. Que cada tamano corresponda a un equipo esta **por verificar**."""),
    3: dict(dataset="dentex_mandibula",
            fuente="**DENTEX, Zenodo 7812323 (CC BY 4.0)**",
            etiqueta="diagnosticos dentales por panoramica (caries, caries profunda, diente impactado, lesion periapical); no hay etiqueta de osteoporosis.",
            mide="""- **Senal**: una sonda binaria por diagnostico (lo tiene / no lo tiene), solo en las panoramicas
  anotadas del subconjunto `quadrant-enumeration-disease`. En las demas, que falte un
  diagnostico no significa que no lo tengan, asi que no entran.
- **Control positivo**: el **diente impactado**, el hallazgo mas visible de los cuatro.
- **Atajo**: si cada diagnostico se adivina solo con tamano, brillo y contraste.
- **Huella**: si la imagen delata su tamano original (las tres instituciones usan equipos distintos)."""),
}

DATASETS_CFG = r'''DATASETS = {
    "mendeley_mandibula_seg": {
        "nombre": "Panoramic Dental X-rays With Segmented Mandibles (Mendeley hxt48yk462)",
        "region": "mandibula",
        "url": "https://data.mendeley.com/public-api/zip/hxt48yk462/download/2",
        "zip": "ds_mendeley_mandibula_seg.zip",
        "dir": "ds_mendeley_mandibula_seg",
        "clases": ["sin_etiqueta"],
        "ordinal": False,
        "panoramica": True,
    },
    "mendeley_panoramica": {
        "nombre": "Panoramic Dental Xray Dataset (Mendeley 73n3kz2k4k)",
        "region": "mandibula",
        "url": "https://data.mendeley.com/public-api/zip/73n3kz2k4k/download/3",
        "zip": "ds_mendeley_panoramica.zip",
        "dir": "ds_mendeley_panoramica",
        "clases": ["sin_etiqueta"],
        "ordinal": False,
        "panoramica": True,
        "huellas_extra": ["parte"],          # parte del dataset (posible proxy del equipo)
    },
    "dentex_mandibula": {
        "nombre": "DENTEX - Dental Enumeration and Diagnosis on Panoramic X-rays (Zenodo 7812323)",
        "region": "mandibula",
        "url_train": "https://zenodo.org/api/records/7812323/files/training_data.zip/content",
        "url_val": "https://zenodo.org/api/records/7812323/files/validation_data.zip/content",
        "dir": "ds_dentex",
        "clases": ["sin_etiqueta"],
        "ordinal": False,
        "panoramica": True,
        "diagnosticos": ["Caries", "Deep Caries", "Impacted", "Periapical Lesion"],
        "subconjunto_diagnostico": "quadrant-enumeration-disease",
        "control_diagnostico": "Impacted",   # el hallazgo mas visible: control positivo
    },
}'''

HEADER = r'''# Analisis exploratorio del dataset de mandibula %(i)d de 3 — senal diagnostica y confusores

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 3 — Analisis
exploratorio de la senal diagnostica y de los factores de confusion.**

Fuente: %(fuente)s

**Etiquetas:** %(etiqueta)s

**Requisito:** correr antes `auditoriaDatasetMandibula%(i)d.ipynb` (Actividad 2). Ese notebook genera
el **indice auditado** que este lee desde Drive (con los grupos de duplicados confirmados).

Es el mismo analisis que el de rodilla y cadera, con los mismos dos modelos:

- **Preguntas A y B**: si hay grupos estables en los embeddings y si coinciden con la etiqueta.
- **Fase 3**: si esos grupos se explican por variables de adquisicion (brillo, tamano, particion).
- **Pregunta C**: sondas lineales de senal, atajo, procedencia y huella.

Que mide en este dataset:

%(mide)s

Nota sobre panoramicas: la imagen es horizontal (aproximadamente 1 x 2,3) y los modelos la reciben
cuadrada, asi que se deforma; es igual para todas las imagenes y es parte de lo que la
armonizacion geometrica de la Fase 2 tendra que resolver. El angulo del eje oseo y la marca de
"rotada" no aplican a panoramicas (sus bordes negros son propios del formato) y se dejan afuera.

## Como correrlo

1. Primera vez: activar la GPU (Entorno de ejecucion → Cambiar tipo → **T4 GPU**), dejar
   `CACHE_ONLY = False` y ejecutar todo. Descarga el dataset y extrae los embeddings.
2. Despues: con `CACHE_ONLY = True` el analisis corre sin GPU, leyendo los embeddings del cache.'''

DIAG_PROP = r'''# ---------- Diagnosticos por grupo de duplicados (antes de deduplicar) ----------
# En DENTEX la misma panoramica aparece en varios subconjuntos y solo la copia del subconjunto de
# diagnostico trae los diagnosticos. Al deduplicar puede quedar otra copia, asi que primero se
# reparten los diagnosticos a todo el grupo. Solo es evaluable una panoramica cuyo grupo tiene una
# copia ANOTADA en ese subconjunto: en las demas, que falte un diagnostico no dice nada.
if DS.get("diagnosticos") and "diagnosticos" in df_index.columns:
    _col = "grupo_dup_confirmado" if "grupo_dup_confirmado" in df_index.columns else "hash_canonico"
    _anot = ((df_index["subconjunto"].astype(str) == DS["subconjunto_diagnostico"])
             & (pd.to_numeric(df_index["n_anotaciones"], errors="coerce").fillna(0) > 0))
    df_index["diag_evaluable"] = _anot.groupby(df_index[_col]).transform("any").values
    _dg = df_index["diagnosticos"].fillna("").astype(str).where(_anot, "")
    _union = _dg.groupby(df_index[_col]).agg(lambda s: ";".join(sorted({x for v in s for x in v.split(";") if x})))
    df_index["diagnosticos_grupo"] = df_index[_col].map(_union).fillna("")
    _u = df_index.drop_duplicates(_col)
    print("Panoramicas con diagnostico evaluable: %d" % int(_u["diag_evaluable"].sum()))
    for _d in DS["diagnosticos"]:
        print("  %-18s %d" % (_d, int((_u["diag_evaluable"] & _u["diagnosticos_grupo"].str.split(";").apply(lambda l: _d in l)).sum())))

# ---------- Deduplicacion ----------'''

SONDA_DIAG_PRE = r'''# --- Huellas propias del dataset (p. ej. la parte del dataset en 73n3kz2k4k) ---
for _col in DS.get("huellas_extra", []):
    if _col in df_index.columns:
        HUELLAS[_col] = df_index[_col].astype(str).values

# --- Diagnosticos de DENTEX: una sonda binaria por diagnostico ---
DIAG = {}
if DS.get("diagnosticos") and "diagnosticos_grupo" in df_index.columns:
    _ev = df_index["diag_evaluable"].values.astype(bool) & ~FUERA
    for _d in DS["diagnosticos"]:
        _y = np.where(df_index["diagnosticos_grupo"].astype(str).str.split(";").apply(lambda l: _d in l), "con", "sin")
        DIAG[_d] = (_ev, _y.astype(str))
        if COLS_ADQ:   # atajo: el diagnostico solo con tamano, brillo y contraste
            r = evaluar_sonda(df_index.loc[_ev, COLS_ADQ].values.astype(float), _y[_ev], GRUPOS[_ev])
            if r:
                filas_sonda.append({"Sonda": "atajo", "Objetivo": _d, "Modelo": "estadisticas de adquisicion",
                                    "Armonizacion": "-", **r})
    print("Diagnosticos evaluados:", list(DIAG), "| panoramicas evaluables:", int(_ev.sum()))

# Una huella que coincide con la etiqueta mediria la etiqueta'''

SONDA_DIAG_IN_OLD = '''    # --- 5) CONTROLES positivos: la imagen tiene que delatarlos ---'''
SONDA_DIAG_IN_NEW = '''    # --- 6) DIAGNOSTICOS (DENTEX): senal por diagnostico; el mas visible es control positivo ---
    for _d, (_m, _y) in DIAG.items():
        r = evaluar_sonda(Xl[_m], _y[_m], GRUPOS[_m])
        if r:
            filas_sonda.append({"Sonda": "control" if _d == DS.get("control_diagnostico") else "senal",
                                "Objetivo": _d, "Modelo": model_name, "Armonizacion": method, **r})
''' + SONDA_DIAG_IN_OLD


def generar(i):
    nb = copy.deepcopy(T)
    cells = nb["cells"]
    info = dict(INFO[i], i=i)
    cells[0]["source"] = to_lines(HEADER % info)

    # --- configuracion ---
    k = find(cells, lambda s: s.startswith("# ============================================================\n# CONFIGURACION CENTRAL"), "config")
    s = src(cells[k])
    a, b = s.index("DATASETS = {"), s.index("\n\nif DATASET not in DATASETS")
    s = s[:a] + DATASETS_CFG + s[b:]
    s = s.replace('DATASET = "mendeley_cadera"', 'DATASET = "%s"' % info["dataset"])
    s = s.replace("auditoriaDatasetCadera2.ipynb", "auditoriaDatasetMandibula%d.ipynb" % i)
    s = s.replace("NIFTI_TRANSPONER = False   # igual que en la auditoria: el NIfTI de Mendeley ya viene en orientacion anatomica",
                  "NIFTI_TRANSPONER = False\n"
                  "# Solo DENTEX: la auditoria descarga training (10.9 GB) y validation; se borran los zips al extraer.\n"
                  "INCLUIR_TRAINING = True\nBORRAR_ZIP_TRAS_EXTRAER = True")
    s = s.replace("(los datasets de cadera son chicos)", "(DENTEX es el mas grande: unas 2 700 panoramicas)")
    s = s.replace("# No hay un modelo publico entrenado en radiografias de cadera con pesos descargables. Se usa:",
                  "# No hay un modelo publico de panoramicas dentales con pesos descargables equivalente. Se usa:")
    s = re.sub(r"\nCACHE_ONLY = [^\n]*", "\nCACHE_ONLY = False", s)
    cells[k]["source"] = to_lines(s)

    # --- datos: descarga identica a la de la auditoria + diagnosticos por grupo ---
    k = find(cells, lambda s: "def conseguir_imagenes():" in s, "datos")
    s = src(cells[k])
    a, b = s.index("def _bajar("), s.index("# ---------- Indice auditado (Actividad 2) ----------")
    codigo = descarga_de_auditoria(i)
    cuerpo = "\n".join(("    " + l) if l.strip() else l for l in codigo.split("\n"))
    s = (s[:a] + "def conseguir_imagenes():\n"
         '    """Descarga y extrae el dataset con EXACTAMENTE el mismo codigo que la auditoria\n'
         '    (auditoriaDatasetMandibula%d.ipynb), para que las rutas coincidan con el indice."""\n' % i
         + cuerpo + "\n\n\n" + s[b:])
    s = s.replace("auditoriaDatasetCadera2.ipynb", "auditoriaDatasetMandibula%d.ipynb" % i)
    assert "# ---------- Deduplicacion ----------" in s
    s = s.replace("# ---------- Deduplicacion ----------", DIAG_PROP, 1)
    cells[k]["source"] = to_lines(s)

    # --- textos de modelos ---
    k = find(cells, lambda s: s.startswith("## FASE 1b"), "md modelos")
    s = src(cells[k]).replace("No\nexiste un modelo publico entrenado en radiografias de cadera con pesos descargables.",
                              "No\nexiste un modelo publico de panoramicas dentales con pesos descargables equivalente.")
    s = s.replace("cuanto transfiere a la cadera un modelo entrenado en hueso", "cuanto transfiere a la mandibula un modelo entrenado en hueso")
    cells[k]["source"] = to_lines(s)

    # --- sondas ---
    rep(cells, '''COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto",
                         "esquinas_planas", "angulo_eje"]''',
        '''COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto",
                         "esquinas_planas", "angulo_eje"]
            if not (DS.get("panoramica") and c == "angulo_eje")]   # el angulo no aplica a panoramicas
COLS_ADQ = [c for c in COLS_ADQ''', "cols adq")
    rep(cells, 'if "esquinas_planas" in df_index.columns:   # rotada en angulo arbitrario = artefacto de aumentacion',
        'if "esquinas_planas" in df_index.columns and not DS.get("panoramica"):   # rotada = artefacto de aumentacion', "rotada")
    rep(cells, "# Una huella que coincide con la etiqueta mediria la etiqueta", SONDA_DIAG_PRE, "diag pre")
    rep(cells, SONDA_DIAG_IN_OLD, SONDA_DIAG_IN_NEW, "diag in")

    # --- lectura: la lectura general es de la etiqueta 'clase'; los diagnosticos van aparte ---
    rep(cells, '    senal = base[base["Sonda"] == "senal"].sort_values("Exactitud_balanceada", ascending=False)',
        '    senal = base[(base["Sonda"] == "senal") & (base["Objetivo"] == "clase")].sort_values("Exactitud_balanceada", ascending=False)', "ver senal")
    rep(cells, '        a = base[base["Sonda"] == tipo]\n',
        '        a = base[(base["Sonda"] == tipo) & (base["Objetivo"] == "clase")]\n', "ver atajo")
    rep(cells, '    for _, e in base[base["Sonda"] == "senal_estrato"].iterrows():',
        '''    for _, e in base[(base["Sonda"].isin(["senal", "atajo"])) & (base["Objetivo"] != "clase")].sort_values(["Objetivo", "Sonda"]).iterrows():
        print("Diagnostico %-18s %-6s (%s): exactitud balanceada %.3f %s | azar %.3f%s"
              % (e["Objetivo"], e["Sonda"], e["Modelo"], e["Exactitud_balanceada"], _ic(e), e["Azar"],
                 "  <- lo predice" if _supera_azar(e) else ""))
    for _, e in base[base["Sonda"] == "senal_estrato"].iterrows():''', "ver diag")

    # --- tabla del markdown de sondas ---
    k = find(cells, lambda s: s.startswith("## PREGUNTA C"), "md sondas")
    cells[k]["source"] = to_lines(src(cells[k]) + "\n\nEn DENTEX la senal se mide por **diagnostico** (una sonda binaria cada uno) y el "
                                  "**diente impactado** hace de control positivo.")

    for c in cells:
        if c["cell_type"] == "code":
            c["outputs"], c["execution_count"] = [], None
        c["id"] = uuid.uuid4().hex[:12]
        c.setdefault("metadata", {}).pop("id", None)
    nb["metadata"].pop("widgets", None)
    out = "analisisExploratorioDatasetMandibula%d.ipynb" % i
    open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    restos = [n for n, c in enumerate(cells) if re.search(r"[Cc]adera", src(c))]
    print(out, "generado:", len(cells), "celdas | celdas que aun mencionan cadera:", restos)


for i in (1, 2, 3):
    generar(i)
