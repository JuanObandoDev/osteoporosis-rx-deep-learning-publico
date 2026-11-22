"""Genera notebooks/oe2_fase2_preparacion_datos/corpusV3.ipynb: corpus v3 con etiquetas por capa del pipeline
(capa 1 anomalia, capa 2 region, capa 3 hallazgo). Reemplaza la version anterior del notebook, que excluia las placas
marcadas (queda en el historial de git, scripts/08_corpus_v3). Uso: python build_corpus_v3.py <salida.ipynb>"""
import sys
import nbformat as nbf

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Corpus v3: etiquetas por capa del pipeline

**Objetivo específico 2 · Fase 3 — Actividad 13, tercera iteración (formación del pipeline), paso 2.**

Parte del corpus v2 (sin modificarlo), de la revisión de la población imagen por imagen (`corpus/v3/revision_v3.csv`,
criterios en `criterios_revision_v3.md`) y de las fuentes nuevas que pasaron por A1–A6 (`fuentesNuevasA1A6`: Emory MRKR
y FracAtlas original, manifiesto `a5_manifiesto_fuentes_nuevas.csv`). Cada imagen revisada recibe tres etiquetas:

| Columna | Valores | Quién la tiene |
|---|---|---|
| `etiqueta_capa1` | `valida` / `anomalia` | las 2 997 del modelo unificado y las 1 779 nuevas |
| `etiqueta_capa2` | `rodilla` / `cadera` / `mandibula` / `otra` | solo las válidas |
| `etiqueta_capa3` | clase unificada (`normal`, `osteopenia`, `osteoporosis`, `fractura`, `lesion`) y `hallazgo_capa3` (0/1) | solo las válidas de las tres regiones con etiqueta de hallazgo |

Reglas:
- **Anomalía** = pediátrica, dudosa o con material metálico (osteosíntesis o prótesis). Una placa pediátrica con fractura
  es anomalía y no entra a la capa 3. Las placas sin la región evaluada (`region`) son válidas de **otra región**.
- **Entrada de las capas 1 y 2** (`ruta_capas12`): G0 + I0 (lado mayor 1 024, mín-máx) para todas las regiones, porque la
  región todavía no se conoce. Rodilla, cadera y las fuentes nuevas ya están así; para mandíbula se genera G0 + I0 desde
  las panorámicas originales de Cluj-Napoca. La capa 3 usa la cadena de cada región (`ruta_armonizada`).
- **Particiones**: las del v2 para lo que ya existía (FracAtlas se reparticiona si la capa 3 queda con menos de 5
  fracturas en alguna partición); las fuentes nuevas, 70/15/15 por grupo (paciente en MRKR), estratificado por fuente,
  región y anomalía. Prueba y prueba externa quedan reservadas para el OE3.
- **Balance**: no se descartan imágenes; pesos de muestreo jerárquicos en entrenamiento, con media 1 en cada capa:
  capa 1 clase → región → fuente; capa 2 región → fuente; capa 3 región → clase → fuente.

Variables opcionales: `V3_SALIDA` (carpeta de salida, para pruebas), `V3_CONFIRMACIONES` (CSV de la herramienta de
revisión) y `A1A6_DIR` (salidas de fuentesNuevasA1A6).
""")

code(r"""
import os, sys, io, json, glob, shutil, string, zipfile, hashlib, datetime
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from PIL import Image
import matplotlib.pyplot as plt

SEMILLA, LADO_BASE = 42, 1024


def buscar_raiz():
    for c in ["%s:\\%s" % (l, s) for l in string.ascii_uppercase[3:] for s in ("Mi unidad", "My Drive")]:
        if os.path.exists(os.path.join(c, "tesis_corpus", "v2")):
            return c
    raise FileNotFoundError("No se encontro tesis_corpus/v2")


RAIZ = buscar_raiz()
V2 = os.path.join(RAIZ, "tesis_corpus", "v2")
V3 = os.environ.get("V3_SALIDA") or os.path.join(RAIZ, "tesis_corpus", "v3")
A1A6 = os.environ.get("A1A6_DIR") or r"C:\tesis_datos\anomalia\a1a6"
ANOM = os.path.dirname(A1A6)
CLUJ = r"C:\tesis_datos\cluj_zenodo\extraido"
REPO = os.path.abspath(os.path.join(os.getcwd(), "..", "..")) if os.path.basename(os.getcwd()) == "oe2_fase2_preparacion_datos" \
    else os.environ.get("TESIS_REPO", os.getcwd())
