# -*- coding: utf-8 -*-
"""Ejecuta un notebook de auditoria en local con datos reales (sin Colab)."""
import contextlib, io, json, os, re, sys, time, traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"
WORK = os.environ.get("WORK_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "realruns")

nb_name, overrides = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
nb = json.load(open(os.path.join(ROOT, nb_name), encoding="utf-8"))
os.chdir(WORK)
figs = []


def _show(*a, **k):
    f = os.path.join(WORK, "%s_fig%d.png" % (nb_name.replace(".ipynb", ""), len(figs) + 1))
    plt.savefig(f, dpi=55)
    plt.close("all")
    figs.append(f)


plt.show = _show
ns = {}
log = io.StringIO()
t0 = time.time()
codigo = [("".join(c["source"])) for c in nb["cells"] if c["cell_type"] == "code"]
for i, t in enumerate(codigo):
    t = "\n".join(re.sub(r"^(\s*)!.*$", r"\1pass", l) for l in t.split("\n"))
    if i == 0 and overrides:
        t += "\n" + overrides
    try:
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(io.StringIO()):
            exec(compile(t, "%s[celda %d]" % (nb_name, i), "exec"), ns)
    except Exception:
        log.write("\n!!! ERROR en celda de codigo %d:\n%s" % (i, traceback.format_exc()))
        break
salida = log.getvalue()
salida = "\n".join(l for l in salida.splitlines() if "it/s" not in l and "s/it" not in l)
open(os.path.join(WORK, nb_name.replace(".ipynb", "_salida.txt")), "w", encoding="utf-8").write(salida)
print("%s: %.0f s, %d figuras, error=%s" % (nb_name, time.time() - t0, len(figs), "!!! ERROR" in salida))
