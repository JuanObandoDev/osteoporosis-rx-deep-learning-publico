import json, sys, types
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
nb = json.load(open(sys.argv[1], encoding="utf-8"))
src = [ "".join(c["source"]) for c in nb["cells"] if "def preprocesado_oai_nativo" in "".join(c["source"])][0]
fn_src = src[src.index("def preprocesado_oai_nativo"):src.index("class XRayDataset")]
g = {"np": np, "Image": Image, "torch": types.SimpleNamespace(from_numpy=lambda a: a)}
exec(fn_src, g)
a = np.asarray(Image.open(sys.argv[2]).convert("L"))
for lado in (1024, 512):
    t = g["preprocesado_oai_nativo"](a, lado)
    print(lado, t.shape, t.dtype, "media %.3f desvio %.3f min %.2f max %.2f" % (t.mean(), t.std(), t.min(), t.max()),
          "canales iguales:", bool((t[0] == t[1]).all() and (t[1] == t[2]).all()))
