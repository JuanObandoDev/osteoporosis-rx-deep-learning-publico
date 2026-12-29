"""OE4, Actividad 2: cajas de lesion de mandibula (Cluj, clases 5 y 7) en el cuadrado de 512 que recibe el modelo.

original -> base (lado mayor 1 024) -> recorte G3 -> relleno a cuadrado -> 512. Comprueba que cada imagen reprocesada sea
identica a la del corpus. No carga modelos ni predicciones. Deja las cajas sin congelar y las laminas de ejemplo.
"""
import io, json, os, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline import preprocesamiento as pre  # noqa: E402

CORPUS = os.path.join(RAIZ, "resultados", "tesis_corpus", "v3")
CLUJ = r"C:\tesis_datos\cluj_zenodo\extraido"
SAL = os.path.join(RAIZ, "resultados", "oe4", "cajas_mandibula.json")
FIG = os.path.join(RAIZ, "documentos", "oe4", "revision_cajas")
LADO, CLASES = 512, {5: "reabsorcion osea", 7: "periodontitis apical"}
COLOR = {5: "#ffb000", 7: "#00d0ff"}


def recorte(b):
    """Desplazamiento (y, x) y tamano del recorte G3 dentro de la base, comprobados contra la funcion del corpus."""
    b = np.ascontiguousarray(b)
    r = pre._roi_mandibula(b)
    d = r.__array_interface__["data"][0] - b.__array_interface__["data"][0]
    y, x = d // b.strides[0], d % b.strides[0] // b.itemsize
    h, w = r.shape
    assert np.array_equal(b[y:y + h, x:x + w], r)
    return y, x, h, w


