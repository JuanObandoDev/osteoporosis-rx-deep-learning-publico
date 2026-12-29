"""OE4, Actividad 4: estabilidad de LIME entre semillas y acuerdo entre tecnicas (plan, seccion 6, puntos 7 y 8, y Enmienda 4).

Uso: comprobar | lime [regiones] | acuerdo [regiones] | resumir. "lime" guarda cada explicacion y se puede reanudar.
"""
import itertools, json, os, sys, time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from math import comb
from scipy.stats import rankdata
import a3_cordura as K
A, L, M = K.A, K.L, K.M

SAL = os.path.join(A.RAIZ, "resultados", "oe4", "estabilidad")
E4 = next(e for e in A.PLAN["enmiendas"] if e["numero"] == 4)
SEMILLAS, TOP = E4["estabilidad_lime"]["semillas"], E4["estabilidad_lime"]["segmentos_principales"]
PARES = [("gradcam", "gradcam_pp"), ("gradcam", "lime"), ("gradcam_pp", "lime")]


def guardado(r):
    z = np.load(os.path.join(M.SAL, f"lime_{r}.npz")); return {k: i for i, k in enumerate(z["ruta"])}, z["segmentos"], z["pesos"]


def explicar(mo, f, SG, W, i, semilla):
    q, (y0, y1, x0, x1) = A.cargar(f); seg = SG[i][y0:y1, x0:x1].astype(np.int64)
    e, _ = L.explicar(mo, q, (y0, y1, x0, x1), M.ELEGIDA["segmentos"], M.ELEGIDA["relleno"], semilla, A.P["muestras"], seg)
    w = np.zeros(int(seg.max()) + 1); w[[k for k, _ in e.local_exp[1]]] = [v for _, v in e.local_exp[1]]
    return w, float(e.score)


def comprobar():
    """Repetir la semilla 2026 debe dar los pesos ya guardados."""
    _, Mo = A.modelos(); m = K.muestra()
    for r in A.REGIONES:
        pos, SG, W = guardado(r); f = next(m[m.region == r].itertuples()); i = pos[f.ruta_armonizada]; w, _ = explicar(Mo[r], f, SG, W, i, SEMILLAS[0])
        print(r, "dif max %.2e de %.3f" % (np.abs(w - W[i][:len(w)]).max(), np.abs(w).max()), flush=True)


def lime(regiones=A.REGIONES):
    os.makedirs(SAL, exist_ok=True); _, Mo = A.modelos(); m = K.muestra(); t0 = time.time()
    for r in regiones:
        arch = os.path.join(SAL, f"lime_{r}.jsonl"); hechas = set(); pos, SG, W = guardado(r)
        if os.path.exists(arch): hechas = {(d["ruta_armonizada"], d["semilla"]) for d in map(json.loads, open(arch, encoding="utf8"))}
        for s in SEMILLAS[1:]:
            for f in m[m.region == r].itertuples():
                if (f.ruta_armonizada, s) in hechas: continue
                w, r2 = explicar(Mo[r], f, SG, W, pos[f.ruta_armonizada], s); assert np.isfinite(w).all()
                with open(arch, "a", encoding="utf8") as g:
                    g.write(json.dumps({"region": r, "ruta_armonizada": f.ruta_armonizada, "semilla": s, "r2": r2, "pesos": w.tolist()}) + "\n")
            print(r, s, "%.1f min" % ((time.time() - t0) / 60), flush=True)


def acuerdo(regiones=A.REGIONES):
    os.makedirs(SAL, exist_ok=True)
    for r in regiones:
        I = pd.read_csv(os.path.join(M.SAL, f"indice_{r}.csv")); c = np.load(os.path.join(M.SAL, f"cam_{r}.npz")); G, P = c["gradcam"], c["gradcam_pp"]
        pos, SG, W = guardado(r); assert I.ruta_armonizada.tolist() == list(pos) == c["ruta"].tolist()
        rng = np.random.default_rng(2026)
        otro = [int(rng.choice(np.flatnonzero((I.particion == f.particion) & (I.grupo_particion != f.grupo_particion)))) for f in I.itertuples()]

        def mapas(i):
            f = I.loc[i]; y0, y1, x0, x1 = caja = (f.y0, f.y1, f.x0, f.x1); s = SG[i][y0:y1, x0:x1]
            return {"gradcam": M.mapa_cam(G[i], caja), "gradcam_pp": M.mapa_cam(P[i], caja), "lime": M.mapa_lime(s, W[i])}

        def rho(a, b):
            if a.shape != b.shape: b = F.interpolate(torch.from_numpy(b)[None, None], size=a.shape, mode="nearest")[0, 0].numpy()
            return None if np.ptp(a) == 0 or np.ptp(b) == 0 else float(np.corrcoef(rankdata(a), rankdata(b))[0, 1])
        out = []
        for i, f in enumerate(I.itertuples()):
            m, o = mapas(i), mapas(otro[i])
            for a, b in PARES:
                out.append((r, f.particion, f.ruta_armonizada, f.grupo_particion, f.hallazgo, f"{a}|{b}", rho(m[a], m[b]), rho(m[a], o[b])))
        pd.DataFrame(out, columns="region particion ruta_armonizada grupo_particion hallazgo par spearman spearman_otra".split()).to_csv(os.path.join(SAL, f"acuerdo_{r}.csv"), index=False)
        print(r, "listo", len(I), flush=True)


