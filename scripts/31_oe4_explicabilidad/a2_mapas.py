"""OE4, Actividad 2: mapas de Grad-CAM, Grad-CAM++ y LIME de las 621 radiografias de prueba.

Uso: comprobar (validacion) | cam | lime [regiones] | verificar
Siempre para la clase hallazgo (logit de hallazgo menos logit de normal). No calcula desenlaces ni muestra mapas.
CAM: se guarda la rejilla de la ultima capa antes de quitar los negativos. LIME: segmentos y pesos con signo.
"""
import json, os, sys, time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import a2_lime as L
import a2_seleccion_lime as A
from pipeline.mapa_calor import _capa_objetivo

SAL = os.path.join(A.RAIZ, "resultados", "oe4", "mapas")
ELEGIDA = json.load(open(os.path.join(A.SAL, "seleccion.json"), encoding="utf8"))["elegida"]


def cams(modelo, arq, cuadro, signo=1):
    """Rejillas con signo de Grad-CAM y Grad-CAM++, logit y datos de control. float32, sin autocast. signo=-1: clase normal."""
    capa, final = _capa_objetivo(modelo, arq); g = {}

    def adelante(_m, _e, s):
        s.retain_grad(); g["a"] = s
    h = capa.register_forward_hook(adelante)
    try:
        with torch.enable_grad():
            x = L.ent.entrada(torch.from_numpy(cuadro[None].copy()).to(L.ent.DEVICE), arq)
            z = modelo(x).float(); s = signo * (z[0, 1] - z[0, 0]); s.backward()
        a, d = g["a"].detach().double(), g["a"].grad.double()
    finally:
        h.remove(); modelo.zero_grad(set_to_none=True)
    if final:
        a, d = a.permute(0, 3, 1, 2), d.permute(0, 3, 1, 2)
    gc = (d.mean((2, 3), keepdim=True) * a).sum(1)[0]
    # Grad-CAM++ (Chattopadhay et al., 2018): el factor exp(S) de la derivada es comun a todo el mapa y se cancela al normalizar
    den = 2 * d ** 2 + a.sum((2, 3), keepdim=True) * d ** 3
    alfa = torch.where(d != 0, d ** 2 / torch.where(den != 0, den, torch.ones_like(den)), torch.zeros_like(d))
    pp = ((alfa * F.relu(d)).sum((2, 3), keepdim=True) * a).sum(1)[0]
    control = {"den_no_positivo": float(((den <= 0) & (d > 0)).double().mean() / (d > 0).double().mean()),
               "gradiente_uniforme": float((d - d.mean((2, 3), keepdim=True)).abs().max() / d.abs().max())}
    return gc.cpu().numpy(), pp.cpu().numpy(), float(s.detach()), a, control


def mapa_cam(rejilla, caja):
    """Rejilla -> mapa del contenido (sin relleno) que suma 1; todo ceros si no hay evidencia a favor."""
    y0, y1, x0, x1 = caja
    m = F.interpolate(F.relu(torch.as_tensor(np.asarray(rejilla, np.float64)))[None, None], size=(512, 512), mode="bilinear",
                      align_corners=False)[0, 0].numpy()[y0:y1, x0:x1]
    return m / m.sum() if m.sum() > 0 else m


def mapa_lime(segmentos, pesos):
    """Peso positivo de cada segmento en todos sus pixeles; suma 1 en el contenido."""
    m = np.maximum(np.asarray(pesos, float), 0)[segmentos]
    return m / m.sum() if m.sum() > 0 else m


def prueba():
    C = pd.read_csv(os.path.join(A.CORPUS, "corpus_v3.csv"), dtype=str)
    C = C[C.particion.isin(["prueba", "prueba_externa"]) & C.hallazgo_capa3.notna()].sort_values("ruta_armonizada")
    C = C.assign(region=C.region_pipeline, clave=C.dataset + "::" + C.path).reset_index(drop=True)
    assert len(C) == 621 and C.ruta_armonizada.is_unique
    return C


