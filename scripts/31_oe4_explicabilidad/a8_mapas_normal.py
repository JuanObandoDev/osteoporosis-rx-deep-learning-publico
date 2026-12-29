"""OE4, Actividad 8: pruebas de los mapas de la clase normal (Enmienda 7). Uso: cordura | fidelidad | resumir"""
import json, os, sys, time
import numpy as np
import pandas as pd
import a3_cordura as K
import a4_estabilidad as E4
import a6_atajos_fidelidad as Q
A, M = K.A, K.M; SAL = os.path.join(A.RAIZ, "resultados", "oe4", "mapas_normal"); TEC = ("gradcam", "gradcam_pp", "lime")


def cordura():
    os.makedirs(SAL, exist_ok=True); p, _ = A.modelos(); m = K.muestra(); F = []
    for r in A.REGIONES:
        c = p.config[r]; I = [(f, *A.cargar(f)) for f in m[m.region == r].itertuples()]; O = {}
        for f, q, caja in I:
            gc, pp, *_ = M.cams(c["modelo"], c["arq"], q, -1); O[f.Index] = {"gradcam": M.mapa_cam(gc, caja), "gradcam_pp": M.mapa_cam(pp, caja)}
        for s in K.SEMILLAS:
            for e, mod in K.cascada(c["modelo"], c["arq"], s, (1, K.N_ET)):
                for f, q, caja in I:
                    gc, pp, *_ = M.cams(mod, c["arq"], q, -1)
                    for t, g in (("gradcam", gc), ("gradcam_pp", pp)):
                        o = O[f.Index][t]; F.append((r, f.hallazgo, f.ruta_armonizada, t, s, e, int(o.max() <= 0), K.comparar(o, M.mapa_cam(g, caja))[0]))
        pos, SG, W = E4.guardado(r)
        for d in map(json.loads, open(os.path.join(K.SAL, f"lime_{r}.jsonl"), encoding="utf8")):
            if d["etapa"] not in (1, K.N_ET): continue
            i = pos[d["ruta_armonizada"]]; w = np.array(d["pesos"]); y, x = np.where(SG[i] != 255); seg = SG[i][y.min():y.max() + 1, x.min():x.max() + 1]
            o = M.mapa_lime(seg, -W[i][:len(w)]); F.append((r, d["hallazgo"], d["ruta_armonizada"], "lime", d["semilla"], d["etapa"], int(o.max() <= 0), K.comparar(o, M.mapa_lime(seg, -w))[0]))
        print(r, "cordura lista", flush=True)
    pd.DataFrame(F, columns="region hallazgo ruta_armonizada tecnica semilla etapa original_vacio spearman".split()).to_csv(os.path.join(SAL, "cordura.csv"), index=False)


def fidelidad():
    os.makedirs(SAL, exist_ok=True); p, _ = A.modelos(); C = M.prueba().set_index("ruta_armonizada", drop=False); out, t0 = [], time.time()
    for r in A.REGIONES:
        I = pd.read_csv(os.path.join(M.SAL, f"indice_{r}.csv")); c = p.config[r]; pos, SG, W = E4.guardado(r)
        for i, f in enumerate(I.itertuples()):
            if f.p_oe3 >= c["umbral"]: continue
            q, caja = A.cargar(C.loc[f.ruta_armonizada]); img = q[f.y0:f.y1, f.x0:f.x1]; fill = A.L.color(img, "media"); rng = np.random.default_rng([2026, i])
            gc, pp, s, *_ = M.cams(c["modelo"], c["arq"], q, -1); assert abs(s + f.logit_dif) < .05 or abs(s) > 100, (s, f.logit_dif)
            mp = {"gradcam": M.mapa_cam(gc, caja), "gradcam_pp": M.mapa_cam(pp, caja), "lime": M.mapa_lime(SG[i][f.y0:f.y1, f.x0:f.x1], -W[i][np.isfinite(W[i])])}
            xs, vivos = [q], []
            for t in TEC:
                if mp[t].max() <= 0: continue
                z = Q.zona_activa(mp[t]); a, b, d = Q.referencias(z, img, fill, rng); vivos.append(t); xs += [Q.tapar(q, f, v, fill) for v in [z] + a + b]
            y = -Q.logits(c, xs); n = 1 + 2 * Q.REP; base = {"region": r, "particion": f.particion, "ruta_armonizada": f.ruta_armonizada, "grupo_particion": f.grupo_particion, "hallazgo": f.hallazgo, "logit_normal": float(y[0])}
            for t in TEC:
                if t not in vivos: out.append({**base, "tecnica": t, "vacio": 1}); continue
                k = 1 + n * vivos.index(t); v = y[0] - y[k:k + n]; u = -Q.logit_u(c)
                out.append({**base, "tecnica": t, "vacio": 0, "caida_activa": v[0], "caida_azar": v[1:1 + Q.REP].mean(), "caida_control": v[1 + Q.REP:].mean(),
                            "cambia_activa": float(y[k] <= u), "cambia_azar": float((y[k + 1:k + 1 + Q.REP] <= u).mean())})
        print(r, "fidelidad lista %.1f min" % ((time.time() - t0) / 60), flush=True)
    pd.DataFrame(out).to_csv(os.path.join(SAL, "fidelidad.csv"), index=False)


