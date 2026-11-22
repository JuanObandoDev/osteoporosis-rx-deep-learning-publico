"""Genera notebooks/oe2_fase2_preparacion_datos/corpusV3.ipynb."""
import sys
import nbformat as nbf

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Corpus v3: exclusión de placas pediátricas, con material metálico y sin la región

**Objetivo específico 2 · Fase 2 — corrección de la población (actividades 5 a 9 aplicadas al corpus v2).**

Parte del corpus v2 y de la revisión imagen por imagen (`corpus/v3/revision_v3.csv`; criterios en
`criterios_revision_v3.md`). La decisión final de cada imagen es la del investigador (`clasif_revisor`) si la confirmó y,
si no, la primera clasificación (`clasif_claude`). Se excluye todo lo que no quede como `adulto`.

Reglas: no entran imágenes nuevas (la deduplicación del v2 se hereda); se conservan las particiones del v2 (quitar
imágenes no crea fuga) y se verifica que ningún grupo quede en dos particiones; se recalculan los pesos de muestreo
de entrenamiento por clase y fuente; zips, SHA-256 de archivos e imágenes, ficha, versión y CHANGELOG. **El v2 no se
modifica.** Variables opcionales: `V3_SALIDA` (carpeta de salida, para pruebas) y `V3_CONFIRMACIONES` (CSV exportado
por la herramienta de revisión).
""")

code(r"""
import os, sys, io, json, glob, shutil, string, zipfile, hashlib, datetime
import numpy as np, pandas as pd


def buscar_raiz():
    for c in ["%s:\\%s" % (l, s) for l in string.ascii_uppercase[3:] for s in ("Mi unidad", "My Drive")]:
        if os.path.exists(os.path.join(c, "tesis_corpus", "v2")):
            return c
    raise FileNotFoundError("No se encontro tesis_corpus/v2")


RAIZ = buscar_raiz()
V2 = os.path.join(RAIZ, "tesis_corpus", "v2")
V3 = os.environ.get("V3_SALIDA") or os.path.join(RAIZ, "tesis_corpus", "v3")
REPO = os.path.abspath(os.path.join(os.getcwd(), "..", "..")) if os.path.basename(os.getcwd()) == "oe2_fase2_preparacion_datos" \
    else os.environ.get("TESIS_REPO", os.getcwd())
REV = os.path.join(REPO, "corpus", "v3", "revision_v3.csv")
CONF = os.environ.get("V3_CONFIRMACIONES") or os.path.join(REPO, "corpus", "v3", "confirmaciones_v3.csv")
os.makedirs(V3, exist_ok=True)
assert os.path.abspath(V3) != os.path.abspath(V2)
print("v2:", V2, "| v3:", V3, "| revision:", REV)
""")

code(r"""
# ---------- Decisión final por imagen ----------
R = pd.read_csv(REV, dtype=str)
if os.path.exists(CONF):
    K = pd.read_csv(CONF, dtype=str).drop_duplicates("id", keep="last").set_index("id")
    for c in ("clasif_revisor", "revisor", "fecha_revision"):
        R[c] = R["id"].map(K[c]).fillna(R[c].fillna(""))
    R.to_csv(REV, index=False)
R = R.fillna("")
R["clasif_final"] = np.where(R["clasif_revisor"] != "", R["clasif_revisor"], R["clasif_claude"])
pend = int(((R["revisar"] == "True") & (R["clasif_revisor"] == "")).sum())
PROVISIONAL = pend > 0
print("Confirmadas por el revisor:", int((R["clasif_revisor"] != "").sum()), "| pendientes:", pend,
      "-> PROVISIONAL" if PROVISIONAL else "")
print(pd.crosstab([R["dataset"]], R["clasif_final"]).to_string())
""")

code(r"""
# ---------- Corpus v3 ----------
C2 = pd.read_csv(os.path.join(V2, "corpus_v2.csv"), dtype=str)
clave = C2["dataset"] + "::" + C2["path"]
excl = set(R.loc[R["clasif_final"] != "adulto", "dataset"] + "::" + R.loc[R["clasif_final"] != "adulto", "path"])
assert excl <= set(clave)
C3 = C2[~clave.isin(excl)].reset_index(drop=True)
print("v2:", len(C2), "| excluidas:", len(excl), "| v3:", len(C3))

