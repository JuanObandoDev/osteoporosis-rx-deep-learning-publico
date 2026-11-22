"""Prueba la celda de trazabilidad por paciente con los nombres reales de Kaggle y la logica de
conflictos/grupos del analisis con ese indice."""
import json, sys
import numpy as np, pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
INV = "C:/Users/Ryzen 7/Downloads/INVEST/"
d = pd.read_csv("kaggle_names.csv", dtype=str)
df_index = d[["split", "clase", "archivo"]].copy().reset_index(drop=True)
# grupos simulados: emparejar rodilla L y R del mismo paciente (lo que hace el espejo)
pid = df_index.archivo.str.extract(r"^(\d{7})")[0]
df_index["grupo_dup_confirmado"] = pd.factorize(pid)[0]
df_index["dup_confirmado"] = 1
g = {"np": np, "pd": pd, "df_index": df_index}
nb = json.load(open(INV + "auditoriaDatasetRodilla3.ipynb", encoding="utf-8"))
src = [ "".join(c["source"]) for c in nb["cells"] if "".join(c["source"]).startswith("# ---------- Trazabilidad por paciente")][0]
exec(src, g)
print("\n--- logica del analisis con ese indice ---")
nb = json.load(open(INV + "analisisExploratorioDatasetRodilla3.ipynb", encoding="utf-8"))
ded = [ "".join(c["source"]) for c in nb["cells"] if "_clave_conflicto" in "".join(c["source"])][0]
ded = ded[ded.index("# Si el indice trae identificador de paciente"):ded.index("# ---------- Deduplicacion")]
exec(ded, g)
print("COL_GRUPO:", g["COL_GRUPO"], "| conflictos:", int(g["df_index"]["conflicto_clase"].sum()))
