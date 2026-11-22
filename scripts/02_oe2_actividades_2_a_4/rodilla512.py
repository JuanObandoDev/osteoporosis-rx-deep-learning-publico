"""Activa la variante OAI nativo 512 en los analisis de rodilla 1 y 2."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
for i in (1, 2):
    f = "analisisExploratorioDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    hits = [c for c in nb["cells"] if "OAI_VARIANTES_EXTRA = []" in "".join(c["source"])]
    assert len(hits) == 1, (f, len(hits))
    s = "".join(hits[0]["source"])
    linea = [l for l in s.split("\n") if l.startswith("OAI_VARIANTES_EXTRA = []")][0]
    s = s.replace(linea, 'OAI_VARIANTES_EXTRA = [("nativo", 512)]   # la mejor variante en Kaggle; se agrega para comparar modelos entre regiones')
    viejo = [l for l in s.split("\n") if l.startswith("CACHE_ONLY = ")][0]
    s = s.replace(viejo, "CACHE_ONLY = False   # False para extraer la variante OAI nativo 512 (los demas embeddings se leen del cache)")
    L = s.split("\n")
    hits[0]["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")
