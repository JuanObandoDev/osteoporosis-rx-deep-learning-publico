"""OE4, Actividad 2: eleccion de los parametros de LIME solo con validacion (plan, seccion 3 y Enmienda 2).

Uso: comprobar | correr | resumir, y opcionalmente las regiones. "correr" guarda cada explicacion al terminar y se puede reanudar.
"""
import io, itertools, json, os, sys, time, zipfile
import numpy as np
import pandas as pd
from PIL import Image
from math import comb
import a2_lime as L
from a2_cajas_mandibula import CLUJ, CORPUS, RAIZ, recorte
from pipeline import preprocesamiento as pre
from pipeline.mapa_calor import _caja_contenido

PLAN = json.load(open(os.path.join(RAIZ, "documentos", "oe4", "plan_analisis_OE4.json"), encoding="utf8"))
P, E2 = PLAN["lime"], next(e for e in PLAN["enmiendas"] if e["numero"] == 2)["lime"]
S = P["seleccion"]
SAL = os.path.join(RAIZ, "resultados", "oe4", "lime_validacion")
REGIONES = ("rodilla", "cadera", "mandibula")
SEMILLAS = [P["semilla"] + k for k in range(S["semillas"])]
COMBOS = list(itertools.product(S["segmentos"], S["relleno"]))
TOP = E2["jaccard"]["segmentos_principales"]


def muestra():
    """5 normales y 5 con hallazgo por region, sin repetir grupo: se sortea el grupo y luego una imagen del grupo."""
    C = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), dtype=str)
    C = C[(C.particion == S["particion"]) & C.hallazgo_capa3.notna()].sort_values("ruta_armonizada")
    rng, out = np.random.default_rng(P["semilla"]), []
    for r in REGIONES:
        usados = set()
        for h, n in (("0", E2["muestra_validacion"]["normal"]), ("1", E2["muestra_validacion"]["con_hallazgo"])):
            t = C[(C.region_pipeline == r) & (C.hallazgo_capa3 == h) & ~C.grupo_particion.isin(usados)]
            for g in rng.choice(sorted(t.grupo_particion.unique()), n, replace=False):
                q = t[t.grupo_particion == g]
                f = q.iloc[rng.integers(len(q))]; usados.add(g)
                out.append({"region": r, "hallazgo": int(h), "dataset": f.dataset, "grupo_particion": g, "path": f.path,
                            "ruta_armonizada": f.ruta_armonizada})
    return pd.DataFrame(out)


def cargar(f):
    """Cuadrado de 512 que recibe el modelo y caja del contenido sin relleno negro."""
    with zipfile.ZipFile(os.path.join(CORPUS, f"corpus_{f.region}.zip")) as z:
        nombres = set(z.namelist()); k = f.ruta_armonizada
        k = next(x for x in (k, k.split("/", 1)[-1], "v3/" + k) if x in nombres)
        a = np.asarray(Image.open(io.BytesIO(z.read(k))).convert("L"))
    if f.region == "mandibula":
        b = pre.base(os.path.join(CLUJ, f.path))
        assert np.array_equal(pre.mandibula_g3i1(b), a)
        _, _, h, w = recorte(b); s = max(h, w); e = 512 / s
        y, x = (s - h) // 2, (s - w) // 2
        caja = (int(np.ceil(y * e)), int((y + h) * e), int(np.ceil(x * e)), int((x + w) * e))
    else:
        y, x, h, w = _caja_contenido(*a.shape); caja = (y, y + h, x, x + w)
    return L.ent.cuadrado(a), caja


def modelos():
    from pipeline.pipeline import Pipeline
    p = Pipeline(usar_capa0=False)
    return p, {r: L.Modelo(p, r) for r in REGIONES}


