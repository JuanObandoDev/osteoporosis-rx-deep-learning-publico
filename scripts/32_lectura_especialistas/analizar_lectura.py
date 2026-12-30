"""Analisis de la lectura de especialistas (Enmienda 2 del plan del OE3 y Enmienda 8 del OE4).

Uso: analizar_lectura.py            lecturas reales; guarda resultados/oe3/a10_lectura.json (sin usuarios: E1, E2...)
     analizar_lectura.py comprobar  calculos conocidos y tres lectores FICTICIOS; no guarda nada en el repositorio
Solo entran las tandas cerradas de cuentas que no son de prueba.
"""
import hashlib, json, os, sqlite3, sys
import numpy as np
import pandas as pd
from scipy import stats

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "31_oe4_explicabilidad"))
import a5_localizacion as Q  # noqa: E402

DIR = os.environ.get("LECTURA_DIR", "C:/tesis_datos/lectura"); B, TEC = 2000, ("gradcam", "gradcam_pp", "lime")


def cargar_clave():
    p = os.path.join(DIR, "clave.csv"); s = json.load(open(os.path.join(RAIZ, "documentos", "oe3", "lectura_lista.json"), encoding="utf8"))
    assert hashlib.sha256(open(p, "rb").read()).hexdigest() == s["sha256_clave"], "la clave no es la registrada"
    K = pd.read_csv(p); P = Q.A.modelos()[0].config
    I = pd.concat([pd.read_csv(os.path.join(Q.M.SAL, f"indice_{r}.csv")) for r in ("rodilla", "cadera")])
    K = K.merge(I[["ruta_armonizada", "p_oe3", "y0", "y1", "x0", "x1"]], on="ruta_armonizada", validate="1:1"); assert len(K) == 60
    K["modelo"] = [int(p >= P[r]["umbral"]) for p, r in zip(K.p_oe3, K.region)]
    return K


def leer(bd):
    with sqlite3.connect(bd) as c:
        R = pd.read_sql("""SELECT u.id AS uid, r.* FROM respuestas r JOIN usuarios u ON u.id=r.usuario_id WHERE u.prueba=0""", c)
        T = pd.read_sql("SELECT usuario_id, region, tanda FROM tandas", c)
    return R, T


def juntar(R, T, K):
    D = R.merge(K, on="codigo").merge(T, on=["usuario_id", "region", "tanda"]); u = {x: f"E{i + 1}" for i, x in enumerate(sorted(D.uid.unique()))}
    return D.assign(lector=D.uid.map(u), lectura=D.hallazgo_x.astype(int), etiqueta=D.hallazgo_y, zonas=D.zonas.map(json.loads))


def kappa(M):
    """M: radiografias x lectores, 0 o 1. Cohen con dos lectores, Fleiss con tres o mas. NaN si todos responden siempre lo mismo."""
    n, m = M.shape; s = M.sum(1)
    po = ((s * (s - 1) + (m - s) * (m - s - 1)) / (m * (m - 1))).mean(); p = M.mean(0) if m == 2 else np.repeat(M.mean(), 2)
    pe = p[0] * p[1] + (1 - p[0]) * (1 - p[1]); return (po - pe) / (1 - pe) if pe < 1 else np.nan


def ic(f, n, semilla=2026):
    rng = np.random.default_rng(semilla); v = np.array([f(rng.integers(n, size=n)) for _ in range(B)], float); v = v[~np.isnan(v)]
    return [float(x) for x in np.percentile(v, [2.5, 97.5])] if len(v) > B / 2 else None


def con_kappa(M):
    k = kappa(M); return {"n": len(M), "lectores": M.shape[1], "acuerdo": float((M == M[:, :1]).all(1).mean()), "kappa": None if np.isnan(k) else float(k), "ic95": ic(lambda i: kappa(M[i]), len(M))}


def wilson(k, n):
    if not n: return None
    i = stats.binomtest(int(k), int(n)).proportion_ci(method="wilson"); return {"valor": k / n, "k": int(k), "n": int(n), "ic95": [float(i.low), float(i.high)]}


def rendimiento(p, y): return {"sensibilidad": wilson(((p == 1) & (y == 1)).sum(), (y == 1).sum()), "especificidad": wilson(((p == 0) & (y == 0)).sum(), (y == 0).sum())}


