"""Genera protocoloDeduplicacion.ipynb (OE2 - Fase 2 - Actividad 5)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Protocolo de deduplicacion y de conflictos de etiqueta

**Objetivo especifico 2 · Fase 2 (Preparacion de los datos) · Actividad 5 — Protocolo de
deduplicacion y de conflictos de etiqueta.**

Convierte lo que encontraron las auditorias (Actividad 2) y la sintesis (Actividad 4) en un
**manifiesto**: una fila por imagen de los nueve datasets con una decision trazable. No se borra
ningun archivo; las actividades 6 a 9 leen el manifiesto, no las carpetas.

| Paso | Que hace |
|---|---|
| P1 | Unidad de cada dataset: radiografia distinta (`grupo_dup_confirmado`) o paciente (Kaggle). Excluye `auto_test` de Kaggle y marca el lote de 73n3kz2k4k. |
| P2 | Casi-duplicados (0,92-0,97): no se fusionan, pero se les obliga a compartir particion. |
| P3 | Rodilla: copias de Mendeley dentro de Zenodo y copias internas de Zenodo, buscando **giros en cualquier angulo y zoom** (la auditoria solo probaba 8 rotaciones y espejos). |
| P4 | Duplicados entre datasets de cadera y mandibula (candidatos por embeddings). |
| P5 | Grupo global, grupo de particion y **un representante** por radiografia (regla fija). |
| P6 | Conflictos de etiqueta: el grupo completo se excluye. |
| P7 | Verificacion, mosaicos y exportacion. |

**Decisiones (aprobadas):** los conflictos excluyen el grupo completo; solo entra el representante
(las copias aumentadas no entran: el aumento controlado es la Actividad 8); los datasets sin
etiqueta se deduplican y entran como material sin etiqueta.

**Salidas en Drive:** `manifiesto_dedup.csv` (todos), `manifiesto_dedup__<dataset>.csv`,
`dedup_rodilla_enlaces.csv` (enlaces de P3, para no repetir la busqueda), `dedup_resumen.csv` y
`dedup_entre_datasets.csv`.

No necesita GPU. Solo descarga imagenes de Zenodo y Mendeley rodilla (paso P3); el resto sale de
los indices auditados y de los embeddings que ya estan en Drive.
""")

