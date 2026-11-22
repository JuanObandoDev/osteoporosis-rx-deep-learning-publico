# -*- coding: utf-8 -*-
"""Genera auditoriaDatasetMandibula1/2/3.ipynb (OE2 · Fase 1 · Actividad 2)."""
import copy
import importlib.util
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cad", os.path.join(AQUI, "build_audit_cadera.py"))
cad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cad)

md, code = cad.md, cad.code
ROOT = cad.ROOT


def intro(n, fuente, etiquetas, notas, tiempo):
    return f'''
# Auditoria tecnica del dataset de mandibula {n} de 3

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 2 — Auditoria tecnica.**

Fuente: **{fuente}**.

**Etiquetas:** {etiquetas}

{notas.strip()}

Este notebook revisa el estado real del dataset **antes** de armonizarlo o analizarlo. No
modifica ni descarta imagenes: solo detecta y reporta, con el mismo protocolo que las
auditorias de rodilla y cadera.

- **Duplicados**: por hash canonico (cota superior) y **confirmados por correlacion de pixeles**.
- **Duplicados que cruzan clases y particiones o subconjuntos**.
- **Formato y resolucion**: tamanos, modo de color y profundidad de bits.
- **Intensidad**: brillo y contraste.
- **Anotaciones** propias del dataset y una **muestra visual**.

## Como correrlo

No necesita GPU. En Colab: **Entorno de ejecucion → Ejecutar todo**. {tiempo}

La descarga reintenta sola si el servidor falla. Si aun asi no funciona, bajar el zip desde
el navegador, subirlo a Drive en `MyDrive/tesis_datasets/` con el nombre que indica el
mensaje de error y volver a ejecutar.

## Que produce

1. El **REPORTE DE AUDITORIA DE DATOS** impreso en este notebook.
2. El **indice auditado** (una fila por imagen), guardado en Drive.
3. Una fila en `auditoria_comparativa.csv`, la misma tabla que acumulan rodilla y cadera.
'''


SAMPLE_MD = '''
## Muestra visual

Para confirmar a simple vista que son **radiografias panoramicas dentales** y que estan en
orientacion normal (maxilar arriba, mandibula abajo).
'''


def sample_code(titulo_col, n=8, extra_dibujo=""):
    return f'''
# ---------- Muestra visual ----------
import matplotlib.pyplot as plt

grupos = df_index.groupby("{titulo_col}")
por_grupo = max(1, {n} // max(1, grupos.ngroups))
muestra = pd.concat([g.sample(min(len(g), por_grupo), random_state=SEED) for _, g in grupos])
muestra = muestra.head({n})
fig, axes = plt.subplots(2, 4, figsize=(18, 6))
for ax, r in zip(axes.ravel(), muestra.itertuples()):
    arr = load_gray(r.path)
    ax.imshow(arr, cmap="gray")
{extra_dibujo}    ax.set_title("%s\\n%s (%dx%d)" % (getattr(r, "{titulo_col}"), r.archivo[:28], arr.shape[0], arr.shape[1]), fontsize=8)
    ax.axis("off")
for ax in axes.ravel()[len(muestra):]:
    ax.axis("off")
plt.suptitle("Verificar: panoramicas dentales en orientacion normal")
plt.tight_layout()
plt.show()
'''


def ds_block(clave, nombre, extra_campos, url_campos):
    return f'''
# ============================================================
# QUE DATASET AUDITAR
# ============================================================
DATASET = "{clave}"

DATASETS = {{
    "{clave}": {{
        "nombre": "{nombre}",
        "region": "mandibula", "modalidad": "radiografia panoramica", "formato": "imagen",
{extra_campos}{url_campos}    }},
}}
DS = DATASETS[DATASET]
'''


# ======================================================================
# 1 — Panoramic Dental X-rays With Segmented Mandibles (Mendeley hxt48yk462)
# ======================================================================
M1_DS = ds_block(
    "mendeley_mandibula_seg",
    "Panoramic Dental X-rays With Segmented Mandibles (Mendeley hxt48yk462)",
    '        "tipo_etiqueta": "segmentacion de mandibula (2 anotadores)",\n',
    '        # Zip completo del dataset (version 2), CC BY-NC 3.0\n'
    '        "url": "https://data.mendeley.com/public-api/zip/hxt48yk462/download/2",\n'
    '        "zip": "ds_mendeley_mandibula_seg.zip",\n'
    '        "dir": "ds_mendeley_mandibula_seg",\n')