def resumir():
    D = pd.read_csv(os.path.join(SAL, "cordura.csv")); cor, fid, est = [], [], []
    for (r, t, e), g in D.groupby(["region", "tecnica", "etapa"]):
        v = g[g.original_vacio == 0]; u = v.assign(a=v.spearman.abs()).groupby("ruta_armonizada").a.mean().dropna(); rng = np.random.default_rng(2026)
        B = np.median(u.values[rng.integers(len(u), size=(2000, len(u)))], 1); lo, hi = np.percentile(B, [2.5, 97.5]); sin = float(v.spearman.isna().mean())
        dec = "no concluyente" if len(u) < 5 or sin > .2 else "pasa" if hi < .5 else "no pasa"
        cor.append({"region": r, "tecnica": t, "etapa": int(e), "radiografias": len(u), "originales_vacios": int(g[g.original_vacio == 1].ruta_armonizada.nunique()), "sin_comparar": sin, "spearman_abs": [float(u.median()), float(lo), float(hi)], "decision": dec if e == K.N_ET else None})
    F = pd.read_csv(os.path.join(SAL, "fidelidad.csv"))
    for (r, t), g in F.groupby(["region", "tecnica"]):
        v = g[g.vacio == 0]; c = v[["caida_activa", "caida_azar", "caida_control"]].to_numpy(); V = np.c_[c, c[:, 0] - c[:, 1], c[:, 0] - c[:, 2]]; nom = ("caida_activa", "caida_azar", "caida_control", "dif_azar", "dif_control")
        md = Q.boot_np(V, v.grupo_particion, lambda x: np.median(x, 0)); me = Q.boot_np(V, v.grupo_particion, lambda x: x.mean(0))
        fid.append({"region": r, "tecnica": t, "n": len(v), "vacios": int(g.vacio.sum()), "mediana": dict(zip(nom, md)), "media": dict(zip(nom, me)), "fiel": bool(md[3][1] > 0 and md[4][1] > 0), "supera_azar": float((V[:, 3] > 0).mean()),
                    "cambia_activa": float(v.cambia_activa.mean()), "cambia_azar": float(v.cambia_azar.mean())})
    import itertools
    for r in A.REGIONES:
        pos, SG, W = E4.guardado(r); X = {}
        for d in map(json.loads, open(os.path.join(E4.SAL, f"lime_{r}.jsonl"), encoding="utf8")): X.setdefault(d["ruta_armonizada"], []).append(np.array(d["pesos"]))
        J = []
        for k, w in X.items():
            w = [W[pos[k]][:len(w[0])]] + w; t = [{j for j in np.argsort(x, kind="stable")[:5] if x[j] < 0} for x in w]; J.append(np.mean([len(a & b) / len(a | b) if a | b else 0 for a, b in itertools.combinations(t, 2)]))
        est.append({"region": r, "radiografias": len(J), "jaccard_media": float(np.mean(J)), "jaccard_min": float(np.min(J))})
    json.dump({"cordura": cor, "fidelidad": fid, "estabilidad_lime": est}, open(os.path.join(SAL, "resumen_mapas_normal.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    fm = lambda v: [round(x, 3) for x in v] if isinstance(v, list) else ({k: [round(x, 2) for x in y] for k, y in v.items()} if isinstance(v, dict) else v)
    import textwrap
    print(pd.DataFrame(cor).map(fm).to_string()); [print(fm({k: v for k, v in f["mediana"].items()}), {k: (round(v, 3) if isinstance(v, float) else v) for k, v in f.items() if not isinstance(v, dict)}) for f in fid]; print(pd.DataFrame(est).round(3).to_string())


if __name__ == "__main__":
    {"cordura": cordura, "fidelidad": fidelidad, "resumir": resumir}[sys.argv[1]]()
