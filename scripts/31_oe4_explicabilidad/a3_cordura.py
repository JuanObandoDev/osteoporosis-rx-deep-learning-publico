"""OE4, Actividad 3: pruebas de cordura por aleatorizacion de pesos en cascada (plan, seccion 4 y Enmienda 3).

Uso: comprobar (validacion) | cam | lime [regiones] | resumir
Se compara el mapa positivo, sin relleno, con el del modelo entrenado. "lime" guarda cada explicacion y se puede reanudar.
"""
import copy, json, os, sys, time
import numpy as np
import pandas as pd
import torch
from scipy.stats import rankdata
from skimage.metrics import structural_similarity
import a2_lime as L
import a2_mapas as M
import a2_seleccion_lime as A
from pipeline.pipeline import _Clasificador

SAL = os.path.join(A.RAIZ, "resultados", "oe4", "cordura")
E3 = next((e for e in A.PLAN["enmiendas"] if e["numero"] == 3), {}).get("cordura")
C0, REM = A.PLAN["cordura"], 2000
SEMILLAS = [2026 + k for k in range(C0["semillas"])]
ETAPAS = {"swin_t": [["cabeza"], ["backbone.norm", "backbone.features.7"]] + [[f"backbone.features.{k}" for k in g] for g in ((6, 5), (4, 3), (2, 1), (0,))],
          "efficientnet_b3": [["cabeza"]] + [[f"backbone.features.{k}" for k in g] for g in ((8, 7), (6, 5), (4, 3), (2, 1), (0,))]}
N_ET = 6


def cascada(modelo, arq, semilla, etapas=range(1, N_ET + 1)):
    """Entrega (etapa, modelo) con las etapas 1..e con pesos de una inicializacion nueva; la 6 no conserva ningun peso."""
    with torch.random.fork_rng():
        torch.manual_seed(semilla); az = _Clasificador(arq, 2).state_dict()
    m = copy.deepcopy(modelo); sd = m.state_dict(); vistos = set()
    for e, g in enumerate(ETAPAS[arq], 1):
        for k in sd:
            if any(k.startswith(x + ".") for x in g):
                sd[k].copy_(az[k]); vistos.add(k)
        if e == N_ET: assert vistos == set(sd)
        if e in etapas: yield e, m


class SinSesgo:
    """Logit para LIME sin el sesgo de la cabeza (constante que absorbe el intercepto); en 32 bits conserva salidas diminutas."""
    def __init__(self, modelo, arq, bits=32):
        self.m, self.arq, self.bits = modelo.to(memory_format=torch.channels_last), arq, bits
        self.w = (modelo.cabeza.weight[1] - modelo.cabeza.weight[0]).detach().double()

    @torch.inference_mode()
    def logit(self, x_u8):
        x = L.ent.entrada(x_u8, self.arq).contiguous(memory_format=torch.channels_last)
        with torch.autocast("cuda", dtype=torch.float16, enabled=self.bits == 16):
            f = self.m.backbone(x)
        return f.double() @ self.w


def comparar(a, b):
    """Spearman y SSIM entre dos mapas; None si alguno esta vacio o es constante."""
    if a.max() <= 0 or b.max() <= 0 or np.ptp(a) == 0 or np.ptp(b) == 0: return None, None
    ra, rb = rankdata(a), rankdata(b)
    return float(np.corrcoef(ra, rb)[0, 1]), float(structural_similarity(a / a.max(), b / b.max(), data_range=1.0))


def muestra():
    """30 por region de la prueba interna, una por grupo; las primeras n de cada clase son las de LIME."""
    C = M.prueba(); C = C[C.particion == "prueba"]; rng, out = np.random.default_rng(2026), []
    for r in A.REGIONES:
        usados = set()
        for h in ("0", "1"):
            n = E3["muestra"][r]["normal" if h == "0" else "con_hallazgo"]
            t = C[(C.region == r) & (C.hallazgo_capa3 == h) & ~C.grupo_particion.isin(usados)]
            for i, g in enumerate(rng.choice(sorted(t.grupo_particion.unique()), n, replace=False)):
                q = t[t.grupo_particion == g]; f = q.iloc[rng.integers(len(q))]; usados.add(g)
                out.append({"region": r, "hallazgo": int(h), "dataset": f.dataset, "grupo_particion": g, "path": f.path,
                            "ruta_armonizada": f.ruta_armonizada, "lime": int(i < E3["muestra"]["lime_por_clase"])})
    return pd.DataFrame(out)


