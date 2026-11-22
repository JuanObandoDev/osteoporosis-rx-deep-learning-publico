"""Reemplaza la celda de duplicados por correlacion de las auditorias de rodilla:
candidatos a 64 px, confirmacion a 224 px y agrupacion por representante (sin encadenar)."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")

MD_CORR = r'''## Duplicados por correlacion de pixeles (todos los pares)

El hash de 8x8 falla en las dos direcciones:

- **sobrecuenta**: en imagenes muy parecidas entre si (recortes estandarizados de rodilla) dos
  radiografias **distintas** pueden compartir hash;
- **subcuenta**: una copia con un recorte o un cambio de brillo leve puede tener otro hash, y
  entonces la deduplicacion por hash la deja pasar.

Por eso se compara **cada imagen contra todas las demas**, con las 8 rotaciones y espejos, en dos
etapas:

1. **Candidatos**: miniaturas de 64x64 normalizadas con correlacion de al menos 0,97.
2. **Confirmacion**: cada par candidato se vuelve a comparar a **224x224**. Es duplicado
   confirmado si la correlacion es de al menos 0,97 tambien a esa resolucion. En Zenodo, las copias
   verdaderas dan 0,976 o mas a 224 px y las rodillas distintas pero parecidas quedan cerca de 0,95.

Los duplicados confirmados se agrupan **por representante, sin encadenar** (el mismo criterio que
las auditorias de cadera y mandibula): cada imagen se une al representante mas parecido o abre un
grupo nuevo. Encadenar (A parecida a B, B a C...) en recortes tan estandarizados como los de Kaggle
termina uniendo miles de radiografias distintas en un solo grupo.

Los pares de 0,92 a 0,97 en 64 px se cuentan como **casi-duplicados**, sin fusionarlos.

Limitacion conocida: las copias **rotadas en angulos arbitrarios** (no multiplos de 90 grados)
bajan mucho la correlacion y no se detectan con este metodo.'''

CODE_CORR = r'''# ---------- Duplicados por correlacion de pixeles, entre TODOS los pares ----------
UMBRAL_DUPLICADO = 0.97      # candidatos (64 px) y confirmacion (224 px)
UMBRAL_CASI = 0.92
LADO_FIRMA = 64
LADO_CONFIRMACION = 224
BLOQUE = 512                 # filas por bloque: limita la memoria
BLOQUE_PARES = 256


def firma(arr, lado=LADO_FIRMA):
    """Miniatura normalizada (media 0, desvio 1)."""
    small = np.asarray(Image.fromarray(to_uint8(arr)).resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    return (small - small.mean()) / (small.std() + 1e-6)


def _dihedral(v):
    """Las 8 rotaciones y espejos de un lote (b, h, w)."""
    out = []
    for k in range(4):
        r = np.rot90(v, k, axes=(1, 2))
        out += [r, r[:, :, ::-1]]
    return out


FIRMAS, GRANDES = [], []
for p in tqdm(df_index["path"], desc="Firmas"):
    arr = load_gray(p)
    FIRMAS.append(firma(arr))
    GRANDES.append(np.asarray(Image.fromarray(to_uint8(arr)).resize(
        (LADO_CONFIRMACION, LADO_CONFIRMACION), Image.BILINEAR), dtype=np.uint8))
FIRMAS, GRANDES = np.stack(FIRMAS), np.stack(GRANDES)
n_img = len(FIRMAS)
PLANAS = FIRMAS.reshape(n_img, -1)

# --- Etapa 1: candidatos a 64 px ---
cand_i, cand_j = [], []
casi = np.zeros(n_img, dtype=bool)
for i0 in tqdm(range(0, n_img, BLOQUE), desc="Candidatos 64 px"):
    i1 = min(i0 + BLOQUE, n_img)
    S = np.full((i1 - i0, n_img), -1.0, dtype=np.float32)
    for v in _dihedral(FIRMAS[i0:i1]):
        np.maximum(S, v.reshape(len(v), -1) @ PLANAS.T / PLANAS.shape[1], out=S)
    S[np.arange(i1 - i0), np.arange(i0, i1)] = -1.0
    casi[i0:i1] = ((S >= UMBRAL_CASI) & (S < UMBRAL_DUPLICADO)).any(axis=1)
    a, b = np.nonzero(S >= UMBRAL_DUPLICADO)
    a = a + i0
    m = a < b                               # cada par una sola vez
    cand_i.append(a[m])
    cand_j.append(b[m])
cand_i, cand_j = np.concatenate(cand_i), np.concatenate(cand_j)

# --- Etapa 2: confirmacion a 224 px ---
def _z(x):
    x = x.astype(np.float32)
    m = x.mean(axis=(1, 2), keepdims=True)
    s = x.std(axis=(1, 2), keepdims=True) + 1e-6
    return (x - m) / s

r_conf = np.zeros(len(cand_i), dtype=np.float32)
for k0 in tqdm(range(0, len(cand_i), BLOQUE_PARES), desc="Confirmacion 224 px"):
    k1 = min(k0 + BLOQUE_PARES, len(cand_i))
    A = _z(GRANDES[cand_i[k0:k1]]).reshape(k1 - k0, -1)
    best = np.full(k1 - k0, -1.0, dtype=np.float32)
    for v in _dihedral(_z(GRANDES[cand_j[k0:k1]])):
        np.maximum(best, (A * np.ascontiguousarray(v).reshape(k1 - k0, -1)).mean(axis=1), out=best)
    r_conf[k0:k1] = best
ok = r_conf >= UMBRAL_DUPLICADO
print("Pares candidatos (64 px): %d | confirmados (224 px): %d" % (len(cand_i), int(ok.sum())))

# --- Agrupacion por representante, sin encadenar ---
vecinos = [[] for _ in range(n_img)]
for a, b, r in zip(cand_i[ok], cand_j[ok], r_conf[ok]):
    vecinos[b].append((float(r), int(a)))   # a < b: b se compara con imagenes anteriores
grupo = np.full(n_img, -1, dtype=np.int64)
for i in range(n_img):
    reps = [(r, a) for r, a in vecinos[i] if grupo[a] == a]
    grupo[i] = max(reps)[1] if reps else i
df_index["grupo_dup_confirmado"] = pd.factorize(grupo)[0]
tam_grupo = df_index.groupby("grupo_dup_confirmado")["path"].transform("size")
df_index["dup_confirmado"] = (tam_grupo > 1).astype(int)
df_index["casi_duplicado"] = (casi & (df_index["dup_confirmado"] == 0)).astype(int)
N_CASI_DUPLICADOS = int(df_index["casi_duplicado"].sum())
del GRANDES
df_audit = df_index.copy()

g_conf = df_index.groupby("grupo_dup_confirmado")
print("Imagenes en grupos de hash canonico:          %d" % int(df_index.duplicated("hash_canonico", keep=False).sum()))
print("Imagenes en grupos de duplicados CONFIRMADOS: %d" % int(df_index["dup_confirmado"].sum()))
print("Imagenes unicas confirmadas: %d de %d" % (df_index["grupo_dup_confirmado"].nunique(), n_img))
print("Grupo confirmado mas grande: %d imagenes" % int(tam_grupo.max()))
print("Grupos confirmados que cruzan CLASES: %d (%d imagenes)"
      % (int((g_conf["clase"].nunique() > 1).sum()),
         int((df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1).sum())))
print("Grupos confirmados que cruzan SPLITS: %d" % int((g_conf["split"].nunique() > 1).sum()))
print("Casi-duplicados (correlacion %.2f-%.2f en 64 px, no fusionados): %d"
      % (UMBRAL_CASI, UMBRAL_DUPLICADO, N_CASI_DUPLICADOS))
mixtos = df_index[df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1]
if len(mixtos):
    comb = mixtos.groupby("grupo_dup_confirmado")["clase"].apply(lambda s: " + ".join(sorted(set(map(str, s)))))
    print("\nLa MISMA radiografia con etiquetas distintas (combinaciones):")
    print(comb.value_counts().to_string())
spl = df_index[df_index.groupby("grupo_dup_confirmado")["split"].transform("nunique") > 1]
if len(spl):
    combs = spl.groupby("grupo_dup_confirmado")["split"].apply(lambda s: " + ".join(sorted(set(map(str, s)))))
    print("\nDuplicados confirmados ENTRE particiones (combinaciones):")
    print(combs.value_counts().to_string())'''


def to_lines(text):
    lines = text.split("\n")
    return [l + "\n" for l in lines[:-1]] + [lines[-1]]


for i in (1, 2, 3):
    f = "auditoriaDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    cells = nb["cells"]
    k = [n for n, c in enumerate(cells)
         if "".join(c["source"]).startswith("# ---------- Duplicados por correlacion de pixeles, entre TODOS")]
    assert len(k) == 1, (f, k)
    k = k[0]
    assert "".join(cells[k - 1]["source"]).startswith("## Duplicados por correlacion de pixeles (todos los pares)")
    cells[k - 1]["source"] = to_lines(MD_CORR)
    cells[k]["source"] = to_lines(CODE_CORR)
    cells[k]["outputs"], cells[k]["execution_count"] = [], None
    sangria = 2 if raw.startswith('{\n  "') else 1
    out = json.dumps(nb, indent=sangria, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
    open(f, "w", encoding="utf-8", newline="\n").write(out)
    print(f, "celda de duplicados reemplazada (sangria %d)" % sangria)
