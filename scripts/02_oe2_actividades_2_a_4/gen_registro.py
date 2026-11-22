"""Crea registroSeleccionModelos.ipynb: junta las tablas de sondas de todos los analisis exploratorios
para ir reuniendo evidencia sobre que modelos conviene llevar a la Fase 3."""
import json, sys, uuid
sys.stdout.reconfigure(encoding="utf-8")

MD0 = r'''# Registro para la seleccion de modelos

**Objetivo especifico 2 · insumo para la Fase 3 (Modelado), actividades 10 y 11.**

Este notebook no entrena nada. Junta las tablas `sondas__<dataset>.csv` que dejan en Drive los
notebooks de analisis exploratorio (rodilla, cadera y mandibula, y los conjuntos por region) y las ordena para
responder, con la misma vara en todas las regiones:

1. **Que modelo lee mejor la etiqueta** de cada dataset (sonda de senal, sin armonizar).
2. **Que modelo detecta los controles positivos** (rasgos que si o si se ven).
3. **Que modelo carga mas huella de adquisicion** (lo que la armonizacion tendra que reducir).
4. **Como cambian la senal y la huella con cada metodo de armonizacion.**

Es evidencia **exploratoria**: sondas lineales sobre embeddings congelados, no modelos entrenados.
La validacion formal con metricas corresponde al OE3. Se vuelve a ejecutar cada vez que se corre
un analisis exploratorio nuevo; no hay que tocar nada mas.'''

CFG = r'''# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, glob
import numpy as np
import pandas as pd

USE_DRIVE_CACHE = True
DRIVE_CACHE_PATH = "/content/drive/MyDrive/tesis_clustering_cache"
CACHE_DIR = "embeddings_cache"      # carpeta local, solo si no se usa Drive
REGISTRO_CSV_NAME = "registro_seleccion_modelos.csv"

# Region de cada dataset (el sufijo del nombre ya la dice; esto la deja explicita)
REGION = {"zenodo_rodilla": "rodilla", "mendeley_rodilla": "rodilla", "kaggle_rodilla_kl": "rodilla",
          "fracatlas_cadera": "cadera", "mendeley_cadera": "cadera", "pelvixnet_cadera": "cadera",
          "cadera_conjunto": "cadera",
          "mendeley_mandibula_seg": "mandibula", "mendeley_panoramica": "mandibula", "dentex_mandibula": "mandibula",
          "mandibula_conjunto": "mandibula", "rodilla_conjunto": "rodilla"}

if USE_DRIVE_CACHE and "google.colab" in sys.modules:
    from google.colab import drive
    drive.mount("/content/drive")
    CACHE_DIR = DRIVE_CACHE_PATH
print("Leyendo sondas desde:", CACHE_DIR)'''

LOAD = r'''# ---------- Todas las tablas de sondas ----------
archivos = sorted(glob.glob(os.path.join(CACHE_DIR, "sondas__*.csv")))
if not archivos:
    raise FileNotFoundError("No hay archivos sondas__*.csv en %s: correr antes los analisis exploratorios." % CACHE_DIR)
df = pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True)
df["region"] = df["dataset"].map(REGION).fillna(df["dataset"].str.split("_").str[-1])
# ganancia sobre el azar: 0 = azar, 1 = perfecto (permite comparar tareas con distinto numero de clases)
df["ganancia"] = (df["Exactitud_balanceada"] - df["Azar"]) / (1 - df["Azar"])
df["supera_azar"] = df["IC95_inf"] > df["Azar"] if "IC95_inf" in df.columns else df["ganancia"] > 0.05
print("Archivos:", [os.path.basename(a) for a in archivos])
print("Filas: %d | datasets: %s" % (len(df), sorted(df["dataset"].unique())))
print("Modelos:", sorted(df.loc[df["Modelo"].str.contains("XRay|OAI|ImageNet"), "Modelo"].unique()))


def celda(r):
    ic = "" if pd.isna(r.get("IC95_inf")) else " [%.2f-%.2f]" % (r["IC95_inf"], r["IC95_sup"])
    return "%.3f%s%s" % (r["Exactitud_balanceada"], ic, "" if r["supera_azar"] else " (=azar)")


def tabla(sub, columnas="dataset"):
    if not len(sub):
        return pd.DataFrame()
    t = sub.assign(valor=sub.apply(celda, axis=1)).pivot_table(
        index="Modelo", columns=columnas, values="valor", aggfunc="first")
    return t.fillna("-")'''

