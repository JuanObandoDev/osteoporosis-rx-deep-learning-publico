import json, sys
sys.stdout.reconfigure(encoding="utf-8")
for i in (1, 2, 3):
    f = "auditoriaDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    old = 'print("Angulo del eje oseo respecto de la vertical (mediana por clase, grados):",'
    new = ('print("Angulo del eje oseo respecto de la vertical (mediana por clase, grados; aproximado:"\n'
           '      " una placa bilateral tambien da un angulo alto):",')
    hits = [c for c in nb["cells"] if old in "".join(c["source"])]
    if not hits:
        print(f, "ya estaba")
        continue
    s = "".join(hits[0]["source"]).replace(old, new, 1)
    L = s.split("\n")
    hits[0]["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(
        json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")