REV = os.path.join(REPO, "corpus", "v3", "revision_v3.csv")
CONF = os.environ.get("V3_CONFIRMACIONES") or os.path.join(REPO, "corpus", "v3", "confirmaciones_v3.csv")
FIG = os.path.join(V3, "figuras")
os.makedirs(FIG, exist_ok=True)
assert os.path.abspath(V3) != os.path.abspath(V2)
print("v2:", V2, "| v3:", V3, "| fuentes nuevas:", A1A6)
""")

md("## Decisión final de la revisión de la población")
code(r"""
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
print(pd.crosstab(R["dataset"], R["clasif_final"]).to_string())
""")

md("## Etiquetas por capa sobre el corpus v2")
code(r"""
ANOMALIAS = {"pediatrico", "dudoso", "metal"}
C2 = pd.read_csv(os.path.join(V2, "corpus_v2.csv"), dtype=str)
clave = C2["dataset"] + "::" + C2["path"]
cf = clave.map(dict(zip(R["dataset"] + "::" + R["path"], R["clasif_final"]))).fillna("")
assert (cf != "").sum() == len(R) == 2997
V = C2.copy()
V["origen"] = "v2"
V["etiqueta_capa1"] = np.where(cf.isin(ANOMALIAS), "anomalia", np.where(cf != "", "valida", ""))
V["tipo_anomalia"] = np.where(V["etiqueta_capa1"] == "anomalia", cf, "")
V["etiqueta_capa2"] = np.where(V["etiqueta_capa1"] == "valida", np.where(cf == "region", "otra", V["region"]), "")
V["region_pipeline"] = np.where(cf == "region", "otra", np.where(cf != "", V["region"], ""))
con3 = (V["etiqueta_capa2"].isin(["rodilla", "cadera", "mandibula"])) & V["clase_unificada"].notna()
V["etiqueta_capa3"] = np.where(con3, V["clase_unificada"].fillna(""), "")
V["hallazgo_capa3"] = np.where(con3, np.where(V["clase_unificada"] == "normal", "0", "1"), "")
# entrada de las capas 1 y 2: G0 + I0 (en mandibula se genera desde el original)
V["ruta_capas12"] = np.where(V["etiqueta_capa1"] == "", "",
                             np.where(V["region"] == "mandibula",
                                      "mandibula_g0i0/" + V["dataset"] + "/" + V["ruta_armonizada"].str.split("/").str[-1],
                                      V["ruta_armonizada"]))
print(pd.crosstab([V["region"], V["dataset"]], V["etiqueta_capa1"].replace("", "(sin capa)")).to_string())
""")

md("## Fuentes nuevas (MRKR y FracAtlas original)")
code(r"""
M = pd.read_csv(os.path.join(A1A6, "a5_manifiesto_fuentes_nuevas.csv"), dtype=str)
M = M[M["decision"] == "conservar"].reset_index(drop=True)
assert len(M) == 1779
ra = M["ruta_armonizada"].str.replace("\\", "/", regex=False)
N = pd.DataFrame({
    "dataset": M["dataset"], "region": np.where(M["region_capa2"] == "rodilla", "rodilla", "otra"),
    "path": [os.path.relpath(p, ANOM).replace("\\", "/") for p in M["path"]],
    "ruta_armonizada": ra, "tarea": "capas_1_2",
    "etiqueta": np.where(M["anomalia"] == "1", "anomalia", "valida"),
    "grupo_particion": M["grupo_particion"], "origen": "fuentes_nuevas",
    "etiqueta_capa1": np.where(M["anomalia"] == "1", "anomalia", "valida"),
    "tipo_anomalia": M["tipo_anomalia"].fillna(""),
    "region_pipeline": M["region_capa2"], "etiqueta_capa3": "", "hallazgo_capa3": "", "ruta_capas12": ra})
N["etiqueta_capa2"] = np.where(N["etiqueta_capa1"] == "valida", N["region_pipeline"], "")
assert not set(N["grupo_particion"]) & set(V["grupo_particion"])

# particion 70/15/15 por grupo, estratificada por fuente, region y anomalia
estr = N["dataset"] + "|" + N["region_pipeline"] + "|" + N["etiqueta_capa1"]
G = estr.groupby(N["grupo_particion"]).agg(lambda e: sorted(e)[0])
rng = np.random.default_rng(SEMILLA); part = {}
for e in sorted(G.unique()):
    gs = np.array(sorted(G[G == e].index)); rng.shuffle(gs)
    n = len(gs); a1, a2 = int(round(0.70 * n)), int(round(0.85 * n))
    part.update(zip(gs, ["entrenamiento"] * a1 + ["validacion"] * (a2 - a1) + ["prueba"] * (n - a2)))
