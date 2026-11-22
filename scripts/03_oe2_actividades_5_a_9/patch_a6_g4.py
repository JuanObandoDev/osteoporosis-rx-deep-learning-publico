import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:70])
    s = s.replace(a, b)


# --- documentacion ---
rep('''| G3 ROI | Rodilla: endereza con el eje oseo, se queda con una rodilla si la placa es bilateral y recorta alrededor de la articulacion. Mandibula: recorta la zona central de la panoramica. Cadera: igual que G2 |
''', '''| G3 ROI | Rodilla: endereza con el eje oseo, se queda con una rodilla si la placa es bilateral y recorta alrededor de la articulacion. Mandibula: recorta la zona central de la panoramica. Cadera: igual que G2 |
| G4 ROI adaptativa | Solo rodilla: como G3, pero no vuelve a recortar las imagenes que ya son un recorte de la articulacion (ancho del hueso / alto de la imagen >= `UMBRAL_RECORTE`). Se decide mirando la imagen, sin el dataset ni la etiqueta |
''')

# --- configuracion ---
rep('''GEOMETRIAS = ["G0", "G1", "G2", "G3"]''',
    '''GEOMETRIAS = ["G0", "G1", "G2", "G3"] + (["G4"] if REGION == "rodilla" else [])''')
rep('''NOMBRE_METODO = {"G0": "directo", "G1": "proporcion", "G2": "contenido", "G3": "ROI",''',
    '''NOMBRE_METODO = {"G0": "directo", "G1": "proporcion", "G2": "contenido", "G3": "ROI", "G4": "ROI adaptativa",''')
rep('''LADO_BASE = 1024 ''', '''# G4 (rodilla): ancho del hueso / alto de la imagen desde el cual la imagen ya es un recorte de la articulacion.
# Medido en las imagenes reales: las placas completas de Mendeley llegan como maximo a 0,38.
UMBRAL_RECORTE = 0.40
LADO_BASE = 1024 ''')

# --- ROI ---
rep('''def roi_rodilla(a):
    """1) separa las placas bilaterales; 2) endereza si el hueso es alargado; 3) recorta alrededor de la
    interlinea articular. Es una regla simple, sin modelo: los casos dudosos quedan marcados."""
    info = {"bilateral": False, "sin_articulacion": False}''',
    '''def roi_rodilla(a, adaptativa=False):
    """1) separa las placas bilaterales; 2) endereza si el hueso es alargado; 3) recorta alrededor de la
    interlinea articular. Es una regla simple, sin modelo: los casos dudosos quedan marcados.
    Con adaptativa=True no recorta las imagenes que ya son un recorte de la articulacion."""
    info = {"bilateral": False, "sin_articulacion": False, "ya_recorte": False}''')
rep('''    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
    cx = int(np.median(xx))
    # interlinea articular''',
    '''    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
    if adaptativa and ancho / h >= UMBRAL_RECORTE:
        info["ya_recorte"] = True
        return a, info
    cx = int(np.median(xx))
    # interlinea articular''')
rep('''    if G == "G3" and REGION == "rodilla":
        c, info = roi_rodilla(a)
        return c, True, info''',
    '''    if G in ("G3", "G4") and REGION == "rodilla":
        c, info = roi_rodilla(a, adaptativa=(G == "G4"))
        return c, True, info''')

# --- guardar y reportar ---
rep('''    feats, hists, bil, sinart = [], [], [], []''', '''    feats, hists, bil, sinart, yarec = [], [], [], [], []''')
rep('''                sinart.append(info.get("sin_articulacion", False) or info.get("sin_recorte", False))''',
    '''                sinart.append(info.get("sin_articulacion", False) or info.get("sin_recorte", False))
                yarec.append(info.get("ya_recorte", False))''')
rep('''           "bilateral": np.array(bil), "sin_roi": np.array(sinart)}''',
    '''           "bilateral": np.array(bil), "sin_roi": np.array(sinart), "ya_recorte": np.array(yarec)}''')
rep('''        if G == "G3":
            extra = " | bilaterales: %d, sin ROI clara: %d" % (int(r["bilateral"].sum()), int(r["sin_roi"].sum()))''',
    '''        if G in ("G3", "G4"):
            extra = " | bilaterales: %d, sin ROI clara: %d" % (int(r["bilateral"].sum()), int(r["sin_roi"].sum()))
        if G == "G4" and "ya_recorte" in r:
            yr = pd.Series(r["ya_recorte"]).groupby(D["dataset"].map(NOMBRE).values).mean()
            extra += " | ya eran un recorte (no se recortan): " + ", ".join("%s %.0f %%" % (k, 100 * v) for k, v in yr.items())''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