M1_DL_MD = '''
## Descarga e indexado del dataset

El zip de Mendeley trae **otro zip adentro** (`DentalPanoramicXrays.zip`) con tres carpetas
de 116 archivos cada una:

- `Images/`: las radiografias panoramicas.
- `Segmentation1/` y `Segmentation2/`: la segmentacion de la mandibula hecha por **dos
  odontologos distintos**, con el mismo nombre de archivo que la imagen.

Las "segmentaciones" no son mascaras binarias: son **la misma radiografia con todo lo que
esta fuera de la mandibula en negro**. Por eso la mascara se obtiene como `valor > 0`.

No hay etiqueta diagnostica: la clase de todas las imagenes es `sin_etiqueta`.
'''

M1_DL = cad.DOWNLOAD_HELPERS + '''

if os.path.isdir(DATA_DIR) and any(os.scandir(DATA_DIR)):
    print("Dataset ya extraido en", DATA_DIR)
else:
    descargar(DS["url"], DS["zip"])
    extraer(DS["zip"], DATA_DIR)
    for root, _, files in os.walk(DATA_DIR):          # zip interno
        for f in files:
            if f.lower().endswith(".zip"):
                p = os.path.join(root, f)
                print("  zip interno:", os.path.relpath(p, DATA_DIR))
                extraer(p, os.path.splitext(p)[0])
mostrar_arbol(DATA_DIR)

rows = []
for root, dirs, files in os.walk(DATA_DIR):
    dirs[:] = sorted(d for d in dirs if _dir_valido(d))
    if os.path.basename(root).lower() != "images":
        continue
    padre = os.path.dirname(root)
    for f in sorted(files):
        if not _es_imagen(f):
            continue
        s1 = os.path.join(padre, "Segmentation1", f)
        s2 = os.path.join(padre, "Segmentation2", f)
        rows.append({"path": os.path.join(root, f), "clase": "sin_etiqueta", "split": "unico",
                     "archivo": f,
                     "seg1": s1 if os.path.exists(s1) else None,
                     "seg2": s2 if os.path.exists(s2) else None})

if not rows:
    raise RuntimeError("No se encontro la carpeta 'Images' (revisar el arbol de arriba).")
df_index = pd.DataFrame(rows).reset_index(drop=True)
print("\\nImagenes indexadas: %d" % len(df_index))
print("Con Segmentation1: %d | con Segmentation2: %d"
      % (df_index["seg1"].notna().sum(), df_index["seg2"].notna().sum()))
'''

M1_SEG_MD = '''
## Acuerdo entre los dos anotadores

Para cada imagen se comparan las dos segmentaciones con el **indice Dice**
(2·|A∩B| / (|A|+|B|)): 1 = identicas, 0 = sin solapamiento. Es la medida estandar de acuerdo
entre segmentaciones y conecta directamente con la **variabilidad inter-observador** que se
caracterizo en el OE1.

Tambien se cuentan los pares **identicos pixel a pixel**: si dos odontologos segmentaron de
forma independiente, que coincidan exactamente es improbable y sugiere que una segmentacion
se copio de la otra.
'''

