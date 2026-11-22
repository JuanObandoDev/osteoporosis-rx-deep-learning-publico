import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


rep('''    info = {"bilateral": False, "sin_articulacion": False, "ya_recorte": False}
    a, _ = recorte_contenido(a)
    a, info["bilateral"] = separar_bilateral(a)
    a, _ = recorte_contenido(a)''',
    '''    info = {"bilateral": False, "sin_articulacion": False, "ya_recorte": False}
    a, _ = recorte_contenido(a)
    a0 = a
    a, info["bilateral"] = separar_bilateral(a)
    a, _ = recorte_contenido(a)
    if adaptativa and info["bilateral"] and razon_recorte(a) >= UMBRAL_RECORTE:
        # Una placa bilateral de verdad deja una pierna larga y angosta en cada mitad. Si la mitad sigue
        # siendo "ancha", el valle era la escotadura de un recorte de la articulacion: no se separa.
        info.update(bilateral=False, ya_recorte=True)
        return a0, info''')
rep('''def roi_rodilla(a, adaptativa=False):''',
    '''def razon_recorte(a):
    """Ancho del hueso / alto de la imagen: alto en un recorte de la articulacion, bajo en una placa completa."""
    yy, xx = np.nonzero(_hueso(a))
    if len(xx) < 50:
        return 0.0
    return float((np.quantile(xx, 0.95) - np.quantile(xx, 0.05)) / a.shape[0])


def roi_rodilla(a, adaptativa=False):''')
rep('''UMBRAL_RECORTE = 0.40
''', '''UMBRAL_RECORTE = 0.40
VERSION_GEOMETRIA = {"G4": "b"}   # G4b: no separa como bilateral un recorte (invalida solo el cache de G4)
''')
rep('''    return os.path.join(CACHE_DIR, "a6%s__%s__%s__%s.npz" % (VERSION, REGION, G, I))''',
    '''    return os.path.join(CACHE_DIR, "a6%s__%s__%s%s__%s.npz" % (VERSION, REGION, G, VERSION_GEOMETRIA.get(G, ""), I))''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