def ic(v, grupo, f, n=2000):
    """IC95 por remuestreo de grupos; v: vector o matriz por radiografia."""
    v = np.asarray(v, float); u, g = np.unique(grupo, return_inverse=True); idx = [np.flatnonzero(g == k) for k in range(len(u))]; rng = np.random.default_rng(2026)
    B = [f(v[np.concatenate([idx[k] for k in rng.integers(len(u), size=len(u))])]) for _ in range(n)]
    return [float(f(v)), *map(float, np.percentile(B, [2.5, 97.5]))]


def resumir():
    azar = lambda a, b, n: sum(comb(a, i) * comb(n - a, b - i) / comb(n, b) * i / (a + b - i) for i in range(1, min(a, b) + 1))
    m = K.muestra(); E, F_ = [], []
    for r in A.REGIONES:
        pos, SG, W = guardado(r); D = [json.loads(l) for l in open(os.path.join(SAL, f"lime_{r}.jsonl"), encoding="utf8")]; assert len(D) == 30 * (len(SEMILLAS) - 1)
        X = {(d["ruta_armonizada"], d["semilla"]): np.array(d["pesos"]) for d in D}; assert len(X) == len(D)
        for f in m[m.region == r].itertuples():
            n = int(np.isfinite(W[pos[f.ruta_armonizada]]).sum()); w = [W[pos[f.ruta_armonizada]][:n]] + [X[f.ruta_armonizada, s] for s in SEMILLAS[1:]]
            t = [frozenset(k for k in np.argsort(-x, kind="stable")[:TOP] if x[k] > 0) for x in w]; q = list(itertools.combinations(t, 2)); assert len(q) == 10
            E.append({"region": r, "ruta_armonizada": f.ruta_armonizada, "grupo_particion": f.grupo_particion, "hallazgo": f.hallazgo, "segmentos": n,
                      "jaccard": np.mean([len(a & b) / len(a | b) if a | b else 0 for a, b in q]), "azar": np.mean([azar(len(a), len(b), n) for a, b in q]),
                      "en_las_5": len(frozenset.intersection(*t)), "min_positivos": min(map(len, t))})
    E = pd.DataFrame(E); E.to_csv(os.path.join(SAL, "estabilidad_lime.csv"), index=False); est = []
    for r in A.REGIONES:
        g = E[E.region == r]
        est.append({"region": r, "radiografias": len(g), "jaccard": ic(g.jaccard, g.grupo_particion, np.mean), "azar": float(g.azar.mean()), "jaccard_min": float(g.jaccard.min()),
                    "por_debajo_0_5": int((g.jaccard < .5).sum()), "comunes_a_las_5_media": float(g.en_las_5.mean()), "normal": float(g[g.hallazgo == 0].jaccard.mean()), "hallazgo": float(g[g.hallazgo == 1].jaccard.mean())})
    C = pd.concat([pd.read_csv(os.path.join(SAL, f"acuerdo_{r}.csv")) for r in A.REGIONES])
    for (r, p, par), g in C.groupby(["region", "particion", "par"], sort=False):
        u = g.dropna(subset=["spearman"]); d = g.dropna(subset=["spearman", "spearman_otra"])
        F_.append({"region": r, "particion": p, "par": par, "radiografias": len(g), "sin_comparar": len(g) - len(u), "spearman": ic(u.spearman, u.grupo_particion, np.median),
                   "p25_p75": np.percentile(u.spearman, [25, 75]).tolist(), "otra": float(d.spearman_otra.median()),
                   "diferencia": ic(d.spearman - d.spearman_otra, d.grupo_particion, np.median)})
    json.dump({"semillas": SEMILLAS, "estabilidad_lime": est, "acuerdo": F_}, open(os.path.join(SAL, "resumen_estabilidad.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    fmt = lambda v: [round(x, 3) for x in v] if isinstance(v, list) else v
    print(pd.DataFrame(est).map(fmt).round(3).T.to_string(), "\n", pd.DataFrame(F_).map(fmt).round(3).to_string())


if __name__ == "__main__":
    {"comprobar": comprobar, "lime": lime, "acuerdo": acuerdo, "resumir": resumir}[sys.argv[1]](*([sys.argv[2:]] if sys.argv[2:] else []))