def cam():
    os.makedirs(SAL, exist_ok=True); m = muestra(); m.to_csv(os.path.join(SAL, "muestra.csv"), index=False)
    p, _ = A.modelos(); F = []
    for r in A.REGIONES:
        c = p.config[r]; z = np.load(os.path.join(M.SAL, f"cam_{r}.npz")); pos = {k: i for i, k in enumerate(z["ruta"])}
        G = {"gradcam": z["gradcam"], "gradcam_pp": z["gradcam_pp"]}
        I = [(f, *A.cargar(f)) for f in m[m.region == r].itertuples()]
        O = {(f.Index, t): M.mapa_cam(G[t][pos[f.ruta_armonizada]], caja) for f, q, caja in I for t in G}
        for s in SEMILLAS:
            for e, mod in cascada(c["modelo"], c["arq"], s):
                for f, q, caja in I:
                    gc, pp, *_ = M.cams(mod, c["arq"], q)
                    for t, g in (("gradcam", gc), ("gradcam_pp", pp)):
                        assert np.isfinite(g).all(); rho, ss = comparar(O[f.Index, t], M.mapa_cam(g, caja))
                        F.append((r, f.hallazgo, f.ruta_armonizada, t, s, e, rho, ss))
            print(r, s, flush=True)
    pd.DataFrame(F, columns="region hallazgo ruta_armonizada tecnica semilla etapa spearman ssim".split()).to_csv(os.path.join(SAL, "comparacion_cam.csv"), index=False)


def lime(regiones=A.REGIONES):
    m = muestra(); p, _ = A.modelos(); el = M.ELEGIDA; t0 = time.time()
    for r in regiones:
        arch = os.path.join(SAL, f"lime_{r}.jsonl"); hechas = set()
        if os.path.exists(arch): hechas = {(d["ruta_armonizada"], d["semilla"], d["etapa"]) for d in map(json.loads, open(arch, encoding="utf8"))}
        z = np.load(os.path.join(M.SAL, f"lime_{r}.npz")); pos = {k: i for i, k in enumerate(z["ruta"])}; SG, W = z["segmentos"], z["pesos"]
        c = p.config[r]; I = [(f, *A.cargar(f)) for f in m[(m.region == r) & (m.lime == 1)].itertuples()]
        # primero la etapa 6, que es la que decide; luego el resto de la cascada
        for grupo in ((N_ET,), range(1, N_ET)):
            for s in SEMILLAS:
                for e, mod in cascada(c["modelo"], c["arq"], s, grupo):
                    mo = SinSesgo(mod, c["arq"], E3["lime_bits"][c["arq"]])
                    for f, q, caja in I:
                        if (f.ruta_armonizada, s, e) in hechas: continue
                        i = pos[f.ruta_armonizada]; seg = SG[i][caja[0]:caja[1], caja[2]:caja[3]].astype(np.int64)
                        x, _ = L.explicar(mo, q, caja, el["segmentos"], el["relleno"], A.P["semilla"], A.P["muestras"], seg)
                        w = np.zeros(int(seg.max()) + 1); w[[k for k, _ in x.local_exp[1]]] = [v for _, v in x.local_exp[1]]
                        assert np.isfinite(w).all(); rho, ss = comparar(M.mapa_lime(seg, W[i][:len(w)]), M.mapa_lime(seg, w))
                        with open(arch, "a", encoding="utf8") as g:
                            g.write(json.dumps({"region": r, "hallazgo": f.hallazgo, "ruta_armonizada": f.ruta_armonizada, "tecnica": "lime", "semilla": s,
                                                "etapa": e, "spearman": rho, "ssim": ss, "r2": float(x.score), "pesos": w.tolist()}) + "\n")
                    print(r, "semilla", s, "etapa", e, "%.1f min" % ((time.time() - t0) / 60), flush=True)


