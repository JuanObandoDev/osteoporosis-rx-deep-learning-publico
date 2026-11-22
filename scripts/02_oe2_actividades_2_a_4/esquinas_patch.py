import json, sys
sys.stdout.reconfigure(encoding="utf-8")

def edit(f, reemplazos):
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    for anc, nuevo in reemplazos:
        hits = [c for c in nb["cells"] if anc in "".join(c["source"])]
        assert len(hits) == 1, (f, anc[:40], len(hits))
        s = "".join(hits[0]["source"]).replace(anc, nuevo, 1)
        L = s.split("\n"); hits[0]["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")

AUD = [
 ('''FIRMAS, GRANDES = [], []
for p in tqdm(df_index["path"], desc="Firmas"):
    arr = load_gray(p)
''', '''def fraccion_esquinas_negras(arr):
    """Fraccion de pixeles casi negros en las 4 esquinas. Alta = imagen rotada en un angulo
    arbitrario (artefacto de aumentacion) o placa con bordes negros."""
    a = to_uint8(arr)
    c = max(4, min(a.shape[:2]) // 12)
    esq = np.concatenate([a[:c, :c].ravel(), a[:c, -c:].ravel(), a[-c:, :c].ravel(), a[-c:, -c:].ravel()])
    return float((esq <= 2).mean())


FIRMAS, GRANDES, ESQUINAS = [], [], []
for p in tqdm(df_index["path"], desc="Firmas"):
    arr = load_gray(p)
    ESQUINAS.append(fraccion_esquinas_negras(arr))
'''),
 ('''df_index["grupo_dup_confirmado"] = pd.factorize(grupo)[0]
''', '''df_index["grupo_dup_confirmado"] = pd.factorize(grupo)[0]
df_index["esquinas_negras"] = ESQUINAS
'''),
 ('''mixtos = df_index[df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1]
if len(mixtos):''', '''_rot = df_index["esquinas_negras"] > 0.9
print("Imagenes con las 4 esquinas negras (rotadas o con bordes negros): %d (%.1f%%)"
      % (int(_rot.sum()), 100 * _rot.mean()))
print("  por clase:", df_index.assign(r=_rot).groupby("clase")["r"].mean().round(3).to_dict())
mixtos = df_index[df_index.groupby("grupo_dup_confirmado")["clase"].transform("nunique") > 1]
if len(mixtos):'''),
]
for i in (1, 2, 3):
    edit("auditoriaDatasetRodilla%d.ipynb" % i, AUD)

ANA = [
 ('''COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto"]''',
  '''COLS_ADQ = [c for c in ["brillo_medio", "contraste_std", "p01", "p99", "alto", "ancho", "aspecto",
                         "esquinas_negras"]'''),
 ('''if "familia_nombre" in df_index.columns:
    PROC["familia_nombre"] = df_index["familia_nombre"].astype(str)
''', '''if "familia_nombre" in df_index.columns:
    PROC["familia_nombre"] = df_index["familia_nombre"].astype(str)
if "esquinas_negras" in df_index.columns:   # rotada en angulo arbitrario = artefacto de aumentacion
    PROC["rotada"] = np.where(df_index["esquinas_negras"] > 0.9, "rotada", "sin_rotar")
'''),
]
for i in (1, 2, 3):
    edit("analisisExploratorioDatasetRodilla%d.ipynb" % i, ANA)
