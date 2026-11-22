import sys, glob, numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
paths = sorted(glob.glob("zen/Knee_Osteoporosis_Dataset/*/train/Normal/*"))[:300]
load_gray = lambda p: np.asarray(Image.open(p).convert("L"), dtype=np.float32)
SEED = 42
def viejo(paths, max_n=300, seed=SEED):
    rng = np.random.default_rng(seed)
    sel = rng.choice(len(paths), min(max_n, len(paths)), replace=False)
    allv = np.concatenate([load_gray(paths[i]).ravel() for i in sel])
    return float(allv.mean()), float(allv.std() + 1e-8)
def nuevo(paths, max_n=300, seed=SEED):
    rng = np.random.default_rng(seed)
    sel = rng.choice(len(paths), min(max_n, len(paths)), replace=False)
    suma, suma2, n = 0.0, 0.0, 0
    for i in sel:
        a = load_gray(paths[i]).astype(np.float64).ravel()
        suma += float(a.sum()); suma2 += float(np.dot(a, a)); n += a.size
    media = suma / n
    return float(media), float(np.sqrt(max(suma2 / n - media ** 2, 0.0)) + 1e-8)
print("antes:", viejo(paths)); print("ahora:", nuevo(paths))
