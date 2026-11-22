"""Actualiza las auditorias de rodilla: duplicados por correlacion entre todos los pares,
fila completa en la tabla comparativa y (Zenodo) trazabilidad por nombre y formato."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD_CORR = r'''## Duplicados por correlacion de pixeles (todos los pares)

El hash de 8x8 falla en las dos direcciones:

- **sobrecuenta**: en imagenes muy parecidas entre si (recortes estandarizados de rodilla) dos
  radiografias **distintas** pueden compartir hash;
- **subcuenta**: una copia con un recorte o un cambio de brillo leve puede tener otro hash, y
  entonces la deduplicacion por hash la deja pasar.

Por eso se compara **cada imagen contra todas las demas** (no solo dentro de los grupos de hash)
con miniaturas de 64x64 normalizadas y las 8 rotaciones y espejos. Dos imagenes son
**duplicado confirmado** si su correlacion es de al menos 0,97, el mismo umbral usado en el
resto de las auditorias; las de 0,92 a 0,97 se cuentan como **casi-duplicados**, sin fusionarlas.
Los duplicados confirmados se unen en grupos (componentes conexas), que son los que usa el
analisis exploratorio para que dos copias de la misma radiografia nunca queden una en
entrenamiento y otra en prueba.

Limitacion conocida: las copias **rotadas en angulos arbitrarios** (no multiplos de 90 grados)
bajan mucho la correlacion y no se detectan con este metodo.'''

CODE_CORR = r'''# ---------- Duplicados por correlacion de pixeles, entre TODOS los pares ----------
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

UMBRAL_DUPLICADO = 0.97   # mismo umbral que en las demas auditorias
UMBRAL_CASI = 0.92
LADO_FIRMA = 64
BLOQUE = 512              # filas por bloque: limita la memoria


def firma(arr, lado=LADO_FIRMA):
    """Miniatura normalizada (media 0, desvio 1)."""
    small = np.asarray(Image.fromarray(to_uint8(arr)).resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    return (small - small.mean()) / (small.std() + 1e-6)


FIRMAS = np.stack([firma(load_gray(p)) for p in tqdm(df_index["path"], desc="Firmas")])
n_img = len(FIRMAS)
PLANAS = FIRMAS.reshape(n_img, -1)
filas_dup, cols_dup = [], []
casi = np.zeros(n_img, dtype=bool)
for i0 in tqdm(range(0, n_img, BLOQUE), desc="Correlacion"):
    i1 = min(i0 + BLOQUE, n_img)
    blq = FIRMAS[i0:i1]
    S = np.full((i1 - i0, n_img), -1.0, dtype=np.float32)
    for k in range(4):
        r = np.rot90(blq, k, axes=(1, 2))
        for v in (r, r[:, :, ::-1]):
            np.maximum(S, v.reshape(len(v), -1) @ PLANAS.T / PLANAS.shape[1], out=S)
    S[np.arange(i1 - i0), np.arange(i0, i1)] = -1.0      # sin comparar cada imagen consigo misma
    a, b = np.nonzero(S >= UMBRAL_DUPLICADO)
    filas_dup.append(a + i0)
    cols_dup.append(b)
    casi[i0:i1] = ((S >= UMBRAL_CASI) & (S < UMBRAL_DUPLICADO)).any(axis=1)

filas_dup, cols_dup = np.concatenate(filas_dup), np.concatenate(cols_dup)
grafo = coo_matrix((np.ones(len(filas_dup)), (filas_dup, cols_dup)), shape=(n_img, n_img))
_, grupo = connected_components(grafo, directed=False)
df_index["grupo_dup_confirmado"] = grupo
tam_grupo = df_index.groupby("grupo_dup_confirmado")["path"].transform("size")
df_index["dup_confirmado"] = (tam_grupo > 1).astype(int)
df_index["casi_duplicado"] = (casi & (df_index["dup_confirmado"] == 0)).astype(int)
N_CASI_DUPLICADOS = int(df_index["casi_duplicado"].sum())
df_audit = df_index.copy()

g_conf = df_index.groupby("grupo_dup_confirmado")
print("Imagenes en grupos de hash canonico:          %d" % int(df_index.duplicated("hash_canonico", keep=False).sum()))
print("Imagenes en grupos de duplicados CONFIRMADOS: %d" % int(df_index["dup_confirmado"].sum()))
print("Imagenes unicas confirmadas: %d de %d" % (df_index["grupo_dup_confirmado"].nunique(), n_img))
print("Grupo confirmado mas grande: %d imagenes (si es muy grande, el umbral encadena imagenes distintas)"
      % int(tam_grupo.max()))
print("Grupos confirmados que cruzan CLASES: %d (%d imagenes)"
      % (int((g_conf["clase"].nunique() > 1).sum()),
         int(df_index[df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1].shape[0])))
print("Grupos confirmados que cruzan SPLITS: %d" % int((g_conf["split"].nunique() > 1).sum()))
print("Casi-duplicados (correlacion %.2f-%.2f, no fusionados): %d" % (UMBRAL_CASI, UMBRAL_DUPLICADO, N_CASI_DUPLICADOS))
mixtos = df_index[df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1]
if len(mixtos):
    comb = mixtos.groupby("grupo_dup_confirmado")["clase"].apply(lambda s: " + ".join(sorted(set(map(str, s)))))
    print("\nLa MISMA radiografia con etiquetas distintas (combinaciones):")
    print(comb.value_counts().to_string())'''

CODE_COMP = r'''# ---------- Fila de este dataset en la tabla comparativa (reemplaza la anterior) ----------
DATASET_ID = globals().get("DATASET", "zenodo_rodilla")
_DS = globals().get("DS", {"nombre": "Knee Osteoporosis (Zenodo 20053147)", "region": "rodilla",
                          "modalidad": "radiografia", "formato": "imagen"})
COMPARATIVA_CSV = globals().get("COMPARATIVA_CSV", os.path.join(CACHE_DIR, "auditoria_comparativa.csv"))
_n = len(df_audit)
_tam = df_audit.groupby(["alto", "ancho"]).size().sort_values(ascending=False)
_gc = df_audit.groupby("grupo_dup_confirmado")
fila_comp = {
    "dataset": DATASET_ID,
    "nombre": _DS.get("nombre", "?"),
    "region": _DS.get("region", "rodilla"),
    "modalidad": _DS.get("modalidad", "radiografia"),
    "formato": _DS.get("formato", "imagen"),
    "n_imagenes": _n,
    "n_unicas": int(df_audit["hash_canonico"].nunique()),
    "dup_exacto_pct": round(100 * df_audit.duplicated("hash_exacto", keep=False).mean(), 1),
    "dup_canonico_pct": round(100 * df_audit.duplicated("hash_canonico", keep=False).mean(), 1),
    "grupos_cruzan_clases": int((df_audit.groupby("hash_canonico")["clase"].nunique() > 1).sum()),
    "grupos_cruzan_splits": int((df_audit.groupby("hash_canonico")["split"].nunique() > 1).sum()),
    "dup_confirmado_pct": round(100 * df_audit["dup_confirmado"].mean(), 1),
    "n_unicas_confirmadas": int(df_audit["grupo_dup_confirmado"].nunique()),
    "grupos_confirmados_cruzan_clases": int((_gc["clase"].nunique() > 1).sum()),
    "grupos_confirmados_cruzan_splits": int((_gc["split"].nunique() > 1).sum()),
    "casi_duplicados": N_CASI_DUPLICADOS,
    "n_tamanos": int(len(_tam)),
    "tamano_mas_comun": "%dx%d" % _tam.index[0],
    "brillo_medio": round(float(df_audit["brillo_medio"].mean()), 1),
}
if os.path.exists(COMPARATIVA_CSV):
    df_comp = pd.read_csv(COMPARATIVA_CSV)
    df_comp = df_comp[df_comp["dataset"] != DATASET_ID]
else:
    df_comp = pd.DataFrame()
df_comp = pd.concat([df_comp, pd.DataFrame([fila_comp])], ignore_index=True)
df_comp.to_csv(COMPARATIVA_CSV, index=False)
cols_comp = [c for c in ["dataset", "region", "n_imagenes", "n_unicas", "n_unicas_confirmadas",
                         "dup_canonico_pct", "dup_confirmado_pct", "grupos_confirmados_cruzan_clases",
                         "n_tamanos", "tamano_mas_comun"] if c in df_comp.columns]
print("COMPARATIVA DE DATASETS AUDITADOS (fila de %s actualizada)" % DATASET_ID)
print(df_comp[cols_comp].to_string(index=False))
print("\nGuardada en:", COMPARATIVA_CSV)'''

MD_TRAZ = r'''## Trazabilidad por nombre y formato de archivo

Los nombres de archivo de este dataset siguen dos convenciones distintas (`N26_aug_2.jpeg` y
`Normal 624_aug_0.jpeg`) y los archivos vienen en formatos distintos (jpg, jpeg, JPEG, png). Si la
convencion o el formato cambian segun la clase, las clases vienen de fuentes o procesos distintos:
es un factor de confusion de procedencia, independiente de la anatomia.

Tambien se verifica si el numero del nombre identifica a la radiografia de origen: si fuera asi,
las copias con el mismo numero deberian caer en el mismo grupo de duplicados confirmados.'''

CODE_TRAZ = r'''# ---------- Trazabilidad por nombre y formato de archivo ----------
_m = df_index["archivo"].str.extract(
    r"^(?:(N|OP|OS)|(Normal|Osteopenia|Osteoporosis) )(\d+)(?:_aug_(\d+))?\.(\w+)$")
df_index["familia_nombre"] = np.where(_m[0].notna(), "corta (N/OP/OS)",
                                      np.where(_m[1].notna(), "larga (Clase N)", "otra"))
df_index["numero_nombre"] = _m[2]
df_index["es_aug_nombre"] = _m[3].notna().astype(int)
df_index["formato_archivo"] = df_index["archivo"].str.rsplit(".", n=1).str[-1]
df_audit = df_index.copy()

print("Archivos por convencion de nombre, formato y clase:")
print(pd.crosstab([df_index["familia_nombre"], df_index["formato_archivo"]], df_index["clase"]).to_string())

_base = df_index["familia_nombre"] + "|" + df_index["clase"] + "|" + df_index["numero_nombre"].astype(str)
print("\nRadiografias 'base' segun el nombre: %d" % _base.nunique())
print("Radiografias distintas segun la correlacion de pixeles: %d" % df_index["grupo_dup_confirmado"].nunique())
_grupos_por_base = df_index.assign(base=_base).groupby("base")["grupo_dup_confirmado"].nunique()
print("Bases del nombre cuyas copias caen en UN solo grupo confirmado: %.1f%%"
      % (100 * (_grupos_por_base == 1).mean()))
_bases_por_grupo = df_index.assign(base=_base).groupby("grupo_dup_confirmado")["base"].nunique()
print("Grupos confirmados que reunen archivos de VARIAS bases del nombre: %d"
      % int((_bases_por_grupo > 1).sum()))
print("\nSi el porcentaje es bajo o hay muchos grupos con varias bases, el numero del nombre NO")
print("identifica a la radiografia de origen y la trazabilidad solo puede reconstruirse por imagen.")'''


def to_lines(text):
    lines = text.split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


def new_cell(kind, text):
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(text)}
    if kind == "code":
        c["execution_count"] = None
        c["outputs"] = []
    return c


def idx_con(cells, marker, start=True):
    hits = [k for k, c in enumerate(cells) if ("".join(c["source"]).startswith(marker) if start
                                               else marker in "".join(c["source"]))]
    if len(hits) != 1:
        raise RuntimeError("ancla '%s': %d coincidencias" % (marker, len(hits)))
    return hits[0]


for i in (1, 2, 3):
    f = "auditoriaDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "todos los pares" in raw:
        print(f, "ya actualizado; se omite")
        continue
    nb = json.loads(raw)
    cells = nb["cells"]
    if i == 1:
        k = idx_con(cells, 'INDEX_CSV_NAME = "indice_auditado.csv"', start=False)
        src = "".join(cells[k]["source"]).replace('INDEX_CSV_NAME = "indice_auditado.csv"',
                                                   'INDEX_CSV_NAME = "indice_auditado__zenodo_rodilla.csv"')
        cells[k]["source"] = to_lines(src)
    k_rep = idx_con(cells, "# ---------- Reporte de la auditoria ----------")
    nuevas = [new_cell("markdown", MD_CORR), new_cell("code", CODE_CORR)]
    if i == 1:
        nuevas += [new_cell("markdown", MD_TRAZ), new_cell("code", CODE_TRAZ)]
    cells[k_rep:k_rep] = nuevas
    k_rep = idx_con(cells, "# ---------- Reporte de la auditoria ----------")
    cells[k_rep + 1:k_rep + 1] = [new_cell("code", CODE_COMP)]
    sangria = 2 if raw.startswith('{\n  "') else 1
    out = json.dumps(nb, indent=sangria, ensure_ascii=False)
    if raw.endswith("\n"):
        out += "\n"
    open(f, "w", encoding="utf-8", newline="\n").write(out)
    print(f, "actualizado:", len(cells), "celdas")