M1_SEG_CODE = '''
# ---------- Acuerdo entre anotadores (Dice) ----------
def mascara(path):
    return np.asarray(Image.open(path).convert("L")) > 0


dice, identicas, forma_distinta, frac_mandibula = {}, 0, [], {}
con_ambas = df_index[df_index["seg1"].notna() & df_index["seg2"].notna()]
for r in tqdm(con_ambas.itertuples(), total=len(con_ambas), desc="Dice"):
    a1 = np.asarray(Image.open(r.seg1).convert("L"))
    a2 = np.asarray(Image.open(r.seg2).convert("L"))
    if a1.shape != (r.alto, r.ancho) or a2.shape != a1.shape:
        forma_distinta.append("%s (imagen %dx%d, seg1 %dx%d, seg2 %dx%d)"
                              % ((r.archivo, r.alto, r.ancho) + a1.shape + a2.shape))
        continue
    identicas += int(np.array_equal(a1, a2))
    m1, m2 = a1 > 0, a2 > 0
    suma = m1.sum() + m2.sum()
    dice[r.path] = float(2 * (m1 & m2).sum() / suma) if suma else np.nan
    frac_mandibula[r.path] = float(m1.mean())

df_index["dice_anotadores"] = df_index["path"].map(dice)
df_index["fraccion_mandibula"] = df_index["path"].map(frac_mandibula)
df_audit = df_index.copy()
N_SEG_IDENTICAS, N_SEG_FORMA_DISTINTA = identicas, len(forma_distinta)

d = df_index["dice_anotadores"].dropna()
print("Pares comparados: %d" % len(d))
print("Dice medio %.4f | mediana %.4f | minimo %.4f | maximo %.4f" % (d.mean(), d.median(), d.min(), d.max()))
print("Segmentaciones identicas pixel a pixel: %d de %d" % (identicas, len(d)))
print("Segmentaciones con tamano distinto al de la imagen (no se comparan): %d" % len(forma_distinta))
for x in forma_distinta:
    print("   ", x)
print("\\nLas 5 imagenes con MENOR acuerdo:")
print(df_index.nsmallest(5, "dice_anotadores")[["archivo", "dice_anotadores"]].to_string(index=False))
'''

M1_SAMPLE_EXTRA = '''    if isinstance(r.seg1, str) and isinstance(r.seg2, str):
        m1, m2 = mascara(r.seg1), mascara(r.seg2)
        if m1.shape == arr.shape:
            ax.contour(m1, levels=[0.5], colors="r", linewidths=0.7)
            ax.contour(m2, levels=[0.5], colors="c", linewidths=0.7)
'''

M1_REP = '''
    d = df_audit["dice_anotadores"].dropna()
    print("\\nAcuerdo entre los dos anotadores (Dice): medio %.4f | minimo %.4f" % (d.mean(), d.min()))
    print("  Segmentaciones identicas pixel a pixel: %d de %d" % (N_SEG_IDENTICAS, len(d)))
    if N_SEG_FORMA_DISTINTA:
        print("  Segmentaciones de tamano distinto a su imagen (excluidas del Dice): %d" % N_SEG_FORMA_DISTINTA)
    print("  Fraccion de la imagen ocupada por la mandibula: %.1f%% en promedio"
          % (100 * df_audit["fraccion_mandibula"].mean()))
'''

M1_ROW = '''
    fila["dice_medio"] = round(float(df_audit["dice_anotadores"].mean()), 4)
    fila["dice_minimo"] = round(float(df_audit["dice_anotadores"].min()), 4)
    fila["n_seg_identicas"] = int(N_SEG_IDENTICAS)
'''

M1_NOTAS = '''
> **Dataset de segmentacion, sin etiqueta diagnostica.** 116 panoramicas de pacientes desde
> sanos hasta edentulos totales (Noor Medical Imaging Center, Qom, Iran), con la mandibula
> segmentada por dos odontologos. Licencia **CC BY-NC 3.0** (uso no comercial).
'''

# ======================================================================
# 2 — Panoramic Dental Xray Dataset (Mendeley 73n3kz2k4k)
# ======================================================================
M2_DS = ds_block(
    "mendeley_panoramica",
    "Panoramic Dental Xray Dataset (Mendeley 73n3kz2k4k)",
    '        "tipo_etiqueta": "anotacion de dientes (segmentacion / clasificacion)",\n',
    '        # Zip completo del dataset (version 3), CC BY 4.0\n'
    '        "url": "https://data.mendeley.com/public-api/zip/73n3kz2k4k/download/3",\n'
    '        "zip": "ds_mendeley_panoramica.zip",\n'
    '        "dir": "ds_mendeley_panoramica",\n')