def comprobar(regiones=REGIONES):
    """La version en GPU frente al paquete sin modificar, con las mismas semillas; y la entrada frente al pipeline."""
    p, M = modelos(); m = muestra()
    print(m.groupby(["region", "hallazgo", "dataset"]).size().to_string())
    for r in regiones:
        f = m[m.region == r].iloc[-1]; q, caja = cargar(f); y0, y1, x0, x1 = caja
        z = float(M[r].logit(L.torch.from_numpy(q[None]).to(L.ent.DEVICE))[0])
        pr = p.probabilidades(r, [q])[0, 1]
        for rel in S["relleno"]:
            e, seg = L.explicar(M[r], q, caja, 50, rel, 2026, 128)

            def fn(x):
                c = np.repeat(q[None], len(x), 0); c[:, y0:y1, x0:x1] = x[..., 0]
                v = M[r].logit(L.torch.from_numpy(c).to(L.ent.DEVICE)).cpu().numpy(); return np.c_[-v, v]
            img = q[y0:y1, x0:x1]
            o = L.lime_image.LimeImageExplainer(random_state=2026).explain_instance(
                img, fn, labels=(1,), top_labels=None, hide_color=L.color(img, rel), num_samples=128, batch_size=32,
                segmentation_fn=lambda _: seg, random_seed=2026)
            a, b = dict(e.local_exp[1]), dict(o.local_exp[1])
            print(r, rel, "seg", len(a), "dif max peso %.2e de %.3f" % (max(abs(a[k] - b[k]) for k in a), max(map(abs, b.values()))),
                  "R2 %.4f %.4f" % (e.score, o.score), "p %.5f pipeline %.5f" % (1 / (1 + np.exp(-z)), pr))
        u = L.torch.from_numpy(np.repeat(q[None], 64, 0)).to(L.ent.DEVICE)
        for lote in (16, 32):
            M[r].logit(u[:lote]); L.torch.cuda.synchronize(); t = time.time()
            for _ in range(256 // lote): M[r].logit(u[:lote])
            L.torch.cuda.synchronize(); print("   lote", lote, "%.0f img/s" % (256 / (time.time() - t)))


def correr(regiones=REGIONES):
    os.makedirs(SAL, exist_ok=True)
    m = muestra(); m.to_csv(os.path.join(SAL, "muestra.csv"), index=False)
    arch = os.path.join(SAL, "explicaciones.jsonl"); hechas = set()
    if os.path.exists(arch):
        for l in open(arch, encoding="utf8"):
            d = json.loads(l); hechas.add((d["ruta_armonizada"], d["segmentos"], d["relleno"], d["semilla"]))
    _, M = modelos(); t0 = time.time(); n = 0
    for f in m[m.region.isin(regiones)].itertuples():
        q, caja = cargar(f); y0, y1, x0, x1 = caja
        for s in S["segmentos"]:
            seg = L.segmentar(np.repeat(q[y0:y1, x0:x1, None], 3, 2), s)
            for rel, sem in itertools.product(S["relleno"], SEMILLAS):
                if (f.ruta_armonizada, s, rel, sem) in hechas: continue
                e, _ = L.explicar(M[f.region], q, caja, s, rel, sem, P["muestras"], seg)
                w = sorted(((int(k), float(v)) for k, v in e.local_exp[1]), key=lambda t: -t[1])
                with open(arch, "a", encoding="utf8") as g:
                    g.write(json.dumps({"region": f.region, "hallazgo": f.hallazgo, "ruta_armonizada": f.ruta_armonizada,
                                        "segmentos": s, "relleno": rel, "semilla": sem, "obtenidos": int(seg.max()) + 1,
                                        "r2": float(e.score), "pesos": w}) + "\n")
                n += 1
        print(f.Index + 1, "de", len(m), f.region, n, "explicaciones, %.1f min" % ((time.time() - t0) / 60), flush=True)


def resumir():
    D = pd.read_json(os.path.join(SAL, "explicaciones.jsonl"), lines=True)
    assert len(D) == 30 * len(COMBOS) * len(SEMILLAS)
    D["top"] = [frozenset(k for k, v in w if v > 0) if sum(v > 0 for _, v in w) <= TOP
                else frozenset(k for k, v in w[:TOP]) for w in D.pesos]
    azar = lambda a, b, n: sum(comb(a, i) * comb(n - a, b - i) / comb(n, b) * i / (a + b - i) for i in range(1, min(a, b) + 1))
    F = []
    for (r, im, s, rel), g in D.groupby(["region", "ruta_armonizada", "segmentos", "relleno"]):
        pares = list(itertools.combinations(g.top, 2)); assert len(pares) == 3
        n = g.obtenidos.iloc[0]
        F.append((r, im, s, rel, np.mean([len(a & b) / len(a | b) if a | b else 0 for a, b in pares]),
                  np.mean([azar(len(a), len(b), n) for a, b in pares]), g.r2.mean(), n, min(map(len, g.top))))
    F = pd.DataFrame(F, columns="region imagen segmentos relleno jaccard azar r2 obtenidos min_top".split())
    R = F.groupby(["segmentos", "relleno", "region"])[["jaccard", "azar", "r2", "obtenidos"]].mean()
    G = R.groupby(["segmentos", "relleno"]).mean()
    c = G[G.jaccard.max() - G.jaccard < S["empate"]]
    el = c.r2.idxmax()
    print(R.round(3).to_string(), "\n", G.round(3).to_string(), "\nempatadas:", list(c.index), "elegida:", el,
          "\nimagenes con menos de 5 positivos:", int((F.min_top < TOP).sum()))
    json.dump({"elegida": {"segmentos": int(el[0]), "relleno": el[1]}, "empatadas": [[int(a), b] for a, b in c.index],
               "por_combinacion": G.reset_index().to_dict("records"), "por_region": R.reset_index().to_dict("records"),
               "semillas": SEMILLAS, "muestras": P["muestras"]},
              open(os.path.join(SAL, "seleccion.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"comprobar": comprobar, "correr": correr, "resumir": resumir}[sys.argv[1]](*([sys.argv[2:]] if sys.argv[2:] else []))
