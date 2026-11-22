"""Cache de prueba: indices reales (imagenes locales) de Zenodo y Mendeley rodilla con grupos al estilo
de la auditoria; el resto de datasets desde los sustitutos de drive_sim."""
import os, shutil, sys
from pathlib import Path
import numpy as np, pandas as pd
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
OLD = Path(r"C:\Users\RYZEN7~1\AppData\Local\Temp\claude\C--Users-Ryzen-7-Downloads-INVEST\f818b192-d99a-4daa-9442-583b4a454d15\scratchpad")
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
for f in (OLD / "drive_sim").iterdir():
    if f.name.startswith(("indice_auditado__zenodo", "indice_auditado__mendeley_rodilla", "dedup_", "manifiesto")):
        continue
    shutil.copy(f, OUT / f.name)


def grupos(paths):
    """Grupos como la auditoria: candidatos 64 px (8 rotaciones), confirmacion 224 px, por representante."""
    def z(a):
        a = a.astype(np.float32); return (a - a.mean((1, 2), keepdims=True)) / (a.std((1, 2), keepdims=True) + 1e-6)
    ims = [Image.open(p).convert("L") for p in paths]
    F = z(np.stack([np.asarray(i.resize((64, 64), Image.BILINEAR)) for i in ims]))
    G = z(np.stack([np.asarray(i.resize((224, 224), Image.BILINEAR)) for i in ims]))
    n = len(F); P = F.reshape(n, -1)
    def dih(v):
        out = []
        for k in range(4):
            r = np.rot90(v, k, axes=(1, 2)); out += [r, r[:, :, ::-1]]
        return out
    S = np.full((n, n), -1, np.float32)
    for v in dih(F):
        np.maximum(S, P @ v.reshape(n, -1).T / P.shape[1], out=S)
    np.fill_diagonal(S, -1)
    casi = ((S >= 0.92) & (S < 0.97)).any(1)
    a, b = np.nonzero(np.triu(S >= 0.97, 1))
    vec = [[] for _ in range(n)]
    for x, y in zip(a, b):
        r = max(float((G[x] * v[0]).mean()) for v in dih(G[y][None]))
        if r >= 0.97:
            vec[y].append((r, x))
    g = np.arange(n)
    for i in range(n):
        reps = [(r, x) for r, x in vec[i] if g[x] == x]
        g[i] = max(reps)[1] if reps else i
    sz = [i.size for i in ims]
    esq = []
    for i in ims:
        A = np.asarray(i); c = max(4, min(A.shape) // 12)
        e = np.concatenate([A[:c, :c].ravel(), A[:c, -c:].ravel(), A[-c:, :c].ravel(), A[-c:, -c:].ravel()])
        esq.append(float(((e <= 2) | (e >= 253)).mean()))
    return pd.factorize(g)[0], casi.astype(int), [s[1] for s in sz], [s[0] for s in sz], esq


zen = pd.read_csv(OLD / "zen_names2.csv")
zen = zen[zen.clase.isin(["Normal", "Osteopenia", "Osteoporosis"])].reset_index(drop=True)
zen["path"] = [str(OLD / p) for p in zen.path]
g, casi, al, an, esq = grupos(list(zen.path))
zi = pd.DataFrame({"path": zen.path, "clase": zen.clase, "split": zen.split, "archivo": zen.archivo, "alto": al, "ancho": an,
                   "grupo_dup_confirmado": g, "casi_duplicado": casi, "esquinas_planas": esq,
                   "es_aug_nombre": zen.aug.notna().astype(int), "dup_confirmado": 0})
zi.to_csv(OUT / "indice_auditado__zenodo_rodilla.csv", index=False)
print("Zenodo:", len(zi), "grupos", zi.grupo_dup_confirmado.nunique(), "| cruzan clases",
      int((zi.groupby("grupo_dup_confirmado").clase.nunique() > 1).sum()))
mp = sorted(str(p) for p in (OLD / "mend").rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
g, casi, al, an, esq = grupos(mp)
mi = pd.DataFrame({"path": mp, "clase": [Path(p).parent.name for p in mp], "split": "unico",
                   "archivo": [Path(p).name for p in mp], "alto": al, "ancho": an, "grupo_dup_confirmado": g,
                   "casi_duplicado": casi, "esquinas_planas": esq, "dup_confirmado": 0})
mi.to_csv(OUT / "indice_auditado__mendeley_rodilla.csv", index=False)
print("Mendeley:", len(mi), "grupos", mi.grupo_dup_confirmado.nunique(), "| cruzan clases",
      int((mi.groupby("grupo_dup_confirmado").clase.nunique() > 1).sum()))

# --- otros datasets: rutas unicas y embeddings sintetizados (con algunos pares casi iguales) ---
rng = np.random.default_rng(0)
OTROS = ["kaggle_rodilla_kl", "fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera",
         "mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"]
proto = {}
for ds in OTROS:
    idx = pd.read_csv(OUT / ("indice_auditado__%s.csv" % ds), dtype=str)
    idx["path"] = ["%s/img_%05d.png" % (ds, i) for i in range(len(idx))]
    idx.to_csv(OUT / ("indice_auditado__%s.csv" % ds), index=False)
    reps = idx.drop_duplicates("grupo_dup_confirmado")
    X = rng.normal(size=(len(reps), 64)).astype(np.float32) + 3 * rng.normal(size=64).astype(np.float32)
    casi = np.where(reps.get("casi_duplicado", pd.Series("0", index=reps.index)).astype(str).values == "1")[0]
    for k in casi[1::2]:
        X[k] = X[k - 1] + 0.05 * rng.normal(size=64)
    proto[ds] = (X, list(reps.path))
# un duplicado entre datasets (Mendeley-pan <-> DENTEX) para probar P4
proto["dentex_mandibula"][0][0] = proto["mendeley_panoramica"][0][0] + 0.001
for ds, (X, p) in proto.items():
    np.savez(OUT / ("%s__DenseNet121-XRay__identity__full__dedup.npz" % ds), X=X, paths=np.array(p, dtype=object))
print("Sustitutos con rutas unicas listos.")
