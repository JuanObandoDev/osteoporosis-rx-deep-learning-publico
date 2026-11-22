"""Registra un rango de imágenes: excepciones explícitas y el resto con la clasificación por defecto.
Uso: python reg.py <clasif.csv> <prefijo> <ini> <fin> <defecto> <motivo_defecto> [id:clasif:motivo ...]"""
import sys, csv
f, pre, a, b, dc, dm = sys.argv[1:7]
exc = {}
for e in sys.argv[7:]:
    i, c, m = e.split(":", 2)
    for k in i.split(","):
        exc[int(k)] = (c, m)
existentes = {r[0] for r in csv.reader(open(f, encoding="utf-8"))}
with open(f, "a", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    n = 0
    for k in range(int(a), int(b) + 1):
        idx = "%s%04d" % (pre, k)
        assert idx not in existentes, idx
        c, m = exc.get(k, (dc, dm))
        w.writerow([idx, c, m]); n += 1
print(pre, a, b, n, "registradas;", len(exc), "excepciones")
