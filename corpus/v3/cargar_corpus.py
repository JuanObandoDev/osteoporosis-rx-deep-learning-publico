"""Carga y verificacion del corpus de la tesis (OE2, Actividad 9).

Uso en la Fase 3:
    from cargar_corpus import cargar_corpus, particiones
    df, info = cargar_corpus("/content/drive/MyDrive/tesis_corpus/v1", tarea="osteoporosis_rodilla")
    p = particiones(df)                 # {"entrenamiento": ..., "validacion": ..., "prueba": ..., ...}
    politica = info["politica_aumento"]["regiones"]["rodilla"]

cargar_corpus verifica las sumas SHA-256 de los archivos de la version y que ningun grupo de particion
este en dos particiones; con verificar_imagenes=True tambien verifica cada imagen dentro de los zips.
"""
import glob
import hashlib
import json
import os
import zipfile

import pandas as pd

PARTICIONES = ["entrenamiento", "validacion", "prueba", "prueba_externa"]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_archivo(ruta, bloque=1 << 20):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for trozo in iter(lambda: f.read(bloque), b""):
            h.update(trozo)
    return h.hexdigest()


def leer_version(carpeta):
    vs = sorted(glob.glob(os.path.join(carpeta, "version_*.json")))
    if len(vs) != 1:
        raise FileNotFoundError("Se esperaba un version_*.json en %s (hay %d)" % (carpeta, len(vs)))
    with open(vs[0], encoding="utf-8") as f:
        return json.load(f)


def verificar(carpeta, verificar_imagenes=False):
    """Compara la carpeta con checksums_<version>.csv. Devuelve la lista de problemas (vacia si todo coincide)."""
    v = leer_version(carpeta)["version"]
    ck = pd.read_csv(os.path.join(carpeta, "checksums_%s.csv" % v))
    problemas = []
    for r in ck[ck["tipo"] == "archivo"].itertuples():
        p = os.path.join(carpeta, r.archivo)
        if not os.path.exists(p):
            problemas.append("falta " + r.archivo)
        elif sha256_archivo(p) != r.sha256:
            problemas.append("cambio " + r.archivo)
    if verificar_imagenes:
        img = ck[ck["tipo"] == "imagen"]
        for zp, sub in img.groupby(img["archivo"].str.split("::").str[0]):
            esperado = dict(zip(sub["archivo"].str.split("::").str[1], sub["sha256"]))
            with zipfile.ZipFile(os.path.join(carpeta, zp)) as z:
                presentes = set(z.namelist())
                for nombre, h in esperado.items():
                    if nombre not in presentes:
                        problemas.append("falta %s::%s" % (zp, nombre))
                    elif sha256_bytes(z.read(nombre)) != h:
                        problemas.append("cambio %s::%s" % (zp, nombre))
                for nombre in presentes - set(esperado):
                    problemas.append("sobra %s::%s" % (zp, nombre))
    return problemas


def cargar_corpus(carpeta, tarea=None, verificar_archivos=True, verificar_imagenes=False):
    """Devuelve (df, info). df: el corpus (filtrado por tarea si se indica). info: version, parametros de
    armonizacion y politica de aumento. Lanza un error si la verificacion falla o si hay fuga."""
    version = leer_version(carpeta)
    if verificar_archivos or verificar_imagenes:
        problemas = verificar(carpeta, verificar_imagenes)
        if problemas:
            raise ValueError("El corpus no coincide con la version %s: %s" % (version["version"], problemas[:10]))
    df = pd.read_csv(os.path.join(carpeta, "corpus_%s.csv" % version["version"]), dtype=str)
    for c in [c for c in df.columns if c.startswith("peso_")]:
        df[c] = pd.to_numeric(df[c])
    fuga = df.groupby("grupo_particion")["particion"].nunique()
    if (fuga > 1).any():
        raise ValueError("Hay %d grupos de particion en mas de una particion" % int((fuga > 1).sum()))
    if tarea is not None:
        df = df[df["tarea"] == tarea].reset_index(drop=True)
    with open(os.path.join(carpeta, "parametros_armonizacion.json"), encoding="utf-8") as f:
        armonizacion = json.load(f)
    with open(os.path.join(carpeta, "politica_aumento.json"), encoding="utf-8") as f:
        aumento = json.load(f)
    return df, {"version": version, "parametros_armonizacion": armonizacion, "politica_aumento": aumento}


def particiones(df):
    return {p: df[df["particion"] == p].reset_index(drop=True) for p in PARTICIONES if (df["particion"] == p).any()}
