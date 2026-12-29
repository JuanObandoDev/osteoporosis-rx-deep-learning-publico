"""OE4, Actividad 2: segundo marcado de 30 radiografias (15 de cadera y 15 de rodilla) y coeficiente Dice.

preparar: elige las 30 al azar (semilla 2026), las copia con codigos nuevos (C901.., R901..) y guarda la clave aparte.
calcular: compara el segundo marcado (marcas2) con el primero (marcas) antes de cualquier correccion.
"""
import csv, json, os, random, shutil, sys
import numpy as np
import a2_marcado as m

B = m.BASE
CLAVE = os.path.join(B, "clave_segundo_marcado.csv")

if sys.argv[1] == "preparar":
    assert not os.path.exists(CLAVE), "ya existe el segundo marcado"
    os.makedirs(os.path.join(B, "ciego2")); os.makedirs(os.path.join(B, "marcas2"))
    rng = random.Random(2026)
    with open(CLAVE, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f); w.writerow(["codigo2", "codigo"])
        for g in "CR":
            todos = sorted(x[:-4] for x in os.listdir(os.path.join(B, "ciego")) if x[0] == g)
            for i, c in enumerate(rng.sample(todos, 15), 1):
                w.writerow([f"{g}{900 + i}", c])
                shutil.copyfile(os.path.join(B, "ciego", c + ".png"), os.path.join(B, "ciego2", f"{g}{900 + i}.png"))
    print("30 copias listas")
else:
    m1, m2 = m.leer_marcas(os.path.join(B, "marcas")), m.leer_marcas(os.path.join(B, "marcas2"))
    m.IMGS = os.path.join(B, "ciego")
    filas = []
    for r in csv.DictReader(open(CLAVE, encoding="utf8")):
        t = m.original(r["codigo"]).size
        e = 1024 / max(t); t = (round(t[0] * e), round(t[1] * e))
        a, b = m.zonas(m1[r["codigo"]], t, r["codigo"][0]), m.zonas(m2[r["codigo2"]], t, r["codigo"][0])
        filas.append({**r, **{k: round(float(2 * (a[k] & b[k]).sum() / (a[k].sum() + b[k].sum())), 4) for k in a}})
    res = {}
    for g, n in (("C", "cadera"), ("R", "rodilla")):
        for k in ("hueso", "articulacion", "trocanter"):
            v = [f[k] for f in filas if f["codigo"][0] == g and k in f]
            if v:
                res[f"{n}_{k}"] = {"n": len(v), "media": round(float(np.mean(v)), 3), "mediana": round(float(np.median(v)), 3),
                                   "min": min(v), "max": max(v)}
    os.makedirs("resultados/oe4", exist_ok=True)
    json.dump({"resumen": res, "detalle": filas}, open("resultados/oe4/consistencia_marcado.json", "w", encoding="utf8"),
              ensure_ascii=False, indent=1)
    for k, v in res.items(): print(k, v)
    print(sorted(((f["articulacion"], f["codigo"], f["codigo2"]) for f in filas))[:6])