def leer_cajas(path):
    lab = os.path.join(CLUJ, path.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt")
    out = []
    for n in (l.split() for l in open(lab, encoding="utf8") if l.strip()):
        if int(n[0]) in CLASES:
            cx, cy, w, h = map(float, n[1:])
            out.append((int(n[0]), cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    return out


def procesar(f):
    path, ruta, particion, hallazgo, grupo = f
    b = pre.base(os.path.join(CLUJ, path))
    H, W = b.shape
    y, x, h, w = recorte(b)
    with zipfile.ZipFile(os.path.join(CORPUS, "corpus_mandibula.zip")) as z:
        assert np.array_equal(np.asarray(Image.open(io.BytesIO(z.read(ruta))).convert("L")), pre.mandibula_g3i1(b)), path
    s = max(h, w); e = LADO / s; oy, ox = (s - h) // 2, (s - w) // 2
    contenido = [ox * e, oy * e, (ox + w) * e, (oy + h) * e]
    cajas, m = [], np.zeros((h, w), bool)
    for c, x0, y0, x1, y1 in leer_cajas(path):
        a = np.array([x0 * W - x, y0 * H - y, x1 * W - x, y1 * H - y])
        r = np.array([max(a[0], 0), max(a[1], 0), min(a[2], w), min(a[3], h)])
        area = max(r[2] - r[0], 0) * max(r[3] - r[1], 0)
        vis = area / ((a[2] - a[0]) * (a[3] - a[1]))
        if vis > 0:
            m[int(r[1]):int(np.ceil(r[3])), int(r[0]):int(np.ceil(r[2]))] = True
            r = (r + [ox, oy, ox, oy]) * e
        cajas.append({"clase": c, "visible": round(float(vis), 4),
                      "caja_512": [round(float(v), 2) for v in r] if vis > 0 else None})
    return {"ruta_armonizada": ruta, "path": path, "particion": particion, "hallazgo": int(hallazgo),
            "grupo_particion": grupo, "contenido_512": [round(float(v), 2) for v in contenido],
            "recorte_base": [int(v) for v in (y, x, h, w)], "proporcion_area": float(m.mean()), "cajas": cajas}


def par(d, alto=400):
    """Original con el recorte (verde) y las cajas, junto a la entrada del modelo con las cajas."""
    b = pre.base(os.path.join(CLUJ, d["path"])); H, W = b.shape
    izq = Image.fromarray(pre.a_uint8(b)).convert("RGB"); g = ImageDraw.Draw(izq)
    y, x, h, w = d["recorte_base"]; g.rectangle((x, y, x + w, y + h), outline="#30e060", width=3)
    for c, x0, y0, x1, y1 in leer_cajas(d["path"]):
        g.rectangle((x0 * W, y0 * H, x1 * W, y1 * H), outline=COLOR[c], width=2)
    der = Image.fromarray(pre.mandibula_g3i1(b)).resize((LADO, LADO), Image.BILINEAR).convert("RGB")
    g = ImageDraw.Draw(der)
    for c in d["cajas"]:
        if c["caja_512"]:
            g.rectangle(c["caja_512"], outline=COLOR[c["clase"]], width=2)
    return izq.resize((round(W * alto / H), alto)), der


def lamina(filas, nombre):
    f, A = ImageFont.truetype("arialbd.ttf", 22), LADO
    pares = [(t, *par(d, A)) for t, d in filas]
    W = max(i.width for _, i, _ in pares) + LADO + 30
    out = Image.new("RGB", (W, len(pares) * (A + 44) + 40), "white"); g = ImageDraw.Draw(out)
    g.text((10, 8), "Verde: recorte G3   Naranja: reabsorción ósea   Celeste: periodontitis apical", fill="black", font=f)
    for k, (t, i, r) in enumerate(pares):
        y = 40 + k * (A + 44)
        g.text((10, y + 6), t, fill="black", font=f); out.paste(i, (10, y + 36)); out.paste(r, (W - LADO - 10, y + 36))
    out.save(os.path.join(FIG, nombre))


if __name__ == "__main__":
    assert not os.path.exists(SAL.replace(".json", "_congeladas.json")), "las cajas ya estan congeladas"
    os.makedirs(FIG, exist_ok=True)
    C = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), dtype=str)
    C = C[(C.region_pipeline == "mandibula") & C.hallazgo_capa3.notna() & C.particion.isin(["prueba", "prueba_externa"])]
    C = C.sort_values("ruta_armonizada")
    with ProcessPoolExecutor(6) as ex:
        R = list(ex.map(procesar, C[["path", "ruta_armonizada", "particion", "hallazgo_capa3", "grupo_particion"]].values.tolist(),
                        chunksize=8))
    assert all(bool(d["cajas"]) == bool(d["hallazgo"]) for d in R)
    res = {}
    for p in ("prueba", "prueba_externa"):
        q = [d for d in R if d["particion"] == p and d["hallazgo"]]
        v = sorted((d for d in q if d["proporcion_area"] > 0), key=lambda d: d["proporcion_area"])
        res[p] = {"con_hallazgo": len(q), "lesion_visible": len(v), "cajas": sum(len(d["cajas"]) for d in q),
                  "cajas_visibles": sum(c["visible"] > 0 for d in q for c in d["cajas"]),
                  "mediana_area": float(np.median([d["proporcion_area"] for d in v]))}
        cu = (0, .25, .5, .75, 1) if p == "prueba" else (0, .5, 1)
        fil = [(f"{'Interna' if p == 'prueba' else 'Externa'}, percentil {int(k * 100)} de área de lesión: "
                f"{100 * v[round(k * (len(v) - 1))]['proporcion_area']:.2f} %".replace(".", ","), v[round(k * (len(v) - 1))]) for k in cu]
        fil += [("Interna, lesión fuera del recorte (excluida)", d) for d in q if d["proporcion_area"] == 0]
        for j in range(0, len(fil), 3):
            lamina(fil[j:j + 3], f"cajas_{p}_{j // 3 + 1}.png")
    json.dump({"lado": LADO, "clases": CLASES, "resumen": res, "radiografias": R}, open(SAL, "w", encoding="utf8"),
              ensure_ascii=False, indent=1)
    print(len(R), "identicas al corpus;", json.dumps(res))