def comprobar():
    """Con validacion: el logit sin sesgo repite el del modelo, y 16 frente a 32 bits en modelos con pesos al azar."""
    p, _ = A.modelos(); m = A.muestra()
    for r in ("rodilla", "cadera"):
        c = p.config[r]; q, caja = A.cargar(m[m.region == r].iloc[-1]); y0, y1, x0, x1 = caja; img = q[y0:y1, x0:x1]
        seg = L.segmentar(np.repeat(img[..., None], 3, 2), 50); rng = np.random.RandomState(0); X = np.repeat(q[None], 64, 0)
        for x in X: x[y0:y1, x0:x1] = np.where(rng.randint(0, 2, seg.max() + 1)[seg] > 0, img, int(img.mean()))
        X = torch.from_numpy(X).to(L.ent.DEVICE); f = lambda mo: torch.cat([mo.logit(X[k:k + 16]) for k in range(0, 64, 16)]).cpu().numpy()
        b = float((c["modelo"].cabeza.bias[1] - c["modelo"].cabeza.bias[0]).detach())
        with torch.inference_mode(): d = torch.cat([c["modelo"](L.ent.entrada(X[k:k + 16], c["arq"])) for k in range(0, 64, 16)]).double()
        print(r, "dif logit sin sesgo", np.abs(f(SinSesgo(c["modelo"], c["arq"])) + b - (d[:, 1] - d[:, 0]).cpu().numpy()).max())
        for e, mod in cascada(c["modelo"], c["arq"], 2026):
            v = {}
            for bits in (16, 32):
                mo = SinSesgo(mod, c["arq"], bits); f(mo); torch.cuda.synchronize(); t = time.time(); v[bits] = f(mo); v[bits, "t"] = 64 / (time.time() - t)
            print(" etapa", e, "corr 16/32 %.4f" % np.corrcoef(v[16], v[32])[0, 1], "desv %.2e media %.2e" % (v[32].std(), v[32].mean()), "img/s %.0f %.0f" % (v[16, "t"], v[32, "t"]), flush=True)


def resumir():
    D = pd.concat([pd.read_csv(os.path.join(SAL, "comparacion_cam.csv"))] +
                  [pd.read_json(os.path.join(SAL, f"lime_{r}.jsonl"), lines=True) for r in A.REGIONES], ignore_index=True)
    assert not D.duplicated(["region", "tecnica", "ruta_armonizada", "semilla", "etapa"]).any()
    lim, F = C0["limite_spearman_abs"], []
    for (t, r, e), g in D.groupby(["tecnica", "region", "etapa"]):
        assert len(g) == (10 if t == "lime" else 30) * len(SEMILLAS), (t, r, e, len(g))
        g = g.assign(a=pd.to_numeric(g.spearman).abs(), s=pd.to_numeric(g.ssim)); u = g.groupby("ruta_armonizada")[["a", "s"]].mean().dropna()
        rng = np.random.default_rng(2026); B = np.median(u.a.values[rng.integers(len(u), size=(REM, len(u)))], 1); ic = np.percentile(B, [2.5, 97.5])
        sin = float(g.a.isna().mean())
        F.append({"tecnica": t, "region": r, "etapa": int(e), "radiografias": len(u), "sin_comparar": sin, "spearman_abs_mediana": float(u.a.median()),
                  "ic95": ic.tolist(), "spearman_con_signo_mediana": float(pd.to_numeric(g.spearman).median()), "ssim_mediana": float(u.s.median()),
                  "decision": None if e < N_ET else "no concluyente" if sin > E3["max_sin_comparar"] else "pasa" if ic[1] < lim else "no pasa"})
    json.dump({"criterio": lim, "semillas": SEMILLAS, "por_etapa": F}, open(os.path.join(SAL, "resumen_cordura.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(pd.DataFrame(F).round(3).to_string())


if __name__ == "__main__":
    {"comprobar": comprobar, "cam": cam, "lime": lime, "resumir": resumir}[sys.argv[1]](*([sys.argv[2:]] if sys.argv[2:] else []))
