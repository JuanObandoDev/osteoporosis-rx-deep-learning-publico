"""Lleva a las auditorias de mandibula el metodo de duplicados de rodilla/cadera (reutiliza los textos
y celdas de cadera_patch.py, que al importarse no cambia nada: las de cadera ya estan actualizadas)."""
import json, sys, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cadera_patch import MD_CORR, CODE_CORR, CODE_COMP, cell, src, to_lines   # noqa: E402

for i in (1, 2, 3):
    f = "auditoriaDatasetMandibula%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "LADO_CONFIRMACION" in raw:
        print(f, "ya actualizado"); continue
    nb = json.loads(raw)
    cells = nb["cells"]
    k = [n for n, c in enumerate(cells) if src(c).startswith("# ---------- Confirmacion de duplicados por correlacion")]
    assert len(k) == 1 and src(cells[k[0] - 1]).startswith("## Confirmacion de duplicados por correlacion"), f
    k = k[0]
    cells[k - 1]["source"] = to_lines(MD_CORR)
    cells[k]["source"] = to_lines(CODE_CORR)
    cells[k]["outputs"], cells[k]["execution_count"] = [], None
    r = [n for n, c in enumerate(cells) if src(c).startswith("# ---------- Reporte de la auditoria")]
    assert len(r) == 1, f
    cells[r[0] + 1:r[0] + 1] = [cell("code", CODE_COMP)]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(
        json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "actualizado:", len(cells), "celdas")
