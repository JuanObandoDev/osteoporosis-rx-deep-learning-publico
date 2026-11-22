"""Lleva a las auditorias de cadera el metodo de duplicados de rodilla (todos los pares, 224 px,
agrupacion por representante, rotacion) y la fila comparativa completa."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")


def to_lines(text):
    L = text.split("\n")
    return [l + "\n" for l in L[:-1]] + [L[-1]]


def src(c):
    return "".join(c["source"])


ref = json.load(open("auditoriaDatasetRodilla1.ipynb", encoding="utf-8"))["cells"]
MD_CORR = [src(c) for c in ref if src(c).startswith("## Duplicados por correlacion de pixeles (todos los pares)")][0]
CODE_CORR = [src(c) for c in ref if src(c).startswith("# ---------- Duplicados por correlacion de pixeles, entre TODOS")][0]
MD_CORR = MD_CORR.replace(
    "- **sobrecuenta**: en imagenes muy parecidas entre si (recortes estandarizados de rodilla) dos\n  radiografias **distintas** pueden compartir hash;",
    "- **sobrecuenta**: en imagenes muy parecidas entre si dos radiografias **distintas** pueden\n  compartir hash;")
MD_CORR += ("\n\nEl metodo es el mismo de las auditorias de rodilla, donde se calibro: en Zenodo las copias "
            "verdaderas quedan por encima de 0,97 a 224 px; en Kaggle, sin embargo, agrupo rodillas de "
            "pacientes distintos, porque los recortes estandarizados se parecen demasiado. Por eso conviene "
            "revisar a mano los grupos que mezclan clases.")

CODE_COMP = r'''# ---------- Fila de este dataset en la tabla comparativa (completa la anterior) ----------
_n = len(df_audit)
_tam = df_audit.groupby(["alto", "ancho"]).size().sort_values(ascending=False)
_gc = df_audit.groupby("grupo_dup_confirmado")
fila_comp = {
    "dataset": DATASET,
    "nombre": DS.get("nombre", "?"),
    "region": DS.get("region", "?"),
    "n_imagenes": _n,
    "n_unicas": int(df_audit["hash_canonico"].nunique()),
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
}
if os.path.exists(COMPARATIVA_CSV):
    df_comp = pd.read_csv(COMPARATIVA_CSV)
    previa = df_comp[df_comp["dataset"] == DATASET]
    base = previa.iloc[0].dropna().to_dict() if len(previa) else {}
    df_comp = df_comp[df_comp["dataset"] != DATASET]
else:
    df_comp, base = pd.DataFrame(), {}
base.update(fila_comp)                       # conserva las columnas que ya tenia (formato, bits, espaciado...)
df_comp = pd.concat([df_comp, pd.DataFrame([base])], ignore_index=True)
df_comp.to_csv(COMPARATIVA_CSV, index=False)
cols_comp = [c for c in ["dataset", "region", "n_imagenes", "n_unicas", "n_unicas_confirmadas",
                         "dup_canonico_pct", "dup_confirmado_pct", "grupos_confirmados_cruzan_clases",
                         "n_tamanos", "tamano_mas_comun"] if c in df_comp.columns]
print("COMPARATIVA DE DATASETS AUDITADOS (fila de %s actualizada)" % DATASET)
print(df_comp[cols_comp].to_string(index=False))
print("\nGuardada en:", COMPARATIVA_CSV)'''


def cell(kind, text):
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": to_lines(text)}
    if kind == "code":
        c["execution_count"], c["outputs"] = None, []
    return c


for i in (1, 2, 3):
    f = "auditoriaDatasetCadera%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "LADO_CONFIRMACION" in raw:
        print(f, "ya actualizado"); continue
    nb = json.loads(raw)
    cells = nb["cells"]
    if i == 2:
        k = [n for n, c in enumerate(cells) if src(c).startswith("# ---------- Confirmacion de duplicados por correlacion")]
        assert len(k) == 1 and src(cells[k[0] - 1]).startswith("## Confirmacion de duplicados por correlacion")
        k = k[0]
        cells[k - 1]["source"] = to_lines(MD_CORR)
        cells[k]["source"] = to_lines(CODE_CORR)
        cells[k]["outputs"], cells[k]["execution_count"] = [], None
    else:
        k = [n for n, c in enumerate(cells) if src(c).startswith("# ---------- Reporte de la auditoria")]
        assert len(k) == 1
        cells[k[0]:k[0]] = [cell("markdown", MD_CORR), cell("code", CODE_CORR)]
        k = [n for n, c in enumerate(cells) if src(c).startswith("# ---------- Reporte de la auditoria")][0]
        cells[k + 1:k + 1] = [cell("code", CODE_COMP)]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(
        json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "actualizado:", len(cells), "celdas")