N["particion"] = N["grupo_particion"].map(part)
print(pd.crosstab([N["dataset"], N["region_pipeline"], N["etiqueta_capa1"]], N["particion"]).to_string())
""")

md("## Corpus v3, reparto de FracAtlas y pesos por capa")
code(r"""
C3 = pd.concat([V, N], ignore_index=True)

# FracAtlas (cadera): si la capa 3 queda con menos de 5 fracturas en alguna particion, se reparticiona 70/15/15 por
# grupo, estratificado por capa 1 y clase de la capa 3; las demas fuentes del v2 conservan sus particiones
fa = C3["dataset"] == "fracatlas_cadera"
nf = C3[fa & (C3["etiqueta_capa3"] == "fractura")]["particion"].value_counts()
print("FracAtlas, fracturas de la capa 3 por particion (v2):", nf.to_dict())
REPART_FA = bool(nf.reindex(["entrenamiento", "validacion", "prueba"], fill_value=0).min() < 5)
if REPART_FA:
    e = C3.loc[fa, "etiqueta_capa1"] + "|" + C3.loc[fa, "etiqueta_capa3"]
    G = e.groupby(C3.loc[fa, "grupo_particion"]).agg(lambda x: sorted(x)[0])
    rng = np.random.default_rng(SEMILLA); nueva = {}
    for k in sorted(G.unique()):
        gs = np.array(sorted(G[G == k].index)); rng.shuffle(gs)
        n = len(gs); a1, a2 = int(round(0.70 * n)), int(round(0.85 * n))
        nueva.update(zip(gs, ["entrenamiento"] * a1 + ["validacion"] * (a2 - a1) + ["prueba"] * (n - a2)))
    C3.loc[fa, "particion"] = C3.loc[fa, "grupo_particion"].map(nueva)
print("FracAtlas reparticionado:", REPART_FA)


def pesos_jerarquicos(s, niveles):
    # cada nivel reparte su parte en partes iguales entre sus valores; media 1 sobre el conjunto
    w = pd.Series(0.0, index=s.index)

    def rec(idx, k, parte):
        if k == len(niveles):
            w[idx] = parte / len(idx); return
        grupos = s.loc[idx].groupby(niveles[k]).groups
        for ii in grupos.values():
            rec(ii, k + 1, parte / len(grupos))
    rec(s.index, 0, 1.0)
    return w * len(s)


ent = C3["particion"] == "entrenamiento"
NIVELES = {"capa1": ["etiqueta_capa1", "region_pipeline", "dataset"],
           "capa2": ["etiqueta_capa2", "dataset"],
           "capa3": ["region", "etiqueta_capa3", "dataset"]}
for capa, niv in NIVELES.items():
    m = ent & (C3["etiqueta_" + capa] != "")
    C3["peso_" + capa] = ""
    C3.loc[m, "peso_" + capa] = pesos_jerarquicos(C3[m], niv).round(6).astype(str)

# verificaciones
g = C3.groupby("grupo_particion")["particion"].nunique()
assert (g == 1).all(), "grupos en dos particiones"
assert C3["ruta_armonizada"].is_unique and C3[C3["ruta_capas12"] != ""]["ruta_capas12"].is_unique
TAB = {}
for capa, col, filas in (("capa1", "etiqueta_capa1", ["region_pipeline", "etiqueta_capa1"]),
                         ("capa2", "etiqueta_capa2", ["etiqueta_capa2", "dataset"]),
                         ("capa3", "etiqueta_capa3", ["region", "etiqueta_capa3"])):
    s = C3[C3[col] != ""]
    TAB[capa] = pd.crosstab([s[f] for f in filas], s["particion"]).reindex(
        columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0)
    print("\n" + capa.upper()); print(TAB[capa].to_string())
for capa in ("capa1", "capa3"):
    t = TAB[capa][["entrenamiento", "validacion", "prueba"]]
    assert (t > 0).all().all(), "alguna clase quedo vacia en una particion (%s)" % capa