md(r"""
## Configuracion

Todo lo ajustable esta en esta celda.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, glob, zipfile, subprocess, warnings
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm

SEED = 42
REGIONES = {
    "rodilla": ["zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl"],
    "cadera": ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"],
    "mandibula": ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"],
}
NOMBRE_CORTO = {"zenodo_rodilla": "Zenodo", "mendeley_rodilla": "Mendeley-rod", "kaggle_rodilla_kl": "Kaggle",
                "fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley-cad", "pelvixnet_cadera": "PelviXNet",
                "mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan", "dentex_mandibula": "DENTEX"}
CON_ETIQUETA = {"zenodo_rodilla", "mendeley_rodilla", "kaggle_rodilla_kl", "fracatlas_cadera", "pelvixnet_cadera"}
MULTIETIQUETA = {"dentex_mandibula"}                 # diagnosticos por diente: se unen, no hay conflicto
SPLITS_EXCLUIDOS = {"kaggle_rodilla_kl": ["auto_test"]}   # recortes redundantes de pacientes de test
# Prioridad para elegir el representante cuando un grupo cruza datasets (menor = preferido)
PRIORIDAD_DATASET = {"mendeley_rodilla": 0, "zenodo_rodilla": 1}
# DENTEX: el representante es el del subconjunto con la anotacion mas rica
PRIORIDAD_SUBCONJUNTO = {"quadrant-enumeration-disease": 0, "quadrant_enumeration": 1, "quadrant": 2}
# 73n3kz2k4k: parte 1 y Secondpart son la misma serie; second y third son otra
LOTE_PANORAMICA = {"parte1_suelta": "lote_1", "Secondpart.rar": "lote_1",
                   "secondpanoramicdataset.rar": "lote_2", "thirdpartpanoramicdataset.rar": "lote_2"}

# --- P2/P4: embeddings que ya dejaron los analisis exploratorios ---
MODELO_EMB = "DenseNet121-XRay"
SIN_PREFIJO = {"zenodo_rodilla"}
CUANTIL_ENTRE = 0.99          # par entre datasets sospechoso si supera este cuantil del vecino interno de AMBOS

# --- P3: busqueda con giro arbitrario y zoom (Zenodo + Mendeley rodilla) ---
DATASETS_ROTACION = ["mendeley_rodilla", "zenodo_rodilla"]   # el primero es el original
ANGULOS = list(range(-44, 45, 4))     # grados, sobre cada una de las 8 rotaciones/espejos
ZOOMS = [1.0, 1.25, 1.5]              # el candidato puede ser un recorte ampliado del original
FRACCION_CENTRO = 0.6                 # se compara el centro (evita las esquinas de relleno del giro)
LADO_GRUESO, LADO_FINO = 48, 128
TOP_CANDIDATOS = 3
UMBRAL_SEGURO_MIN = 0.985             # copia segura: nunca por debajo de esto (y siempre sobre el nulo)
UMBRAL_PARTICION_MIN = 0.975          # solo comparten particion: nunca por debajo de esto (y >= p99 del nulo)
DESCARGAS_ROTACION = {
    "zenodo_rodilla": {"url": "https://zenodo.org/records/20053147/files/Knee_Osteoporosis_Dataset.zip?download=1",
                       "zip": "knee_dataset.zip", "dir": "knee_dataset"},
    "mendeley_rodilla": {"url": "https://data.mendeley.com/public-files/datasets/fxjm8fb6mw/files/"
                                "b7a95139-dfef-4db3-b3b9-e0a36315f334/file_downloaded",
                         "zip": "ds_mendeley_rodilla.zip", "dir": "ds_mendeley_rodilla"},
}
ZIPS_MANUALES = "/content/drive/MyDrive/tesis_datasets"

# CACHE_ONLY=True: no descarga imagenes; P3 se lee de dedup_rodilla_enlaces.csv si ya existe.
CACHE_ONLY = False
MOSAICOS = True

USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"
if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
warnings.filterwarnings("ignore", category=UserWarning)
np.random.seed(SEED)
TODOS = [ds for dss in REGIONES.values() for ds in dss]
REGION_DE = {ds: reg for reg, dss in REGIONES.items() for ds in dss}
print("Cache:", CACHE_DIR)
''')

code(r'''
# ---------- Indices auditados (Actividad 2) ----------
def leer_indice(ds):
    p = os.path.join(CACHE_DIR, "indice_auditado__%s.csv" % ds)
    if not os.path.exists(p):
        return None
    return pd.read_csv(p, dtype={"hash_canonico": str, "hash_exacto": str, "clase": str, "split": str,
                                 "paciente_id": str, "diagnosticos": str, "parte": str, "subconjunto": str})


INDICES = {ds: leer_indice(ds) for ds in TODOS}
faltan = [NOMBRE_CORTO[d] for d in TODOS if INDICES[d] is None]
if faltan:
    raise FileNotFoundError("Faltan indices auditados de: %s (correr sus auditorias)" % faltan)
for ds in TODOS:
    print("%-13s %6d imagenes" % (NOMBRE_CORTO[ds], len(INDICES[ds])))
''')

md(r"""
## P1. Unidad de cada dataset

- **Unidad = radiografia distinta**: el `grupo_dup_confirmado` de la auditoria (correlacion
  r >= 0,97 en 64 px y confirmada a 224 px, agrupada por representante, sin encadenar).
- **Kaggle** es la excepcion: sus "duplicados" por pixeles son la rodilla izquierda y la derecha
  espejadas, asi que la unidad es la **rodilla** (`paciente_id` + `lado`) y la particion se
  agrupa por **paciente**. `auto_test` (1 526 recortes de 811 pacientes de test) se excluye por
  redundante.
- **73n3kz2k4k**: se agrega la columna `lote` (parte 1 y Secondpart frente a second y third) para
  comprobar en la Actividad 6 si la separacion perfecta entre partes es el equipo.
- **Etiqueta normalizada**: minusculas; los datasets sin etiqueta quedan como `sin_etiqueta`.
""")

code(r'''
# ---------- P1) Unidad de cada dataset ----------
def area(df):
    return (pd.to_numeric(df.get("alto"), errors="coerce").fillna(0)
            * pd.to_numeric(df.get("ancho"), errors="coerce").fillna(0))


partes = []
for ds in TODOS:
    idx = INDICES[ds].copy()
    m = pd.DataFrame({"dataset": ds, "region": REGION_DE[ds], "path": idx["path"].astype(str),
                      "archivo": idx["archivo"].astype(str) if "archivo" in idx else idx["path"].map(os.path.basename),
                      "split_original": idx["split"].astype(str) if "split" in idx else "sin_particion"})
    m["etiqueta_original"] = idx["clase"].astype(str).str.strip().str.lower() if ds in CON_ETIQUETA else "sin_etiqueta"
    m["id_paciente"] = idx["paciente_id"].astype(str) if "paciente_id" in idx else ""
    if "paciente_id" in idx and idx["paciente_id"].notna().all():
        lado = idx["lado"].astype(str) if "lado" in idx else ""
        m["grupo_local"] = ds + "|" + idx["paciente_id"].astype(str) + "|" + lado
        m["unidad"] = "rodilla del paciente"
    else:
        m["grupo_local"] = ds + "|" + idx["grupo_dup_confirmado"].astype(str)
        m["unidad"] = "radiografia distinta"
    m["casi_duplicado"] = idx.get("casi_duplicado", pd.Series(0, index=idx.index)).fillna(0).astype(int)
    m["esquinas_planas"] = pd.to_numeric(idx.get("esquinas_planas"), errors="coerce").fillna(0)
    m["area"] = area(idx)
    nombre_aug = idx.get("es_aug_nombre", pd.Series(0, index=idx.index)).fillna(0).astype(int) == 1
    m["derivado_nombre"] = (nombre_aug | m["archivo"].str.contains(r"\.rf\.|_aug", case=False, regex=True)).astype(int)
    m["subconjunto"] = idx["subconjunto"].astype(str) if "subconjunto" in idx else ""
    m["n_anotaciones"] = idx.get("n_anotaciones", pd.Series(0, index=idx.index)).fillna(0).astype(int)
    m["diagnosticos"] = idx["diagnosticos"].fillna("").astype(str) if "diagnosticos" in idx else ""
    m["lote"] = idx["parte"].map(LOTE_PANORAMICA).fillna(idx["parte"]) if "parte" in idx else ""
    m["excluir_redundante"] = m["split_original"].isin(SPLITS_EXCLUIDOS.get(ds, []))
    partes.append(m)
M = pd.concat(partes, ignore_index=True)
M["clave"] = M["dataset"] + "::" + M["path"]
assert M["clave"].is_unique, "Hay rutas repetidas dentro de un dataset"

print("Imagenes: %d | redundantes excluidas (auto_test): %d" % (len(M), int(M["excluir_redundante"].sum())))
r = M[~M["excluir_redundante"]].groupby("dataset").agg(imagenes=("path", "size"), unidades=("grupo_local", "nunique"))
r.index = r.index.map(NOMBRE_CORTO)
print(r.to_string())
mp = M[M["dataset"] == "mendeley_panoramica"]
if len(mp):
    print("\n73n3kz2k4k, imagenes por lote:", mp["lote"].value_counts().to_dict())
''')

md(r"""
## P2. Casi-duplicados: misma particion, sin fusionar

La auditoria marco las imagenes con un vecino de correlacion 0,92-0,97 (`casi_duplicado`), pero
no guardo cual era ese vecino. Aqui se recupera con los embeddings: cada imagen marcada se une, **solo
para particionar**, a su vecino mas parecido dentro del mismo dataset. Una union de mas solo resta
algo de libertad al repartir; una que falte deja una posible fuga, por eso se une siempre.

Zenodo y Mendeley rodilla no usan este paso: la busqueda de P3 es mas fina. Kaggle tampoco: se
agrupa por paciente y sus recortes estandarizados se parecen entre pacientes distintos.
""")

code(r'''
# ---------- P2) Casi-duplicados por embeddings (solo particion) ----------
def leer_embeddings(ds, modelo=MODELO_EMB, metodo="identity"):
    nombre = ("%s__%s__full__dedup.npz" % (modelo, metodo) if ds in SIN_PREFIJO
              else "%s__%s__%s__full__dedup.npz" % (ds, modelo, metodo))
    p = os.path.join(CACHE_DIR, nombre)
    if not os.path.exists(p):
        return None
    d = np.load(p, allow_pickle=True)
    X = d["X"].astype(np.float32)
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12), [str(x) for x in d["paths"]]


EMB = {ds: leer_embeddings(ds) for ds in TODOS}
print("Sin embeddings:", [NOMBRE_CORTO[d] for d in TODOS if EMB[d] is None] or "ninguno")
ENLACES_PARTICION = []      # pares (clave_a, clave_b, motivo)
filas = []
for ds in TODOS:
    if ds in DATASETS_ROTACION or ds == "kaggle_rodilla_kl" or EMB[ds] is None:
        continue
    X, paths = EMB[ds]
    sub = M[M["dataset"] == ds]
    marcadas = sub[sub["casi_duplicado"] == 1]
    pos = {p: i for i, p in enumerate(paths)}
    sel = [p for p in marcadas["path"] if p in pos]
    if not sel:
        filas.append({"dataset": NOMBRE_CORTO[ds], "casi_duplicados": len(marcadas), "unidos": 0})
        continue
    S = X[[pos[p] for p in sel]] @ X.T
    for k, p in enumerate(sel):
        S[k, pos[p]] = -1
    j = S.argmax(axis=1)
    for k, p in enumerate(sel):
        ENLACES_PARTICION.append((ds + "::" + p, ds + "::" + paths[j[k]], "casi_duplicado"))
    filas.append({"dataset": NOMBRE_CORTO[ds], "casi_duplicados": len(marcadas), "unidos": len(sel),
                  "similitud_mediana_con_su_vecino": round(float(np.median(S.max(axis=1))), 4)})
print(pd.DataFrame(filas).to_string(index=False))
''')

md(r"""
## P3. Rodilla: copias con giro arbitrario y zoom (Zenodo y Mendeley)

En la Actividad 4 se confirmo que Zenodo contiene las imagenes de Mendeley fxjm8fb6mw. Una
revision posterior mostro que muchas copias estan **giradas en angulos arbitrarios y ampliadas**,
y la busqueda de la auditoria (8 rotaciones y espejos) no las ve. Aqui se buscan entre **todas** las
radiografias distintas de los dos datasets (Mendeley contra Zenodo y Zenodo contra Zenodo):

1. **Busqueda gruesa** (48 px): se compara el centro de cada imagen con el centro de las demas
   giradas (-44 a +44 grados cada 4, sobre las 8 rotaciones/espejos) y ampliadas (x1; x1,25; x1,5).
   Se guardan los 3 mejores candidatos de cada una.
2. **Confirmacion fina** (128 px): se afina el angulo (+-2 grados) y el zoom (+-0,1) de cada candidato.
3. **Modelo nulo**: la misma busqueda entre radiografias **distintas** de Mendeley. Como Mendeley
   puede tener la misma rodilla en placa bilateral y en recorte, el nulo es conservador (alto).
4. **Umbrales**: *copia segura* (mismo grupo global) por encima del maximo del nulo y nunca bajo
   0,985; *misma particion* por encima del cuantil 99 del nulo y nunca bajo 0,975.

Si `dedup_rodilla_enlaces.csv` ya esta en Drive, se lee y la busqueda no se repite.
""")

code(r'''
# ---------- P3a) Imagenes de Zenodo y Mendeley rodilla ----------
IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff")
ENLACES_CSV = os.path.join(CACHE_DIR, "dedup_rodilla_enlaces.csv")
NULO_CSV = os.path.join(CACHE_DIR, "dedup_rodilla_nulo.csv")
HAY_ENLACES = os.path.exists(ENLACES_CSV) and os.path.exists(NULO_CSV)


def descargar(cfg):
    if os.path.isdir(cfg["dir"]) and any(os.scandir(cfg["dir"])):
        return
    manual = os.path.join(ZIPS_MANUALES, cfg["zip"])
    if not os.path.exists(cfg["zip"]) and os.path.exists(manual):
        print("  usando el zip manual de Drive:", manual)
        subprocess.run(["cp", manual, cfg["zip"]], check=True)
    if not os.path.exists(cfg["zip"]) or os.path.getsize(cfg["zip"]) < 10000:
        print("  descargando", cfg["zip"], "...")
        subprocess.run(["wget", "-q", "-c", "-O", cfg["zip"], cfg["url"]], check=True)
    with open(cfg["zip"], "rb") as f:
        if f.read(2) != b"PK":
            raise RuntimeError("%s no es un zip: bajarlo a mano y dejarlo en %s" % (cfg["zip"], ZIPS_MANUALES))
    os.makedirs(cfg["dir"], exist_ok=True)
    with zipfile.ZipFile(cfg["zip"]) as z:
        z.extractall(cfg["dir"])
    print("  extraido en", cfg["dir"])


def resolver_rutas(paths, raiz):
    """Ruta real de cada imagen del indice: la misma si existe; si no, se busca dentro de `raiz`
    por sus ultimos componentes (clase/archivo o particion/clase/archivo)."""
    if all(os.path.exists(p) for p in paths):
        return list(paths)
    por_cola = {}
    for r, _, fs in os.walk(raiz):
        for f in fs:
            if f.lower().endswith(IMG_EXT):
                full = os.path.join(r, f)
                partes_ = os.path.normpath(full).split(os.sep)
                for n in (3, 2):
                    por_cola.setdefault("/".join(partes_[-n:]).lower(), full)
    out = []
    for p in paths:
        partes_ = os.path.normpath(p.replace("\\", "/")).split(os.sep)
        out.append(por_cola.get("/".join(partes_[-3:]).lower()) or por_cola.get("/".join(partes_[-2:]).lower()))
    return out


RUTAS = {}
if not HAY_ENLACES and not CACHE_ONLY:
    for ds in DATASETS_ROTACION:
        sub = M[M["dataset"] == ds]
        if not all(os.path.exists(p) for p in sub["path"]):
            descargar(DESCARGAS_ROTACION[ds])
        RUTAS[ds] = dict(zip(sub["path"], resolver_rutas(list(sub["path"]), DESCARGAS_ROTACION[ds]["dir"])))
        faltan_ = sum(v is None for v in RUTAS[ds].values())
        print("%-13s imagenes encontradas: %d de %d" % (NOMBRE_CORTO[ds], len(sub) - faltan_, len(sub)))
        if faltan_:
            raise FileNotFoundError("No se encontraron %d imagenes de %s" % (faltan_, ds))
elif HAY_ENLACES:
    print("Enlaces de P3 ya calculados: se leen de", ENLACES_CSV)
else:
    print("CACHE_ONLY sin enlaces previos: P3 se omite (Zenodo y Mendeley quedan solo con los grupos de la auditoria).")
''')

code(r'''
# ---------- P3b) Busqueda con giro arbitrario y zoom ----------
def _z(a):
    a = np.asarray(a, dtype=np.float32).ravel()
    return (a - a.mean()) / (a.std() + 1e-6)


def centro(im, frac, lado):
    w, h = im.size
    s = min(w, h) * frac
    return im.crop(((w - s) / 2, (h - s) / 2, (w + s) / 2, (h + s) / 2)).resize((lado, lado), Image.BILINEAR)


def diedro(a, espejo, k90):
    """Una de las 8 rotaciones/espejos de una miniatura cuadrada."""
    a = np.rot90(a, k90)
    return a[:, ::-1] if espejo else a


def transformar(im, angulo, zoom, lado, espejo=False, k90=0):
    """Gira la imagen, toma el centro ampliado y aplica la rotacion/espejo. Como el rango de angulos es
    simetrico, girar y luego aplicar las 8 rotaciones/espejos cubre lo mismo que hacerlo al reves."""
    a = np.asarray(centro(im.rotate(angulo, resample=Image.BILINEAR), FRACCION_CENTRO / zoom, lado), dtype=np.float32)
    return _z(diedro(a, espejo, k90))


def busqueda_rotacion(U):
    """U: DataFrame de unidades (una imagen por grupo local) con columna 'ruta'.
    Devuelve los enlaces (i, j, r_grueso, r_fino) entre unidades y el nulo de Mendeley."""
    n = len(U)
    base = [Image.open(p).convert("L").resize((448, 448), Image.BILINEAR) for p in tqdm(U["ruta"], desc="Cargando")]
    peq = [im.resize((224, 224), Image.BILINEAR) for im in base]
    mini = [im.resize((112, 112), Image.BILINEAR) for im in base]
    Q = np.stack([_z(centro(im, FRACCION_CENTRO, LADO_GRUESO)) for im in peq])
    GIROS = [(a, z) for z in ZOOMS for a in ANGULOS]
    PARAMS = [(a, z, e, k) for a, z in GIROS for e in (False, True) for k in range(4)]
    R = np.full((n, n), -1.0, dtype=np.float32)
    P = np.zeros((n, n), dtype=np.int16)
    ip = 0
    for a, z in tqdm(GIROS, desc="Busqueda gruesa"):
        T0 = np.stack([np.asarray(centro(im.rotate(a, resample=Image.BILINEAR), FRACCION_CENTRO / z, LADO_GRUESO),
                                  dtype=np.float32) for im in mini])
        for e in (False, True):
            for k in range(4):
                T = np.rot90(T0, k, axes=(1, 2))
                T = T[:, :, ::-1] if e else T
                T = T.reshape(n, -1)
                T = (T - T.mean(axis=1, keepdims=True)) / (T.std(axis=1, keepdims=True) + 1e-6)
                S = Q.reshape(n, -1) @ T.T / T.shape[1]
                mejor = S > R
                R[mejor] = S[mejor]
                P[mejor] = ip
                ip += 1
    np.fill_diagonal(R, -1)
    g = pd.factorize(U["grupo_local"])[0]
    R[g[:, None] == g[None, :]] = -1                  # mismo grupo de la auditoria: ya es duplicado
    cache_t = {}

    def plantilla(j, ip, da, dz):
        key = (j, ip, da, dz)
        if key not in cache_t:
            a, z, e, k = PARAMS[ip]
            cache_t[key] = transformar(base[j], a + da, z + dz, LADO_FINO, e, k)
        return cache_t[key]

    def fino(i, j):
        x = _z(centro(peq[i], FRACCION_CENTRO, LADO_FINO))
        return max(float(x @ plantilla(j, int(P[i, j]), da, dz)) / len(x)
                   for da in (-2, 0, 2) for dz in (-0.1, 0, 0.1))

    enl = []
    for i in tqdm(range(n), desc="Confirmacion fina"):
        for j in np.argsort(R[i])[::-1][:TOP_CANDIDATOS]:
            if R[i, j] > 0:
                enl.append((i, int(j), float(R[i, j]), fino(i, int(j))))
        if len(cache_t) > 200000:
            cache_t.clear()
    E = pd.DataFrame(enl, columns=["i", "j", "r_grueso", "r_fino"])
    # nulo: Mendeley contra radiografias DISTINTAS de Mendeley (mejores candidatos solo de Mendeley)
    es_m = (U["dataset"] == DATASETS_ROTACION[0]).values
    im_ = np.where(es_m)[0]
    nulo = []
    for i in tqdm(im_, desc="Modelo nulo"):
        fila = np.where(es_m, R[i], -1)
        nulo.append(max(fino(i, int(j)) for j in np.argsort(fila)[::-1][:TOP_CANDIDATOS]))
    return E, np.array(nulo)


if not HAY_ENLACES and not CACHE_ONLY:
    U = (M[M["dataset"].isin(DATASETS_ROTACION)]
         .assign(_p=lambda d: d["dataset"].map(PRIORIDAD_DATASET), _r=lambda d: (d["esquinas_planas"] > 0.9).astype(int),
                 _a=lambda d: -d["area"])
         .sort_values(["_p", "derivado_nombre", "_r", "_a", "path"])
         .drop_duplicates("grupo_local").reset_index(drop=True))
    U["ruta"] = [RUTAS[d][p] for d, p in zip(U["dataset"], U["path"])]
    print("Unidades en la busqueda:", U["dataset"].map(NOMBRE_CORTO).value_counts().to_dict())
    E, NULO = busqueda_rotacion(U)
    claves = np.asarray(U["clave"], dtype=object)
    E["clave_a"], E["clave_b"] = claves[E["i"].values], claves[E["j"].values]
    E[["clave_a", "clave_b", "r_grueso", "r_fino"]].to_csv(ENLACES_CSV, index=False)
    pd.DataFrame({"r_nulo": NULO}).to_csv(NULO_CSV, index=False)
    print("Guardado:", ENLACES_CSV)
if os.path.exists(ENLACES_CSV) and os.path.exists(NULO_CSV):
    E = pd.read_csv(ENLACES_CSV)
    NULO = pd.read_csv(NULO_CSV)["r_nulo"].values
    UMBRAL_SEGURO = max(UMBRAL_SEGURO_MIN, float(np.ceil(NULO.max() * 1000) / 1000))
    UMBRAL_PARTICION = max(UMBRAL_PARTICION_MIN, float(np.quantile(NULO, 0.99)))
    UMBRAL_PARTICION = min(UMBRAL_PARTICION, UMBRAL_SEGURO)
    print("Nulo (Mendeley contra radiografias distintas de Mendeley), cuantiles 50/90/99/max:",
          np.round(np.quantile(NULO, [0.5, 0.9, 0.99, 1.0]), 3))
    print("Umbral copia segura: %.3f | umbral misma particion: %.3f" % (UMBRAL_SEGURO, UMBRAL_PARTICION))
    ds_a = E["clave_a"].str.split("::").str[0]
    ds_b = E["clave_b"].str.split("::").str[0]
    for nombre, msk in [("Zenodo-Mendeley", ds_a != ds_b), ("Zenodo-Zenodo", (ds_a == ds_b) & (ds_a == "zenodo_rodilla")),
                        ("Mendeley-Mendeley", (ds_a == ds_b) & (ds_a == "mendeley_rodilla"))]:
        e = E[msk]
        print("  %-18s enlaces seguros %5d | solo particion %5d"
              % (nombre, int((e["r_fino"] >= UMBRAL_SEGURO).sum()),
                 int(((e["r_fino"] >= UMBRAL_PARTICION) & (e["r_fino"] < UMBRAL_SEGURO)).sum())))
    ENLACES_SEGUROS = list(zip(E.loc[E["r_fino"] >= UMBRAL_SEGURO, "clave_a"], E.loc[E["r_fino"] >= UMBRAL_SEGURO, "clave_b"]))
    sel = (E["r_fino"] >= UMBRAL_PARTICION) & (E["r_fino"] < UMBRAL_SEGURO)
    ENLACES_PARTICION += [(a, b, "giro_zoom_probable") for a, b in zip(E.loc[sel, "clave_a"], E.loc[sel, "clave_b"])]
else:
    E, NULO, ENLACES_SEGUROS = None, None, []
''')

md(r"""
## P4. Duplicados entre datasets de cadera y mandibula

Con los embeddings, un par de imagenes de dos datasets distintos es **candidato** si su similitud
supera el cuantil 99 de la similitud con el vecino mas parecido **dentro** de cada uno de los dos
datasets (las radiografias de una region se parecen mucho entre si; la sola similitud alta no basta).
Los candidatos no se fusionan sin confirmacion por pixeles: se guardan para revisarlos a mano y,
mientras tanto, **comparten particion** (decision conservadora). El caso Zenodo-Mendeley ya se
resolvio por pixeles en P3.
""")

code(r'''
# ---------- P4) Candidatos entre datasets (embeddings) ----------
def p_interno(X, q=CUANTIL_ENTRE):
    S = X @ X.T
    np.fill_diagonal(S, -1)
    return float(np.quantile(S.max(axis=1), q))


filas, pares = [], []
for reg, dss in REGIONES.items():
    if reg == "rodilla":
        continue
    for a_i, a in enumerate(dss):
        for b in dss[a_i + 1:]:
            if EMB[a] is None or EMB[b] is None:
                continue
            (Xa, pa), (Xb, pb) = EMB[a], EMB[b]
            u = min(p_interno(Xa), p_interno(Xb))
            S = Xa @ Xb.T
            ii, jj = np.nonzero(S >= u)
            for x, y in zip(ii, jj):
                pares.append({"region": reg, "dataset_a": a, "path_a": pa[x], "dataset_b": b, "path_b": pb[y],
                              "similitud": round(float(S[x, y]), 4), "umbral": round(u, 4)})
            filas.append({"region": reg, "dataset_a": NOMBRE_CORTO[a], "dataset_b": NOMBRE_CORTO[b],
                          "umbral (p99 interno)": round(u, 4), "similitud_maxima": round(float(S.max()), 4),
                          "pares_candidatos": len(ii)})
T_ENTRE = pd.DataFrame(filas)
PARES_ENTRE = pd.DataFrame(pares, columns=["region", "dataset_a", "path_a", "dataset_b", "path_b", "similitud", "umbral"])
print(T_ENTRE.to_string(index=False))
PARES_ENTRE.to_csv(os.path.join(CACHE_DIR, "dedup_entre_datasets.csv"), index=False)
ENLACES_PARTICION += [(r.dataset_a + "::" + r.path_a, r.dataset_b + "::" + r.path_b, "entre_datasets_candidato")
                      for r in PARES_ENTRE.itertuples()]
print("Candidatos guardados en dedup_entre_datasets.csv (%d pares)." % len(PARES_ENTRE))
''')

md(r"""
## P5. Grupo global, grupo de particion y representante

- **`grupo_global`**: el grupo de la auditoria unido con las copias seguras de P3. Es la identidad
  de la radiografia: de cada grupo global entra **un solo representante**.
- **`grupo_particion`**: el grupo global unido ademas con los casi-duplicados (P2), las copias
  probables (P3), los candidatos entre datasets (P4) y, en Kaggle, el paciente. La Actividad 7
  reparte por esta columna.
- **Representante** (regla fija, en este orden): dataset original antes que el derivado (Mendeley
  antes que Zenodo); en DENTEX el subconjunto con la anotacion mas rica; nombre no derivado (sin
  `_aug` ni `.rf.` de Roboflow); sin las esquinas de relleno de un giro; mayor resolucion; ruta en
  orden alfabetico.
""")

code(r'''
# ---------- P5) Grupos y representante ----------
class UnionFind:
    def __init__(self, claves):
        self.padre = {k: k for k in claves}

    def raiz(self, k):
        while self.padre[k] != k:
            self.padre[k] = self.padre[self.padre[k]]
            k = self.padre[k]
        return k

    def unir(self, a, b):
        ra, rb = self.raiz(a), self.raiz(b)
        if ra != rb:
            self.padre[max(ra, rb)] = min(ra, rb)


# grupo global: grupos locales + copias seguras
uf = UnionFind(M["grupo_local"].unique())
gl = dict(zip(M["clave"], M["grupo_local"]))
for a, b in ENLACES_SEGUROS:
    if a in gl and b in gl:
        uf.unir(gl[a], gl[b])
M["grupo_global"] = M["grupo_local"].map(uf.raiz)

# grupo de particion: grupo global + enlaces de particion + paciente (Kaggle)
up = UnionFind(M["grupo_global"].unique())
gg = dict(zip(M["clave"], M["grupo_global"]))
for a, b, _ in ENLACES_PARTICION:
    if a in gg and b in gg:
        up.unir(gg[a], gg[b])
con_pac = M["id_paciente"].replace({"nan": ""}).ne("")
for _, g in M[con_pac].groupby(["dataset", "id_paciente"])["grupo_global"]:
    vals = g.unique()
    for v in vals[1:]:
        up.unir(vals[0], v)
M["grupo_particion"] = M["grupo_global"].map(up.raiz)

# representante de cada grupo global (sin contar los redundantes)
orden = (M.assign(_p=M["dataset"].map(PRIORIDAD_DATASET).fillna(0),
                  _s=np.where(M["dataset"] == "dentex_mandibula", M["subconjunto"].map(PRIORIDAD_SUBCONJUNTO).fillna(9), 0),
                  _r=(M["esquinas_planas"] > 0.9).astype(int), _a=-M["area"],
                  _x=M["excluir_redundante"].astype(int))
         .sort_values(["_x", "_p", "_s", "derivado_nombre", "_r", "_a", "path"]))
rep = orden.drop_duplicates("grupo_global")
M["es_representante"] = M["clave"].isin(rep.loc[~rep["excluir_redundante"], "clave"])

tam_gg = M.groupby("grupo_global")["clave"].transform("size")
tam_gp = M.groupby("grupo_particion")["grupo_global"].transform("nunique")
r = (M[~M["excluir_redundante"]].groupby("dataset")
     .agg(imagenes=("clave", "size"), grupos_auditoria=("grupo_local", "nunique"),
          grupos_globales=("grupo_global", "nunique"), grupos_particion=("grupo_particion", "nunique")))
r["grupo_global_max"] = M.assign(t=tam_gg).groupby("dataset")["t"].max()
r["radiografias_por_particion_max"] = M.assign(t=tam_gp).groupby("dataset")["t"].max()
r.index = r.index.map(NOMBRE_CORTO)
print(r.to_string())
cruza = M.groupby("grupo_global")["dataset"].nunique()
print("\nGrupos globales que cruzan datasets:", int((cruza > 1).sum()))
print("Grupos de particion que cruzan datasets:", int((M.groupby("grupo_particion")["dataset"].nunique() > 1).sum()))
''')

md(r"""
## P6. Conflictos de etiqueta

No hay referencia clinica (DXA o T-score) para decidir cual etiqueta es la correcta, y votar por
mayoria no sirve: las copias de un mismo archivo no son evidencias independientes. Por eso **se
excluye el grupo global completo** cuando sus imagenes tienen etiquetas distintas. Esto cubre a la
vez los conflictos dentro de Zenodo, dentro de Mendeley y entre los dos (copias de Mendeley que en
Zenodo llevan otra clase).

- **Kaggle**: el conflicto se mide por rodilla (las dos rodillas de un paciente pueden tener KL distinto).
- **DENTEX**: los diagnosticos son por diente; se unen los de todo el grupo. Una radiografia sin
  anotacion de diagnostico queda como `desconocido`, **no** como sana.
""")

code(r'''
# ---------- P6) Conflictos y etiqueta final ----------
ORDEN_CLASES = ["normal", "osteopenia", "osteoporosis"]
base_lab = M[~M["excluir_redundante"] & M["dataset"].isin(CON_ETIQUETA)]
n_et = base_lab.groupby("grupo_global")["etiqueta_original"].nunique()
CONFLICTO = set(n_et[n_et > 1].index)
M["conflicto"] = M["grupo_global"].isin(CONFLICTO)

# etiqueta final
M["etiqueta_final"] = M["etiqueta_original"]
unica = base_lab.groupby("grupo_global")["etiqueta_original"].first()
lab = M["dataset"].isin(CON_ETIQUETA)
M.loc[lab, "etiqueta_final"] = M.loc[lab, "grupo_global"].map(unica)
M.loc[M["conflicto"], "etiqueta_final"] = "conflicto"
dx = M["dataset"].isin(MULTIETIQUETA)
if dx.any():
    con_dx = M[dx & (M["subconjunto"] == "quadrant-enumeration-disease") & (M["n_anotaciones"] > 0)]
    union = con_dx.groupby("grupo_global")["diagnosticos"].apply(
        lambda s: ";".join(sorted({d for v in s for d in str(v).split(";") if d and d != "nan"})) or "ninguno")
    M.loc[dx, "etiqueta_final"] = M.loc[dx, "grupo_global"].map(union).fillna("desconocido")

# decision
M["decision"] = "conservar"
M["motivo"] = "representante"
M.loc[~M["es_representante"], ["decision", "motivo"]] = ["excluir_duplicado", "copia de otra imagen del grupo"]
M.loc[M["conflicto"], ["decision", "motivo"]] = ["excluir_conflicto", "misma radiografia con etiquetas distintas"]
M.loc[M["excluir_redundante"], ["decision", "motivo"]] = ["excluir_redundante", "auto_test: recorte redundante de test"]

# reporte de conflictos por origen
rod = M[M["grupo_global"].isin(CONFLICTO)]
tipo = rod.groupby("grupo_global")["dataset"].agg(lambda s: " + ".join(sorted(set(NOMBRE_CORTO[d] for d in s))))
print("Grupos globales con etiquetas distintas: %d" % len(CONFLICTO))
print(tipo.value_counts().to_string())
comb = rod.groupby("grupo_global")["etiqueta_original"].agg(lambda s: " + ".join(sorted(set(s))))
print("\nCombinaciones de etiquetas:")
print(comb.value_counts().to_string())

# balance antes y despues de excluir (una fila por grupo global)
for ds in sorted(CON_ETIQUETA, key=TODOS.index):
    sub = M[(M["dataset"] == ds) & ~M["excluir_redundante"]]
    antes = sub.groupby("grupo_global")["etiqueta_original"].first().value_counts()
    despues = sub[sub["decision"] == "conservar"]["etiqueta_final"].value_counts()
    t = pd.DataFrame({"antes (grupos)": antes, "despues (representantes)": despues}).fillna(0).astype(int)
    print("\n%s:" % NOMBRE_CORTO[ds])
    print(t.to_string())
if dx.any():
    print("\nDENTEX, etiqueta final de los representantes:",
          M[dx & (M["decision"] == "conservar")]["etiqueta_final"].eq("desconocido").map(
              {True: "desconocido", False: "con diagnosticos"}).value_counts().to_dict())
''')

md(r"""
## P7. Verificacion y exportacion
""")

code(r'''
# ---------- P7a) Verificaciones ----------
cons = M[M["decision"] == "conservar"]
chk = {
    "cada grupo global conservado tiene exactamente un representante":
        bool(cons.groupby("grupo_global").size().eq(1).all()),
    "ningun grupo global conservado tiene dos etiquetas finales":
        bool(cons.groupby("grupo_global")["etiqueta_final"].nunique().le(1).all()),
    "ninguna imagen conservada esta en conflicto": not bool(cons["conflicto"].any()) if "conflicto" in cons else True,
    "auto_test fuera del corpus": not bool(cons["split_original"].isin(["auto_test"]).any()),
    "todas las imagenes tienen decision": bool(M["decision"].notna().all()),
}
for k, v in chk.items():
    print(("OK    " if v else "FALLA ") + k)
if not all(chk.values()):
    raise AssertionError("Alguna verificacion fallo; revisar antes de exportar.")

# fuga que traian las particiones originales (por grupo de particion)
fuga = (M[~M["excluir_redundante"]].groupby(["dataset", "grupo_particion"])["split_original"].nunique() > 1).groupby("dataset").sum()
print("\nGrupos de particion repartidos entre particiones originales (fuga que se corrige en la Actividad 7):")
print(fuga.rename(index=NOMBRE_CORTO).to_string())

# resumen por dataset
res = (M.groupby("dataset")["decision"].value_counts().unstack(fill_value=0)
       .reindex(columns=["conservar", "excluir_duplicado", "excluir_conflicto", "excluir_redundante"], fill_value=0))
res.insert(0, "imagenes", res.sum(axis=1))
res["grupos_particion"] = cons.groupby("dataset")["grupo_particion"].nunique()
res = res.reindex(TODOS)
res.insert(0, "region", [REGION_DE[d] for d in res.index])
res.index = res.index.map(NOMBRE_CORTO)
print("\nResumen del protocolo:")
print(res.to_string())
''')

code(r'''
# ---------- P7b) Mosaicos para revisar a ojo (solo si las imagenes de rodilla estan) ----------
import matplotlib.pyplot as plt


def mostrar_pares(pares, titulo, n=6):
    if not len(pares):
        print("Sin pares para:", titulo)
        return
    pares = pares.sample(min(n, len(pares)), random_state=SEED)
    fig, ax = plt.subplots(2, len(pares), figsize=(2.3 * len(pares), 4.8))
    ax = np.atleast_2d(ax).reshape(2, -1)
    for k, r in enumerate(pares.itertuples()):
        for fila, clave in enumerate((r.clave_a, r.clave_b)):
            ds, p = clave.split("::", 1)
            ax[fila, k].imshow(Image.open(RUTAS[ds][p]).convert("L"), cmap="gray")
            ax[fila, k].set_title("%s\n%s" % (NOMBRE_CORTO[ds], ETQ.get(clave, "")), fontsize=7)
            ax[fila, k].axis("off")
        ax[0, k].text(0, -40, "r=%.3f" % r.r_fino, fontsize=7)
    fig.suptitle(titulo, fontsize=9)
    plt.tight_layout()
    plt.show()


if MOSAICOS and E is not None and RUTAS:
    ETQ = dict(zip(M["clave"], M["etiqueta_original"]))
    dsa = E["clave_a"].str.split("::").str[0]
    dsb = E["clave_b"].str.split("::").str[0]
    seg = E["r_fino"] >= UMBRAL_SEGURO
    mostrar_pares(E[seg & (dsa != dsb)], "Copias seguras Zenodo-Mendeley")
    mostrar_pares(E[seg & (dsa != dsb) & (E["clave_a"].map(ETQ) != E["clave_b"].map(ETQ))],
                  "Copias seguras con etiqueta distinta (se excluyen)")
    mostrar_pares(E[seg & (dsa == dsb)], "Copias seguras dentro del mismo dataset")
    mostrar_pares(E[(E["r_fino"] >= UMBRAL_PARTICION) & ~seg], "Solo misma particion (probables)")
    mostrar_pares(E[(E["r_fino"] < UMBRAL_PARTICION) & (E["r_fino"] >= UMBRAL_PARTICION - 0.03)],
                  "Justo bajo el umbral (no se unen)")
else:
    print("Mosaicos omitidos (sin imagenes locales de rodilla en esta corrida).")
''')

code(r'''
# ---------- P7c) Exportacion ----------
COLS = ["dataset", "region", "path", "archivo", "split_original", "unidad", "grupo_local", "grupo_global",
        "id_paciente", "grupo_particion", "lote", "subconjunto", "es_representante", "etiqueta_original",
        "etiqueta_final", "decision", "motivo"]
MAN = M[COLS].copy()
MAN.to_csv(os.path.join(CACHE_DIR, "manifiesto_dedup.csv"), index=False)
for ds in TODOS:
    MAN[MAN["dataset"] == ds].to_csv(os.path.join(CACHE_DIR, "manifiesto_dedup__%s.csv" % ds), index=False)
res.to_csv(os.path.join(CACHE_DIR, "dedup_resumen.csv"))
print("Manifiesto: %d filas | conservadas: %d" % (len(MAN), int((MAN["decision"] == "conservar").sum())))
print("Guardado en", CACHE_DIR, ": manifiesto_dedup.csv, manifiesto_dedup__<dataset>.csv, dedup_resumen.csv,")
print("dedup_entre_datasets.csv y dedup_rodilla_enlaces.csv / dedup_rodilla_nulo.csv")
''')


def build(path):
    cells = []
    for t, s in CELLS:
        cid = uuid.uuid4().hex[:12]
        c = {"cell_type": t, "id": cid, "metadata": {"id": cid}, "source": s.splitlines(keepends=True)}
        if t == "code":
            c["execution_count"] = None
            c["outputs"] = []
        cells.append(c)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}, "colab": {"provenance": []}},
          "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