# FracAtlas: si alguna particion queda con menos de 5 fracturas, se reparticiona FracAtlas (70/15/15 por grupo,
# estratificado por etiqueta, semilla 42); las demas fuentes conservan las particiones del v2
REPART_FA = False
fa = C3["tarea"] == "fractura_fracatlas"
nf = C3[fa & (C3["etiqueta"] == "fracturada")]["particion"].value_counts()
if nf.reindex(["entrenamiento", "validacion", "prueba"], fill_value=0).min() < 5:
    REPART_FA = True
    G = C3[fa].groupby("grupo_particion")["etiqueta"].agg(lambda e: "fracturada" if (e == "fracturada").any() else "no_fracturada")
    rng = np.random.default_rng(42); nueva = {}
    for e in sorted(G.unique()):
        gs = np.array(sorted(G[G == e].index)); rng.shuffle(gs)
        n = len(gs); a1, a2 = int(round(0.70 * n)), int(round(0.85 * n))
        nueva.update({g: p for g, p in zip(gs, ["entrenamiento"] * a1 + ["validacion"] * (a2 - a1) + ["prueba"] * (n - a2))})
    C3.loc[fa, "particion"] = C3.loc[fa, "grupo_particion"].map(nueva)
print("FracAtlas reparticionado:", REPART_FA)

# pesos de entrenamiento: por clase y, dentro de cada clase, por fuente (media 1 dentro de cada tarea)
for t in ["osteoporosis_rodilla", "fractura_fracatlas", "fractura_pelvixnet", "lesion_mandibula"]:
    m = (C3["tarea"] == t) & (C3["particion"] == "entrenamiento")
    s = C3[m]
    w = np.zeros(len(s))
    k = s["etiqueta"].nunique()
    for e in s["etiqueta"].unique():
        me = (s["etiqueta"] == e).values
        fs = s.loc[me, "dataset"].unique()
        for f in fs:
            mf = me & (s["dataset"] == f).values
            w[mf] = 1.0 / (k * len(fs) * mf.sum())
    C3.loc[m, "peso_muestreo"] = (w * len(s)).astype(str)

# verificaciones
g = C3.groupby("grupo_particion")["particion"].nunique()
assert (g == 1).all(), "grupos en dos particiones"
assert set(C3["particion"]) <= set(C2["particion"])
tab = pd.crosstab([C3["region"], C3["clase_unificada"]], C3["particion"])
print(tab.to_string())
fa = C3[C3["tarea"] == "fractura_fracatlas"]
print("FracAtlas fracturas por particion:", fa[fa["etiqueta"] == "fracturada"]["particion"].value_counts().to_dict())
assert (tab.drop(columns=[c for c in tab.columns if c == "prueba_externa"]) > 0).all().all(), "alguna clase quedo vacia en una particion"
C3.to_csv(os.path.join(V3, "corpus_v3.csv"), index=False)
""")

code(r"""
# ---------- Zips (las imágenes son las del v2; se copian solo las conservadas) ----------
quedan = set(C3["ruta_armonizada"].str.replace("\\", "/", regex=False))
for reg in ("rodilla", "cadera", "mandibula"):
    with zipfile.ZipFile(os.path.join(V2, "corpus_%s.zip" % reg)) as zi, \
         zipfile.ZipFile(os.path.join(V3, "corpus_%s.zip" % reg), "w", zipfile.ZIP_STORED) as zo:
        n = 0
        for it in zi.infolist():
            if it.filename in quedan:
                zo.writestr(it, zi.read(it.filename)); n += 1
    print(reg, n)
for f in ("parametros_armonizacion.json", "politica_aumento.json", "aumento.py", "cargar_corpus.py"):
    shutil.copy(os.path.join(V2, f), os.path.join(V3, f))
