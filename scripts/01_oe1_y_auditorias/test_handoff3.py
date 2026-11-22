# -*- coding: utf-8 -*-
"""Prueba funcional del traspaso auditoria -> analisis con un dataset sintetico."""
import io, json, os, re, shutil, sys, tempfile, contextlib
import numpy as np
from PIL import Image

ROOT = r"C:\Users\Ryzen 7\Downloads\INVEST"


def cells(fname):
    nb = json.load(open(os.path.join(ROOT, fname), encoding="utf-8"))
    return [("".join(c["source"])) for c in nb["cells"] if c["cell_type"] == "code"]


def strip_magics(t):
    return "\n".join(re.sub(r"^(\s*)!.*$", r"\1pass", l) for l in t.split("\n"))


def run(code_text, ns):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(strip_magics(code_text), "<celda>", "exec"), ns)
    return buf.getvalue()


def make_images(base, layout, rng):
    """layout: lista de (split, clase). Crea imagenes y agrega duplicados deliberados."""
    paths = []
    for k, (split, cls) in enumerate(layout):
        d = os.path.join(base, split, cls) if split else os.path.join(base, cls)
        os.makedirs(d, exist_ok=True)
        arr = (rng.random((64, 64)) * 255).astype(np.uint8)
        arr[: 8 + k % 20, :] = 255          # patron distinto por imagen
        p = os.path.join(d, "img_%03d.png" % k)
        Image.fromarray(arr).save(p)
        paths.append((p, arr))
    # duplicados: copia exacta en otra clase, rotada en otro split, espejada
    extra = [(0, 0, "exacta"), (1, 1, "rot90"), (2, 2, "espejo")]
    for src_i, dst_i, tipo in extra:
        p_src, arr = paths[src_i]
        dst_dir = os.path.dirname(paths[-1 - dst_i][0])
        a2 = arr if tipo == "exacta" else (np.rot90(arr) if tipo == "rot90" else np.fliplr(arr))
        Image.fromarray(np.ascontiguousarray(a2)).save(os.path.join(dst_dir, "dup_%s.png" % tipo))


def reference_dedup(df_index):
    """Logica ORIGINAL: drop_duplicates en memoria justo despues de la auditoria."""
    return df_index.drop_duplicates(subset="hash_canonico", keep="first")["path"].tolist()


def test(n, clases, splits):
    tmp = tempfile.mkdtemp(prefix="handoff%d_" % n)
    cwd = os.getcwd()
    os.chdir(tmp)
    try:
        rng = np.random.default_rng(0)
        if n == 1:
            base = os.path.join("knee_dataset", "Knee_Osteoporosis_Dataset", "Knee Osteoporosis Classification")
        else:
            base = os.path.join("ds_kaggle_rodilla_kl", "raiz")
        layout = [(s, c) for s in splits for c in clases for _ in range(4)]
        make_images(base, layout, rng)

        # ---------------- Auditoria ----------------
        ns = {}
        out = ""
        for t in cells("auditoriaDatasetRodilla%d.ipynb" % n):
            out += run(t, ns)
        ref = reference_dedup(ns["df_index"])
        n_total = len(ns["df_index"])
        assert os.path.exists(ns["INDEX_CSV"]), "No se exporto el indice auditado"
        assert "REPORTE DE AUDITORIA DE DATOS" in out

        # ---------------- Analisis (config + helpers + datos) ----------------
        a = cells("datasetRodillas%d.ipynb" % n)
        ns2 = {}
        run(a[0], ns2)                       # configuracion
        import os as _os, random, zipfile, subprocess, shutil as _sh
        import pandas as pd
        ns2.update(os=_os, np=np, pd=pd, Image=Image, zipfile=zipfile, subprocess=subprocess,
                   shutil=_sh, random=random, IN_COLAB=False)
        ns2["INDEX_CSV"] = _os.path.join(ns2["CACHE_DIR"], ns2["INDEX_CSV_NAME"])
        # a[1] instalacion y a[2] imports usan torch/sklearn: se reemplazan por lo de arriba
        out2 = run(a[3], ns2)               # helpers de carga
        out2 += run(a[4], ns2)              # datos: indice auditado + dedup
        got = ns2["PATHS"]

        assert got == ref, "El deduplicado NO coincide con el flujo original"
        assert list(ns2["Y_TRUE"]) == list(ns2["df_index"]["clase"])
        assert all(isinstance(v, str) for v in ns2["Y_TRUE"]), "Las clases no quedaron como texto"
        # columnas que usa el chequeo de confusores
        for col in ["brillo_medio", "contraste_std", "alto", "ancho", "split", "p01", "p99", "aspecto"]:
            assert col in ns2["df_index"].columns, "Falta la columna %s" % col
        img = ns2["load_gray"](got[0])
        assert img.ndim == 2
        print("Notebook %d OK: %d imagenes auditadas -> %d tras deduplicar (identico al flujo original)"
              % (n, n_total, len(got)))
    finally:
        os.chdir(cwd)
        shutil.rmtree(tmp, ignore_errors=True)


test(3, ["0", "1", "2", "3", "4"], ["train", "test", "val", "auto_test"])
print("Y_TRUE tipo str:", "OK")
