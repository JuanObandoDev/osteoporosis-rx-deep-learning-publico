import json, re, sys

path, first_analysis = sys.argv[1], int(sys.argv[2])
with open(path, encoding="utf-8") as f:
    nb = json.load(f)

names = ["df_audit", "fila", "df_comp", "COMPARATIVA_CSV", "reporte_auditoria", "image_hashes",
         "CLASSES", "DS", "DATASET", "ZIP_URL", "ZIP_PATH", "BASE_FOLDER", "IMG_EXT", "n_antes",
         "PATHS", "Y_TRUE", "load_gray", "to_uint8", "load_dicom", "load_dicom_meta", "ES_DICOM",
         "INDEX_CSV", "DATA_DIR", "hash_canonico", "brillo_medio", "contraste_std", "alto", "ancho",
         "split", "SOLO_AUDITORIA", "ParadaIntencional", "N_HARMON_STATS", "HARMON_STATS_SIDE",
         "_media", "df_hs", "descubrir_estructura", "paciente_id", "archivo", "p01", "p99", "aspecto",
         "hash_exacto", "IN_COLAB", "PYDICOM_OK", "MAX_IMAGES_PER_CLASS", "QUICK_TEST"]
for i, c in enumerate(nb["cells"]):
    if i < first_analysis or c["cell_type"] != "code":
        continue
    src = "".join(c["source"])
    hits = [n for n in names if re.search(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])", src)
            or (n.startswith("_") and n in src)]
    if hits:
        print(i, hits)