M2_DL_MD = '''
## Descarga e indexado del dataset

El zip trae la **parte 1** suelta (107 JPG + `annotations.json` en formato VIA, con la
segmentacion de los dientes) y otras partes comprimidas en **tres archivos .rar**:

| Archivo | Contenido (segun su indice) |
|---|---|
| `secondpanoramicdataset.rar` | 54 JPG |
| `thirdpartpanoramicdataset.rar` | 54 JPG, **mismo tamano y misma carpeta interna** que el anterior |
| `Secondpart.rar` | 60 JPG con nombres de exportacion de Roboflow y particiones train/valid/test |

Cada .rar se extrae **en su propia carpeta**: si se extrajeran juntos, el segundo pisaria al
primero y no se podria detectar si son copias. La columna `split` registra de que parte (y
particion) viene cada imagen, asi que los duplicados entre partes aparecen como grupos que
"cruzan splits".

Se leen tambien las anotaciones (VIA y COCO) para saber cuantas regiones anotadas tiene cada
imagen. No hay etiqueta diagnostica: la clase es `sin_etiqueta`.
'''

M2_DL = cad.DOWNLOAD_HELPERS + '''
import json


def herramienta_rar():
    for h in ("unrar", "7z", "bsdtar"):
        if shutil.which(h):
            return h
    if IN_COLAB:
        print("  instalando unrar...")
        subprocess.run(["apt-get", "-qq", "install", "-y", "unrar"], capture_output=True)
        if shutil.which("unrar"):
            return "unrar"
    raise RuntimeError("No hay herramienta para extraer .rar (unrar, 7z o bsdtar). "
                       "En Colab: !apt-get install -y unrar")


def extraer_rar(rar, destino):
    os.makedirs(destino, exist_ok=True)
    h = herramienta_rar()
    cmd = {"unrar": ["unrar", "x", "-o+", "-inul", rar, destino + os.sep],
           "7z": ["7z", "x", "-y", "-o" + destino, rar],
           "bsdtar": ["bsdtar", "-xf", rar, "-C", destino]}[h]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Fallo la extraccion de %s: %s" % (rar, (r.stderr or r.stdout)[-800:]))
    print("  .rar extraido:", os.path.basename(rar), "->", destino)


if os.path.isdir(DATA_DIR) and any(os.scandir(DATA_DIR)):
    print("Dataset ya extraido en", DATA_DIR)
else:
    descargar(DS["url"], DS["zip"])
    extraer(DS["zip"], DATA_DIR)
    for root, _, files in os.walk(DATA_DIR):
        for f in sorted(files):
            if f.lower().endswith(".rar"):
                p = os.path.join(root, f)
                extraer_rar(p, os.path.join(root, "__rar__" + os.path.splitext(f)[0]))
mostrar_arbol(DATA_DIR, max_dirs=60)

# ---------- Anotaciones: VIA (parte 1) y COCO (Roboflow) ----------
anotaciones = {}   # nombre de archivo -> numero de regiones anotadas
for root, _, files in os.walk(DATA_DIR):
    for f in files:
        if not f.lower().endswith(".json"):
            continue
        try:
            d = json.load(open(os.path.join(root, f), encoding="utf-8"))
        except Exception as e:
            print("  JSON ilegible:", f, repr(e)[:80])
            continue
        if isinstance(d, dict) and "_via_img_metadata" in d:
            for v in d["_via_img_metadata"].values():
                anotaciones[v["filename"]] = anotaciones.get(v["filename"], 0) + len(v.get("regions", []))
        elif isinstance(d, dict) and "images" in d and "annotations" in d:
            nombre_de = {im["id"]: os.path.basename(im["file_name"]) for im in d["images"]}
            for nm in nombre_de.values():
                anotaciones.setdefault(nm, 0)
            for a in d["annotations"]:
                nm = nombre_de.get(a["image_id"])
                if nm:
                    anotaciones[nm] += 1
print("\\nArchivos con anotaciones en algun JSON: %d" % len(anotaciones))

SUBSPLITS = {"train": "train", "valid": "valid", "val": "valid", "test": "test"}
rows = []
for root, dirs, files in os.walk(DATA_DIR):
    dirs[:] = sorted(d for d in dirs if _dir_valido(d))
    for f in sorted(files):
        if not _es_imagen(f):
            continue
        p = os.path.join(root, f)
        partes_ruta = os.path.relpath(p, DATA_DIR).split(os.sep)
        rar = next((x[len("__rar__"):] for x in partes_ruta if x.startswith("__rar__")), None)
        parte = (rar + ".rar") if rar else "parte1_suelta"
        sub = next((SUBSPLITS[x.lower()] for x in partes_ruta[:-1] if x.lower() in SUBSPLITS), None)
        rows.append({"path": p, "clase": "sin_etiqueta",
                     "split": parte + (":" + sub if sub else ""), "parte": parte, "archivo": f,
                     "n_anotaciones": int(anotaciones.get(f, 0))})

df_index = pd.DataFrame(rows).reset_index(drop=True)
print("Imagenes indexadas: %d" % len(df_index))
print(df_index.groupby("split").agg(imagenes=("path", "size"),
                                    con_anotaciones=("n_anotaciones", lambda s: int((s > 0).sum()))))
'''

