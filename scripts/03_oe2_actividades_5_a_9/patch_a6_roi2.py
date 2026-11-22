import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
i0 = s.index("def angulo_eje(a):")
i1 = s.index("def roi_mandibula(a):")
NUEVO = '''def angulo_eje(a):
    """Angulo (grados, con signo) del eje principal de lo mas brillante respecto de la vertical, y si la
    forma es alargada (cociente de autovalores > 2,5). Si no es alargada, el eje no es confiable."""
    an = norm01(a)
    m = mascara_contenido(a)
    if m.sum() < 50:
        return 0.0, False
    yy, xx = np.nonzero(m & (an >= np.quantile(an[m], 0.8)))
    if len(xx) < 50:
        return 0.0, False
    vals, vecs = np.linalg.eigh(np.cov(np.stack([xx - xx.mean(), yy - yy.mean()])))
    vx, vy = vecs[:, -1]
    if vy < 0:
        vx, vy = -vx, -vy
    return float(np.degrees(np.arctan2(vx, vy))), bool(vals[-1] > 2.5 * max(vals[0], 1e-8))


def girar(a, ang):
    """Gira la imagen para llevar a la vertical un eje que forma `ang` grados con ella."""
    return np.asarray(Image.fromarray(a.astype(np.float32), mode="F").rotate(-ang, resample=Image.BILINEAR,
                                                                             expand=True, fillcolor=0.0))


def _hueso(a):
    an = norm01(a)
    m = mascara_contenido(a)
    return m & (an >= np.quantile(an[m], 0.75)) if m.sum() > 50 else m


def separar_bilateral(a):
    """Si hay un valle claro en el centro del perfil de columnas, se queda con la rodilla con mas hueso."""
    hueso = _hueso(a)
    h, w = a.shape
    p = _suave(hueso.mean(axis=0), 0.05 * w)
    c0, c1 = int(0.3 * w), int(0.7 * w)
    if c1 <= c0 + 2:
        return a, False
    xv = c0 + int(np.argmin(p[c0:c1]))
    izq, der = (p[:xv].max() if xv > 0 else 0), p[xv:].max()
    if min(izq, der) > 0 and p[xv] < 0.35 * min(izq, der):
        return (a[:, :xv] if hueso[:, :xv].sum() >= hueso[:, xv:].sum() else a[:, xv:]), True
    return a, False


def roi_rodilla(a):
    """1) separa las placas bilaterales; 2) endereza si el hueso es alargado; 3) recorta alrededor de la
    interlinea articular. Es una regla simple, sin modelo: los casos dudosos quedan marcados."""
    info = {"bilateral": False, "sin_articulacion": False}
    a, _ = recorte_contenido(a)
    a, info["bilateral"] = separar_bilateral(a)
    a, _ = recorte_contenido(a)
    ang, alargado = angulo_eje(a)
    if alargado and abs(ang) > 3:
        a, _ = recorte_contenido(girar(a, ang))
        if not info["bilateral"]:                       # una placa bilateral girada se ve recien al enderezar
            a, info["bilateral"] = separar_bilateral(a)
            a, _ = recorte_contenido(a)
    hueso = _hueso(a)
    h, w = a.shape
    yy, xx = np.nonzero(hueso)
    if len(xx) < 50:
        info["sin_articulacion"] = True
        return a, info
    ancho = np.quantile(xx, 0.95) - np.quantile(xx, 0.05)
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
    lado = int(np.clip(2.0 * ancho, 0.6 * min(h, w), min(h, w)))
    y0 = int(np.clip(cy - lado // 2, 0, h - lado))
    x0 = int(np.clip(cx - lado // 2, 0, w - lado))
    return a[y0:y0 + lado, x0:x0 + lado], info


'''
s = s[:i0] + NUEVO + s[i1:]
open(p, "w", encoding="utf-8").write(s)
print("ok")