def comprobar():
    """Con validacion: Grad-CAM debe ser igual al CAM clasico (pesos de la cabeza) y reconstruir el logit."""
    p, _ = A.modelos(); m = A.muestra()
    for r in A.REGIONES:
        c = p.config[r]; w = c["modelo"].cabeza if hasattr(c["modelo"], "cabeza") else [k for k in c["modelo"].modules() if isinstance(k, torch.nn.Linear)][-1]
        W, b = (w.weight[1] - w.weight[0]).detach().double(), float(w.bias[1] - w.bias[0]); E = []
        for f in m[m.region == r].itertuples():
            q, caja = A.cargar(f); gc, pp, s, a, k = cams(c["modelo"], c["arq"], q)
            clasico = (W.view(1, -1, 1, 1) * a).sum(1)[0].cpu().numpy() / gc.size
            E.append((np.abs(gc - clasico).max() / np.abs(gc).max(), abs(gc.sum() + b - s), k["den_no_positivo"],
                      k["gradiente_uniforme"], mapa_cam(gc, caja).sum(), mapa_cam(pp, caja).sum(), pp.min(), pp.max(),
                      np.corrcoef(gc.ravel(), pp.ravel())[0, 1]))
        E = pd.DataFrame(E, columns="dif_cam dif_logit den<=0 grad_no_unif suma_gc suma_pp pp_min pp_max corr".split())
        print(r, gc.shape, "\n", E.agg(["min", "median", "max"]).round(6).to_string())


def cam():
    os.makedirs(SAL, exist_ok=True); p, _ = A.modelos(); C = prueba()
    ref = pd.read_csv(os.path.join(A.RAIZ, "resultados", "oe3", "predicciones_prueba.csv")).drop_duplicates("clave").set_index("clave").p_capa3_region_real
    for r in A.REGIONES:
        c, t = p.config[r], C[C.region == r]; G, P, F_ = [], [], []
        for f in t.itertuples():
            q, caja = A.cargar(f); gc, pp, s, _, k = cams(c["modelo"], c["arq"], q)
            G.append(gc.astype(np.float32)); P.append(pp.astype(np.float32))
            F_.append({"ruta_armonizada": f.ruta_armonizada, "particion": f.particion, "dataset": f.dataset, "grupo_particion": f.grupo_particion,
                       "hallazgo": int(f.hallazgo_capa3), "clase_original": f.etiqueta, "logit_dif": s, "p_oe3": float(ref[f.clave]),
                       "y0": caja[0], "y1": caja[1], "x0": caja[2], "x1": caja[3], "den_no_positivo": k["den_no_positivo"]})
        np.savez_compressed(os.path.join(SAL, f"cam_{r}.npz"), gradcam=np.stack(G), gradcam_pp=np.stack(P), ruta=np.array(t.ruta_armonizada.tolist(), dtype="U"))
        pd.DataFrame(F_).to_csv(os.path.join(SAL, f"indice_{r}.csv"), index=False); print(r, len(t), flush=True)


