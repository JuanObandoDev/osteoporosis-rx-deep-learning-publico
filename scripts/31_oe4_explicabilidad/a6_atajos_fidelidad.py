"""OE4, Actividad 6: atajos y fidelidad (plan, seccion 6, puntos 5 y 6, y Enmienda 6).

Uso: comprobar | fidelidad [regiones] | resumir
"""
import json, os, sys, time
import a5_localizacion as X
import numpy as np
import pandas as pd
import torch
A, M = X.A, X.M
SAL = os.path.join(X.OE4, "atajos_fidelidad")
E6 = next(e for e in A.PLAN["enmiendas"] if e["numero"] == 6); FI = E6["fidelidad"]
FRAC, REP, NC, TOL = A.PLAN["fidelidad"]["fraccion_tapada"], FI["repeticiones"], FI["control"]["candidatas"], FI["control"]["tolerancia"]


def zona_activa(m):
    """Mascara con exactamente el 10 % de los pixeles mas activos; los empates (LIME) entran en orden de lectura."""
    k = round(FRAC * m.size); z = np.zeros(m.size, bool); z[np.argsort(-m.ravel(), kind="stable")[:k]] = True
    return z.reshape(m.shape)


def poner(z, v):
    """v = (reflejo vertical, reflejo horizontal, desplazamiento y, desplazamiento x)."""
    z = z[::-1] if v[0] else z; z = z[:, ::-1] if v[1] else z
    return np.roll(z, (v[2], v[3]), (0, 1))


def sortear(rng, n, forma): return np.c_[rng.integers(2, size=(n, 2)), rng.integers(forma[0], size=n), rng.integers(forma[1], size=n)]


def referencias(z, img, fill, rng):
    """10 zonas al azar y 10 igualadas por el cambio medio de intensidad que produce taparlas."""
    c = np.abs(img.astype(np.float64) - fill); a, k = c[z].mean(), z.sum(); azar = [poner(z, v) for v in sortear(rng, REP, z.shape)]
    can, F = sortear(rng, NC, z.shape), np.fft.rfft2(c)
    # cambio medio de todos los desplazamientos a la vez, con una correlacion circular por reflejo
    T = {(i, j): np.fft.irfft2(F * np.conj(np.fft.rfft2(poner(z, (i, j, 0, 0)).astype(float))), s=z.shape) / k for i in (0, 1) for j in (0, 1)}
    dif = np.array([abs(T[i, j][y, x] - a) for i, j, y, x in can]) / max(a, 1e-6); ok = np.flatnonzero(dif <= TOL)
    e = rng.choice(ok, REP, replace=False) if len(ok) >= REP else np.argsort(dif)[:REP]; con = [poner(z, can[i]) for i in e]
    assert abs(c[con[0]].mean() - T[tuple(can[e[0]][:2])][tuple(can[e[0]][2:])]) < 1e-6
    return azar, con, float(dif[e].mean())


@torch.inference_mode()
def logits(c, xs):
    out = []
    for k in range(0, len(xs), 16):
        z = c["modelo"](A.L.ent.entrada(torch.from_numpy(np.stack(xs[k:k + 16])).to(A.L.ent.DEVICE), c["arq"])).float(); out.append((z[:, 1] - z[:, 0]).cpu().numpy())
    return np.concatenate(out)


def tapar(q, f, z, fill):
    x = q.copy(); x[f.y0:f.y1, f.x0:f.x1][z] = fill; return x


def comprobar():
    """Las zonas al azar conservan el tamano, tapar nada no cambia la salida y los logits coinciden con los guardados."""
    p, _ = A.modelos(); C = M.prueba().set_index("ruta_armonizada", drop=False); rng = np.random.default_rng(0)
    for r in A.REGIONES:
        I, mapas, _ = X.cargar_mapas(r); D = []
        for i in rng.choice(len(I), 6, replace=False):
            f = I.loc[i]; q, _k = A.cargar(C.loc[f.ruta_armonizada]); m = mapas(i, f); img = q[f.y0:f.y1, f.x0:f.x1]; fill = A.L.color(img, "media")
            for t in X.TEC:
                z = zona_activa(m[t]); assert z.sum() == round(FRAC * z.size); assert m[t].max() == 0 or m[t][z].min() >= m[t][~z].max()
                a, b, d = referencias(z, img, fill, rng); assert all(v.sum() == z.sum() and v.shape == z.shape for v in a + b)
            y = logits(p.config[r], [q, tapar(q, f, np.zeros_like(z), fill)]); D.append((abs(y[0] - f.logit_dif), abs(y[0] - y[1]), d))
        print(r, "dif logit guardado %.1e | tapar nada %.1e | desajuste del control %.3f" % tuple(np.max(D, 0)), flush=True)


