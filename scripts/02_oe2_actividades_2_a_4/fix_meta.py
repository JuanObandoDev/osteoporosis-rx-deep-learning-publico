import json, sys
sys.stdout.reconfigure(encoding="utf-8")
OLD = 'META = pd.concat(META, ignore_index=True).set_index(["dataset", "path"])   # clave: (dataset, ruta)'
NEW = ('META = (pd.concat(META, ignore_index=True)\n'
       '        .drop_duplicates(["dataset", "path"])        # una fila por imagen aunque el indice repita la ruta\n'
       '        .set_index(["dataset", "path"]))             # clave: (dataset, ruta)')
for f in ("analisisExploratorioCaderaConjunto.ipynb", "analisisExploratorioMandibulaConjunto.ipynb"):
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    n = 0
    for c in nb["cells"]:
        s = "".join(c["source"])
        if OLD in s:
            L = s.replace(OLD, NEW).split("\n")
            c["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
            n += 1
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "celdas corregidas:", n)
