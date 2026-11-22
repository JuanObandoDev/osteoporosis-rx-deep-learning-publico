import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep("""r'''exec(AUMENTO_PY)""", """r'''_ns = {}
exec(AUMENTO_PY, _ns)                       # mismas funciones que quedan en aumento.py
aumentar, cargar_politica = _ns["aumentar"], _ns["cargar_politica"]""")
rep('''    elegido = "sin"
    for nivel in reversed(CONDICIONES[1:]):          # de la mas fuerte a la mas suave
        c = admisible(reg, nivel)
        RESUMEN.append({"region": reg, "nivel": nivel, "admisible": not c, "caidas": "; ".join(c)})
        if not c and elegido == "sin":
            elegido = nivel''',
'''    elegido, sigue = "sin", True
    for nivel in CONDICIONES[1:]:                    # de la mas suave a la mas fuerte, sin saltar ninguna
        c = admisible(reg, nivel)
        RESUMEN.append({"region": reg, "nivel": nivel, "admisible": not c, "caidas": "; ".join(c)})
        if sigue and not c:
            elegido = nivel
        else:
            sigue = False''')
rep('''**Regla de seleccion (fijada antes de correr):** en cada region se elige la politica **mas fuerte** que
no baje ninguna senal ni control mas de 0,02 respecto de sin aumento (salvo que su IC95 aun alcance ese
valor) y que no suba la huella mas de 0,02 (salvo que su IC95 aun la alcance). Si ninguna cumple, sin
aumento.''',
'''**Regla de seleccion (fijada antes de correr):** una politica cumple si no baja ninguna senal ni
control mas de 0,02 respecto de sin aumento (salvo que su IC95 aun alcance ese valor) y no sube la
huella mas de 0,02 (salvo que su IC95 aun la alcance). Se avanza de la mas suave a la mas fuerte y se
elige la ultima que cumple sin saltar ninguna; si la suave no cumple, sin aumento.''')
open(p, "w", encoding="utf-8").write(s); print("ok")