def fidelidad(*regiones):
    os.makedirs(SAL, exist_ok=True); p, _ = A.modelos(); C = M.prueba().set_index("ruta_armonizada", drop=False); datos = X.leer_zonas()
    for r in regiones or A.REGIONES:
        I, mapas, _ = X.cargar_mapas(r); c = p.config[r]; out, tz, t0 = [], [], time.time()
        for i, f in enumerate(I.itertuples()):
            q, _k = A.cargar(C.loc[f.ruta_armonizada]); img = q[f.y0:f.y1, f.x0:f.x1]; fill = A.L.color(img, "media"); m = mapas(i, f); rng = np.random.default_rng([2026, i])
            xs, meta = [q], []
            for t in X.TEC:
                if m[t].max() <= 0: meta.append((t, None)); continue
                z = zona_activa(m[t]); a, b, d = referencias(z, img, fill, rng); meta.append((t, d)); xs += [tapar(q, f, v, fill) for v in [z] + a + b]
            if r != "mandibula": h = X.zonas(r, f, datos)["hueso"]; xs += [tapar(q, f, ~h, fill), tapar(q, f, h, fill)]
            y = logits(c, xs); k = 1; base = {"region": r, "particion": f.particion, "dataset": f.dataset, "ruta_armonizada": f.ruta_armonizada, "grupo_particion": f.grupo_particion, "hallazgo": f.hallazgo, "logit": float(y[0])}
            for t, d in meta:
                if d is None: out.append({**base, "tecnica": t, "vacio": 1}); continue
                v = y[k:k + 1 + 2 * REP]; k += len(v); s = y[0] - v
                out.append({**base, "tecnica": t, "vacio": 0, "caida_activa": s[0], "caida_azar": s[1:1 + REP].mean(), "caida_control": s[1 + REP:].mean(), "desajuste_control": d,
                            "logit_activa": v[0], **{f"cambia_{n}": float((w < logit_u(c)).mean()) for n, w in (("activa", v[:1]), ("azar", v[1:1 + REP]), ("control", v[1 + REP:]))}})
            if r != "mandibula": tz.append({**base, "logit_solo_hueso": y[k], "logit_sin_hueso": y[k + 1], "umbral_logit": logit_u(c)})
            if (i + 1) % 50 == 0: print(r, i + 1, "%.1f min" % ((time.time() - t0) / 60), flush=True)
        D = pd.DataFrame(out); D["umbral_logit"] = logit_u(c); D.to_csv(os.path.join(SAL, f"fidelidad_{r}.csv"), index=False)
        if tz: pd.DataFrame(tz).to_csv(os.path.join(SAL, f"hueso_{r}.csv"), index=False)
        print(r, "listo %.1f min" % ((time.time() - t0) / 60), flush=True)


def logit_u(c): return float(np.log(c["umbral"] / (1 - c["umbral"])))


def boot(D, f, n=2000):
    """f(D) -> vector; IC95 por remuestreo de grupos."""
    u, g = np.unique(D.grupo_particion, return_inverse=True); idx = [np.flatnonzero(g == k) for k in range(len(u))]; rng = np.random.default_rng(2026); e = np.atleast_1d(f(D))
    B = np.array([np.atleast_1d(f(D.iloc[np.concatenate([idx[k] for k in rng.integers(len(u), size=len(u))])])) for _ in range(n)])
    return [[float(e[j]), *map(float, np.nanpercentile(B[:, j], [2.5, 97.5]))] for j in range(len(e))]


def boot_np(V, grupo, f, n=2000):
    """Como boot, con una matriz: f recibe (filas remuestreadas) y devuelve un vector."""
    V = np.asarray(V, float); u, g = np.unique(grupo, return_inverse=True); idx = [np.flatnonzero(g == k) for k in range(len(u))]; rng = np.random.default_rng(2026); e = f(V)
    B = np.array([f(V[np.concatenate([idx[k] for k in rng.integers(len(u), size=len(u))])]) for _ in range(n)])
    return [[float(e[j]), *map(float, np.percentile(B[:, j], [2.5, 97.5]))] for j in range(len(e))]


INESTABLE = 100      # |logit| de la imagen sin tapar; en las demas radiografias no pasa de 20


def auc(y, s):
    from scipy.stats import rankdata
    y = np.asarray(y) == 1; a, b = y.sum(), (~y).sum()
    return np.nan if a == 0 or b == 0 else (rankdata(s)[y].sum() - a * (a + 1) / 2) / (a * b)


