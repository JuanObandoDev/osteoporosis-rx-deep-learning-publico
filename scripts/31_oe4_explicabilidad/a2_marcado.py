"""OE4, Actividad 2: hojas para marcar, dibujo de las zonas y mascaras. Solo usa los codigos neutros.

Uso:  a2_marcado.py hoja|dibujo SALIDA.png LADO COLUMNAS C001 C002 ...
Marcas: archivos .txt de la carpeta de marcas; una linea por poligono, con x,y en porcentaje del ancho y del alto:
    CODIGO  LETRA  x,y x,y ...        (si un codigo aparece en varios archivos, vale el ultimo en orden alfabetico)
Cadera:  I coxal, S sacro, F femur proximal, O agujero (se resta del coxal), A articulacion, T region trocanterica
Rodilla: K contorno femur-tibia con el espacio articular (el primer vertice es del femur), P perone, R rotula fuera de K,
         J linea articular: dos puntos en los bordes de los condilos, H agujero (se resta), N nota
Banda articular de rodilla: con w = largo de J, desde 0,6 w hacia el femur hasta 0,3 w hacia la tibia, dentro de K.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

BASE = r"C:\tesis_datos\oe4"
IMGS = os.path.join(BASE, os.environ.get("OE4_IMGS", "ciego"))
MARCAS = os.path.join(BASE, os.environ.get("OE4_MARCAS", "marcas"))
ARRIBA, ABAJO, LATERAL = 0.6, 0.3, 0.2
COLOR = {"hueso": (60, 230, 120), "articulacion": (255, 60, 90), "trocanter": (255, 170, 40)}


def leer_marcas(carpeta=None):
    m = {}
    for f in sorted(glob.glob(os.path.join(carpeta or MARCAS, "*.txt"))):
        nuevo = {}
        for n, l in enumerate(open(f, encoding="utf8"), 1):
            p = l.split()
            if not p or p[0].startswith("#"):
                continue
            z = nuevo.setdefault(p[0], {})
            if p[1] == "N":
                z["N"] = " ".join(p[2:]); continue
            try:
                q = [tuple(float(v) for v in x.split(",")) for x in p[2:]]
                assert all(len(v) == 2 for v in q) and len(q) >= (2 if p[1] == "J" else 3)
            except (ValueError, AssertionError):
                raise SystemExit(f"{f}:{n}: linea mal escrita: {l}")
            z.setdefault(p[1], []).append(q)
        m.update(nuevo)
    return m


def raster(tam, pols):
    im = Image.new("1", tam)
    d = ImageDraw.Draw(im)
    for p in pols:
        d.polygon([(x / 100 * tam[0], y / 100 * tam[1]) for x, y in p], fill=1)
    return np.array(im)


def zonas(marca, tam, region):
    """Mascaras booleanas finales. La articulacion siempre queda dentro del hueso e incluye el espacio articular."""
    g = lambda c: raster(tam, marca.get(c, []))
    if region == "C":
        hueso = (g("I") & ~g("O")) | g("S") | g("F")
        # el cierre incluye el espacio articular, que queda entre los contornos del acetabulo y la cabeza
        r = max(1, round(0.02 * max(tam)))
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        lleno = np.pad(hueso, r)
        lleno = ndimage.binary_erosion(ndimage.binary_dilation(lleno, xx ** 2 + yy ** 2 <= r * r),
                                       xx ** 2 + yy ** 2 <= r * r)[r:-r, r:-r]
        art = g("A") & (hueso | lleno)
        hueso = hueso | art
        return {"hueso": hueso, "articulacion": art, "trocanter": g("T") & g("F") & ~art}
    K = g("K") & ~g("H")
    art = np.zeros_like(K)
    esc = np.array(tam) / 100
    for a, b in marca.get("J", []):
        a, b = np.array(a) * esc, np.array(b) * esc
        w = np.linalg.norm(b - a); u = (b - a) / w; n = np.array([-u[1], u[0]])
        # cada linea articular usa el contorno K cuyo centro le queda mas cerca
        k = min(marca["K"], key=lambda p: np.linalg.norm(np.mean(p, 0) * esc - (a + b) / 2))
        if np.dot(np.array(k[0]) * esc - (a + b) / 2, n) < 0:
            n = -n
        e = LATERAL * w
        q = [a - u * e + n * ARRIBA * w, b + u * e + n * ARRIBA * w, b + u * e - n * ABAJO * w, a - u * e - n * ABAJO * w]
        art |= raster(tam, [[tuple(v / esc) for v in q]]) & raster(tam, [k])
    return {"hueso": K | g("P") | g("R"), "articulacion": art & K}


def original(cod):
    return Image.open(os.path.join(IMGS, cod + ".png")).convert("L")


def vista(cod, lado):
    a = np.asarray(original(cod)).astype(float)
    lo, hi = np.percentile(a, [1, 99.5])
    a = (np.clip((a - lo) / (hi - lo + 1e-6), 0, 1) ** 0.8 * 255).astype(np.uint8)   # solo para verla mejor
    im = Image.fromarray(a)
    f = lado / max(im.size)
    return im.resize((round(im.width * f), round(im.height * f)), Image.BICUBIC).convert("RGB")


def cuadricula(im):
    d = ImageDraw.Draw(im, "RGBA")
    f = ImageFont.truetype("arial.ttf", 12)
    for k in range(0, 101, 5):
        x, y = k / 100 * (im.width - 1), k / 100 * (im.height - 1)
        c = (0, 255, 255, 110) if k % 10 == 0 else (0, 255, 255, 38)
        d.line([x, 0, x, im.height], fill=c); d.line([0, y, im.width, y], fill=c)
        if k % 10 == 0 and 0 < k < 100:
            for p in ((x + 1, 0), (x + 1, im.height - 14), (1, y), (im.width - 16, y)):
                d.text(p, str(k), fill=(255, 255, 0, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return im


def dibujar(im, z):
    a = np.asarray(im).astype(float)
    for nombre, m in z.items():
        i = m.copy()
        i[1:-1, 1:-1] = m[1:-1, 1:-1] & m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        borde = m & ~i
        g = borde.copy(); g[1:] |= borde[:-1]; g[:, 1:] |= borde[:, :-1]
        if nombre != "hueso":
            a[m] = a[m] * 0.82 + np.array(COLOR[nombre]) * 0.18
        a[g] = COLOR[nombre]
    return Image.fromarray(a.astype(np.uint8))


def hoja(cods, modo, lado, cols, salida):
    marcas = leer_marcas() if modo == "dibujo" else {}
    ims = []
    for c in cods:
        im = vista(c, lado)
        im = cuadricula(im) if modo == "hoja" else dibujar(im, zonas(marcas[c], im.size, c[0]))
        ImageDraw.Draw(im).text((im.width / 2 - 25, 14), c, fill=(255, 80, 255), font=ImageFont.truetype("arial.ttf", 20),
                                stroke_width=3, stroke_fill=(0, 0, 0))
        ims.append(im)
    filas = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    out = Image.new("RGB", (max(sum(i.width + 6 for i in f) for f in filas),
                            sum(max(i.height for i in f) + 6 for f in filas)), (40, 40, 40))
    y = 0
    for f in filas:
        x = 0
        for i in f:
            out.paste(i, (x, y)); x += i.width + 6
        y += max(i.height for i in f) + 6
    out.save(salida)


if __name__ == "__main__":
    hoja(sys.argv[5:], sys.argv[1], int(sys.argv[3]), int(sys.argv[4]), sys.argv[2])