M2_REP = '''
    print("\\nImagenes por parte del dataset:", df_audit["parte"].value_counts().to_dict())
    print("Imagenes con anotaciones de dientes:", int((df_audit["n_anotaciones"] > 0).sum()))
    if conf:
        cruces = df_audit[df_audit["dup_confirmado"] == 1].groupby("grupo_dup_confirmado")["parte"].apply(
            lambda s: " + ".join(sorted(set(s))))
        cruces = cruces[cruces.str.contains("\\\\+")]
        if len(cruces):
            print("Duplicados confirmados ENTRE PARTES (combinacion de partes: grupos):")
            print("  ", cruces.value_counts().to_dict())
'''

M2_ROW = '''
    fila["n_con_anotaciones"] = int((df_audit["n_anotaciones"] > 0).sum())
'''

M2_NOTAS = '''
> **Dataset de anotacion dental, sin etiqueta diagnostica.** Panoramicas de Tunez tomadas con
> **dos equipos distintos** (Orthoralix 9200 y Dentio III), lo que lo hace util para medir la
> huella del equipo en la armonizacion. Licencia **CC BY 4.0**. La ficha declara 221 imagenes
> en tres partes; la auditoria verifica cuantas son realmente distintas.
'''

# ======================================================================
# 3 — DENTEX (Zenodo 7812323)
# ======================================================================
M3_DS = ds_block(
    "dentex_mandibula",
    "DENTEX - Dental Enumeration and Diagnosis on Panoramic X-rays (Zenodo 7812323)",
    '        "tipo_etiqueta": "deteccion dental (cuadrante / numeracion / diagnostico)",\n',
    '        # Archivos publicados en Zenodo (CC BY 4.0)\n'
    '        "url_train": "https://zenodo.org/api/records/7812323/files/training_data.zip/content",\n'
    '        "url_val": "https://zenodo.org/api/records/7812323/files/validation_data.zip/content",\n'
    '        "dir": "ds_dentex",\n')

M3_CFG = '''
# --- Tamano de la corrida ---
# training_data.zip pesa 10.9 GB (14.7 GB descomprimido); validation_data.zip 150 MB.
# Con INCLUIR_TRAINING = False se audita solo la validacion (50 imagenes), util para probar.
INCLUIR_TRAINING = True
BORRAR_ZIP_TRAS_EXTRAER = True   # libera ~11 GB de disco en Colab
'''

M3_DL_MD = '''
## Descarga e indexado del dataset

DENTEX tiene cinco subconjuntos, cada uno en su carpeta `xrays/`:

| Subconjunto | Imagenes | Anotacion |
|---|---|---|
| `training_data/quadrant` | 693 | cuadrantes |
| `training_data/quadrant_enumeration` | 634 | cuadrantes + numeracion dental |
| `training_data/quadrant-enumeration-disease` | 705 | cuadrantes + numeracion + diagnostico |
| `training_data/unlabelled` | 1571 | sin anotar |
| `validation_data/quadrant_enumeration_disease` | 50 | sin anotacion publicada |

**Los nombres de archivo se repiten entre subconjuntos** (`train_184.png` existe en varios),
porque la numeracion se reinicia en cada uno. La columna `split` registra el subconjunto, asi
que si alguna radiografia estuviera repetida entre subconjuntos aparece como grupo de
duplicados que "cruza splits".

De los JSON (formato COCO) se registra por imagen cuantas anotaciones tiene y, en el
subconjunto de diagnostico, **que diagnosticos aparecen** (caries, caries profunda, lesion
periapical, diente impactado). No hay etiqueta de osteoporosis: la clase es `sin_etiqueta`.
'''