def resumir():
    fid, fue, com, hue = [], [], [], []
    for r in A.REGIONES:
        D = pd.read_csv(os.path.join(SAL, f"fidelidad_{r}.csv"))
        for (p, h, t), d in D.groupby(["particion", "hallazgo", "tecnica"]):
            v = d[d.vacio == 0]; c = v[["caida_activa", "caida_azar", "caida_control"]].to_numpy()
            W = np.c_[c, c[:, 0] - c[:, 1], c[:, 0] - c[:, 2]]; q = boot_np(W, v.grupo_particion, lambda x: x.mean(0)); md = boot_np(W, v.grupo_particion, lambda x: np.median(x, 0))
            s = v[v.logit >= v.umbral_logit]; e = (v.logit.abs() < INESTABLE).to_numpy(); ex = boot_np(W[e], v.grupo_particion[e], lambda x: x.mean(0))
            fid.append({"region": r, "particion": p, "hallazgo": int(h), "tecnica": t, "n": len(v), "vacios": int(d.vacio.sum()), "logit_mediana": float(v.logit.median()),
                        **dict(zip(("caida_activa", "caida_azar", "caida_control", "dif_azar", "dif_control"), q)), "fiel": bool(q[3][1] > 0 and q[4][1] > 0), "supera_azar": float((W[:, 3] > 0).mean()), "mediana": dict(zip(("caida_activa", "caida_azar", "caida_control", "dif_azar", "dif_control"), md)), "inestables": int((~e).sum()), "sin_inestables": {**dict(zip(("caida_activa", "caida_azar", "caida_control", "dif_azar", "dif_control"), ex)), "fiel": bool(ex[3][1] > 0 and ex[4][1] > 0)}, "desajuste_control": float(v.desajuste_control.mean()),
                        "predichas_hallazgo": len(s), **{k: float(s[k].mean()) for k in ("cambia_activa", "cambia_azar", "cambia_control")}})
    for r in ("rodilla", "cadera"):
        L = pd.read_csv(os.path.join(X.SAL, f"localizacion_{r}.csv")); L = L[L.zona == "fuera_hueso"]
        for t in X.TEC:
            T = L[(L.tecnica == t) & (L.vacio == 0)]
            for h in (0, 1):
                S = T[T.hallazgo == h]
                for ds, d in S.groupby("dataset"):
                    q = boot_np(d[["activacion", "area", "enriquecimiento"]], d.grupo_particion, lambda x: x.mean(0)); fue.append({"region": r, "tecnica": t, "hallazgo": h, "dataset": ds, "n": len(d), "vacios": int(L[(L.tecnica == t) & (L.hallazgo == h) & (L.dataset == ds)].vacio.sum()), "activacion": q[0], "area": q[1], "enriquecimiento": q[2]})
                a, b = {"rodilla": ("zenodo_rodilla", "mendeley_rodilla"), "cadera": ("fracatlas_cadera", "pelvixnet_cadera")}[r]
                q = boot(S, lambda x: (x[x.dataset == b][["activacion", "enriquecimiento"]].to_numpy().mean(0) if (x.dataset == b).any() else np.full(2, np.nan)) - (x[x.dataset == a][["activacion", "enriquecimiento"]].to_numpy().mean(0) if (x.dataset == a).any() else np.nan))
                com.append({"region": r, "tecnica": t, "comparacion": f"{b} menos {a}", "hallazgo": h, "activacion": q[0], "enriquecimiento": q[1]})
            for (ds, h), S in T.groupby(["dataset", "hallazgo"]):
                if S.acierta.value_counts().min() < 5 or S.acierta.nunique() < 2: continue
                q = boot(S, lambda x: x[x.acierta == 0][["activacion", "enriquecimiento"]].to_numpy().mean(0) - x[x.acierta == 1][["activacion", "enriquecimiento"]].to_numpy().mean(0) if x.acierta.nunique() == 2 else np.full(2, np.nan))
                com.append({"region": r, "tecnica": t, "comparacion": f"errores menos aciertos, {ds}", "hallazgo": int(h), "n_errores": int((S.acierta == 0).sum()), "n_aciertos": int((S.acierta == 1).sum()), "activacion": q[0], "enriquecimiento": q[1]})
        H = pd.read_csv(os.path.join(SAL, f"hueso_{r}.csv")); G = [(p, H[H.particion == p]) for p in H.particion.unique()]
        if r == "cadera": G += [(d, H[H.dataset == d]) for d in H.dataset.unique()]
        for k, d in G:
            q = boot(d, lambda x: np.array([auc(x.hallazgo, x[c]) for c in ("logit", "logit_solo_hueso", "logit_sin_hueso")]))
            hue.append({"region": r, "grupo": k, "normal": int((d.hallazgo == 0).sum()), "con_hallazgo": int(d.hallazgo.sum()), "auc_original": q[0], "auc_solo_hueso": q[1], "auc_sin_hueso": q[2],
                        "predice_hallazgo": {c: [float((d[d.hallazgo == h][c] >= d.umbral_logit.iloc[0]).mean()) for h in (0, 1)] for c in ("logit", "logit_solo_hueso", "logit_sin_hueso")}})
    json.dump({"fidelidad": fid, "fuera_hueso": fue, "comparaciones": com, "tapar_hueso": hue}, open(os.path.join(SAL, "resumen_atajos_fidelidad.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    fm = lambda v: "%.3f [%.3f, %.3f]" % tuple(v) if isinstance(v, list) and len(v) == 3 else (round(v, 3) if isinstance(v, float) else v)
    for x in (fid, fue, com, hue): print(pd.DataFrame(x).map(fm).to_string(), "\n")


if __name__ == "__main__":
    {"comprobar": comprobar, "fidelidad": fidelidad, "resumir": resumir}[sys.argv[1]](*sys.argv[2:])
