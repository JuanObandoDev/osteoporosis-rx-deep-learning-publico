# Banco de radiografias de ejemplo de la interfaz: imagenes de la particion de PRUEBA del corpus v3, elegidas a ojo
# (rodillas verticales, placas completas). La interfaz elige una al azar cada vez que se escoge un caso.
# Son imagenes que el modelo no vio en el entrenamiento; el nombre del caso es la etiqueta del dataset, no el resultado.
import io, json, os, zipfile
import pandas as pd
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CORPUS = os.environ.get("CORPUS_V3", "G:/Mi unidad/tesis_corpus/v3")
SAL = os.path.join(RAIZ, "app", "frontend", "public", "ejemplos")
BANCO = os.path.join(SAL, "banco")

# Indices de la hoja de contacto (mismo orden y semilla que la seleccion): ver elegir() abajo
ELEGIDAS = {
    "rodilla_hallazgo": [0, 1, 2, 3, 4, 5, 6, 7, 8, 16],
    "rodilla_sin": [0, 1, 2, 3, 4, 6, 10, 11, 12, 13, 15, 18, 19, 22, 24],
    "cadera_hallazgo": [2, 3, 5, 7, 8, 9, 10, 12, 14, 15, 16],
    "cadera_sin": [3, 4, 5, 9, 12, 13, 14, 18, 19, 24, 25, 29],
    "mandibula_hallazgo": [0, 1, 2, 3, 4, 6, 9, 13, 14, 16, 18, 20],
    "mandibula_sin": list(range(10)),
    "anomalia": [0, 1, 3, 4, 6, 9, 12, 13, 15, 22, 27, 28],
    "region": [1, 2, 5, 9, 11, 14, 16, 19, 22, 26, 27, 29],
}


def candidatos():
    d = pd.read_csv(os.path.join(CORPUS, "corpus_v3.csv"))
    t = d[d.particion == "prueba"].copy()
    v = t[t.etiqueta_capa1 == "valida"]
    casos = {
        "rodilla_hallazgo": v[(v.region_pipeline == "rodilla") & (v.hallazgo_capa3 == 1)],
        "rodilla_sin": v[(v.region_pipeline == "rodilla") & (v.hallazgo_capa3 == 0)],
        "cadera_hallazgo": v[(v.region_pipeline == "cadera") & (v.hallazgo_capa3 == 1)],
        "cadera_sin": v[(v.region_pipeline == "cadera") & (v.hallazgo_capa3 == 0)],
        "mandibula_hallazgo": v[(v.region_pipeline == "mandibula") & (v.hallazgo_capa3 == 1)],
        "mandibula_sin": v[(v.region_pipeline == "mandibula") & (v.hallazgo_capa3 == 0)],
        "anomalia": t[t.etiqueta_capa1 == "anomalia"],
        "region": v[v.region_pipeline == "otra"],
    }
    out = {}
    for caso, df in casos.items():
        if caso.startswith("rodilla"):   # primero las originales; las de aumento vienen giradas
            df = pd.concat([df[~df.path.str.contains("_aug_")], df[df.path.str.contains("_aug_")].sample(frac=1, random_state=1)])
        else:
            df = df.sample(frac=1, random_state=1)
        out[caso] = df.head(30).reset_index(drop=True)
    return out


def main():
    os.makedirs(BANCO, exist_ok=True)
    for f in os.listdir(BANCO):
        os.remove(os.path.join(BANCO, f))
    zips, banco = {}, {}
    for caso, df in candidatos().items():
        banco[caso] = []
        for n, k in enumerate(ELEGIDAS[caso]):
            r = df.iloc[k]
            reg = r.ruta_armonizada.split("/")[0]
            z = zips.setdefault(reg, zipfile.ZipFile(os.path.join(CORPUS, "corpus_%s.zip" % reg)))
            im = Image.open(io.BytesIO(z.read(r.ruta_armonizada))).convert("L")
            im.thumbnail((1024, 1024))
            nombre = "%s_%02d.png" % (caso, n)
            im.save(os.path.join(BANCO, nombre), optimize=True)
            banco[caso].append({"imagen": "banco/" + nombre, "dataset": r.dataset,
                                "tipo": r.tipo_anomalia if isinstance(r.tipo_anomalia, str) else None})
            if n == 0:   # la primera de cada caso queda tambien como ejemplo fijo (respaldo y presentacion)
                im.save(os.path.join(SAL, caso + ".png"), optimize=True)
    json.dump(banco, open(os.path.join(SAL, "banco.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tam = sum(os.path.getsize(os.path.join(BANCO, f)) for f in os.listdir(BANCO)) / 1e6
    print({c: len(x) for c, x in banco.items()}, "%.1f MB" % tam)


if __name__ == "__main__":
    main()
