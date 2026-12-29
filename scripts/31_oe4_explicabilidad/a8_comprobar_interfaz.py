"""OE4, Actividad 8: los mapas de la interfaz (src/pipeline/mapa_calor.py) frente a los del estudio (resultados/oe4/mapas)."""
import json, os
import numpy as np
import a4_estabilidad as E4
import a2_mapas as M
from a2_cajas_mandibula import CLUJ
from pipeline import mapa_calor as I
A = M.A; p, _ = A.modelos(); C = M.prueba(); out = []
rel = lambda a, b: float(np.abs(a - b).max() / max(np.abs(b).max(), 1e-12))
for r in A.REGIONES:
    t = C[C.region == r].sample(10, random_state=2026); c = p.config[r]; z = np.load(os.path.join(M.SAL, f"cam_{r}.npz")); pc = {k: i for i, k in enumerate(z["ruta"])}; pos, SG, W = E4.guardado(r)
    for k, f in enumerate(t.itertuples()):
        q, caja = A.cargar(f); i = pc[f.ruta_armonizada]; d = {"region": r, "ruta_armonizada": f.ruta_armonizada}
        g, pp = I.rejillas_cam(c["modelo"], c["arq"], q, 1); gn, pn = I.rejillas_cam(c["modelo"], c["arq"], q, -1); eg, ep, *_ = M.cams(c["modelo"], c["arq"], q, -1)
        d.update(gradcam=rel(g, z["gradcam"][i]), gradcam_pp=rel(pp, z["gradcam_pp"][i]), gradcam_normal=rel(gn, eg), gradcam_pp_normal=rel(pn, ep))
        if r == "mandibula":
            q2, caja2 = I.entrada_capa3(os.path.join(CLUJ, f.path), f.path, r); d["entrada_igual"] = bool(np.array_equal(q, q2) and tuple(caja) == tuple(caja2))
        if k < 3:
            seg, w = I.pesos_lime(c["modelo"], c["arq"], q, caja); y0, y1, x0, x1 = caja; j = pos[f.ruta_armonizada]
            d["lime_segmentos"] = bool(np.array_equal(seg, SG[j][y0:y1, x0:x1])); d["lime"] = rel(w, W[j][:len(w)])
        out.append(d)
res = {r: {k: (min if isinstance(v[0], bool) else max)(v) for k in out[0].keys() | {"entrada_igual"} if k not in ("region", "ruta_armonizada") for v in [[d[k] for d in out if d["region"] == r and k in d]] if v} for r in A.REGIONES}
json.dump({"diferencia_relativa_maxima": res, "radiografias_por_region": 10, "lime_por_region": 3}, open(os.path.join(A.RAIZ, "resultados", "oe4", "mapas_normal", "comprobacion_interfaz.json"), "w", encoding="utf8"), indent=1)
print(json.dumps(res, indent=1))
