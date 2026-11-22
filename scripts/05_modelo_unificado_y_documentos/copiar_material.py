"""Copia al repositorio el material de trabajo liviano: resultados de Drive, notebooks de la otra PC y scripts de las sesiones."""
import os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/Ryzen 7/Downloads/INVEST"
DRIVE = r"G:/Mi unidad"
TMP = r"C:/Users/RYZEN7~1/AppData/Local/Temp/claude/C--Users-Ryzen-7-Downloads-INVEST"
LIM = 5_000_000
EXT = {".csv", ".json", ".png", ".txt", ".md", ".py", ".npz", ".html"}
total = [0, 0]


def copiar(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    total[0] += 1
    total[1] += os.path.getsize(src)


# 1) resultados de Drive
for carpeta in ["tesis_modelos", "tesis_clustering_cache", "tesis_corpus", "tesis_complemento", "tesis_figuras_legibles"]:
    for raiz, dirs, archivos in os.walk(os.path.join(DRIVE, carpeta)):
        rel = os.path.relpath(raiz, DRIVE)
        if "codigo" in rel.split(os.sep) or "pesos" in os.path.basename(raiz):
            continue
        for a in archivos:
            ext = os.path.splitext(a)[1].lower()
            p = os.path.join(raiz, a)
            if ext not in EXT:
                continue
            tam = os.path.getsize(p)
            if ext == ".npz" and (not a.startswith("pred__") or tam > LIM):
                continue
            if tam > LIM:
                continue
            copiar(p, os.path.join(REPO, "resultados", rel, a))
print("resultados:", total)

# 2) material de la otra PC (TORRE)
cod = os.path.join(DRIVE, "tesis_modelos", "codigo")
copiar(os.path.join(cod, "LEEME_otra_pc.md"), os.path.join(REPO, "documentos", "otra_pc", "LEEME_otra_pc.md"))
for a in os.listdir(cod):
    if a.endswith("_TORRE.ipynb"):
        copiar(os.path.join(cod, a), os.path.join(REPO, "notebooks", "ejecuciones_otra_pc", a))

# 3) scripts de las sesiones de trabajo (generadores de notebooks, bitacoras y propuesta)
SESIONES = {"a1029603-ca56-4ef9-b240-fa932f80b470": "01_oe1_y_auditorias",
            "f818b192-d99a-4daa-9442-583b4a454d15": "02_oe2_actividades_2_a_4",
            "276d2a0e-62cd-44a0-88e6-02158a0552f4": "03_oe2_actividades_5_a_9",
            "98db9599-1e26-4932-8d4d-4374e03295e9": "04_oe2_actividades_10_a_13",
            "0f65e69c-49a6-44c0-88d3-83369aaed57c": "05_modelo_unificado_y_documentos"}
for sid, nombre in SESIONES.items():
    sp = os.path.join(TMP, sid, "scratchpad")
    for a in sorted(os.listdir(sp)):
        if a.endswith(".py") and os.path.isfile(os.path.join(sp, a)):
            copiar(os.path.join(sp, a), os.path.join(REPO, "scripts", nombre, a))
print("total:", total[0], "archivos,", round(total[1] / 1e6, 1), "MB")
