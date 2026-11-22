"""Verifica las referencias de la propuesta contra Crossref: busca por titulo y, si traen DOI, resuelve el DOI."""
import json, re, sys, time, difflib, urllib.request, urllib.parse, os
sys.stdout.reconfigure(encoding="utf-8")
SP = os.path.dirname(os.path.abspath(__file__))
refs = json.load(open(os.path.join(SP, "refs_v2.json"), encoding="utf-8"))
UA = {"User-Agent": "verificacion-referencias-tesis/1.0"}


def get(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(2)
    return {"error": str(err)}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("‐", "-"))


def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


out = []
for r in refs:
    n = int(re.match(r"\[(\d+)\]", r).group(1))
    m = re.search(r"«(.+?)»", r)
    titulo = m.group(1) if m else r[5:120]
    doi = re.search(r"10\.\d{4,9}/[^\s,]+", r)
    doi = doi.group(0).rstrip(".") if doi else None
    fila = {"n": n, "titulo": titulo, "doi_ref": doi}
    if doi:
        j = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))
        it = j.get("message") if isinstance(j, dict) and j.get("status") == "ok" else None
        if it:
            t = (it.get("title") or [""])[0]
            fila["doi_titulo"] = t
            fila["doi_sim"] = round(sim(titulo, t), 2)
        else:
            fila["doi_titulo"] = None
    j = get("https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(titulo))
    best = None
    for it in (j.get("message", {}).get("items", []) if isinstance(j, dict) else []):
        t = (it.get("title") or [""])[0]
        s = sim(titulo, t)
        if best is None or s > best["sim"]:
            au = it.get("author", [{}])
            best = {"sim": round(s, 2), "titulo": t, "doi": it.get("DOI"), "revista": (it.get("container-title") or [""])[0],
                    "anio": (it.get("issued", {}).get("date-parts") or [[None]])[0][0],
                    "autor1": (au[0].get("family", "") if au else "")}
    fila["mejor"] = best
    out.append(fila)
    print(n, fila.get("doi_sim"), best and best["sim"], "|", titulo[:70], "->", best and best["titulo"][:70], best and best["anio"])
    time.sleep(0.3)
json.dump(out, open(os.path.join(SP, "refs_verificacion.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
