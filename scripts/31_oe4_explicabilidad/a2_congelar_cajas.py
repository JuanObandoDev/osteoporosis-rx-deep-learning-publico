"""OE4, Actividad 2: congela las cajas de mandibula (SHA-256) tras el visto bueno del investigador y antes de los mapas."""
import datetime, hashlib, json, os

ENT, SAL = "resultados/oe4/cajas_mandibula.json", "resultados/oe4/cajas_mandibula_congeladas.json"
assert not os.path.exists(SAL), "las cajas ya estan congeladas"
canon = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")).hexdigest()
d = json.load(open(ENT, encoding="utf8"))
assert len(d["radiografias"]) == 235
d = {"fecha": datetime.datetime.now().isoformat(timespec="seconds"), "revision": "aprobadas por el investigador (8 ejemplos y la excluida)",
     "sha256_radiografias": canon(d["radiografias"]), **d}
json.dump(d, open(SAL, "w", encoding="utf8"), ensure_ascii=False, indent=1)
assert canon(json.load(open(SAL, encoding="utf8"))["radiografias"]) == d["sha256_radiografias"]
os.remove(ENT)      # misma informacion, ya congelada
print(d["fecha"], d["sha256_radiografias"], d["resumen"])
