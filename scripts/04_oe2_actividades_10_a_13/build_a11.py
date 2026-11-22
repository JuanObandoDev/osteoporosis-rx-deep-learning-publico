"""Genera estrategiaModelos.ipynb (OE2 - Fase 3 - Actividad 11: modelos por region o modelo general multirregion)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Estrategia de modelado: por tarea, por region o multirregion

**Objetivo especifico 2 · Fase 3 (Modelado) · Actividad 11 — Modelos por region o un modelo general
multirregion.**

Experimento piloto que compara cuatro formas de organizar los modelos, con el mismo protocolo de
entrenamiento y el mismo presupuesto de imagenes por tarea:

| | Estrategia | Que se entrena |
|---|---|---|
| E1 | Por tarea | Un modelo por tarea: osteoporosis, KL, FracAtlas, PelviXNet, DENTEX |
| E2 | Por region | Rodilla (osteoporosis + KL), cadera (FracAtlas + PelviXNet), mandibula (DENTEX); una cabeza por tarea |
| E3 | General multirregion | Un solo modelo con las cinco cabezas |
| E4 | General y ajuste por region | E3 y despues un ajuste corto por region (agrupacion de E2) |

**Backbones:** ResNet50 y EfficientNet-B3 (ImageNet, torchvision). **Protocolo piloto** (igual para
todas): entrada de 512 px con relleno, AdamW (backbone 1e-4, cabezas 1e-3), calentamiento y coseno,
precision mixta, lotes de 8 imagenes de una sola tarea, muestreo con los pesos del corpus y aumento segun
`politica_aumento.json` (rodilla sin aumento). Por epoca, cada tarea aporta las mismas imagenes en todas
las estrategias (KL: 1 500 por epoca). Se reporta la ultima epoca, sin seleccion de epoca.

**Evaluacion solo en validacion** (la prueba y la prueba externa no se tocan): exactitud balanceada con
IC95 por bootstrap de grupos y AUC; en DENTEX, el promedio de los cuatro diagnosticos.

**Regla de decision (fijada antes de correr).** Criterio principal: osteoporosis en validacion,
promediando los dos backbones. (1) Una estrategia supera a E2 si la diferencia es mayor que 0,02 y su
IC95 (bootstrap pareado) no alcanza a E2. (2) E3 o E4 tambien se eligen si mejoran cadera o mandibula en
mas de 0,05 (con IC95 que no alcanza a E2) sin bajar la osteoporosis mas de 0,02 (salvo que su IC95
alcance a E2). (3) Si ninguna cumple, se elige E2, la mas simple. Si varias cumplen, la de mayor
diferencia en osteoporosis.

Corre en Colab o en local (Google Drive para escritorio). Los resultados de cada backbone y estrategia
se guardan en `tesis_modelos/a11/` y la corrida continua donde quedo.
""")