M3_DL = cad.DOWNLOAD_HELPERS + '''
import json

zips = [("validation_data", DS["url_val"], "ds_dentex_val.zip")]
if INCLUIR_TRAINING:
    zips.insert(0, ("training_data", DS["url_train"], "ds_dentex_train.zip"))

for carpeta, url, zp in zips:
    if os.path.isdir(os.path.join(DATA_DIR, carpeta)):
        print("Ya extraido:", carpeta)
        continue
    descargar(url, zp)
    extraer(zp, DATA_DIR)
    if BORRAR_ZIP_TRAS_EXTRAER:
        os.remove(zp)
mostrar_arbol(DATA_DIR)

# ---------- Anotaciones COCO por subconjunto ----------
anot = {}   # (subconjunto, archivo) -> (n_anotaciones, diagnosticos)
for root, _, files in os.walk(DATA_DIR):
    for f in files:
        if not f.lower().endswith(".json"):
            continue
        d = json.load(open(os.path.join(root, f), encoding="utf-8"))
        sub = os.path.basename(root)
        nombre_de = {im["id"]: im["file_name"] for im in d["images"]}
        diag_de = {c["id"]: c["name"] for c in d.get("categories_3", [])}
        conteo, diags = {}, {}
        for a in d["annotations"]:
            nm = nombre_de.get(a["image_id"])
            conteo[nm] = conteo.get(nm, 0) + 1
            if "category_id_3" in a and a["category_id_3"] in diag_de:
                diags.setdefault(nm, set()).add(diag_de[a["category_id_3"]])
        for nm in nombre_de.values():
            anot[(sub, nm)] = (conteo.get(nm, 0), ";".join(sorted(diags.get(nm, []))))
        print("  %-45s imagenes %4d | anotaciones %6d" % (os.path.join(sub, f), len(nombre_de), len(d["annotations"])))

rows = []
for root, dirs, files in os.walk(DATA_DIR):
    dirs[:] = sorted(d for d in dirs if _dir_valido(d))
    if os.path.basename(root) != "xrays":
        continue
    sub = os.path.basename(os.path.dirname(root))
    top = os.path.relpath(root, DATA_DIR).split(os.sep)[0]
    for f in sorted(files):
        if not _es_imagen(f):
            continue
        n_a, dg = anot.get((sub, f), (0, ""))
        rows.append({"path": os.path.join(root, f), "clase": "sin_etiqueta",
                     "split": "%s:%s" % (top.replace("_data", ""), sub), "subconjunto": sub,
                     "archivo": f, "n_anotaciones": n_a, "diagnosticos": dg})

df_index = pd.DataFrame(rows).reset_index(drop=True)
print("\\nImagenes indexadas: %d" % len(df_index))
print(df_index.groupby("split").agg(imagenes=("path", "size"),
                                    con_anotaciones=("n_anotaciones", lambda s: int((s > 0).sum()))))
'''

M3_REP = '''
    print("\\nImagenes por subconjunto:", df_audit["split"].value_counts().to_dict())
    dg = df_audit.loc[df_audit["diagnosticos"].fillna("") != "", "diagnosticos"].str.split(";").explode()
    if len(dg):
        print("Diagnosticos (imagenes que tienen cada uno):", dg.value_counts().to_dict())
    if conf:
        cruces = df_audit[df_audit["dup_confirmado"] == 1].groupby("grupo_dup_confirmado")["split"].apply(
            lambda s: " + ".join(sorted(set(s))))
        cruces = cruces[cruces.str.contains("\\\\+")]
        print("Grupos de duplicados confirmados ENTRE subconjuntos: %d" % len(cruces))
        if len(cruces):
            print("  ", cruces.value_counts().head(10).to_dict())
'''

