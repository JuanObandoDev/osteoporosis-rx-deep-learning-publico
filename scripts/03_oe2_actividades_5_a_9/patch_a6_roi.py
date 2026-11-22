import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep('''    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
    cx = int(np.median(xx))
    r = _suave(hueso.mean(axis=1), 0.04 * h)
    f0, f1 = int(0.3 * h), int(0.7 * h)
    banda = r[f0:f1]
    if len(banda) and banda.min() < 0.6 * np.median(banda):
        cy = f0 + int(np.argmin(banda))
    else:
        cy, info["sin_articulacion"] = h // 2, True
    lado = int(np.clip(1.6 * ancho, 0.3 * min(h, w), min(h, w)))''',
'''    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
    cx = int(np.median(xx))
    # interlinea articular: la fila con menos hueso en la columna osea, entre el 15 % y el 85 % de la altura
    x0c, x1c = max(0, int(cx - ancho / 2)), min(w, int(cx + ancho / 2) + 1)
    r = _suave(hueso[:, x0c:x1c].mean(axis=1), 0.03 * h)
    f0, f1 = int(0.15 * h), int(0.85 * h)
    banda = r[f0:f1]
    if len(banda) and banda.min() < 0.6 * np.median(banda):
        cy = f0 + int(np.argmin(banda))
    else:
        cy, info["sin_articulacion"] = h // 2, True
    lado = int(np.clip(2.0 * ancho, 0.6 * min(h, w), min(h, w)))''')
rep('''LADO_BASE = 1024 ''', '''VERSION = "v1"              # cambia si cambia el preprocesado: invalida los caches anteriores
LADO_BASE = 1024 ''')
rep('''    return os.path.join(CACHE_DIR, "a6__%s__%s__%s.npz" % (REGION, G, I))''',
    '''    return os.path.join(CACHE_DIR, "a6%s__%s__%s__%s.npz" % (VERSION, REGION, G, I))''')
rep('''en `a6__<region>__<G>__<I>.npz` y no se recalcula si ya existe.''',
    '''en `a6<version>__<region>__<G>__<I>.npz` y no se recalcula si ya existe.''')
open(p, "w", encoding="utf-8").write(s); print("ok")