t2 = C3[C3["etiqueta_capa2"] != ""].groupby(["etiqueta_capa2", "particion"]).size().unstack()
assert (t2[["entrenamiento", "validacion", "prueba"]] > 0).all().all()
C3.to_csv(os.path.join(V3, "corpus_v3.csv"), index=False)
print("\nv3:", len(C3), "imagenes | con etiquetas de pipeline:", int((C3["etiqueta_capa1"] != "").sum()))
""")

md("## Imágenes y zips")
code(r"""
def reducir(a, lado):
    h, w = a.shape
    f = lado / max(h, w)
    if f >= 1:
        return a
    return np.asarray(Image.fromarray(a, mode="F").resize((max(1, round(w * f)), max(1, round(h * f))), Image.BILINEAR), np.float32)


def g0i0_png(ruta):
    a = np.asarray(Image.open(ruta).convert("L"), dtype=np.float32)
    a = reducir(a, LADO_BASE)
    u8 = (np.clip((a - a.min()) / max(a.max() - a.min(), 1e-8), 0, 1) * 255).astype(np.uint8)
    b = io.BytesIO(); Image.fromarray(u8).save(b, format="PNG", optimize=True)
    return b.getvalue()


MAND = C3[(C3["region"] == "mandibula") & (C3["ruta_capas12"] != "")]
with ThreadPoolExecutor(8) as ex:
    mand_png = dict(zip(MAND["ruta_capas12"], ex.map(g0i0_png, [os.path.join(CLUJ, p) for p in MAND["path"]])))
nuevas = {r: open(os.path.join(A1A6, "armonizadas", r), "rb").read() for r in N["ruta_armonizada"]}

for reg in ("rodilla", "cadera", "mandibula", "otra"):
    extra = {r: b for r, b in list(nuevas.items()) + list(mand_png.items()) if r.split("/")[0] in (reg, reg + "_g0i0")}
    with zipfile.ZipFile(os.path.join(V3, "corpus_%s.zip" % reg), "w", zipfile.ZIP_STORED) as zo:
        n = 0
        if reg != "otra":
            with zipfile.ZipFile(os.path.join(V2, "corpus_%s.zip" % reg)) as zi:
                for it in zi.infolist():
                    zo.writestr(it, zi.read(it.filename)); n += 1
        for r, b in sorted(extra.items()):
            zo.writestr(r, b)
    print(reg, "| del v2:", n, "| nuevas:", len(extra))

par = json.load(open(os.path.join(V2, "parametros_armonizacion.json"), encoding="utf-8"))
par["version"] = "v3"
par["capas_1_2"] = {"geometria": "G0", "intensidad": "I0", "rellenar_a_cuadrado": False, "columna": "ruta_capas12",
                    "nota": "misma entrada para todas las regiones; la region aun no se conoce"}
