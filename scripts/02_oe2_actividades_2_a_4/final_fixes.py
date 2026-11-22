import json, sys
sys.stdout.reconfigure(encoding="utf-8")


def editar(f, fn):
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    cambios = 0
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        s = "".join(c["source"])
        t = fn(s)
        if t != s:
            L = t.split("\n")
            c["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
            cambios += 1
    if cambios:
        sang = 2 if raw.startswith('{\n  "') else 1
        open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "celdas cambiadas:", cambios)


def sin_get_ipython(s):
    return s.replace('get_ipython().system("pip install -q kagglehub")',
                     'subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kagglehub"], check=True)')


def cache_only(s):
    out = []
    for l in s.split("\n"):
        if l.startswith("CACHE_ONLY = False"):
            l = "CACHE_ONLY = True    # los embeddings ya estan en Drive; poner False solo para volver a extraerlos (con GPU)"
        out.append(l)
    return "\n".join(out)


for f in ("analisisExploratorioDatasetRodilla3.ipynb", "auditoriaDatasetRodilla3.ipynb"):
    editar(f, sin_get_ipython)
for f in ("analisisExploratorioDatasetRodilla1.ipynb", "analisisExploratorioDatasetRodilla2.ipynb",
          "analisisExploratorioDatasetCadera1.ipynb", "analisisExploratorioDatasetCadera2.ipynb",
          "analisisExploratorioDatasetCadera3.ipynb"):
    editar(f, cache_only)
