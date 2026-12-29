"""OE4, Actividad 5: localizacion (plan, secciones 5 y 6, y Enmienda 5).

Uso: comprobar SALIDA.png (zonas sobre la imagen, sin mapas, y casos sinteticos) | medir [regiones] | resumir
"""
import hashlib, json, os, sys
if __name__ == "__main__": os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw
from scipy import ndimage
import a2_mapas as M
import a2_marcado as Z
A = M.A

OE4 = os.path.join(A.RAIZ, "resultados", "oe4"); SAL = os.path.join(OE4, "localizacion")
PR = A.PLAN["principal"]; TEC, G = ("gradcam", "gradcam_pp", "lime"), 256          # G: rejilla comun del mapa intercambiado
COCO = r"C:\tesis_datos\anomalia\fracatlas\extraido\FracAtlas\Annotations\COCO JSON\COCO_fracture_masks.json"
UMBRAL = {"rodilla": 0.6160, "cadera": 0.1019, "mandibula": 0.9968}                 # solo se usan si coinciden con la configuracion


def leer_zonas():
    d = json.load(open(os.path.join(OE4, "zonas_congeladas.json"), encoding="utf8"))
    s = json.dumps(d["marcas"], sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    assert hashlib.sha256(s).hexdigest() == d["sha256_marcas"]
    c = json.load(open(os.path.join(OE4, "cajas_mandibula_congeladas.json"), encoding="utf8"))
    s = {json.dumps(c["radiografias"], sort_keys=o, ensure_ascii=False, separators=p).encode("utf8") for o in (True, False) for p in ((",", ":"), (", ", ": "))}
    assert c["sha256_radiografias"] in {hashlib.sha256(x).hexdigest() for x in s}, "cajas cambiadas"
    k = pd.read_csv(os.path.join(Z.BASE, "clave_ciega.csv"))
    return d["marcas"], dict(zip(k.ruta_armonizada, k.codigo)), {x["ruta_armonizada"]: x["cajas"] for x in c["radiografias"]}


def zonas(r, f, datos):
    """Mascaras del contenido (sin relleno) de la imagen de 512."""
    marcas, cod, cajas = datos; h, w = f.y1 - f.y0, f.x1 - f.x0
    if r != "mandibula":
        c = cod[f.ruta_armonizada]; z = Z.zonas(marcas[c], (w, h), c[0])
        if r == "cadera": z["articulacion_trocanter"] = z["articulacion"] | z["trocanter"]
        return z
    z = {k: np.zeros((512, 512), bool) for k in ("lesion", "reabsorcion", "periapical")}
    for c in cajas[f.ruta_armonizada]:
        if c["caja_512"]:
            x0, y0, x1, y1 = c["caja_512"]; s = np.s_[int(y0):int(np.ceil(y1)), int(x0):int(np.ceil(x1))]
            z["lesion"][s] = True; z["reabsorcion" if c["clase"] == 5 else "periapical"][s] = True
    return {k: v[f.y0:f.y1, f.x0:f.x1] for k, v in z.items()}


def fracturas():
    """Mascaras de FracAtlas de las cuatro fracturas de prueba; la imagen armonizada solo cambia de escala."""
    J = json.load(open(COCO)); ids = {i["file_name"]: i for i in J["images"]}; C = M.prueba(); out = {}
    for f in C[(C.dataset == "fracatlas_cadera") & (C.hallazgo_capa3 == "1")].itertuples():
        i = ids[os.path.basename(f.path)]
        out[f.ruta_armonizada] = (i["width"], i["height"], [s for a in J["annotations"] if a["image_id"] == i["id"] for s in a["segmentation"]])
    assert len(out) == 4 and all(v[2] for v in out.values()); return out


def mascara_fractura(v, w, h):
    W, H, pol = v; im = Image.new("1", (w, h)); d = ImageDraw.Draw(im)
    for p in pol: d.polygon([(x * w / W, y * h / H) for x, y in zip(p[::2], p[1::2])], fill=1)
    return np.array(im)


def comun(m):
    """Mapa o mascara en la rejilla comun G x G, conservando la suma (promedio por area)."""
    t = F.interpolate(torch.from_numpy(m.astype(np.float64))[None, None], size=(G, G), mode="area")[0, 0].numpy()
    return t


def intercambiado(MA, ZO, grupo):
    """Media, sobre las demas radiografias de otro grupo, de la activacion de su mapa dentro de esta zona."""
    P = ZO.reshape(len(ZO), -1) @ MA.reshape(len(MA), -1).T; g = np.asarray(grupo); D = g[:, None] != g[None]
    return (P * D).sum(1) / D.sum(1), np.diag(P)


def punto(m, z, celda, lime):
    """(acierta, proporcion de la imagen que daria acierto) con tolerancia de una celda alrededor de la zona."""
    d = ndimage.maximum_filter(z, size=2 * celda + 1, mode="constant")
    if m.max() <= 0: return 0.0, float(d.mean())
    if lime:
        q = np.argwhere(m == m.max()); y, x = q[np.argmin(((q - q.mean(0)) ** 2).sum(1))]
    else: y, x = np.unravel_index(m.argmax(), m.shape)
    return float(d[y, x]), float(d.mean())


def cargar_mapas(r):
    I = pd.read_csv(os.path.join(M.SAL, f"indice_{r}.csv")); c, l = np.load(os.path.join(M.SAL, f"cam_{r}.npz")), np.load(os.path.join(M.SAL, f"lime_{r}.npz"))
    assert I.ruta_armonizada.tolist() == c["ruta"].tolist() == l["ruta"].tolist(); gc, pp, S, W = c["gradcam"], c["gradcam_pp"], l["segmentos"], l["pesos"]

    def f_(i, f):
        k = (f.y0, f.y1, f.x0, f.x1)
        return {"gradcam": M.mapa_cam(gc[i], k), "gradcam_pp": M.mapa_cam(pp[i], k), "lime": M.mapa_lime(S[i][f.y0:f.y1, f.x0:f.x1], W[i])}
    return I, f_, 512 // gc.shape[1]


def comprobar(salida="zonas.png"):
    datos = leer_zonas(); fr = fracturas(); conf = A.modelos()[0].config
    assert all(abs(conf[r]["umbral"] - UMBRAL[r]) < 5e-4 for r in A.REGIONES)
    C = M.prueba().set_index("ruta_armonizada"); fig = []
    for r in A.REGIONES:
        I, _, celda = cargar_mapas(r); t = I[(I.particion == "prueba") & (I.hallazgo == 1)]; ar, ma, zo = [], [], []
        for f in t.itertuples():
            z = zonas(r, f, datos); p = next(iter(z)) if r == "mandibula" else "articulacion"; v = z[p]; assert v.shape == (f.y1 - f.y0, f.x1 - f.x0)
            if not v.any(): continue
            ar.append(v.mean()); u = np.full(v.shape, 1 / v.size); assert abs(u[v].sum() / v.mean() - 1) < 1e-9
            ma.append(comun(v / v.sum())); zo.append(comun(v))
        # mapa perfecto: toda la activacion en la zona; en la rejilla comun debe seguir cerca de 1
        ma = np.stack(ma); ma /= ma.sum((1, 2), keepdims=True); _, d = intercambiado(ma, np.stack(zo), range(len(ma)))
        un, _ = intercambiado(np.full_like(ma, 1 / G ** 2), np.stack(zo), range(len(ma)))
        print(r, "celda", celda, "n", len(ar), "area mediana %.4f min %.4f max %.4f" % (np.median(ar), min(ar), max(ar)),
              "| mapa perfecto %.3f a %.3f" % (d.min(), d.max()), "| mapa uniforme = area, dif max %.1e" % np.abs(un - ar).max(), flush=True)
        e = t[t.ruta_armonizada.isin(fr)] if r == "cadera" else t.iloc[[5, 40, 70, 100]]
        for f in e.itertuples():
            q, _k = A.cargar(C.loc[f.ruta_armonizada].to_frame().T.assign(ruta_armonizada=f.ruta_armonizada).iloc[0]); q = q[f.y0:f.y1, f.x0:f.x1]; z = zonas(r, f, datos)
            z = {k: v for k, v in z.items() if k in ("hueso", "articulacion", "trocanter")} if r != "mandibula" else {"articulacion": z["reabsorcion"], "trocanter": z["periapical"]}
            im = Z.dibujar(Image.fromarray(q).convert("RGB"), z)
            if r == "cadera": im = Image.blend(im, Z.dibujar(im, {"hueso": mascara_fractura(fr[f.ruta_armonizada], im.width, im.height)}), .8)
            o = Image.new("RGB", (512, 512)); o.paste(im, (f.x0, f.y0)); fig.append(o)
    W = Image.new("RGB", (4 * 516, 3 * 516), "white")
    for i, o in enumerate(fig): W.paste(o, (i % 4 * 516, i // 4 * 516))
    W.save(salida)


def medir(*regiones):
    os.makedirs(SAL, exist_ok=True); datos = leer_zonas(); fr = fracturas()
    for r in regiones or A.REGIONES:
        I, mapas, celda = cargar_mapas(r); X, out = [], []
        for i, f in enumerate(I.itertuples()):
            z = zonas(r, f, datos)
            if r != "mandibula": z["resto_hueso"] = z["hueso"] & ~z["articulacion"]; z["fuera_hueso"] = ~z["hueso"]
            if f.ruta_armonizada in fr: z["fractura"] = mascara_fractura(fr[f.ruta_armonizada], f.x1 - f.x0, f.y1 - f.y0)
            m = mapas(i, f); X.append((f, z, m, {t: comun(m[t]) for t in TEC}))
        for z in dict.fromkeys(k for x in X for k in x[1]):
            for (p, h), J in I.groupby(["particion", "hallazgo"]).groups.items():
                J = [j for j in J if z in X[j][1] and X[j][1][z].any()]
                if not J: continue
                g = [X[j][0].grupo_particion for j in J]; ZO = np.stack([comun(X[j][1][z]) for j in J])
                for t in TEC:
                    q = np.stack([X[j][3][t] for j in J]); s = q.sum((1, 2), keepdims=True); q = np.divide(q, s, out=np.zeros_like(q), where=s > 0)
                    inter, propia = intercambiado(q, ZO, g) if len(set(g)) > 1 else [[np.nan] * len(J)] * 2
                    for j, k, o in zip(J, inter, propia):
                        f, zz, m, _ = X[j]; v = zz[z]; a, b = punto(m[t], v, celda, t == "lime"); prop = float(m[t][v].sum())
                        out.append({"region": r, "zona": z, "tecnica": t, "particion": p, "dataset": f.dataset, "ruta_armonizada": f.ruta_armonizada, "grupo_particion": f.grupo_particion,
                                    "hallazgo": h, "clase_original": f.clase_original, "acierta": int((f.p_oe3 >= UMBRAL_EXACTO[r]) == bool(h)), "vacio": int(m[t].max() <= 0), "area": float(v.mean()),
                                    "activacion": prop, "enriquecimiento": prop / v.mean(), "intercambiado": k, "activacion_rejilla": o, "punto_maximo": a, "punto_azar": b})
        pd.DataFrame(out).to_csv(os.path.join(SAL, f"localizacion_{r}.csv"), index=False); print(r, len(I), flush=True)


def ics(D, n=2000):
    """Medidas con IC95 e IC98,3 por remuestreo de grupos."""
    V = D[["activacion", "area", "enriquecimiento", "intercambiado", "punto_maximo", "punto_azar"]].to_numpy(float); V = np.c_[V, D.activacion_rejilla - D.intercambiado, V[:, 4] - V[:, 5]]
    u, g = np.unique(D.grupo_particion, return_inverse=True); idx = [np.flatnonzero(g == k) for k in range(len(u))]; rng = np.random.default_rng(2026)

    def est(v):
        m = v.mean(0)
        return np.array([m[0], m[1], m[2], np.median(v[:, 2]), m[0] / m[1], m[3], m[6], m[4], m[5], m[7]])
    B = np.stack([est(V[np.concatenate([idx[k] for k in rng.integers(len(u), size=len(u))])]) for _ in range(n)]); e = est(V); q = (1 - PR["ic_decision"]) / 2 * 100
    nom = "activacion area enriquecimiento enriquecimiento_mediana cociente_de_medias intercambiado diferencia_intercambiado punto_maximo punto_azar punto_diferencia".split()
    return {"n": len(D), "vacios": int(D.vacio.sum()), **{k: {"valor": float(e[i]), "ic95": np.percentile(B[:, i], [2.5, 97.5]).tolist(), "ic98": np.percentile(B[:, i], [q, 100 - q]).tolist()} for i, k in enumerate(nom)},
            "maximo_posible_mediana": float((1 / D.area).median()), "por_encima_del_area": float((D.enriquecimiento > 1).mean())}


def resumir():
    D = pd.concat([pd.read_csv(os.path.join(SAL, f"localizacion_{r}.csv")) for r in A.REGIONES], ignore_index=True); H = D[D.hallazgo == 1]; pri, sec = [], []
    ZP = {"rodilla": "articulacion", "cadera": "articulacion", "mandibula": "lesion"}
    for r, z in ZP.items():
        s = ics(H[(H.region == r) & (H.zona == z) & (H.tecnica == PR["tecnica"]) & (H.particion == PR["particion"])]); assert s["n"] == PR["regiones"][r]["n"]
        a, b = s["enriquecimiento"]["ic98"][0] > 1, s["diferencia_intercambiado"]["ic98"][0] > 0
        pri.append({"region": r, "zona": z, **s, "supera_area": bool(a), "supera_intercambiado": bool(b), "decision": ("sin evidencia", "no concluyente", "mas que el azar")[a + b]})

    def add(nombre, d):
        if d.grupo_particion.nunique() >= 5: sec.append({"analisis": nombre, "region": d.region.iloc[0], "particion": d.particion.iloc[0], "tecnica": d.tecnica.iloc[0], "zona": d.zona.iloc[0], **ics(d)})
    for (r, p, t), d in H.groupby(["region", "particion", "tecnica"], sort=False):
        q = d[d.zona == ZP[r]]; add("total", q)
        for z in [x for x in d.zona.unique() if x not in (ZP[r], "fractura", "hueso")]: add("zona", d[d.zona == z])
        for v, x in q.groupby("acierta"): add("aciertos" if v else "errores", x)
        if r == "rodilla":
            for c, x in q.groupby("clase_original"): add(c, x)
    fx = D[D.zona == "fractura"].drop(columns=["intercambiado", "activacion_rejilla"]).to_dict("records")
    json.dump({"principal": pri, "secundarios": sec, "fracturas_anotadas": fx}, open(os.path.join(SAL, "resumen_localizacion.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    fm = lambda v: "%.3f [%.3f, %.3f]" % (v["valor"], *v["ic95"]) if isinstance(v, dict) else (round(v, 3) if isinstance(v, float) else v)
    for p in pri: print({k: ("%.3f [%.3f, %.3f]" % (v["valor"], *v["ic98"]) if isinstance(v, dict) else v) for k, v in p.items()})
    S = pd.DataFrame(sec).map(fm); print(S[["analisis", "region", "particion", "tecnica", "zona", "n", "activacion", "area", "enriquecimiento", "enriquecimiento_mediana", "diferencia_intercambiado", "punto_maximo", "punto_azar"]].to_string())
    print(pd.DataFrame(fx)[["ruta_armonizada", "tecnica", "acierta", "area", "activacion", "enriquecimiento", "punto_maximo", "punto_azar"]].to_string())


if __name__ == "__main__":
    if sys.argv[1] == "medir": UMBRAL_EXACTO = {r: A.modelos()[0].config[r]["umbral"] for r in A.REGIONES}
    {"comprobar": comprobar, "medir": medir, "resumir": resumir}[sys.argv[1]](*sys.argv[2:])