M3_ROW = '''
    fila["n_con_anotaciones"] = int((df_audit["n_anotaciones"] > 0).sum())
'''

M3_NOTAS = '''
> **Dataset de deteccion dental, sin etiqueta de osteoporosis.** Panoramicas de **tres
> instituciones con equipos y protocolos distintos**, de pacientes de 12 anos en adelante
> (desafio MICCAI 2023). Licencia **CC BY 4.0**.
'''


SPECS = {
    1: dict(fuente="Panoramic Dental X-rays With Segmented Mandibles, Mendeley Data hxt48yk462 (CC BY-NC 3.0)",
            etiquetas="segmentacion de la mandibula por dos odontologos. Sin etiqueta diagnostica (`sin_etiqueta`).",
            notas=M1_NOTAS, tiempo="Descarga unos 325 MB; tarda unos minutos.",
            ds=M1_DS, cfg="", dl_md=M1_DL_MD, dl=M1_DL,
            post=[md(M1_SEG_MD), code(M1_SEG_CODE), md(SAMPLE_MD),
                  code(sample_code("split", extra_dibujo=M1_SAMPLE_EXTRA))],
            rep=M1_REP, row=M1_ROW),
    2: dict(fuente="Panoramic Dental Xray Dataset, Mendeley Data 73n3kz2k4k (CC BY 4.0)",
            etiquetas="anotacion de dientes (no diagnostica, `sin_etiqueta`).",
            notas=M2_NOTAS, tiempo="Descarga unos 80 MB; tarda pocos minutos.",
            ds=M2_DS, cfg="", dl_md=M2_DL_MD, dl=M2_DL,
            post=[md(SAMPLE_MD), code(sample_code("parte"))],
            rep=M2_REP, row=M2_ROW),
    3: dict(fuente="DENTEX, Zenodo 7812323 (CC BY 4.0)",
            etiquetas="deteccion dental por cuadrante, numeracion y diagnostico (no de osteoporosis, `sin_etiqueta`).",
            notas=M3_NOTAS,
            tiempo="Descarga unos 11 GB y audita unas 3 600 imagenes grandes: cuenta con 30 a 45 minutos.",
            ds=M3_DS, cfg=M3_CFG, dl_md=M3_DL_MD, dl=M3_DL,
            post=[md(SAMPLE_MD), code(sample_code("split"))],
            rep=M3_REP, row=M3_ROW),
}


def build(n):
    s = SPECS[n]
    cells = [
        md(intro(n, s["fuente"], s["etiquetas"], s["notas"], s["tiempo"])),
        md("## Configuracion\n\nTodo lo ajustable esta en esta celda."),
        code(cad.common_config(s["ds"], s["cfg"]).replace(
            "(rodilla + cadera + mandibula)", "(rodilla + cadera + mandibula)")),
        md("## Instalacion e imports\n\nSolo lo necesario para la auditoria: no usa GPU, modelos ni embeddings."),
        code(cad.INSTALL),
        code(cad.IMPORTS),
        md(s["dl_md"]),
        code(s["dl"]),
        md(cad.AUDIT_MD),
        code(cad.AUDIT_CODE),
        md(cad.DUP_MD),
        code(cad.DUP_CODE),
        *s["post"],
        code(cad.report_code(s["rep"], s["row"])),
        md(cad.EXPORT_MD),
        code(cad.EXPORT),
    ]
    tpl = json.load(open(cad.TEMPLATE, encoding="utf-8"))
    nb = {"nbformat": tpl["nbformat"], "nbformat_minor": tpl["nbformat_minor"],
          "metadata": copy.deepcopy(tpl.get("metadata", {})), "cells": cells}
    nb["metadata"].pop("widgets", None)
    colab = nb["metadata"].get("colab")
    if isinstance(colab, dict):
        colab["name"] = "auditoriaDatasetMandibula%d.ipynb" % n
        colab.pop("provenance", None)
    out = os.path.join(ROOT, "auditoriaDatasetMandibula%d.ipynb" % n)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("Escrito", out, "(%d celdas)" % len(cells))


if __name__ == "__main__":
    for n in [int(x) for x in (sys.argv[1:] or ["1", "2", "3"])]:
        build(n)