def mascara(zs, h, w):
    """Union de los circulos: centro en fraccion del ancho y del alto, radio en fraccion del lado mayor."""
    y, x = np.mgrid[:h, :w] + .5; m = np.zeros((h, w), bool)
    for z in zs: m |= (x - z["x"] * w) ** 2 + (y - z["y"] * h) ** 2 <= (z["r"] * max(h, w)) ** 2
    return m


def coincidencia(D, r, MP):
    """Calor de hallazgo dentro de las zonas del lector, en las radiografias donde el lector ve un hallazgo."""
    d = D[(D.region == r) & (D.lectura == 1)]; out = {}
    for t in TEC:
        v = []
        for f in d.itertuples():
            h, w = f.y1 - f.y0, f.x1 - f.x0; m = MP[f.ruta_armonizada][t]; z = mascara(f.zonas, h, w); assert m.shape == z.shape
            if m.max() <= 0 or not z.any(): v.append([np.nan] * 5); continue
            zc = Q.comun(z); otros = [(zc * MP[k]["comun"][t]).sum() for k, g in MP["grupo"][r].items() if g != f.grupo_particion and MP[k][t].max() > 0]
            propio = (zc * MP[f.ruta_armonizada]["comun"][t]).sum(); a, b = Q.punto(m, z, MP["celda"][r], t == "lime")
            v.append([m[z].sum() / m.sum() / z.mean(), z.mean(), propio - np.mean(otros), a, b])
        v = np.array(v, float).reshape(-1, 5); ok = ~np.isnan(v[:, 0]); x = v[ok]
        out[t] = {"n": int(ok.sum()), "vacios": int((~ok).sum())}
        if len(x) >= 5: out[t] |= {"enriquecimiento_mediana": float(np.median(x[:, 0])), "ic95": ic(lambda i: np.median(x[i, 0]), len(x)), "area_media": float(x[:, 1].mean()), "diferencia_con_otras": float(x[:, 2].mean()),
                                   "diferencia_ic95": ic(lambda i: x[i, 2].mean(), len(x)), "punto_maximo_dentro": float(x[:, 3].mean()), "punto_por_azar": float(x[:, 4].mean())}
    return out


def cargar_mapas(K):
    MP = {"grupo": {}, "celda": {}}
    for r, t in K.groupby("region"):
        I, mapa, MP["celda"][r] = Q.cargar_mapas(r); pos = {k: i for i, k in enumerate(I.ruta_armonizada)}; MP["grupo"][r] = dict(zip(t.ruta_armonizada, t.grupo_particion))
        for k in t.ruta_armonizada:
            f = I.iloc[pos[k]]; m = mapa(pos[k], f); c = {}
            for x in TEC: q = Q.comun(np.asarray(m[x], float)); c[x] = q / q.sum() if q.sum() > 0 else q
            MP[k] = {**m, "comun": c}
    return MP


def analizar(R, T, K, MP):
    D = juntar(R, T, K); out = {}
    for r in ("rodilla", "cadera"):
        d = D[D.region == r]; L = sorted(d.lector.unique()); s = {"lectores": {}}
        for e in L:
            x = d[d.lector == e]; y, a, b = x.etiqueta.to_numpy(), x.lectura.to_numpy(), x.modelo.to_numpy(); n10, n01 = int(((a == y) & (b != y)).sum()), int(((a != y) & (b == y)).sum())
            s["lectores"][e] = {"leidas": len(x), "especialista": rendimiento(a, y), "modelo_en_las_mismas": rendimiento(b, y),
                                "mcnemar": {"solo_acierta_especialista": n10, "solo_acierta_modelo": n01, "p": float(stats.binomtest(n10, n10 + n01).pvalue) if n10 + n01 else 1.0},
                                "acuerdo_con_modelo": con_kappa(np.c_[a, b]), "confianza_media": float(x.confianza.mean()), "calidad_limita": int(x.calidad_limita.sum()),
                                "segundos_mediana": float(x.segundos.median()), "mapas": coincidencia(x, r, MP)}
        W = d.pivot(index="codigo", columns="lector", values="lectura").dropna() if len(L) > 1 else pd.DataFrame()
        s["entre_especialistas"] = con_kappa(W.to_numpy(int)) if len(W) else None
        out[r] = s
    return out


