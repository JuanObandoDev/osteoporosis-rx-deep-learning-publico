import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
rep('''    "las imagenes sin etiqueta no estan en prueba": not bool(C.loc[C["tarea"] == "sin_etiqueta", "particion"].isin(["prueba", "prueba_externa"]).any()),''',
    '''    "sin etiqueta en prueba solo si su grupo tiene una imagen etiquetada en prueba": bool(
        C[(C["tarea"] == "sin_etiqueta") & C["particion"].isin(["prueba", "prueba_externa"])]["grupo_particion"].isin(
            C[(C["tarea"] != "sin_etiqueta") & C["particion"].isin(["prueba", "prueba_externa"])]["grupo_particion"]).all()),''')
rep('''3. Las imagenes sin etiqueta heredan la particion de su grupo si ya tiene una; si no, van 85 / 15 a
   entrenamiento y validacion.''',
    '''3. Las imagenes sin etiqueta heredan la particion de su grupo si ya tiene una (por ejemplo, una
   panoramica de DENTEX sin diagnostico que es casi-duplicado de una con diagnostico que quedo en prueba:
   si fuera a entrenamiento habria fuga); si no, van 85 / 15 a entrenamiento y validacion.''')
rep('''print(pd.crosstab([C["tarea"], C["dataset"].map(NOMBRE)], C["particion"]).to_string())''',
    '''print(pd.crosstab([C["tarea"], C["dataset"].map(NOMBRE)], C["particion"]).reindex(
    columns=["entrenamiento", "validacion", "prueba", "prueba_externa"], fill_value=0).to_string())
n_her = int(((C["tarea"] == "sin_etiqueta") & (C["particion"] == "prueba")).sum())
print("\nImagenes sin etiqueta en prueba por pertenecer al grupo de una imagen etiquetada de prueba:", n_her)''')
open(p, "w", encoding="utf-8").write(s); print("ok")
