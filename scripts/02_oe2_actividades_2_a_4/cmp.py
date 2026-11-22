import json, subprocess, sys
for i in (1, 2, 3):
    f = "auditoriaDatasetRodilla%d.ipynb" % i
    head = json.loads(subprocess.run(["git", "show", "HEAD:" + f], capture_output=True).stdout.decode("utf-8"))
    cur = json.load(open(f, encoding="utf-8"))
    hs = ["".join(c["source"]) for c in head["cells"]]
    cs = ["".join(c["source"]).replace("indice_auditado__zenodo_rodilla.csv", "indice_auditado.csv") for c in cur["cells"]]
    hs = [s for s in hs]
    rest = [s for s in cs if s not in hs]
    same_meta = head["metadata"] == cur["metadata"]
    outs_same = all(a.get("outputs") == b.get("outputs") for a, b in zip([c for c in head["cells"]], [c for c in cur["cells"] if "".join(c["source"]).replace("indice_auditado__zenodo_rodilla.csv", "indice_auditado.csv") in hs]))
    print(f, "celdas HEAD", len(hs), "| actuales", len(cs), "| nuevas", len(rest), "| todas las de HEAD presentes:", all(s in cs for s in hs), "| metadata igual:", same_meta, "| salidas iguales:", outs_same)
