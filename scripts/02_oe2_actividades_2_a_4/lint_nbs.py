"""Revision estatica de todos los notebooks: une las celdas de codigo en orden (los comandos de
shell se reemplazan por 'pass') y corre pyflakes. Reporta solo lo que puede romper la ejecucion."""
import glob, json, re, sys, io, contextlib
from pyflakes import api, reporter
sys.stdout.reconfigure(encoding="utf-8")

RAIZ = sys.argv[1]
GRAVES = ("undefined name", "syntax", "invalid", "unexpected", "referenced before assignment",
          "is not defined", "unindent", "expected")
for f in sorted(glob.glob(RAIZ + "/*.ipynb")):
    nb = json.load(open(f, encoding="utf-8"))
    partes, mapa = [], []
    for k, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = "".join(c["source"])
        s = "\n".join((re.match(r"^\s*", l).group(0) + "pass") if re.match(r"^\s*(!|%[A-Za-z%])", l) else l
                      for l in s.split("\n"))
        ini = sum(p.count("\n") + 1 for p in partes) + 1
        partes.append(s)
        mapa.append((ini, ini + s.count("\n"), k))
    codigo = "\n".join(partes)
    out, err = io.StringIO(), io.StringIO()
    api.check(codigo, f, reporter.Reporter(out, err))
    lineas = [l for l in (out.getvalue() + err.getvalue()).splitlines() if any(g in l.lower() for g in GRAVES)]
    nombre = f.replace("\\", "/").split("/")[-1]
    if not lineas:
        print("OK   ", nombre)
        continue
    print("REVISAR", nombre)
    for l in lineas:
        m = re.search(r":(\d+):", l)
        celda = "?"
        if m:
            n = int(m.group(1))
            celda = next((k for a, b, k in mapa if a <= n <= b), "?")
        print("      celda [%s] %s" % (celda, l.split(":", 3)[-1].strip()))