T1 = r'''# ---------- 1) Senal: la etiqueta de cada dataset, sin armonizar ----------
senal = df[(df["Sonda"] == "senal") & (df["Armonizacion"] == "identity")].copy()
# un dataset puede tener varias senales (DENTEX: una por diagnostico); cada una es una columna
senal["dataset_objetivo"] = np.where(senal["Objetivo"] == "clase", senal["dataset"],
                                     senal["dataset"] + " · " + senal["Objetivo"].astype(str))
print("Exactitud balanceada de la sonda de senal (IC95). '(=azar)': el intervalo incluye el azar.\n")
with pd.option_context("display.width", 250, "display.max_colwidth", 40):
    print(tabla(senal, "dataset_objetivo").to_string())
print("\nAzar de cada dataset:", senal.groupby("dataset")["Azar"].first().round(3).to_dict())'''

T2 = r'''# ---------- 2) Controles positivos y huella de adquisicion, sin armonizar ----------
for tipo, titulo in [("control", "CONTROLES POSITIVOS (la imagen tiene que delatarlos)"),
                     ("huella", "HUELLA DE ADQUISICION (lo que la armonizacion debe reducir)")]:
    sub = df[(df["Sonda"] == tipo) & (df["Armonizacion"] == "identity")].copy()
    if not len(sub):
        print(titulo + ": todavia no hay datos.\n")
        continue
    sub["dataset_objetivo"] = sub["dataset"] + " · " + sub["Objetivo"]
    print(titulo)
    with pd.option_context("display.width", 250, "display.max_colwidth", 40):
        print(tabla(sub, "dataset_objetivo").to_string())
    print()'''

T3 = r'''# ---------- 3) Efecto de la armonizacion por modelo ----------
# Lo deseable: la huella baja y la senal no. Se compara cada metodo contra 'identity'.
filas = []
for (ds, mod), g in df[df["Sonda"].isin(["senal", "huella"])].groupby(["dataset", "Modelo"]):
    base = g[g["Armonizacion"] == "identity"]
    if not len(base):
        continue
    for arm, ga in g.groupby("Armonizacion"):
        if arm == "identity":
            continue
        fila = {"dataset": ds, "Modelo": mod, "Armonizacion": arm}
        for tipo in ("senal", "huella"):
            b = base[base["Sonda"] == tipo]["Exactitud_balanceada"].mean()
            a = ga[ga["Sonda"] == tipo]["Exactitud_balanceada"].mean()
            fila["delta_" + tipo] = round(a - b, 3) if pd.notna(a) and pd.notna(b) else np.nan
        filas.append(fila)
df_arm = pd.DataFrame(filas)
if len(df_arm):
    print("Cambio respecto de 'identity' (positivo = sube). Ideal: delta_huella < 0 y delta_senal >= 0.\n")
    with pd.option_context("display.width", 250):
        print(df_arm.sort_values(["dataset", "Modelo", "Armonizacion"]).to_string(index=False))
else:
    print("Todavia no hay armonizaciones para comparar.")'''

