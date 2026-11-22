import ast, json, re, os

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"

def code_cells(nb):
    return [(i, "".join(c["source"])) for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]

def syntax_ok(text):
    fixed = "\n".join(re.sub(r"^(\s*)!.*$", r"\1pass", l) for l in text.split("\n"))
    ast.parse(fixed)

def uses(text, name):
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", text) is not None

PROHIBIDOS_AUDIT = ["CACHE_ONLY", "SOLO_AUDITORIA", "ParadaIntencional", "HARMONIZATIONS", "torch",
                    "sklearn", "EMBEDDINGS", "DEDUP_BEFORE_CLUSTERING", "drop_duplicates", "QUICK_TEST",
                    "MAX_IMAGES_PER_CLASS", "N_HARMON_STATS"]
PROHIBIDOS_ANALISIS = ["SOLO_AUDITORIA", "ParadaIntencional", "COMPARATIVA_CSV", "COMPARATIVA_CSV_NAME",
                       "df_audit", "reporte_auditoria", "image_hashes", "df_comp"]

ok = True
for n in (1, 2, 3):
    for kind, fname, prohib in (("auditoria", "auditoriaDatasetRodilla%d.ipynb" % n, PROHIBIDOS_AUDIT),
                                ("analisis", "datasetRodillas%d.ipynb" % n, PROHIBIDOS_ANALISIS)):
        nb = json.load(open(os.path.join(ROOT, fname), encoding="utf-8"))
        assert nb["nbformat"] == 4
        for i, t in code_cells(nb):
            try:
                syntax_ok(t)
            except SyntaxError as e:
                ok = False
                print("SINTAXIS", fname, "celda", i, e)
            # en la auditoria se toleran menciones en strings de la celda de reporte original
            for p in prohib:
                if uses(t, p):
                    lineas = [l.strip() for l in t.split("\n") if uses(l, p)]
                    solo_strings = all(l.startswith("print(") or l.startswith("#") or l.startswith('"') for l in lineas)
                    if not solo_strings:
                        ok = False
                    print("%-10s %-32s celda %2d usa %-24s %s" % (kind, fname, i, p,
                          "(solo en texto)" if solo_strings else "<-- REVISAR: " + lineas[0][:70]))
        n_md = sum(c["cell_type"] == "markdown" for c in nb["cells"])
        n_code = sum(c["cell_type"] == "code" for c in nb["cells"])
        n_out = sum(len(c.get("outputs", [])) for c in nb["cells"] if c["cell_type"] == "code")
        print("OK estructura %-32s markdown=%d code=%d salidas=%d" % (fname, n_md, n_code, n_out))
print("RESULTADO:", "OK" if ok else "HAY PROBLEMAS")
