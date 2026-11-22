"""Ejecuta las celdas de codigo de un notebook fuera de Colab, con reemplazos de configuracion."""
import json, sys, os, time
import matplotlib
matplotlib.use("Agg")
sys.stdout.reconfigure(encoding="utf-8")

nb_path, workdir = sys.argv[1], sys.argv[2]
overrides = dict(a.split("=", 1) for a in sys.argv[3:])   # VAR=expresion, se aplican tras la celda de config
nb = json.load(open(nb_path, encoding="utf-8"))
os.chdir(workdir)
g = {"__name__": "__main__"}
config_hecha = False
for k, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    import re
    src = "\n".join((re.match(r"^\s*", l).group(0) + "pass") if re.match(r"^\s*(!|%[A-Za-z%])", l) else l
                    for l in src.splitlines())
    t = time.time()
    print("\n>>> celda [%d] %s" % (k, src.splitlines()[0][:70] if src else ""))
    try:
        exec(compile(src, "celda_%d" % k, "exec"), g)
    except Exception as e:
        print("!!! ERROR en celda [%d]: %r" % (k, e))
        raise
    if not config_hecha and "CONFIGURACION" in src:
        for var, expr in overrides.items():
            g[var] = eval(expr, g)
            print("   override %s = %r" % (var, g[var]))
        config_hecha = True
    print("   (%.1fs)" % (time.time() - t))
