"""OE4, Actividad 2: copias de nombre neutro de las 386 radiografias de prueba de cadera y rodilla.

Mezcla el orden con la semilla 2026 y guarda la clave aparte, sin etiquetas. No imprime rutas, porque contienen la clase.
"""
import io, os, zipfile
import numpy as np
import pandas as pd
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.path.join(RAIZ, "resultados", "tesis_corpus", "v3")
SALIDA = r"C:\tesis_datos\oe4"
IMGS = os.path.join(SALIDA, "ciego")

if os.path.exists(os.path.join(SALIDA, "clave_ciega.csv")):
    raise SystemExit("La clave ya existe; no se sobrescribe")
os.makedirs(IMGS, exist_ok=True)
d = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"), low_memory=False)
d = d[d.particion.isin(["prueba", "prueba_externa"]) & d.region_pipeline.isin(["cadera", "rodilla"])
      & d.etiqueta_capa3.notna()]
rng = np.random.default_rng(2026)
clave = []
for region, letra in (("cadera", "C"), ("rodilla", "R")):
    t = d[d.region_pipeline == region].sort_values("ruta_armonizada").iloc[:]
    t = t.iloc[rng.permutation(len(t))]
    z = zipfile.ZipFile(os.path.join(CORPUS, f"corpus_{region}.zip"))
    nombres = set(z.namelist())
    for i, r in enumerate(t.itertuples(), 1):
        k = r.ruta_armonizada.replace("\\", "/")
        k = next(x for x in (k, k.split("/", 1)[-1], "v3/" + k) if x in nombres)
        im = Image.open(io.BytesIO(z.read(k))).convert("L")
        cod = f"{letra}{i:03d}"
        im.save(os.path.join(IMGS, cod + ".png"))
        clave.append((cod, region, r.dataset, r.particion, r.grupo_particion, r.ruta_armonizada, *im.size))
pd.DataFrame(clave, columns="codigo region dataset particion grupo_particion ruta_armonizada ancho alto".split()).to_csv(
    os.path.join(SALIDA, "clave_ciega.csv"), index=False)
print("copias:", len(clave))