def comprobar():
    a = np.array([1] * 25 + [0] * 25); b = np.array([1] * 20 + [0] * 5 + [1] * 10 + [0] * 15); assert abs(kappa(np.c_[a, b]) - .4) < 1e-12        # ejemplo clasico de Cohen
    M = np.array([[1, 1, 1], [1, 1, 0], [0, 0, 0], [0, 0, 1]]); assert abs(kappa(M) - (2 / 3 - .5) / .5) < 1e-12 and kappa(np.c_[a, a]) == 1
    m = mascara([{"x": .5, "y": .5, "r": .1}], 300, 500); assert abs(m.sum() / (np.pi * 50 ** 2) - 1) < .01 and m[150, 250] and not m[150, 305]      # circulo, no elipse
    K = cargar_clave(); MP = cargar_mapas(K)
    C = pd.read_csv(os.path.join(RAIZ, "resultados", "tesis_corpus", "v3", "corpus_v3.csv"), dtype=str); C["clave"] = C.dataset + "::" + C.path      # misma probabilidad que en el OE3
    P = pd.read_csv(os.path.join(RAIZ, "resultados", "oe3", "predicciones_prueba.csv")).merge(C[["clave", "ruta_armonizada"]], on="clave").merge(K, on="ruta_armonizada")
    assert len(P) == 60 and np.allclose(P.p_capa3_region_real, P.p_oe3, atol=1e-5)
    rng, F, T = np.random.default_rng(1), [], []
    for u, (acierto, modo, tandas) in enumerate(((.9, "mapa", 6), (.8, "azar", 6), (.9, "mapa", 3)), 1):
        for f in K[K.tanda <= tandas].itertuples():
            h = int(f.hallazgo) if rng.random() < acierto else 1 - int(f.hallazgo); g = MP[f.ruta_armonizada]["gradcam"]; y, x = np.unravel_index(g.argmax(), g.shape)
            z = {"x": (x + .5) / g.shape[1], "y": (y + .5) / g.shape[0], "r": .08} if modo == "mapa" else {"x": rng.uniform(.1, .9), "y": rng.uniform(.1, .9), "r": .08}
            F.append({"uid": u, "usuario_id": u, "codigo": f.codigo, "hallazgo": h, "confianza": 3, "calidad_limita": 0, "zonas": json.dumps([z] if h else []), "segundos": 40})
        T += [{"usuario_id": u, "region": r, "tanda": n + 1} for r in ("rodilla", "cadera") for n in range(tandas)]
    T.pop()                                                       # la ultima tanda del tercero queda abierta: no debe entrar
    A = analizar(pd.DataFrame(F), pd.DataFrame(T), K, MP)
    for r in A:
        L = A[r]["lectores"]; assert L["E1"]["leidas"] == 30 and L["E3"]["leidas"] == (10 if r == "cadera" else 15) and A[r]["entre_especialistas"]["n"] == L["E3"]["leidas"]
        e = [L[x]["mapas"]["gradcam"]["enriquecimiento_mediana"] for x in ("E1", "E2")]; assert e[0] > 2 > e[1], e        # quien marca donde mira el modelo queda muy por encima del que marca al azar
        print(r, "enriquecimiento mapa/azar %.2f / %.2f" % tuple(e), "| kappa", A[r]["entre_especialistas"], "| IC", L["E1"]["mapas"]["gradcam"]["ic95"])
    print("Analisis: todas las comprobaciones pasan (lectores ficticios)")


def main():
    bd = os.path.join(DIR, "lectura.db"); R, T = leer(bd); K = cargar_clave()
    if not len(juntar(R, T, K)): raise SystemExit("Todavia no hay tandas cerradas de especialistas.")
    A = analizar(R, T, K, cargar_mapas(K)); p = os.path.join(RAIZ, "resultados", "oe3", "a10_lectura.json")
    json.dump(A, open(p, "w", encoding="utf8", newline="\n"), ensure_ascii=False, indent=1); print(json.dumps(A, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    comprobar() if sys.argv[1:] == ["comprobar"] else main()