par["regiones"]["otra"] = {"geometria": "G0", "intensidad": "I0", "rellenar_a_cuadrado": False}
par["conversion_dicom"] = "min-max sobre el rango del DICOM (I0); MONOCHROME1 invertido (A6 de fuentesNuevasA1A6)"
json.dump(par, open(os.path.join(V3, "parametros_armonizacion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for f in ("politica_aumento.json", "aumento.py"):
    shutil.copy(os.path.join(V2, f), os.path.join(V3, f))
cc = open(os.path.join(V2, "cargar_corpus.py"), encoding="utf-8").read()
cc = cc.replace('    df["peso_muestreo"] = pd.to_numeric(df["peso_muestreo"])\n',
                '    for c in [c for c in df.columns if c.startswith("peso_")]:\n        df[c] = pd.to_numeric(df[c])\n')
assert 'startswith("peso_")' in cc
open(os.path.join(V3, "cargar_corpus.py"), "w", encoding="utf-8").write(cc)
""")

md("## Muestra por capa")
code(r"""
filas = [("capa 1 · válida", C3["etiqueta_capa1"] == "valida"), ("capa 1 · anomalía", C3["etiqueta_capa1"] == "anomalia")] + \
        [("capa 2 · " + r, C3["etiqueta_capa2"] == r) for r in ("rodilla", "cadera", "mandibula", "otra")]
k = 6
fig, ax = plt.subplots(len(filas), k, figsize=(2.1 * k, 2.3 * len(filas)))
zs = {reg: zipfile.ZipFile(os.path.join(V3, "corpus_%s.zip" % reg)) for reg in ("rodilla", "cadera", "mandibula", "otra")}
for i, (nombre, m) in enumerate(filas):
    s = C3[m].sample(k, random_state=SEMILLA)
    for j, r in enumerate(s.itertuples()):
        z = zs["mandibula" if r.ruta_capas12.startswith("mandibula") else r.ruta_capas12.split("/")[0]]
        ax[i, j].imshow(Image.open(io.BytesIO(z.read(r.ruta_capas12))), cmap="gray"); ax[i, j].axis("off")
        ax[i, j].set_title(r.dataset + ("\n" + r.tipo_anomalia if r.tipo_anomalia else ""), fontsize=7)
    ax[i, 0].text(-0.15, 0.5, nombre, transform=ax[i, 0].transAxes, rotation=90, va="center", ha="right", fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(FIG, "v3_muestra_capas.png"), dpi=130, bbox_inches="tight"); plt.show()

fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for a, capa in zip(ax, ("capa1", "capa2", "capa3")):
    t = TAB[capa].copy(); t.index = [" · ".join(i) if isinstance(i, tuple) else i for i in t.index]
    t.plot.barh(stacked=True, ax=a, legend=a is ax[0], width=0.8)
    a.set_title(capa.replace("capa", "Capa ")); a.invert_yaxis(); a.set_xlabel("imágenes")
plt.tight_layout(); plt.savefig(os.path.join(FIG, "v3_conteos_capas.png"), dpi=130, bbox_inches="tight"); plt.show()
""")

md("## Sumas SHA-256, versión, registro de cambios y ficha")
code(r"""
def sha(b): return hashlib.sha256(b).hexdigest()
def sha_f(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

ZIPS = ["corpus_%s.zip" % r for r in ("rodilla", "cadera", "mandibula", "otra")]
ARCH = ["corpus_v3.csv"] + ZIPS + ["parametros_armonizacion.json", "politica_aumento.json", "aumento.py", "cargar_corpus.py"]
filas = [(a, "archivo", os.path.getsize(os.path.join(V3, a)), sha_f(os.path.join(V3, a))) for a in ARCH]
for zn in ZIPS:
    with zipfile.ZipFile(os.path.join(V3, zn)) as z:
        for n in sorted(z.namelist()):
            b = z.read(n); filas.append(("%s::%s" % (zn, n), "imagen", len(b), sha(b)))
ck = pd.DataFrame(filas, columns=["archivo", "tipo", "bytes", "sha256"])
assert (ck["tipo"] == "imagen").sum() == len(C3) + len(mand_png)
ck.to_csv(os.path.join(V3, "checksums_v3.csv"), index=False)

conteo = lambda capa: {" | ".join(i) if isinstance(i, tuple) else i: {p: int(v) for p, v in f.items()} for i, f in TAB[capa].iterrows()}
version = {"version": "v3", "fecha": datetime.date.today().isoformat(), "semilla": SEMILLA, "base": "v2",
           "provisional": PROVISIONAL, "notebooks": {"fuentesNuevasA1A6.ipynb": "A1-A6 de MRKR y FracAtlas original",
                                                     "corpusV3.ipynb": "este notebook"},
           "cambios": {"etiquetas": "etiqueta_capa1 (valida/anomalia), etiqueta_capa2 (region u otra), etiqueta_capa3 y hallazgo_capa3",
                       "anomalia": "pediatrica, dudosa o con material metalico (revision de la poblacion); las placas sin la region evaluada son 'otra' region",
                       "fuentes_nuevas": "Emory MRKR (rodilla, adultos, artroplastia/osteosintesis/metal y validas) y FracAtlas original (mano, hombro, pierna)",
                       "entrada_capas_1_2": "ruta_capas12: G0+I0 en todas las regiones (mandibula generada desde los originales de Cluj)",
                       "particiones": "las del v2; fuentes nuevas 70/15/15 por grupo" + ("; FracAtlas reparticionado 70/15/15 por grupo (menos de 5 fracturas en la capa 3)" if REPART_FA else ""),
                       "pesos": "peso_capa1 (clase-region-fuente), peso_capa2 (region-fuente), peso_capa3 (region-clase-fuente), media 1 en entrenamiento"},
           "conteos": {"imagenes": len(C3), "con_etiquetas_pipeline": int((C3["etiqueta_capa1"] != "").sum()),
                       "por_particion": C3["particion"].value_counts().to_dict(),
                       "capa1": conteo("capa1"), "capa2": conteo("capa2"), "capa3": conteo("capa3")},
           "checksums_sha256": sha_f(os.path.join(V3, "checksums_v3.csv"))}
json.dump(version, open(os.path.join(V3, "version_v3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

n1 = C3["etiqueta_capa1"].value_counts()
ent_cl = ("## v3 — %s\n- Etiquetas por capa del pipeline (capa 1 anomalia, capa 2 region, capa 3 hallazgo) sobre las %d "
          "imagenes revisadas del v2 y %d de fuentes nuevas (Emory MRKR, FracAtlas original): %d validas y %d anomalias.\n"
          "- Las placas pediatricas, dudosas o con metal pasan a ser anomalia; las que no muestran la region, 'otra' region.\n"
          "- Entrada comun de las capas 1 y 2 (G0+I0, columna ruta_capas12); en mandibula se agrega la version G0+I0.\n"
          "- Particiones del v2 conservadas%s; fuentes nuevas 70/15/15 por grupo; pesos por capa; v2 sin cambios.%s\n\n"
          % (version["fecha"], len(R), len(N), n1.get("valida", 0), n1.get("anomalia", 0),
             " salvo FracAtlas, reparticionado" if REPART_FA else "",
             "\n- PROVISIONAL: faltan confirmaciones del revisor." if PROVISIONAL else ""))
cl = open(os.path.join(V2, "CHANGELOG.md"), encoding="utf-8").read()
open(os.path.join(V3, "CHANGELOG.md"), "w", encoding="utf-8").write(cl.replace("\n\n", "\n\n" + ent_cl, 1))
le = open(os.path.join(V2, "LEEME_corpus_v2.md"), encoding="utf-8").read()
tablas = "\n\n".join("%s\n```\n%s\n```" % (c.replace("capa", "Capa "), TAB[c].to_string()) for c in ("capa1", "capa2", "capa3"))
cab = ("# Corpus v3 — radiografias de rodilla, cadera, mandibula y otras regiones\n\nVersion v3 (%s, base: v2). Igual al v2 "
       "mas las fuentes nuevas (Emory MRKR y FracAtlas original) y las columnas del pipeline de tres capas:\n\n"
       "- `etiqueta_capa1`: valida / anomalia (pediatrica, dudosa o con material metalico); `tipo_anomalia`.\n"
       "- `etiqueta_capa2`: rodilla / cadera / mandibula / otra (solo validas); `region_pipeline` para todas.\n"
       "- `etiqueta_capa3` (clase unificada) y `hallazgo_capa3` (0 normal / 1 hallazgo): solo validas con etiqueta de hallazgo.\n"
       "- `ruta_capas12`: imagen de entrada de las capas 1 y 2 (G0+I0 en todas las regiones); `ruta_armonizada`: la de la capa 3.\n"
       "- `peso_capa1`, `peso_capa2`, `peso_capa3`: pesos de muestreo en entrenamiento.\n\n"
       "Las filas sin `etiqueta_capa1` son las del v2 que no se revisaron (KL de Kaggle, DENTEX, etc.) y no entran al "
       "pipeline. Criterios de anomalia en criterios_revision_v3.md.%s\n\n%s\n\n---\n(Ficha del v2 a continuacion; los "
       "conteos vigentes estan en version_v3.json.)\n\n"
       % (version["fecha"], "\n\n**Provisional:** faltan confirmaciones del revisor." if PROVISIONAL else "", tablas))
open(os.path.join(V3, "LEEME_corpus_v3.md"), "w", encoding="utf-8").write(cab + le.split("\n", 1)[1])
print(json.dumps(version["conteos"]["por_particion"]), "| provisional:", PROVISIONAL)
""")

md("## Verificación con la función de carga y copia de la documentación al repositorio")
code(r"""
sys.path.insert(0, V3)
import importlib, cargar_corpus as cc_mod
importlib.reload(cc_mod)
p = cc_mod.verificar(V3, verificar_imagenes=True)
assert not p, p[:5]
df, info = cc_mod.cargar_corpus(V3)
for capa in ("capa1", "capa2", "capa3"):
    w = df.loc[df["peso_" + capa].notna(), "peso_" + capa]
    print(capa, "| entrenamiento:", len(w), "| media del peso: %.3f" % w.mean())
print("Version", info["version"]["version"], "verificada:", len(df), "imagenes, sumas correctas y sin fuga")
if not os.environ.get("V3_SALIDA"):
    for f in ("LEEME_corpus_v3.md", "version_v3.json", "CHANGELOG.md", "cargar_corpus.py"):
        shutil.copy(os.path.join(V3, f), os.path.join(REPO, "corpus", "v3", f))
""")

nbf.write(nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}}), sys.argv[1])
print("ok")
