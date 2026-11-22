"""Capturas de celdas ejecutadas de los notebooks (código + salida), renderizadas como HTML y fotografiadas con Edge."""
import json, os, re, sys, html, subprocess
from PIL import Image, ImageChops

NB, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
RUTA = re.compile(r"(/content/drive/\S+|[A-Z]:\\\\?[^\s'\",]+(?:\s[0-9A-Za-z_]+)?[^\s'\",]*|[A-Z]:/[^\s'\",]+)")

SPEC = [
    ("cap01_auditoria", "oe2_fase1_comprension_datos/auditoriaDatasetCadera1.ipynb", [12], 14, 12),
    ("cap02_dedup", "oe2_fase2_preparacion_datos/protocoloDeduplicacion.ipynb", [16], 36, 10),
    ("cap03_armonizacion", "oe2_fase2_preparacion_datos/evaluacionArmonizacion.ipynb", [5, 25], 30, 8),
    ("cap04_verificacion", "oe2_fase2_preparacion_datos/documentacionCorpus.ipynb", [13], 20, 14),
    ("cap05_cribado", "oe2_fase3_modelado/cribadoModelos.ipynb", [7], 34, 10),
    ("cap06_torre", "ejecuciones_otra_pc/modeloUnificado_TORRE.ipynb", [2, 5], 14, 6),
    ("cap07_umbral", "oe2_fase3_modelado/umbralUnificado.ipynb", [3], 30, 10),
    ("cap08_corpusv2", "oe2_fase2_preparacion_datos/corpusV2.ipynb", [14], 20, 10),
]

CSS = """body{font-family:Roboto,'Segoe UI',Arial,sans-serif;margin:0;padding:14px;background:#fff;width:1060px}
.cell{border:1px solid #e0e0e0;border-radius:6px;margin-bottom:12px;overflow:hidden}
.src{background:#f7f7f7;padding:8px 12px;font:12.5px Consolas,'Courier New',monospace;white-space:pre;color:#1f1f1f;border-bottom:1px solid #e8e8e8}
.lab{color:#9e9e9e;font:12px Consolas,monospace;margin-bottom:2px}
.out{padding:8px 12px;font:12.5px Consolas,monospace;white-space:pre-wrap;color:#202124}
.kw{color:#7b1fa2}.cm{color:#2e7d32}.st{color:#c62828}"""


def limpiar_salida(t):
    t = ANSI.sub("", t)
    lineas = []
    for ln in t.split("\n"):
        if "\r" in ln:
            ln = ln.split("\r")[-1]
        if re.search(r"\d+%\|", ln) or "it/s]" in ln or "TqdmWarning" in ln or "IProgress" in ln:
            continue
        lineas.append(ln)
    t = "\n".join(lineas)
    return RUTA.sub("[ruta omitida]", t)


def resaltar(src):
    s = html.escape(src)
    s = re.sub(r"(#[^\n]*)", r'<span class="cm">\1</span>', s)
    s = re.sub(r"\b(import|from|def|for|in|if|else|return|print|with|as|and|not)\b", r'<span class="kw">\1</span>', s)
    return s


for nombre, ruta, celdas, max_src, max_out_extra in SPEC:
    nb = json.load(open(os.path.join(NB, ruta), encoding="utf-8"))
    partes = []
    for ci in celdas:
        c = nb["cells"][ci]
        src = "".join(c["source"]).rstrip("\n").split("\n")
        if len(src) > max_src:
            src = src[:max_src] + ["# ... (%d líneas más)" % (len(src) - max_src)]
        salida = ""
        for o in c.get("outputs", []):
            if o.get("output_type") == "stream":
                salida += "".join(o.get("text", ""))
            elif "text/plain" in o.get("data", {}) and "image/png" not in o.get("data", {}):
                salida += "".join(o["data"]["text/plain"]) + "\n"
        salida = limpiar_salida(salida).strip("\n").split("\n")
        lim = 26 + max_out_extra
        if len(salida) > lim:
            salida = salida[:lim] + ["... (%d líneas más de salida)" % (len(salida) - lim)]
        partes.append('<div class="cell"><div class="src"><div class="lab">[%s]:</div>%s</div><div class="out">%s</div></div>'
                      % (c.get("execution_count") or " ", resaltar(limpiar_salida("\n".join(src))), html.escape("\n".join(salida))))
    doc = "<html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS, "".join(partes))
    fh = os.path.join(OUT, nombre + ".html")
    open(fh, "w", encoding="utf-8").write(doc)
    png = os.path.join(OUT, nombre + "_raw.png")
    subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.6",
                    "--screenshot=" + png, "--window-size=1090,2600", "file:///" + fh.replace("\\", "/")],
                   check=True, capture_output=True, timeout=120)
    im = Image.open(png).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bbox = ImageChops.difference(im, bg).getbbox()
    im = im.crop((0, 0, im.width, min(im.height, bbox[3] + 20)))
    im.save(os.path.join(OUT, nombre + ".png"))
    os.remove(png)
    print(nombre, im.size)
