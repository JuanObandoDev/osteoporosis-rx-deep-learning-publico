"""Kaggle: trazabilidad por paciente OAI (auditoria 3) y agrupacion por paciente / exclusion de
particiones redundantes en los analisis."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")


def to_lines(text):
    L = text.split("\n")
    return [l + "\n" for l in L[:-1]] + [L[-1]]


def load(f):
    raw = open(f, encoding="utf-8").read()
    return raw, json.loads(raw)


def save(f, raw, nb):
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(
        json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")


def replace(nb, old, new, f):
    hits = [c for c in nb["cells"] if old in "".join(c["source"])]
    assert len(hits) == 1, (f, old[:50], len(hits))
    hits[0]["source"] = to_lines("".join(hits[0]["source"]).replace(old, new, 1))


MD_PAC = r'''## Trazabilidad por paciente (identificador OAI en el nombre de archivo)

Los archivos de este dataset llevan el identificador de paciente del estudio OAI: en `train`,
`val` y `test` el nombre es `<paciente><lado>.png` (por ejemplo `9414488L.png`, rodilla izquierda),
y en `auto_test` es `<paciente>_<n>.png`. Con eso la trazabilidad se puede verificar **por paciente**,
que es la unidad correcta para evitar fuga, en lugar de inferirla por parecido de imagen.

Ademas sirve para validar la busqueda de duplicados por pixeles: el hash canonico y la
correlacion incluyen espejos, y la rodilla izquierda espejada se parece mucho a la derecha del
mismo paciente. Si los grupos "duplicados" son en realidad las dos rodillas de una persona, no
son copias ni conflictos de etiqueta: cada rodilla tiene su propio grado KL.'''

CODE_PAC = r'''# ---------- Trazabilidad por paciente (identificador OAI en el nombre de archivo) ----------
_m = df_index["archivo"].astype(str).str.extract(r"^(\d{7})(?:([LR])|_(\d+))\.\w+$")
df_index["paciente_id"] = _m[0]
df_index["lado"] = _m[1].where(_m[1].notna(), "auto_" + _m[2].fillna("?"))
df_audit = df_index.copy()

if df_index["paciente_id"].notna().mean() < 0.9:
    print("Los nombres de archivo no traen un identificador de paciente reconocible.")
else:
    prin = df_index[df_index["split"] != "auto_test"]
    print("Archivos con identificador de paciente: %d de %d" % (int(df_index["paciente_id"].notna().sum()), len(df_index)))
    print("train/val/test: %d imagenes, %d pacientes, %d rodillas (paciente + lado)"
          % (len(prin), prin["paciente_id"].nunique(), prin.groupby(["paciente_id", "lado"]).ngroups))
    print("  imagenes por rodilla:", prin.groupby(["paciente_id", "lado"]).size().value_counts().to_dict())
    print("  pacientes con las dos rodillas:", int((prin.groupby("paciente_id")["lado"].nunique() == 2).sum()))
    print("  pacientes con grado KL distinto en cada rodilla:", int((prin.groupby("paciente_id")["clase"].nunique() > 1).sum()))
    print("  pacientes en MAS DE UNA particion (fuga por paciente):", int((prin.groupby("paciente_id")["split"].nunique() > 1).sum()))
    aut = df_index[df_index["split"] == "auto_test"]
    if len(aut):
        p_aut = set(aut["paciente_id"])
        print("\nauto_test: %d imagenes de %d pacientes; de esos pacientes estan en test: %d, en train: %d, en val: %d"
              % (len(aut), len(p_aut), len(p_aut & set(prin.loc[prin["split"] == "test", "paciente_id"])),
                 len(p_aut & set(prin.loc[prin["split"] == "train", "paciente_id"])),
                 len(p_aut & set(prin.loc[prin["split"] == "val", "paciente_id"]))))
        print("  -> auto_test son recortes automaticos de pacientes de test: es una version redundante de test.")

    # Validacion de la busqueda de duplicados por pixeles contra el paciente
    multi = df_index[df_index["dup_confirmado"] == 1]
    gp = multi.groupby("grupo_dup_confirmado")["paciente_id"].nunique()
    print("\nGrupos de 'duplicados confirmados' por pixeles: %d" % len(gp))
    print("  con UN solo paciente: %d | mezclan pacientes distintos: %d" % (int((gp == 1).sum()), int((gp > 1).sum())))
    gc = multi.groupby("grupo_dup_confirmado").agg(nc=("clase", "nunique"), np_=("paciente_id", "nunique"))
    cruz = gc[gc["nc"] > 1]
    print("  de los que mezclan grados KL: %d son del mismo paciente (rodilla izquierda vs derecha) y %d mezclan pacientes"
          % (int((cruz["np_"] == 1).sum()), int((cruz["np_"] > 1).sum())))
    print("Conclusion: en este dataset los 'duplicados' por pixeles son sobre todo las dos rodillas de un")
    print("paciente o rodillas parecidas de pacientes distintos, no copias. La agrupacion correcta es por paciente.")'''

# --- auditoria 3: nueva seccion despues de la de duplicados ---
f = "auditoriaDatasetRodilla3.ipynb"
raw, nb = load(f)
if "Trazabilidad por paciente" not in raw:
    cells = nb["cells"]
    k = [n for n, c in enumerate(cells) if "".join(c["source"]).startswith("# ---------- Reporte de la auditoria")][0]
    md = {"cell_type": "markdown", "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(MD_PAC)}
    co = {"cell_type": "code", "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(CODE_PAC),
          "execution_count": None, "outputs": []}
    cells[k:k] = [md, co]
    save(f, raw, nb)

# --- analisis: grupos por paciente cuando existen, y particiones excluidas de las sondas ---
OLD_GRUPO = '''COL_GRUPO = "grupo_dup_confirmado" if "grupo_dup_confirmado" in df_index.columns else "hash_canonico"
_clases_por_grupo = df_index.groupby(COL_GRUPO)["clase"].nunique()
GRUPOS_CONFLICTO = set(_clases_por_grupo[_clases_por_grupo > 1].index)
df_index["conflicto_clase"] = df_index[COL_GRUPO].isin(GRUPOS_CONFLICTO)
'''
NEW_GRUPO = '''# Si el indice trae identificador de paciente, se agrupa por paciente (la unidad correcta contra la
# fuga) y un conflicto es la MISMA rodilla con dos etiquetas; las dos rodillas de un paciente pueden
# tener grados distintos sin que eso sea un error.
if "paciente_id" in df_index.columns and df_index["paciente_id"].notna().all():
    COL_GRUPO = "paciente_id"
    _clave_conflicto = df_index["paciente_id"].astype(str) + "|" + df_index["lado"].astype(str)
else:
    COL_GRUPO = "grupo_dup_confirmado" if "grupo_dup_confirmado" in df_index.columns else "hash_canonico"
    _clave_conflicto = df_index[COL_GRUPO].astype(str)
df_index["conflicto_clase"] = df_index.groupby(_clave_conflicto)["clase"].transform("nunique").values > 1
GRUPOS_CONFLICTO = set(_clave_conflicto[df_index["conflicto_clase"]])
'''
OLD_SIN = 'SIN_CONFLICTO = ~df_index["conflicto_clase"].values\n'
NEW_SIN = '''SIN_CONFLICTO = ~df_index["conflicto_clase"].values
# Particiones que no entran a las sondas (p. ej. copias redundantes de otra particion)
SPLITS_EXCLUIDOS_SONDAS = globals().get("SPLITS_EXCLUIDOS_SONDAS", [])
FUERA = df_index["split"].astype(str).isin(SPLITS_EXCLUIDOS_SONDAS).values
SIN_CONFLICTO = SIN_CONFLICTO & ~FUERA
if FUERA.any():
    print("Excluidas de las sondas %d imagenes de las particiones %s" % (int(FUERA.sum()), SPLITS_EXCLUIDOS_SONDAS))
'''
OLD_HUE = '        r = evaluar_sonda(Xl, yh, GRUPOS)\n'
NEW_HUE = '        r = evaluar_sonda(Xl[~FUERA], yh[~FUERA], GRUPOS[~FUERA])\n'
OLD_CFG = "OAI_VARIANTES_EXTRA = "
for i in (1, 2, 3):
    f = "analisisExploratorioDatasetRodilla%d.ipynb" % i
    raw, nb = load(f)
    if "SPLITS_EXCLUIDOS_SONDAS" in raw:
        print(f, "ya estaba"); continue
    replace(nb, OLD_GRUPO, NEW_GRUPO, f)
    replace(nb, OLD_SIN, NEW_SIN, f)
    replace(nb, OLD_HUE, NEW_HUE, f)
    if i == 3:
        hits = [c for c in nb["cells"] if OLD_CFG in "".join(c["source"])]
        assert len(hits) == 1
        s = "".join(hits[0]["source"])
        lineas = s.split("\n")
        j = [n for n, l in enumerate(lineas) if l.startswith(OLD_CFG)][0]
        lineas[j + 1:j + 1] = ['',
            '# auto_test son recortes automaticos de los MISMOS pacientes de test (ver auditoria): se dejan',
            '# fuera de las sondas para no contar dos veces a esos pacientes.',
            'SPLITS_EXCLUIDOS_SONDAS = ["auto_test"]']
        hits[0]["source"] = to_lines("\n".join(lineas))
    save(f, raw, nb)