def lime(regiones=A.REGIONES):
    tmp = os.path.join(SAL, "parcial"); os.makedirs(tmp, exist_ok=True)
    _, M = A.modelos(); C = prueba(); n_seg, rel = ELEGIDA["segmentos"], ELEGIDA["relleno"]
    for r in regiones:
        t, t0, D = C[C.region == r], time.time(), []
        for i, f in enumerate(t.itertuples(), 1):
            arch = os.path.join(tmp, os.path.basename(f.ruta_armonizada)[:-4] + f"_{r}.npz")
            if not os.path.exists(arch):
                q, caja = A.cargar(f)
                e, seg = L.explicar(M[r], q, caja, n_seg, rel, A.P["semilla"], A.P["muestras"])
                w = np.zeros(int(seg.max()) + 1); w[[k for k, _ in e.local_exp[1]]] = [v for _, v in e.local_exp[1]]
                s = np.full((512, 512), 255, np.uint8); s[caja[0]:caja[1], caja[2]:caja[3]] = seg      # 255 = relleno
                np.savez_compressed(arch + ".tmp.npz", seg=s, w=w, r2=e.score); os.replace(arch + ".tmp.npz", arch)
            with np.load(arch) as z: D.append((z["seg"], z["w"], float(z["r2"])))
            if i % 25 == 0: print(r, i, "de", len(t), "%.1f min" % ((time.time() - t0) / 60), flush=True)
        k = max(len(w) for _, w, _ in D); W = np.full((len(D), k), np.nan)
        for j, (_, w, _) in enumerate(D): W[j, :len(w)] = w
        np.savez_compressed(os.path.join(SAL, f"lime_{r}.npz"), segmentos=np.stack([d[0] for d in D]), pesos=W,
                            r2=np.array([d[2] for d in D]), ruta=np.array(t.ruta_armonizada.tolist(), dtype="U"))
        print(r, "listo", len(D), flush=True)


def verificar():
    C, res = prueba(), {}; conf = A.modelos()[0].config
    for r in A.REGIONES:
        c, l = np.load(os.path.join(SAL, f"cam_{r}.npz")), np.load(os.path.join(SAL, f"lime_{r}.npz"))
        I = pd.read_csv(os.path.join(SAL, f"indice_{r}.csv")); rutas = C[C.region == r].ruta_armonizada.tolist()
        assert rutas == I.ruta_armonizada.tolist() == c["ruta"].tolist() == l["ruta"].tolist()
        vac = {"gradcam": 0, "gradcam_pp": 0, "lime": 0}; S, W = l["segmentos"], l["pesos"]
        for i, f in enumerate(I.itertuples()):
            caja = (f.y0, f.y1, f.x0, f.x1); s = S[i][f.y0:f.y1, f.x0:f.x1]
            assert (S[i] == 255).sum() == 512 * 512 - s.size and s.max() + 1 == np.isfinite(W[i]).sum()
            for n, m in (("gradcam", mapa_cam(c["gradcam"][i], caja)), ("gradcam_pp", mapa_cam(c["gradcam_pp"][i], caja)),
                         ("lime", mapa_lime(s, W[i]))):
                assert np.isfinite(m).all() and (abs(m.sum() - 1) < 1e-9 or m.sum() == 0); vac[n] += int(m.sum() == 0)
        p = 1 / (1 + np.exp(-I.logit_dif)); u = conf[r]["umbral"]; sin = c["gradcam"].max((1, 2)) <= 0
        res[r] = {"radiografias": len(I), "por_particion": I.particion.value_counts().to_dict(), "rejilla": list(c["gradcam"].shape[1:]),
                  "mapas_vacios": vac, "dif_max_probabilidad_oe3": float((p - I.p_oe3).abs().max()),
                  "dif_mediana_probabilidad_oe3": float((p - I.p_oe3).abs().median()),
                  "cruzan_umbral_fp32_oe3": int(((p >= u) != (I.p_oe3 >= u)).sum()),
                  "vacios_gradcam": {"con_hallazgo": int(I.hallazgo[sin].sum()), "p_max": float(p[sin].max()) if sin.any() else None},
                  "gradcam_pp_den_no_positivo_mediana": float(I.den_no_positivo.median()),
                  "lime_r2_mediana": float(np.median(l["r2"])), "lime_r2_p25_p75": np.percentile(l["r2"], [25, 75]).tolist(),
                  "lime_segmentos_mediana": float(np.median(np.isfinite(W).sum(1)))}
    json.dump({"lime": ELEGIDA, "semilla_lime": A.P["semilla"], "regiones": res}, open(os.path.join(SAL, "resumen_mapas.json"), "w", encoding="utf8"),
              ensure_ascii=False, indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"comprobar": comprobar, "cam": cam, "lime": lime, "verificar": verificar}[sys.argv[1]](*([sys.argv[2:]] if sys.argv[2:] else []))
