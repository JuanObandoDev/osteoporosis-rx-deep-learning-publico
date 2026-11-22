"""Genera corpusV2.ipynb: corpus v2 = corpus v1 + dataset complementario de mandibula (Cluj-Napoca)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Corpus v2: corpus v1 + mandibula de Cluj-Napoca

**Objetivo especifico 2 · Fase 2 — nueva version del corpus (actividades 7 y 9 aplicadas al dataset
complementario).**

- El corpus v1 se conserva igual: mismas imagenes, mismas particiones y pesos.
- Se agrega Cluj-Napoca (Zenodo 15487430), ya auditado, deduplicado y evaluado en `complementoMandibulaCluj`,
  con la tarea `lesion_mandibula`: **normal** (sin hallazgos patologicos, sin dispositivos quirurgicos u ortodonticos y
  **sin implantes**) frente a **lesion** (periodontitis apical o reabsorcion osea).
- Particiones de Cluj: 70 / 15 / 15 por grupo de particion, estratificadas por etiqueta; las panoramicas de otras
  clinicas (validacion externa del dataset original) son la **prueba externa** de mandibula. Las particiones
  originales del dataset no se usan porque tienen copias repartidas entre ellas.
- Armonizacion de mandibula de la A6 (ROI dental + z-score de la fuente, ajustado solo con el entrenamiento nuevo).
- Pesos de muestreo clase x fuente solo en entrenamiento. El corpus queda **desbalanceado** a proposito: el
  desbalance se maneja con el muestreo ponderado y con metricas para datos desbalanceados.
- Nueva columna `clase_unificada` (normal, osteopenia, osteoporosis, fractura, lesion) para el modelo unificado.
- Version nueva en `tesis_corpus/v2/` (la carpeta v1 no se modifica), con sumas SHA-256, ficha y registro de cambios.
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys
SEED = 42
VERSION = "v2"
RAIZ = r"G:\Mi unidad"
V1 = os.path.join(RAIZ, "tesis_corpus", "v1")
V2 = os.path.join(RAIZ, "tesis_corpus", VERSION)
CLUJ = os.path.join(RAIZ, "tesis_complemento", "cluj")
CLUJ_BASE = r"C:\tesis_datos\cluj_trabajo\base"             # imagenes de trabajo de Cluj (lado mayor 1024)
LOCAL = r"C:\tesis_datos\tesis_corpus_v2_trabajo"
DS = "cluj_mandibula"
TAREA = "lesion_mandibula"
PROPORCION = {"entrenamiento": 0.70, "validacion": 0.15, "prueba": 0.15}
for d in (V2, LOCAL):
    os.makedirs(d, exist_ok=True)
''')

code(r'''
import io, json, shutil, hashlib, zipfile, datetime
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
import matplotlib.pyplot as plt
''')

md(r"""
## 1. Cluj: seleccion, particiones y pesos
""")

code(r'''
M = pd.read_csv(os.path.join(CLUJ, "manifiesto_cluj.csv"), dtype=str)
M["con_implante"] = M["clases"].fillna("").str.split(";").apply(lambda l: "Implant" in l)
M.loc[(M["decision"] == "conservar") & (M["etiqueta"] == "normal") & M["con_implante"], "decision"] = "excluir (normal con implantes)"
K = M[M["decision"] == "conservar"].reset_index(drop=True)
print(M["decision"].value_counts().to_string())

# Particiones por grupo: un grupo con alguna imagen de otras clinicas va completo a la prueba externa
grupo_ext = set(K.loc[K["split_original"] == "externa", "grupo_particion"])
rng = np.random.default_rng(SEED)
asig = {g: "prueba_externa" for g in grupo_ext}
G = K[~K["grupo_particion"].isin(grupo_ext)].groupby("grupo_particion")["etiqueta"].first()
for etq in sorted(G.unique()):
    gs = list(G[G == etq].index)
    rng.shuffle(gs)
    n = len(gs)
    n_tr, n_va = int(round(PROPORCION["entrenamiento"] * n)), int(round(PROPORCION["validacion"] * n))
    for i, g in enumerate(gs):
        asig[g] = "entrenamiento" if i < n_tr else ("validacion" if i < n_tr + n_va else "prueba")
K["particion"] = K["grupo_particion"].map(asig)
assert K.groupby("grupo_particion")["particion"].nunique().max() == 1
tr = K["particion"] == "entrenamiento"
cnt = K[tr]["etiqueta"].value_counts()
K["peso_muestreo"] = np.where(tr, tr.sum() / (len(cnt) * K["etiqueta"].map(cnt)), np.nan)
print(pd.crosstab(K["etiqueta"], K["particion"], margins=True))
''')

md(r"""
## 2. Armonizacion de Cluj (cadena de mandibula de la Actividad 6)
""")

code(r'''
def norm01(a):
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / (hi - lo + 1e-8), 0, 1)


def mascara_contenido(a):
    an = norm01(a)
    return (an > 0.03) & (an < 0.99)


def recorte_contenido(a, margen=0.01):
    m = mascara_contenido(a)
    filas = np.where(m.mean(axis=1) > 0.05)[0]
    cols = np.where(m.mean(axis=0) > 0.05)[0]
    h, w = a.shape
    if len(filas) < 2 or len(cols) < 2:
        return a, True
    y0, y1, x0, x1 = filas[0], filas[-1] + 1, cols[0], cols[-1] + 1
    if (y1 - y0) * (x1 - x0) < 0.2 * h * w:
        return a, True
    dy, dx = int(margen * h), int(margen * w)
    return a[max(0, y0 - dy):min(h, y1 + dy), max(0, x0 - dx):min(w, x1 + dx)], False


def roi_mandibula(a):
    a, _ = recorte_contenido(a)
    h, w = a.shape
    return a[int(0.15 * h):int(0.95 * h), int(0.2 * w):int(0.8 * w)]


def a_cuadrado(u8):
    h, w = u8.shape
    s = max(h, w)
    out = np.zeros((s, s), dtype=np.uint8)
    out[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = u8
    return out


def base(clave):
    return np.load(os.path.join(CLUJ_BASE, hashlib.md5(clave.encode()).hexdigest() + ".npy"))


s, s2, n = 0.0, 0.0, 0
for c in tqdm(K.loc[tr, "clave"], desc="z-score (entrenamiento v2)"):
    a = roi_mandibula(base(c))
    v = a[mascara_contenido(a)].astype(np.float64)
    s, s2, n = s + v.sum(), s2 + (v ** 2).sum(), n + v.size
ZS = (float(s / n), float(np.sqrt(max(s2 / n - (s / n) ** 2, 0)) + 1e-8))
print("z-score de Cluj con el entrenamiento de v2: media %.2f, desvio %.2f" % ZS)

K["ruta_armonizada"] = ["mandibula/%s/%s.png" % (DS, hashlib.md5(c.encode()).hexdigest()[:16]) for c in K["clave"]]
for c, r in tqdm(list(zip(K["clave"], K["ruta_armonizada"])), desc="armonizar"):
    dst = os.path.join(LOCAL, *r.split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    a = roi_mandibula(base(c))
    z = np.clip((a - ZS[0]) / ZS[1], -3, 3)
    Image.fromarray(a_cuadrado(((z + 3) / 6 * 255).astype(np.uint8))).save(dst, optimize=True)
''')

md(r"""
## 3. Tabla del corpus v2 y clase unificada
""")

code(r'''
C1 = pd.read_csv(os.path.join(V1, "corpus_v1.csv"), dtype=str)
nuevas = pd.DataFrame({"dataset": DS, "region": "mandibula", "path": K["path"], "ruta_armonizada": K["ruta_armonizada"],
                       "tarea": TAREA, "etiqueta": K["etiqueta"], "grupo_particion": K["grupo_particion"],
                       "particion": K["particion"], "peso_muestreo": K["peso_muestreo"].map(lambda v: "" if pd.isna(v) else repr(float(v))),
                       "split_original": K["split_original"]})
C2 = pd.concat([C1, nuevas], ignore_index=True)
UNI = {"osteoporosis_rodilla": lambda e: e,
       "fractura_fracatlas": lambda e: "fractura" if e == "fracturada" else "normal",
       "fractura_pelvixnet": lambda e: "normal" if e == "normal" else "fractura",
       "lesion_mandibula": lambda e: e}
C2["clase_unificada"] = [UNI[t](e) if t in UNI else "" for t, e in zip(C2["tarea"], C2["etiqueta"])]
assert C2.groupby("grupo_particion")["particion"].nunique().max() == 1, "fuga"
assert (C2["dataset"] + "::" + C2["path"]).is_unique
C2.to_csv(os.path.join(V2, "corpus_%s.csv" % VERSION), index=False)
U = C2[C2["clase_unificada"] != ""]
print(pd.crosstab([U["region"], U["clase_unificada"]], U["particion"], margins=True))
''')

md(r"""
## 4. Archivos de la version v2
""")

code(r'''
# Zips: rodilla y cadera iguales a v1; mandibula = v1 + Cluj
for reg in ("rodilla", "cadera"):
    shutil.copy(os.path.join(V1, "corpus_%s.zip" % reg), os.path.join(V2, "corpus_%s.zip" % reg))
zl = os.path.join(LOCAL, "corpus_mandibula.zip")
with zipfile.ZipFile(os.path.join(V1, "corpus_mandibula.zip")) as zin, zipfile.ZipFile(zl, "w", zipfile.ZIP_STORED) as zout:
    for it in tqdm(zin.infolist(), desc="mandibula v1"):
        zout.writestr(it, zin.read(it.filename))
    for r in K["ruta_armonizada"]:
        zout.write(os.path.join(LOCAL, *r.split("/")), r)
shutil.copy(zl, os.path.join(V2, "corpus_mandibula.zip"))

P = json.load(open(os.path.join(V1, "parametros_armonizacion.json"), encoding="utf-8"))
P["version"] = VERSION
P["regiones"]["mandibula"]["zscore_por_fuente"][DS] = list(ZS)
json.dump(P, open(os.path.join(V2, "parametros_armonizacion.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
PA = json.load(open(os.path.join(V1, "politica_aumento.json"), encoding="utf-8"))
PA["version"] = VERSION
json.dump(PA, open(os.path.join(V2, "politica_aumento.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
for f in ("aumento.py", "cargar_corpus.py"):
    shutil.copy(os.path.join(V1, f), os.path.join(V2, f))
print(sorted(os.listdir(V2)))
''')

code(r'''
# Sumas SHA-256: archivos e imagenes (rodilla, cadera y mandibula de v1 se toman de checksums_v1; Cluj se calcula)
def sha_archivo(p, bloque=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for t in iter(lambda: f.read(bloque), b""):
            h.update(t)
    return h.hexdigest()


ck1 = pd.read_csv(os.path.join(V1, "checksums_v1.csv"))
img = ck1[ck1["tipo"] == "imagen"].copy()
filas = []
with zipfile.ZipFile(os.path.join(V2, "corpus_mandibula.zip")) as z:
    for r in tqdm(K["ruta_armonizada"], desc="sumas Cluj"):
        b = z.read(r)
        filas.append({"archivo": "corpus_mandibula.zip::" + r, "tipo": "imagen", "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()})
img = pd.concat([img, pd.DataFrame(filas)], ignore_index=True)
DATOS = ["corpus_%s.csv" % VERSION, "corpus_rodilla.zip", "corpus_cadera.zip", "corpus_mandibula.zip",
         "parametros_armonizacion.json", "politica_aumento.json", "aumento.py", "cargar_corpus.py"]
arch = pd.DataFrame([{"archivo": f, "tipo": "archivo", "bytes": os.path.getsize(os.path.join(V2, f)),
                      "sha256": sha_archivo(os.path.join(V2, f))} for f in tqdm(DATOS, desc="sumas archivos")])
CK = pd.concat([arch, img], ignore_index=True)
CK.to_csv(os.path.join(V2, "checksums_%s.csv" % VERSION), index=False)
print("archivos: %d | imagenes: %d" % ((CK.tipo == "archivo").sum(), (CK.tipo == "imagen").sum()))
''')

code(r'''
# Ficha de version, registro de cambios y ficha del corpus
V = {"version": VERSION, "fecha": datetime.date.today().isoformat(), "semilla": SEED, "base": "v1",
     "notebooks": {"complementoMandibulaCluj.ipynb": "auditoria, exploratorio, deduplicacion y armonizacion de Cluj",
                   "corpusV2.ipynb": "este notebook"},
     "cambios": {"dataset_nuevo": "Cluj-Napoca (Zenodo 15487430, CC BY 4.0, uso no comercial)",
                 "tarea_nueva": "%s: normal (sin hallazgos patologicos, dispositivos ni implantes) vs lesion (periodontitis apical o reabsorcion osea)" % TAREA,
                 "particiones_cluj": "70 / 15 / 15 por grupo, estratificada por etiqueta; otras clinicas = prueba externa",
                 "columna_nueva": "clase_unificada (normal, osteopenia, osteoporosis, fractura, lesion)",
                 "balance": "desbalanceado; pesos clase x fuente en entrenamiento y metricas para datos desbalanceados"},
     "zscore_cluj": ZS,
     "conteos": {"imagenes": int(len(C2)), "por_particion": C2["particion"].value_counts().to_dict(),
                 "por_tarea": C2["tarea"].value_counts().to_dict(),
                 "lesion_mandibula": pd.crosstab(nuevas["etiqueta"], nuevas["particion"]).to_dict()},
     "checksums_sha256": sha_archivo(os.path.join(V2, "checksums_%s.csv" % VERSION))}
json.dump(V, open(os.path.join(V2, "version_%s.json" % VERSION), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

cl = open(os.path.join(V1, "CHANGELOG.md"), encoding="utf-8").read().rstrip("\n")
cl = cl.replace("# Registro de cambios del corpus\n", "# Registro de cambios del corpus\n\n## %s — %s\n"
                "- Se agrega el dataset complementario de mandibula Cluj-Napoca (Zenodo 15487430): %d panoramicas\n"
                "  (%d con lesion, %d normales), tarea %s, auditado, deduplicado (sin copias del corpus v1) y armonizado\n"
                "  con la cadena de mandibula de la Actividad 6. Las panoramicas de otras clinicas son la prueba externa.\n"
                "- Nueva columna clase_unificada (normal, osteopenia, osteoporosis, fractura, lesion).\n"
                "- El resto del corpus v1 no cambia (imagenes, particiones y pesos).\n" % (
                    VERSION, V["fecha"], len(K), (K.etiqueta == "lesion").sum(), (K.etiqueta == "normal").sum(), TAREA), 1)
open(os.path.join(V2, "CHANGELOG.md"), "w", encoding="utf-8").write(cl + "\n")

le = open(os.path.join(V1, "LEEME_corpus_v1.md"), encoding="utf-8").read()
tab = pd.crosstab(nuevas["etiqueta"], nuevas["particion"]).reindex(columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0)
cambios = ("## 0. Cambios respecto de v1\n"
           "Version %s (%s). Se agrega el dataset complementario de mandibula **Cluj-Napoca** (Departamento de Cirugia\n"
           "Maxilofacial y Radiologia, Universidad de Medicina y Farmacia Iuliu Hatieganu; Zenodo 15487430; CC BY 4.0 con\n"
           "acuerdo de uso solo no comercial) con la tarea `%s`:\n\n"
           "- **normal**: sin hallazgos patologicos, sin dispositivos quirurgicos u ortodonticos y sin implantes (puede tener\n"
           "  obturaciones, coronas o endodoncias);\n- **lesion**: periodontitis apical o reabsorcion osea.\n\n"
           "| etiqueta | entrenamiento | validacion | prueba | prueba_externa |\n|---|---|---|---|---|\n" % (VERSION, V["fecha"], TAREA)
           + "".join("| %s | %d | %d | %d | %d |\n" % (e, *tab.loc[e].tolist()) for e in tab.index)
           + "\nNueva columna `clase_unificada` (normal, osteopenia, osteoporosis, fractura, lesion) para el modelo unificado.\n"
             "El resto del corpus v1 no cambia. Total: %d imagenes.\n\n" % len(C2))
le = le.replace("# Corpus v1 —", "# Corpus %s —" % VERSION, 1).replace("Version v1, 2026-10-09.", "Version %s, %s (base: v1)." % (VERSION, V["fecha"]), 1)
le = le.replace("## 1. Motivacion", cambios + "## 1. Motivacion", 1)
fila_dentex = [l for l in le.splitlines() if l.startswith("| Mandibula | DENTEX")][0]
le = le.replace(fila_dentex, fila_dentex + "\n| Mandibula | Panoramic radiography dataset, 14 classes (Cluj-Napoca) | Zenodo 15487430 | "
                "10.5281/zenodo.15487430 | CC BY 4.0 (acuerdo de uso no comercial) | Universidad de Medicina y Farmacia Iuliu Hatieganu, Cluj-Napoca |", 1)
le = le.replace("## 7. Mantenimiento y versionado", "- Mandibula (Cluj): solo 67 panoramicas normales de pacientes distintos (desbalance de ~1 a 13 con las\n"
                "  lesiones); \"normal\" significa sin hallazgos patologicos, no boca intacta. El dataset original tenia copias\n"
                "  repartidas entre sus particiones, por eso se reparticiono por grupo.\n\n## 7. Mantenimiento y versionado", 1)
open(os.path.join(V2, "LEEME_corpus_%s.md" % VERSION), "w", encoding="utf-8").write(le)
print(open(os.path.join(V2, "CHANGELOG.md"), encoding="utf-8").read())
''')

md(r"""
## 5. Verificacion
""")

code(r'''
sys.path.insert(0, V2)
import importlib
import cargar_corpus as cc
importlib.reload(cc)
df, info = cc.cargar_corpus(V2, verificar_imagenes=True)
print("Version", info["version"]["version"], "verificada:", len(df), "imagenes, sumas de archivos e imagenes correctas, sin fuga")
d2, _ = cc.cargar_corpus(V2, tarea=TAREA)
print(pd.crosstab(d2["etiqueta"], d2["particion"]))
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
                                       "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
