"""OE4, Actividad 2: registra la revision de la muestra y congela las zonas (SHA-256) antes de generar mapas."""
import csv, datetime, hashlib, json, os
import a2_marcado as m

SAL = "resultados/oe4/zonas_congeladas.json"
assert not os.path.exists(SAL), "las zonas ya estan congeladas"
LISTA = "documentos/oe4/revision_zonas/lista_revision.csv"
filas = list(csv.DictReader(open(LISTA, encoding="utf8")))
for f in filas:
    f["calificacion"] = f["calificacion"] or "bien"      # respuesta del investigador: todas bien
with open(LISTA, "w", newline="", encoding="utf8") as g:
    w = csv.DictWriter(g, filas[0].keys()); w.writeheader(); w.writerows(filas)
marcas = m.leer_marcas()
assert len(marcas) == 386
sha = lambda b: hashlib.sha256(b).hexdigest()
canon = json.dumps(marcas, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")
json.dump({"fecha": datetime.datetime.now().isoformat(timespec="seconds"), "radiografias": len(marcas),
           "revision": {c: sum(f["calificacion"] == c for f in filas) for c in ("bien", "ajustar", "mal")},
           "sha256_marcas": sha(canon), "sha256_a2_marcado_py": sha(open(m.__file__, "rb").read().replace(b"\r\n", b"\n")),
           "marcas": marcas}, open(SAL, "w", encoding="utf8"), ensure_ascii=False)
d = json.load(open(SAL, encoding="utf8"))
assert sha(json.dumps(d["marcas"], sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")) == d["sha256_marcas"]
print({k: v for k, v in d.items() if k != "marcas"})