T4 = r'''# ---------- 4) Resumen por modelo y region ----------
base = df[df["Armonizacion"] == "identity"]
resumen = []
for (reg, mod), g in base.groupby(["region", "Modelo"]):
    s, c = g[g["Sonda"] == "senal"], g[g["Sonda"] == "control"]
    h_dentro = g[(g["Sonda"] == "huella") & (g["Objetivo"] != "dataset_origen")]
    h_entre = g[(g["Sonda"] == "huella") & (g["Objetivo"] == "dataset_origen")]
    if not (len(s) or len(c) or len(h_dentro) or len(h_entre)):
        continue
    resumen.append({
        "region": reg, "Modelo": mod,
        "senales_sobre_azar": "%d de %d" % (int(s["supera_azar"].sum()), len(s)),   # una senal por etiqueta o diagnostico
        "datasets_senal": ", ".join(sorted(set(s["dataset"]))) or "-",
        "ganancia_senal_media": round(s["ganancia"].mean(), 3) if len(s) else np.nan,
        "controles_detectados": "%d de %d" % (int(c["supera_azar"].sum()), len(c)) if len(c) else "-",
        # huella DENTRO de cada dataset (tamano, particion) y ENTRE datasets (de cual fuente viene)
        "ganancia_huella_dentro": round(h_dentro["ganancia"].mean(), 3) if len(h_dentro) else np.nan,
        "ganancia_huella_entre": round(h_entre["ganancia"].mean(), 3) if len(h_entre) else np.nan,
    })
df_res = pd.DataFrame(resumen)
if len(df_res):
    print("ganancia = (exactitud - azar) / (1 - azar): 0 = azar, 1 = perfecto.")
    print("Mas ganancia de senal y de controles es mejor; mas ganancia de huella = mas firma de equipo.")
    print("huella_dentro: dentro de cada dataset (tamano, particion); huella_entre: de cual dataset viene.\n")
    with pd.option_context("display.width", 250):
        print(df_res.sort_values(["region", "ganancia_senal_media"], ascending=[True, False]).to_string(index=False))

# ---------- Comparacion PAREJA: solo los datasets que comparten todos los modelos comparados ----------
# El resumen de arriba promedia sobre los datasets donde se evaluo cada modelo, que pueden ser
# distintos. Aqui se elige el grupo de modelos (dos o mas) que comparte MAS datasets; a igual
# numero de datasets, el grupo con mas modelos. Los modelos que quedan afuera se informan.
from itertools import combinations
print("\nCOMPARACION PAREJA (mismos datasets para todos los modelos comparados)")
sen = base[base["Sonda"] == "senal"]
for reg, g in sen.groupby("region"):
    cobertura = g.groupby("Modelo")["dataset"].apply(set).to_dict()
    mejor = None
    for k in range(2, len(cobertura) + 1):
        for grupo in combinations(sorted(cobertura), k):
            comunes = set.intersection(*[cobertura[m] for m in grupo])
            clave = (len(comunes), len(grupo))
            if comunes and (mejor is None or clave > mejor[0]):
                mejor = (clave, list(grupo), comunes)
    if mejor is None:
        print("  %s: no hay datasets comunes para comparar modelos." % reg)
        continue
    _, modelos, comunes = mejor
    excluidos = sorted(set(cobertura) - set(modelos))
    sub = g[g["Modelo"].isin(modelos) & g["dataset"].isin(comunes)]
    tab = sub.groupby("Modelo").agg(ganancia_senal_media=("ganancia", "mean"),
                                   senales_sobre_azar=("supera_azar", "sum"))
    print("  %s | datasets comunes: %s%s" % (reg, ", ".join(sorted(comunes)),
          (" | sin comparar (menos datasets): " + ", ".join(excluidos)) if excluidos else ""))
    print(tab.sort_values("ganancia_senal_media", ascending=False).round(3).to_string().replace("\n", "\n    "))

REGISTRO_CSV = os.path.join(CACHE_DIR, REGISTRO_CSV_NAME)
df.to_csv(REGISTRO_CSV, index=False)
print("\nRegistro completo guardado en:", REGISTRO_CSV)'''

def cell(kind, text):
    L = text.split("\n")
    c = {"cell_type": kind, "id": uuid.uuid4().hex[:12], "metadata": {}, "source": [l + "\n" for l in L[:-1]] + [L[-1]]}
    if kind == "code":
        c["execution_count"], c["outputs"] = None, []
    return c

nb = {"cells": [cell("markdown", MD0), cell("code", CFG), cell("code", LOAD),
                cell("markdown", "## 1. Senal por modelo y dataset"), cell("code", T1),
                cell("markdown", "## 2. Controles positivos y huella"), cell("code", T2),
                cell("markdown", "## 3. Efecto de la armonizacion"), cell("code", T3),
                cell("markdown", "## 4. Resumen por modelo y region"), cell("code", T4)],
      "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
open("registroSeleccionModelos.ipynb", "w", encoding="utf-8", newline="\n").write(
    json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print("registroSeleccionModelos.ipynb creado")