""")

code(r"""
# ---------- Sumas SHA-256, versión, registro de cambios y ficha ----------
def sha(b): return hashlib.sha256(b).hexdigest()
def sha_f(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

ARCH = ["corpus_v3.csv", "corpus_rodilla.zip", "corpus_cadera.zip", "corpus_mandibula.zip", "parametros_armonizacion.json",
        "politica_aumento.json", "aumento.py", "cargar_corpus.py"]
filas = [(a, "archivo", os.path.getsize(os.path.join(V3, a)), sha_f(os.path.join(V3, a))) for a in ARCH]
for reg in ("rodilla", "cadera", "mandibula"):
    zn = "corpus_%s.zip" % reg
    with zipfile.ZipFile(os.path.join(V3, zn)) as z:
        for n in sorted(z.namelist()):
            b = z.read(n); filas.append(("%s::%s" % (zn, n), "imagen", len(b), sha(b)))
ck = pd.DataFrame(filas, columns=["archivo", "tipo", "bytes", "sha256"])
assert (ck["tipo"] == "imagen").sum() == len(C3)
ck.to_csv(os.path.join(V3, "checksums_v3.csv"), index=False)

motivos = R[R["clasif_final"] != "adulto"].groupby(["dataset", "clasif_final"]).size()
excl_tab = {"%s|%s" % k: int(v) for k, v in motivos.items()}
version = {"version": "v3", "fecha": datetime.date.today().isoformat(), "semilla": 42, "base": "v2",
           "provisional": PROVISIONAL, "notebooks": {"corpusV3.ipynb": "este notebook"},
           "cambios": {"exclusion": "placas pediatricas, dudosas, con material metalico u osteosintesis y sin la region evaluada",
                       "revision": "primera clasificacion visual (Claude) y confirmacion del investigador de las marcadas",
                       "particiones": "las del v2" + ("; FracAtlas reparticionado 70/15/15 por grupo (menos de 5 fracturas en una particion)" if REPART_FA else ""), "pesos": "recalculados por clase y fuente en entrenamiento"},
           "excluidas": excl_tab, "conteos": {"imagenes": len(C3), "por_particion": C3["particion"].value_counts().to_dict(),
           "clase_unificada": {"%s|%s" % k: int(v) for k, v in C3.groupby(["region", "clase_unificada"]).size().items()}},
           "checksums_sha256": sha_f(os.path.join(V3, "checksums_v3.csv"))}
json.dump(version, open(os.path.join(V3, "version_v3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

ent = ("## v3 — %s\n- Se excluyen %d radiografias tras la revision imagen por imagen (criterios_revision_v3.md): %s.\n"
       "- Particiones del v2 conservadas%s; pesos de entrenamiento recalculados; v2 sin cambios.\n\n"
       % (version["fecha"], len(excl), "; ".join("%s %s" % (k, v) for k, v in excl_tab.items()),
          "" if not REPART_FA else " salvo FracAtlas, reparticionado 70/15/15 por grupo"))
cl = open(os.path.join(V2, "CHANGELOG.md"), encoding="utf-8").read()
open(os.path.join(V3, "CHANGELOG.md"), "w", encoding="utf-8").write(cl.replace("\n\n", "\n\n" + ent, 1))
le = open(os.path.join(V2, "LEEME_corpus_v2.md"), encoding="utf-8").read()
cab = ("# Corpus v3 — radiografias de rodilla, cadera y mandibula\n\nVersion v3 (%s, base: v2). Igual al v2 salvo la "
       "exclusion de %d radiografias que no corresponden a la poblacion adulta o a la region evaluada (placas pediatricas "
       "y dudosas, con material metalico u osteosintesis, o sin la region). Criterios en criterios_revision_v3.md y decision "
       "por imagen en revision_v3.csv.\n\n%s\n\n---\n(Ficha del v2 a continuacion; los conteos vigentes estan en "
       "version_v3.json.)\n\n" % (version["fecha"], len(excl), "```\n" + tab.to_string() + "\n```"))
open(os.path.join(V3, "LEEME_corpus_v3.md"), "w", encoding="utf-8").write(cab + le.split("\n", 1)[1])
print(json.dumps(version["conteos"]["por_particion"]), "| provisional:", PROVISIONAL)
""")

code(r"""
# ---------- Verificación con la función de carga y copia de la documentación al repositorio ----------
sys.path.insert(0, V3)
from cargar_corpus import verificar, cargar_corpus
p = verificar(V3, verificar_imagenes=True)
assert not p, p[:5]
df, info = cargar_corpus(V3)
print("Version", info["version"]["version"], "verificada:", len(df), "imagenes, sumas correctas y sin fuga")
if not os.environ.get("V3_SALIDA"):
    for f in ("LEEME_corpus_v3.md", "version_v3.json", "CHANGELOG.md", "cargar_corpus.py"):
        shutil.copy(os.path.join(V3, f), os.path.join(REPO, "corpus", "v3", f))
""")

nbf.write(nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}}), sys.argv[1])
print("ok")
