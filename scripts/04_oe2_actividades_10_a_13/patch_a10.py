import json, uuid
VIEJO = '"Nombrada en la propuesta; usada en osteoporosis en rodilla y en panoramicas dentales (Lee et al., 2020)."'
NUEVO = '"Usada en osteoporosis en rodilla y en panoramicas dentales (Lee et al., 2020); figura en el plan de la actividad."'
CELDA = open("celda_pares.py", encoding="utf-8").read().strip("\n") + "\n"
# 1) script de construccion
p = "build_a10.py"
s = open(p, encoding="utf-8").read()
assert s.count(VIEJO) == 1
s = s.replace(VIEJO, NUEVO)
marca = "\n\ndef build(path):"
assert "Preentrenamiento general frente a medico" not in s
s = s.replace(marca, "\n\ncode(r'''\n" + CELDA + "''')\n" + marca, 1)
open(p, "w", encoding="utf-8").write(s)
# 2) notebook del repo: solo fuentes, conserva salidas
nbp = r"C:/Users/Ryzen 7/Downloads/INVEST/cribadoModelos.ipynb"
nb = json.load(open(nbp, encoding="utf-8"))
n = 0
for c in nb["cells"]:
    src = "".join(c["source"])
    if VIEJO in src:
        c["source"] = src.replace(VIEJO, NUEVO).splitlines(keepends=True); n += 1
assert n == 1
assert not any("Preentrenamiento general frente a medico" in "".join(c["source"]) for c in nb["cells"])
cid = uuid.uuid4().hex[:12]
nb["cells"].append({"cell_type": "code", "id": cid, "metadata": {"id": cid}, "execution_count": None, "outputs": [],
                    "source": CELDA.splitlines(keepends=True)})
with open(nbp, "w", encoding="utf-8", newline="\n") as f:
    json.dump(nb, f, indent=2, ensure_ascii=False); f.write("\n")
print("ok", len(nb["cells"]))
