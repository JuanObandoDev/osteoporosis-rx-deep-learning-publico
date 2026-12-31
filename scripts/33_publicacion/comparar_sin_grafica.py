"""Pasa las radiografias de prueba del OE3 por el paquete, sin GPU, y compara cada decision con la del OE3. No cambia ningun resultado.

Uso: comparar_sin_grafica.py calcular PARTE DE [HILOS]   (por partes, reanudable)  |  comparar_sin_grafica.py resumir
"""
import json, os, sys, time
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import numpy as np, pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAQUETE = os.environ.get("PAQUETE_DIR", "C:/tesis_datos/paquete_nube")
LOCAL = "C:/tesis_datos/tesis_corpus_v3_pipeline"
PARCIAL = os.path.join(PAQUETE + "_comparacion")
SALIDA = os.path.join(RAIZ, "resultados", "publicacion")
REG = ["rodilla", "cadera", "mandibula", "otra"]


def tabla():
    C = pd.read_csv("C:/tesis_datos/corpus_v3_pipeline/corpus_v3.csv", dtype=str); C["clave"] = C.dataset + "::" + C.path
    O = pd.read_csv(os.path.join(RAIZ, "resultados", "oe3", "predicciones_prueba.csv"), keep_default_na=True)
    T = O.merge(C.drop_duplicates("clave")[["clave", "ruta_capas12", "ruta_armonizada", "etiqueta_capa2", "hallazgo_capa3"]], on="clave", how="left")
    assert len(T) == len(O) == 938 and T.ruta_capas12.notna().all()
    return T


def calcular(parte, de, hilos=3):
    sys.path.insert(0, os.path.join(PAQUETE, "src"))
    import torch
    from PIL import Image
    from pipeline import capa0, pipeline as pl
    import entrenamiento as ent
    assert os.path.realpath(pl.__file__).startswith(os.path.realpath(PAQUETE)) and ent.DEVICE.type == "cpu"
    try:            # prioridad minima y pocos nucleos, para no estorbar a quien usa el PC
        import psutil; q = psutil.Process(); q.nice(getattr(psutil, "IDLE_PRIORITY_CLASS", 19)); q.cpu_affinity(q.cpu_affinity()[-4:])
    except Exception as e: print("sin prioridad baja:", e)
    torch.set_num_threads(int(hilos)); P = pl.Pipeline(); c0, m2 = P.capa0, P.config["capa2"]
    leer = lambda r: np.asarray(Image.open(os.path.join(LOCAL, r)).convert("L"))
    os.makedirs(PARCIAL, exist_ok=True); f = os.path.join(PARCIAL, "parte_%s_%s.jsonl" % (parte, de))
    hechas = {json.loads(x)["clave"] for x in open(f, encoding="utf8")} if os.path.exists(f) else set()
    T = tabla().iloc[int(parte)::int(de)]; t0 = time.time()
    with open(f, "a", encoding="utf8") as s:
        for k, x in enumerate(T.itertuples()):
            if x.clave in hechas: continue
            im = leer(x.ruta_capas12)
            d = float(capa0.distancia(capa0.caracteristicas(m2["modelo"], m2["arq"], [im], ent), c0["referencia"])[0])
            r = {"clave": x.clave, "desviacion": float(im.std()), "distancia": d, "p1": float(P.probabilidades("capa1", [im])[0, 1]),
                 "p2": P.probabilidades("capa2", [im])[0].tolist(), "p3": None}
            if np.isfinite(x.p_capa3_region_real):
                r["p3"] = float(P.probabilidades(x.etiqueta_capa2, [leer(x.ruta_armonizada)])[0, 1])
            s.write(json.dumps(r) + "\n"); s.flush()
            if k % 50 == 0: print(parte, k, len(T), round(time.time() - t0), "s", flush=True)


def resumir():
    N = pd.DataFrame([json.loads(x) for f in sorted(os.listdir(PARCIAL)) for x in open(os.path.join(PARCIAL, f), encoding="utf8")])
    T = tabla().merge(N, on="clave", how="left", validate="1:1"); assert T.p1.notna().all(), "faltan %d" % T.p1.isna().sum()
    c0 = json.load(open(os.path.join(RAIZ, "scripts", "26_capa0", "capa0.json"), encoding="utf8"))
    U = {k: v["umbral"] for k, v in json.load(open(os.path.join(RAIZ, "resultados", "oe3", "predicciones_prueba.json"), encoding="utf8"))["configuracion"].items()}
    T["motivo"] = np.where(T.desviacion < c0["desviacion_minima"], "uniforme", np.where(T.distancia > c0["limite_distancia"], "fuera_de_lo_conocido", ""))
    T["region_n"] = np.array(REG)[np.stack(T.p2).argmax(1)]
    T["destino_n"] = np.where(T.motivo != "", "no_radiografia", np.where(T.p1 >= U["capa1"], "anomalia", np.where(T.region_n == "otra", "region_no_disponible", "resultado")))
    res = {"radiografias": len(T), "cambian_de_destino": int((T.destino_n != T.destino).sum()), "cambian_de_region": int((T.region_n != T.region_predicha).sum()),
           "dif_maxima_capa1": float((T.p1 - T.p_capa1_anomalia).abs().max()), "capa3": {}}
    K = T[T.p_capa3_region_real.notna()].copy(); u = K.etiqueta_capa2.map(U)
    K["antes"], K["ahora"], K["dif"] = K.p_capa3_region_real >= u, K.p3.astype(float) >= u, (K.p3.astype(float) - K.p_capa3_region_real).abs()
    y = K.hallazgo_capa3.astype(float).astype(int) == 1
    for (r, p), g in K.groupby(["etiqueta_capa2", "particion"]):
        s = y[g.index]
        res["capa3"]["%s | %s" % (r, p)] = {"n": len(g), "cambian": int((g.antes != g.ahora).sum()), "dif_mediana": float(g.dif.median()), "dif_maxima": float(g.dif.max()),
            "sensibilidad": [round(float(g[c][s].mean()), 4) for c in ("antes", "ahora")], "especificidad": [round(float((~g[c][~s]).mean()), 4) for c in ("antes", "ahora")]}
    res["cambios_capa3"] = [{"clave": x.clave, "region": x.etiqueta_capa2, "particion": x.particion, "hallazgo_dataset": x.hallazgo_capa3, "p_oe3": round(x.p_capa3_region_real, 5),
                             "p_sin_grafica": round(float(x.p3), 5), "umbral": round(U[x.etiqueta_capa2], 5)} for x in K[K.antes != K.ahora].itertuples()]
    res["cambios_destino"] = [{"clave": x.clave, "antes": x.destino, "ahora": x.destino_n} for x in T[T.destino_n != T.destino].itertuples()]
    os.makedirs(SALIDA, exist_ok=True); json.dump(res, open(os.path.join(SALIDA, "comparacion_sin_grafica.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"calcular": calcular, "resumir": resumir}[sys.argv[1]](*sys.argv[2:])