md(r"""
## Configuracion
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import sys, os
IN_COLAB = "google.colab" in sys.modules
VERSION_CORPUS = "v1"
SEED = 42
LADO = 512
BACKBONES = ["resnet50", "efficientnet_b3"]
ESTRATEGIAS = ["E2", "E1", "E3", "E4"]        # E2 primero: es la referencia
EPOCAS, EPOCAS_AJUSTE = 15, 5                 # E4: ajuste por region despues de E3
LR_BACKBONE, LR_CABEZA, ESCALA_LR_AJUSTE, WD = 1e-4, 1e-3, 0.3, 1e-4
BATCH = 8
KL_POR_EPOCA = 1500
N_BOOT = 1000
PRUEBA_RAPIDA = os.environ.get("A11_PRUEBA") == "1"   # True: 1 epoca con pocas imagenes (tiempo y memoria)

# --- Rutas ---
RAIZ = "/content/drive/MyDrive" if IN_COLAB else r"G:\Mi unidad"
TRABAJO = "/content" if IN_COLAB else r"C:\tesis_datos"
CORPUS_DRIVE = os.path.join(RAIZ, "tesis_corpus", VERSION_CORPUS)
SALIDA = os.path.join(RAIZ, "tesis_modelos", "a11")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_" + VERSION_CORPUS)
CKPT_DIR = os.path.join(TRABAJO, "a11_ckpt")
''')

md(r"""
## Imports
""")

code(r'''
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
if PRUEBA_RAPIDA:
    SALIDA = SALIDA + "_prueba"
    EPOCAS, EPOCAS_AJUSTE = 1, 1
for d in (SALIDA, CORPUS_LOCAL, CKPT_DIR):
    os.makedirs(d, exist_ok=True)

import json, time, zipfile, math, warnings
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models as tv_models

warnings.filterwarnings("ignore")
torch.backends.cudnn.benchmark = True
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
LOG = os.path.join(SALIDA, "progreso.txt")


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


log("Inicio | device %s %s | salida %s | prueba rapida %s" % (
    DEVICE, torch.cuda.get_device_name(0) if torch.cuda.is_available() else "", SALIDA, PRUEBA_RAPIDA))
''')

md(r"""
## Corpus y tareas
""")

code(r'''
# ---------- Corpus ----------
sys.path.insert(0, CORPUS_DRIVE)
from cargar_corpus import cargar_corpus
from aumento import aumentar
CORPUS, INFO = cargar_corpus(CORPUS_DRIVE)
CORPUS["ruta_armonizada"] = CORPUS["ruta_armonizada"].str.replace("\\", "/", regex=False)
POLITICA = {r: v["parametros"] for r, v in INFO["politica_aumento"]["regiones"].items()}
for reg in ("rodilla", "cadera", "mandibula"):
    if not os.path.isdir(os.path.join(CORPUS_LOCAL, reg)):
        with zipfile.ZipFile(os.path.join(CORPUS_DRIVE, "corpus_%s.zip" % reg)) as z:
            z.extractall(CORPUS_LOCAL)

TAREAS = {
    "osteoporosis": {"tarea": "osteoporosis_rodilla", "region": "rodilla", "tipo": "multiclase",
                     "clases": ["normal", "osteopenia", "osteoporosis"], "por_epoca": None},
    "kl": {"tarea": "kl_rodilla", "region": "rodilla", "tipo": "multiclase", "clases": ["0", "1", "2", "3", "4"],
           "por_epoca": KL_POR_EPOCA},
    "fracatlas": {"tarea": "fractura_fracatlas", "region": "cadera", "tipo": "multiclase",
                  "clases": ["no_fracturada", "fracturada"], "por_epoca": None},
    "pelvixnet": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                  "clases": ["normal", "fractura_cadera", "fractura_pelvis"], "por_epoca": None},
    "dental": {"tarea": "diagnostico_dental", "region": "mandibula", "tipo": "multietiqueta",
               "clases": ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"], "por_epoca": None},
}
NOMBRE_T = {"osteoporosis": "Osteoporosis", "kl": "KL 0-4", "fracatlas": "FracAtlas", "pelvixnet": "PelviXNet",
            "dental": "DENTEX (media)"}
UNIDADES = {"E1": [[t] for t in TAREAS],
            "E2": [["osteoporosis", "kl"], ["fracatlas", "pelvixnet"], ["dental"]],
            "E3": [list(TAREAS)]}
UNIDADES["E4"] = UNIDADES["E2"]

D = CORPUS[CORPUS["tarea"].isin([v["tarea"] for v in TAREAS.values()]) &
           CORPUS["particion"].isin(["entrenamiento", "validacion"])].reset_index(drop=True)
D["clave"] = D["dataset"] + "::" + D["path"]
for t, v in TAREAS.items():
    s = D[D["tarea"] == v["tarea"]]
    if v["tipo"] == "multiclase":
        assert set(s["etiqueta"]) <= set(v["clases"]), (t, set(s["etiqueta"]) - set(v["clases"]))
    print("%-13s entrenamiento %5d | validacion %4d | %s" % (t, (s["particion"] == "entrenamiento").sum(),
          (s["particion"] == "validacion").sum(), s["etiqueta"].str.split(";").explode().value_counts().to_dict()))
''')

code(r'''
# ---------- Imagenes en memoria: cuadrado de LADO px con relleno negro ----------
def cuadrado(u8, lado):
    h, w = u8.shape
    s = lado / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    out = np.zeros((lado, lado), np.uint8)
    y0, x0 = (lado - nh) // 2, (lado - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = np.asarray(Image.fromarray(u8).resize((nw, nh), Image.BILINEAR))
    return out


_pb = os.path.join(TRABAJO, "a11_base_%d.npz" % LADO)
BASE = None
if os.path.exists(_pb):
    _d = np.load(_pb, allow_pickle=True)
    if list(_d["claves"]) == list(D["clave"]):
        BASE = _d["base"]
if BASE is None:
    BASE = np.stack([cuadrado(np.asarray(Image.open(os.path.join(CORPUS_LOCAL, r)).convert("L")), LADO)
                     for r in tqdm(D["ruta_armonizada"], desc="imagenes")])
    np.savez(_pb, base=BASE, claves=np.array(D["clave"]))
log("Imagenes en memoria: %s (%.2f GB)" % (BASE.shape, BASE.nbytes / 1e9))

# Datos por tarea: indices en BASE, etiquetas, pesos de muestreo y grupos
DATOS = {}
for t, v in TAREAS.items():
    for part, nombre in (("entrenamiento", "tr"), ("validacion", "va")):
        s = D[(D["tarea"] == v["tarea"]) & (D["particion"] == part)]
        if v["tipo"] == "multiclase":
            y = s["etiqueta"].map({c: i for i, c in enumerate(v["clases"])}).values.astype(np.int64)
        else:
            lab = s["etiqueta"].fillna("").str.split(";")
            y = np.stack([lab.apply(lambda l, c=c: c in l).values for c in v["clases"]], 1).astype(np.float32)
        p = s["peso_muestreo"].values.astype(float) if part == "entrenamiento" else None
        idx, g = s.index.values, s["grupo_particion"].values
        if PRUEBA_RAPIDA:
            k = 16 if part == "entrenamiento" else min(len(s), 80)
            r = np.random.default_rng(SEED).permutation(len(s))[:k]
            idx, y, g = idx[r], y[r], g[r]
            p = p[r] if p is not None else None
        DATOS[(t, nombre)] = {"idx": idx, "y": y, "peso": p, "grupos": g}
    if v["tipo"] == "multietiqueta":
        ytr = DATOS[(t, "tr")]["y"]
        v["pos_weight"] = ((len(ytr) - ytr.sum(0)) / np.maximum(ytr.sum(0), 1)).astype(np.float32)
print({k: len(v["idx"]) for k, v in DATOS.items()})
''')

md(r"""
## Modelo, entrenamiento y evaluacion
""")

code(r'''
# ---------- Modelo ----------
MEDIA = torch.tensor([0.485, 0.456, 0.406], device=DEVICE).view(1, 3, 1, 1)
DESV = torch.tensor([0.229, 0.224, 0.225], device=DEVICE).view(1, 3, 1, 1)


class Multitarea(nn.Module):
    """Backbone publicado (pesos ImageNet de torchvision) sin su capa final y una cabeza lineal por tarea."""
    def __init__(self, arq, tareas):
        super().__init__()
        m = getattr(tv_models, arq)(weights="DEFAULT")
        if arq.startswith("resnet"):
            dim = m.fc.in_features
            m.fc = nn.Identity()
        else:
            dim = m.classifier[-1].in_features
            m.classifier = nn.Identity()
        self.backbone, self.drop = m, nn.Dropout(0.2)
        self.cabezas = nn.ModuleDict({t: nn.Linear(dim, len(TAREAS[t]["clases"])) for t in tareas})

    def forward(self, x, t):
        return self.cabezas[t](self.drop(self.backbone(x)))


def lote(t, idx, entrenar, rng):
    pol = POLITICA[TAREAS[t]["region"]] if entrenar else None
    x = torch.from_numpy(np.stack([aumentar(BASE[i], pol, rng) if pol else BASE[i] for i in idx])).to(DEVICE)
    return (x[:, None].float() / 255.0 - MEDIA) / DESV          # gris -> 3 canales normalizados (ImageNet)


def perdida(t, logits, y):
    if TAREAS[t]["tipo"] == "multiclase":
        return F.cross_entropy(logits.float(), y)
    return F.binary_cross_entropy_with_logits(logits.float(), y, pos_weight=torch.from_numpy(TAREAS[t]["pos_weight"]).to(DEVICE))


def plan_epoca(tareas, rng):
    """Lotes de una sola tarea; cada tarea aporta las mismas imagenes por epoca en todas las estrategias."""
    lotes = []
    for t in tareas:
        dt = DATOS[(t, "tr")]
        n = TAREAS[t]["por_epoca"] or len(dt["idx"])
        n = min(n, 16) if PRUEBA_RAPIDA else n
        pos = rng.choice(len(dt["idx"]), size=n, replace=True, p=dt["peso"] / dt["peso"].sum())
        lotes += [(t, pos[k:k + BATCH]) for k in range(0, n, BATCH)]
    return [lotes[i] for i in rng.permutation(len(lotes))]


@torch.no_grad()
def predecir(modelo, t):
    modelo.eval()
    dv = DATOS[(t, "va")]
    out = []
    for k in range(0, len(dv["idx"]), 32):
        x = lote(t, dv["idx"][k:k + 32], False, None)
        with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
            z = modelo(x, t).float()
        if not torch.isfinite(z).all():          # desborde de fp16: se repite en fp32
            z = modelo(x, t).float()
        assert torch.isfinite(z).all(), "predicciones no finitas en %s" % t
        out.append((torch.softmax(z, 1) if TAREAS[t]["tipo"] == "multiclase" else torch.sigmoid(z)).cpu().numpy())
    return np.concatenate(out)


def metricas(t, proba, idx=None):
    dv = DATOS[(t, "va")]
    y = dv["y"] if idx is None else dv["y"][idx]
    p = proba if idx is None else proba[idx]
    if TAREAS[t]["tipo"] == "multiclase":
        ex = balanced_accuracy_score(y, p.argmax(1))
        try:
            auc = roc_auc_score(y, p[:, 1]) if p.shape[1] == 2 else roc_auc_score(y, p, multi_class="ovr", labels=list(range(p.shape[1])))
        except ValueError:
            auc = np.nan
        return ex, auc
    exs, aucs = [], []
    for j in range(y.shape[1]):
        if 0 < y[:, j].sum() < len(y):
            exs.append(balanced_accuracy_score(y[:, j], p[:, j] > 0.5))
            aucs.append(roc_auc_score(y[:, j], p[:, j]))
    return (float(np.mean(exs)) if exs else np.nan), (float(np.mean(aucs)) if aucs else np.nan)


def entrenar(arq, tareas, epocas, etiqueta, estado_inicial=None, escala_lr=1.0):
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    modelo = Multitarea(arq, tareas).to(DEVICE)
    if estado_inicial is not None:
        faltan = modelo.load_state_dict({k: v for k, v in estado_inicial.items()
                                         if not k.startswith("cabezas.") or k.split(".")[1] in tareas}, strict=False)
        assert not faltan.missing_keys, faltan.missing_keys
    opt = torch.optim.AdamW([{"params": modelo.backbone.parameters(), "lr": LR_BACKBONE * escala_lr},
                             {"params": modelo.cabezas.parameters(), "lr": LR_CABEZA * escala_lr}], weight_decay=WD)
    n_lotes = len(plan_epoca(tareas, np.random.default_rng(0)))
    total = epocas * n_lotes
    calent = min(200, max(1, total // 20))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / calent if s < calent else
                                              0.5 * (1 + math.cos(math.pi * (s - calent) / max(1, total - calent))))
    scaler = torch.amp.GradScaler("cuda", enabled=DEVICE.type == "cuda")
    historia, t0 = [], time.time()
    buffers = [b for b in modelo.buffers() if b.is_floating_point()]
    for ep in range(1, epocas + 1):
        modelo.train()
        perdidas, omitidos = {t: [] for t in tareas}, 0
        for t, pos in tqdm(plan_epoca(tareas, rng), desc="%s ep %d" % (etiqueta, ep), leave=False):
            dt = DATOS[(t, "tr")]
            x = lote(t, dt["idx"][pos], True, rng)
            y = torch.from_numpy(dt["y"][pos]).to(DEVICE)
            copia = [b.clone() for b in buffers]
            with torch.autocast("cuda", dtype=torch.float16, enabled=DEVICE.type == "cuda"):
                l = perdida(t, modelo(x, t), y)
            if not torch.isfinite(l) or not all(torch.isfinite(b).all() for b in buffers):
                # desborde de fp16 en este lote: se restauran las estadisticas de BatchNorm y se omite el paso
                for b, c in zip(buffers, copia):
                    b.copy_(c)
                omitidos += 1
                sched.step()
                continue
            opt.zero_grad(set_to_none=True)
            scaler.scale(l).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            perdidas[t].append(l.item())
        fila = {"epoca": ep, "min": (time.time() - t0) / 60, "pasos_omitidos": omitidos}
        for t in tareas:
            fila["perdida_" + t] = float(np.mean(perdidas[t]))
            fila["val_" + t], fila["auc_" + t] = metricas(t, predecir(modelo, t))
        historia.append(fila)
        log("%s | ep %d/%d | %.1f min | %s%s" % (etiqueta, ep, epocas, fila["min"],
            " ".join("%s %.3f" % (t, fila["val_" + t]) for t in tareas), " | omitidos %d" % omitidos if omitidos else ""))
    probas = {t: predecir(modelo, t) for t in tareas}
    return modelo, historia, probas
''')

md(r"""
## Corridas

Orden por backbone: E2, E1, E3 y E4 (que parte de los pesos finales de E3). Cada corrida terminada se guarda
en `SALIDA/res__<backbone>__<estrategia>.json` y sus probabilidades de validacion en `pred__...npz`.
""")

code(r'''
# ---------- Corridas ----------
def ruta(arq, e, ext):
    return os.path.join(SALIDA, "%s__%s__%s.%s" % ("res" if ext == "json" else "pred", arq, e, ext))


def correr(arq, e):
    if os.path.exists(ruta(arq, e, "json")):
        log("%s / %s ya estaba hecho" % (arq, e))
        return
    t0, historias, probas = time.time(), {}, {}
    for unidad in UNIDADES[e]:
        nombre = "+".join(unidad)
        etiqueta = "%s %s [%s]" % (arq, e, nombre)
        if e == "E4":
            ck = os.path.join(CKPT_DIR, "e3__%s.pt" % arq)
            if not os.path.exists(ck):
                raise FileNotFoundError("Falta el checkpoint de E3 (%s): vuelve a correr E3" % ck)
            estado = torch.load(ck, map_location="cpu")
            modelo, h, p = entrenar(arq, unidad, EPOCAS_AJUSTE, etiqueta, estado, ESCALA_LR_AJUSTE)
        else:
            modelo, h, p = entrenar(arq, unidad, EPOCAS, etiqueta)
            if e == "E3":
                torch.save(modelo.state_dict(), os.path.join(CKPT_DIR, "e3__%s.pt" % arq))
        historias[nombre] = h
        probas.update(p)
        del modelo
        torch.cuda.empty_cache()
    np.savez_compressed(ruta(arq, e, "npz"), **probas)
    with open(ruta(arq, e, "json"), "w", encoding="utf-8") as f:
        json.dump({"backbone": arq, "estrategia": e, "minutos": (time.time() - t0) / 60, "historias": historias,
                   "final": {t: dict(zip(("exactitud", "auc"), metricas(t, probas[t]))) for t in probas}}, f, indent=1)
    log("%s / %s terminado en %.1f min" % (arq, e, (time.time() - t0) / 60))


for arq in BACKBONES:
    for e in ESTRATEGIAS:
        correr(arq, e)
log("Corridas completas")
''')

md(r"""
## Resultados y regla de decision
""")

code(r'''
# ---------- Resultados ----------
def remuestreos(t, n=N_BOOT, seed=SEED):
    g = DATOS[(t, "va")]["grupos"]
    _, inv = np.unique(g, return_inverse=True)
    miembros = np.split(np.argsort(inv, kind="stable"), np.cumsum(np.bincount(inv))[:-1])
    r = np.random.default_rng(seed)
    return [np.concatenate([miembros[k] for k in r.integers(0, len(miembros), len(miembros))]) for _ in range(n)]


RM = {t: remuestreos(t) for t in TAREAS}
PRED = {(a, e): dict(np.load(ruta(a, e, "npz"))) for a in BACKBONES for e in ESTRATEGIAS if os.path.exists(ruta(a, e, "npz"))}
BOOT = {}                                   # (backbone, estrategia, tarea) -> exactitud en cada remuestreo
filas = []
for (a, e), P in PRED.items():
    for t in TAREAS:
        ex, auc = metricas(t, P[t])
        BOOT[(a, e, t)] = np.array([metricas(t, P[t], i)[0] for i in RM[t]])
        lo, hi = np.nanquantile(BOOT[(a, e, t)], [0.025, 0.975])
        filas.append({"backbone": a, "estrategia": e, "tarea": t, "exactitud": ex, "ic_inf": lo, "ic_sup": hi, "auc": auc})
R = pd.DataFrame(filas)
R.to_csv(os.path.join(SALIDA, "a11_resultados.csv"), index=False)
with pd.option_context("display.width", 200):
    print(R.pivot_table(index=["tarea", "backbone"], columns="estrategia", values="exactitud").reindex(columns=ESTRATEGIAS).round(3).to_string())
''')

code(r'''
# ---------- Regla de decision (bootstrap pareado, promedio de los dos backbones) ----------
GRUPOS_R = {"osteoporosis": ["osteoporosis"], "cadera": ["fracatlas", "pelvixnet"], "mandibula": ["dental"]}


def diferencia(e, region):
    """Diferencia media (estrategia - E2) sobre backbones y tareas de la region, con su IC95 pareado."""
    obs = np.mean([R[(R.backbone == a) & (R.estrategia == e) & (R.tarea == t)]["exactitud"].item() -
                   R[(R.backbone == a) & (R.estrategia == "E2") & (R.tarea == t)]["exactitud"].item()
                   for a in BACKBONES for t in GRUPOS_R[region]])
    boot = np.nanmean([BOOT[(a, e, t)] - BOOT[(a, "E2", t)] for a in BACKBONES for t in GRUPOS_R[region]], axis=0)
    lo, hi = np.nanquantile(boot, [0.025, 0.975])
    return obs, lo, hi


DEC, candidatas = [], []
for e in [x for x in ESTRATEGIAS if x != "E2"]:
    if not all((a, e) in PRED and (a, "E2") in PRED for a in BACKBONES):
        continue
    d = {r: diferencia(e, r) for r in GRUPOS_R}
    mejora_osteo = d["osteoporosis"][0] > 0.02 and d["osteoporosis"][1] > 0
    baja_osteo = d["osteoporosis"][0] < -0.02 and d["osteoporosis"][2] < 0
    mejora_otra = any(d[r][0] > 0.05 and d[r][1] > 0 for r in ("cadera", "mandibula"))
    cumple = mejora_osteo or (e in ("E3", "E4") and mejora_otra and not baja_osteo)
    if cumple:
        candidatas.append((d["osteoporosis"][0], e))
    DEC.append({"estrategia": e, **{"%s_%s" % (r, k): v for r in d for k, v in zip(("dif", "ic_inf", "ic_sup"), d[r])},
                "mejora_osteoporosis": mejora_osteo, "mejora_cadera_o_mandibula": mejora_otra,
                "baja_osteoporosis": baja_osteo, "cumple": cumple})
DEC = pd.DataFrame(DEC)
ELEGIDA = max(candidatas)[1] if candidatas else "E2"
DEC.to_csv(os.path.join(SALIDA, "a11_decision.csv"), index=False)
with pd.option_context("display.width", 250, "display.float_format", "{:.3f}".format):
    print(DEC.to_string(index=False))
log("Estrategia elegida: %s" % ELEGIDA)
''')

code(r'''
# ---------- Figuras ----------
COL_E = {"E1": "#7a7a7a", "E2": "#1f5aa6", "E3": "#d1495b", "E4": "#e3a21a"}
MAR_E = {"E1": "o", "E2": "s", "E3": "D", "E4": "^"}
NOM_E = {"E1": "E1 por tarea", "E2": "E2 por region", "E3": "E3 general", "E4": "E4 general + ajuste"}
fig, axs = plt.subplots(1, len(BACKBONES), figsize=(12, 4.2), sharey=True)
for ax, a in zip(np.atleast_1d(axs), BACKBONES):
    for k, e in enumerate(ESTRATEGIAS):
        u = R[(R.backbone == a) & (R.estrategia == e)].set_index("tarea").reindex(list(TAREAS))
        y = np.arange(len(TAREAS)) + (k - 1.5) * 0.17
        ax.errorbar(u["exactitud"], y, xerr=[u["exactitud"] - u["ic_inf"], u["ic_sup"] - u["exactitud"]], fmt=MAR_E[e],
                    ms=5, color=COL_E[e], mec="white", mew=0.6, capsize=1.5, lw=1, label=NOM_E[e])
    ax.set_yticks(range(len(TAREAS)))
    ax.set_yticklabels([NOMBRE_T[t] for t in TAREAS], fontsize=8)
    ax.set_title(a, fontsize=9)
    ax.set_xlabel("Exactitud balanceada en validacion (IC95)", fontsize=8)
    ax.grid(axis="x", alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=7)
np.atleast_1d(axs)[0].invert_yaxis()
h, l = np.atleast_1d(axs)[0].get_legend_handles_labels()
fig.legend(h, l, fontsize=8, frameon=False, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Estrategias de modelado: exactitud por tarea en validacion (elegida: %s)" % ELEGIDA, fontsize=10)
fig.subplots_adjust(left=0.1, right=0.99, top=0.86, bottom=0.22, wspace=0.08)
fig.savefig(os.path.join(SALIDA, "a11_estrategias.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()

fig, axs = plt.subplots(1, len(BACKBONES), figsize=(12, 3.8), sharey=True)
for ax, a in zip(np.atleast_1d(axs), BACKBONES):
    for e in ESTRATEGIAS:
        if not os.path.exists(ruta(a, e, "json")):
            continue
        hs = json.load(open(ruta(a, e, "json"), encoding="utf-8"))["historias"]
        h = next(v for k, v in hs.items() if "osteoporosis" in k.split("+"))
        x = [f["epoca"] + (EPOCAS if e == "E4" else 0) for f in h]
        ax.plot(x, [f["val_osteoporosis"] for f in h], marker=MAR_E[e], ms=3.5, lw=1.4, color=COL_E[e], label=NOM_E[e])
    ax.set_title(a, fontsize=9)
    ax.set_xlabel("Epoca (E4 continua despues de las %d de E3)" % EPOCAS, fontsize=8)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=7)
np.atleast_1d(axs)[0].set_ylabel("Osteoporosis: exactitud balanceada (validacion)", fontsize=8)
np.atleast_1d(axs)[0].legend(fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "a11_curvas_osteoporosis.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
print("Guardado en", SALIDA)
''')


def build(path):
    cells = []
    for t, s in CELLS:
        cid = uuid.uuid4().hex[:12]
        c = {"cell_type": t, "id": cid, "metadata": {"id": cid}, "source": s.splitlines(keepends=True)}
        if t == "code":
            c["execution_count"] = None
            c["outputs"] = []
        cells.append(c)
    nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}, "colab": {"provenance": []},
                                       "accelerator": "GPU"},
          "nbformat": 4, "nbformat_minor": 5}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(nb, f, indent=2, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    build(sys.argv[1])
