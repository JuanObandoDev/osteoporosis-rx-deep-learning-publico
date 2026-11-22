import json, sys

path = sys.argv[1]
with open(path, encoding="utf-8") as f:
    nb = json.load(f)

print("nbformat", nb.get("nbformat"), nb.get("nbformat_minor"), "cells:", len(nb["cells"]))
for i, c in enumerate(nb["cells"]):
    src = "".join(c.get("source", []))
    lines = [l for l in src.splitlines() if l.strip()]
    head = " | ".join(lines[:3])[:230]
    n_out = len(c.get("outputs", [])) if c["cell_type"] == "code" else 0
    print(f"{i:3} {c['cell_type'][:4]} L{len(src.splitlines()):4} out{n_out:2} :: {head}")
