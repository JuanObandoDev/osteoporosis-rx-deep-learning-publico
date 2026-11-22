"""Reformula las menciones al asesor en la bitacora, el codigo y los scripts, como decisiones propias."""
import sys, json, shutil, os, docx
sys.stdout.reconfigure(encoding="utf-8")
SP = sys.argv[1]
REPO = r"C:\Users\Ryzen 7\Downloads\INVEST"
R = [
    ("lo que impide que el asesor revise o reproduzca el trabajo", "lo que impide que otras personas revisen o reproduzcan el trabajo"),
    ("Ajuste del enfoque tras la revisión con el asesor", "Ajuste del enfoque del estudio"),
    ("en la revisión del avance con el asesor y la búsqueda de datasets complementarios",
     "al revisar el avance, y la búsqueda de datasets complementarios"),
    ("Decisión del asesor. ", "Decisión. "),
    (", para revisarla con el asesor:", ", para su revisión:"),
    ("las tareas binarias acordadas con el asesor (ver la nota anterior)", "las tareas binarias definidas en la nota anterior"),
    ("Se dejan para decidir con el asesor;", "Quedan por decidir antes de la Actividad 14;"),
    ("enfoque acordado con el asesor el 2026-10-14", "enfoque del estudio definido el 2026-10-14"),
    ("Enfoque acordado con el asesor:", "Enfoque del estudio:"),
    ("Enfoque acordado con el\\nasesor:", "Enfoque del estudio:"),
]

# --- bitacora
F = os.path.join(REPO, "Bitacora_OE2.docx")
shutil.copy(F, os.path.join(SP, "Bitacora_OE2_respaldo_antes_quitar_asesor.docx"))
d = docx.Document(F)
n = 0
for p in d.paragraphs:
    for r in p.runs:
        for a, b in R:
            if a in r.text:
                r.text = r.text.replace(a, b)
                n += 1
d.save(F)
quedan = [p.text[:120] for p in docx.Document(F).paragraphs if "asesor" in p.text.lower()]
print("bitacora: %d reemplazos | menciones restantes: %s" % (n, quedan))

# --- codigo, notebooks y scripts de construccion
for f in [os.path.join(REPO, "entrenamiento.py"), os.path.join(REPO, "entrenamientoModelos.ipynb"),
          os.path.join(SP, "build_a13.py"), os.path.join(SP, "a13_bitacora.py"), os.path.join(SP, "nota_enfoque_bitacora.py")]:
    s = open(f, encoding="utf-8").read()
    s0 = s
    for a, b in R:
        s = s.replace(a, b)
    if s != s0:
        open(f, "w", encoding="utf-8", newline="\n").write(s)
    print(os.path.basename(f), "modificado" if s != s0 else "sin cambios", "| 'asesor' restante:", s.lower().count("asesor"))
