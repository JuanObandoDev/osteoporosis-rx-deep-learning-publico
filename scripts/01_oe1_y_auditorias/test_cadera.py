# -*- coding: utf-8 -*-
import contextlib, io, json, os, re, shutil, tempfile, zipfile
import numpy as np
import pandas as pd
from PIL import Image

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"
rng = np.random.default_rng(1)


def cells(fname):
    nb = json.load(open(os.path.join(ROOT, fname), encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def run_notebook(fname):
    ns = {}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        for t in cells(fname):
            t = "\n".join(re.sub(r"^(\s*)!.*$", r"\1pass", l) for l in t.split("\n"))
            exec(compile(t, fname, "exec"), ns)
    return ns, buf.getvalue()


def img(path, mode="L", size=(96, 80), seed=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r = np.random.default_rng(seed)
    base = (r.random(size[::-1]) * 255)
    base[: r.integers(5, 40), :] = 255
    if mode == "L":
        Image.fromarray(base.astype(np.uint8)).save(path)
    elif mode == "RGB_gris":
        g = base.astype(np.uint8)
        Image.fromarray(np.stack([g, g, g], -1)).save(path)
    elif mode == "RGB_color":
        g = base.astype(np.uint8)
        c = np.stack([g, g, g], -1); c[:5, :5, 0] = 255; c[:5, :5, 1] = 0
        Image.fromarray(c).save(path)
    elif mode == "I16":
        Image.fromarray((base * 200).astype(np.uint16)).save(path)


def check(ns, out, esperado_n, clases):
    assert "REPORTE DE AUDITORIA DE DATOS" in out, out[-2000:]
    assert os.path.exists(ns["INDEX_CSV"]) and os.path.exists(ns["COMPARATIVA_CSV"])
    df = pd.read_csv(ns["INDEX_CSV"])
    assert len(df) == esperado_n, (len(df), esperado_n)
    assert set(df["clase"]) == set(clases), set(df["clase"])
    return df


def en_tmp(fn):
    tmp = tempfile.mkdtemp()
    cwd = os.getcwd(); os.chdir(tmp)
    try:
        return fn()
    finally:
        os.chdir(cwd); shutil.rmtree(tmp, ignore_errors=True)


# ---------------- 1. FracAtlas ----------------
def t1():
    base = os.path.join("ds_fracatlas", "FracAtlas")
    filas = []
    for i in range(20):
        fr = i % 3 == 0
        hip = 1 if i < 14 else 0
        iid = "IMG%07d.jpg" % i
        img(os.path.join(base, "images", "Fractured" if fr else "Non_fractured", iid), seed=i)
        filas.append(dict(image_id=iid, hand=0, leg=1 if i in (1, 2) else 0, hip=hip, shoulder=0,
                          mixed=1 if i in (1, 2) else 0, hardware=1 if i == 4 else 0, multiscan=0,
                          fractured=int(fr), fracture_count=int(fr), frontal=1, lateral=1 if i == 5 else 0, oblique=0))
    # duplicado rotado entre clases
    a = np.asarray(Image.open(os.path.join(base, "images", "Fractured", "IMG0000000.jpg")))
    Image.fromarray(np.rot90(a).copy()).save(os.path.join(base, "images", "Non_fractured", "IMG0000099.jpg"))
    filas.append(dict(image_id="IMG0000099.jpg", hand=0, leg=0, hip=1, shoulder=0, mixed=0, hardware=0,
                      multiscan=0, fractured=0, fracture_count=0, frontal=1, lateral=0, oblique=0))
    pd.DataFrame(filas).to_csv(os.path.join(base, "dataset.csv"), index=False)
    sp = os.path.join(base, "Utilities", "Fracture Split"); os.makedirs(sp)
    pd.DataFrame({"image_id": ["IMG0000000.jpg", "IMG0000003.jpg"]}).to_csv(os.path.join(sp, "train.csv"), index=False)
    pd.DataFrame({"image_id": ["IMG0000006.jpg"]}).to_csv(os.path.join(sp, "test.csv"), index=False)
    ns, out = run_notebook("auditoriaDatasetCadera1.ipynb")
    df = check(ns, out, 15, {"fracturada", "no_fracturada"})
    assert "Con otra region en la misma placa (mixed): 2" in out
    assert "Con material metalico (hardware):          1" in out
    assert set(df["split"]) >= {"train", "test", "sin_particion"}
    assert "cruzan CLASES:   " in out
    print("Cadera 1 (FracAtlas) OK:", len(df), "imagenes de cadera | splits", df["split"].value_counts().to_dict())
    print("   ", [l for l in out.splitlines() if "cruzan CLASES" in l][0].strip())


# ---------------- 2. Mendeley (estructura real: NIfTI) ----------------
def t2():
    import nibabel as nib
    src = "fuente_mendeley"
    os.makedirs(os.path.join(src, "images")); os.makedirs(os.path.join(src, "labels"))
    FILAS, COLS = 120, 80          # imagen "vertical": 120 filas x 80 columnas
    for i in (1, 2, 3):
        r = np.random.default_rng(i)
        img_fc = (r.random((FILAS, COLS)) * 4000).astype(np.int16)   # 16 bits
        img_fc[:10 * i, :] = 4000
        vol = img_fc.T[:, :, None]                                   # NIfTI guarda (x, y, 1)
        ni = nib.Nifti1Image(vol, np.eye(4)); ni.header.set_zooms((0.15, 0.15, 1.0)); ni.header.set_xyzt_units("mm")
        nib.save(ni, os.path.join(src, "images", "image_%03d.nii.gz" % i))
    for i in (1, 2, 4):                                                # 3 sin mascara, 4 sin imagen
        m = np.zeros((FILAS, COLS), np.uint8); m[20:60, 10:40] = 1; m[70:100, 40:70] = 2
        nib.save(nib.Nifti1Image(m.T[:, :, None], np.eye(4)), os.path.join(src, "labels", "label_%03d.nii.gz" % i))
    with zipfile.ZipFile("ds_mendeley_cadera.zip", "w") as z:
        for r_, _, fs in os.walk(src):
            for f in fs:
                z.write(os.path.join(r_, f), os.path.relpath(os.path.join(r_, f), src))
    ns, out = run_notebook("auditoriaDatasetCadera2.ipynb")
    df = check(ns, out, 3, {"sin_etiqueta"})
    assert ns["N_MASCARAS"] == 3
    assert set(df["alto"]) == {FILAS} and set(df["ancho"]) == {COLS}, "La transposicion NIfTI -> fila/columna fallo"
    assert int(df["tiene_mascara"].sum()) == 2 and ns["MASCARAS_SIN_IMAGEN"] == ["4"]
    assert "Valores de etiqueta (cuantas mascaras contienen cada valor): {0: 2, 1: 2, 2: 2}" in out
    assert "Mascaras con tamano distinto al de su imagen: 0" in out
    assert "0.15 x 0.15" in out and set(df["bits"]) == {16}
    assert df["p99"].max() > 255
    print("Cadera 2 (Mendeley NIfTI) OK:", len(df), "imagenes %dx%d, 16 bits, espaciado 0.15 mm, 2 con mascara, 1 mascara huerfana"
          % (FILAS, COLS))


def t2_formatos_comunes():
    src = "fuente_mendeley"
    img(os.path.join(src, "hip joints", "train", "images", "a1.png"), seed=1)
    img(os.path.join(src, "hip joints", "train", "images", "a2.png"), mode="I16", seed=2)
    img(os.path.join(src, "hip joints", "train", "masks", "a1.png"), seed=3)
    img(os.path.join(src, "hip joints", "test", "images", "b1.png"), mode="RGB_color", seed=4)
    img(os.path.join(src, "hip joints", "test", "b1_mask.png"), seed=5)
    inner = os.path.join(src, "extra.zip")
    with zipfile.ZipFile(inner, "w") as z:
        p = os.path.join(src, "tmp_c1.png"); img(p, seed=6); z.write(p, "extra/c1.png"); os.remove(p)
    with zipfile.ZipFile("ds_mendeley_cadera.zip", "w") as z:
        for r, _, fs in os.walk(src):
            for f in fs:
                z.write(os.path.join(r, f), os.path.relpath(os.path.join(r, f), src))
    ns, out = run_notebook("auditoriaDatasetCadera2.ipynb")
    df = check(ns, out, 4, {"sin_etiqueta"})
    assert ns["N_MASCARAS"] == 2, ns["N_MASCARAS"]
    assert set(df["split"]) == {"train", "test", "unico"}, set(df["split"])
    assert 16 in set(df["bits"]) and 8 in set(df["bits"])
    assert "con canales DISTINTOS (posibles marcas de color): 1" in out
    assert "AVISO: conviven imagenes de distinta profundidad de bits" in out
    fila16 = df[df["bits"] == 16].iloc[0]
    assert fila16["p99"] > 255, "La imagen de 16 bits se saturo a 8 bits"
    print("Cadera 2 (Mendeley) OK:", len(df), "radiografias, 2 mascaras apartadas, 16 bits preservado (p99=%.0f)" % fila16["p99"])


# ---------------- 3. PelviXNet ----------------
def t3():
    d = os.path.join("ds_pelvixnet", "pxr-150", "images_all")
    for k, pref in enumerate(["hipfx", "pelvicfx", "normal"]):
        for j in range(3):
            img(os.path.join(d, "%s%d.png" % (pref, j)), mode="RGB_gris", seed=10 * k + j)
    img(os.path.join(d, "otro1.png"), seed=99)
    ns, out = run_notebook("auditoriaDatasetCadera3.ipynb")
    df = check(ns, out, 9, {"fractura_cadera", "fractura_pelvis", "normal"})
    assert "prefijo desconocido" in out
    assert "con canales DISTINTOS (posibles marcas de color): 0" in out
    print("Cadera 3 (PelviXNet) OK:", len(df), "imagenes |", df["clase"].value_counts().to_dict())


import sys, matplotlib
matplotlib.use("Agg")
pruebas = {"1": [t1], "2": [t2, t2_formatos_comunes], "3": [t3]}
for k in (sys.argv[1:] or ["1", "2", "3"]):
    for t in pruebas[k]:
        en_tmp(t)
print("TODAS LAS PRUEBAS PASARON")
