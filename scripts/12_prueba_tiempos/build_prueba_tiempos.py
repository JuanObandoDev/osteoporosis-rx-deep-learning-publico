"""Genera notebooks/oe2_fase3_modelado/pruebaTiemposPipeline.ipynb: corrida corta que mide, en la GPU de cada PC,
segundos por imagen de entrenamiento y milisegundos por imagen de prediccion de las seis arquitecturas, y estima con
eso las horas de las tres capas del pipeline y de cada reparto entre maquinas."""
import json, sys

celdas = []
md = lambda s: celdas.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
code = lambda s: celdas.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                                "source": s.strip("\n")})

md(r"""
# Prueba de tiempos del pipeline de tres capas

**Objetivo especifico 2 · Fase 3 — tercera iteracion (preparacion).** Corrida corta para estimar cuanto tardaran las
tres capas del pipeline en cada PC antes de lanzarlas:

| Capa | Tarea | Imagenes |
|---|---|---|
| 1 | anomalia (fuera de criterio) vs. valida | regiones del estudio; epocas con submuestreo anomalia:valida = 1:`RAZON_CAPA1` |
| 2 | region: rodilla, cadera, mandibula, otra | todas + `N_OTRA` radiografias de otras regiones |
| 3 | hallazgo vs. normal, un modelo por region | solo las validas de cada region |

1. **Medicion** (GPU): cada arquitectura entrena 2 epocas cortas (`N_MED` imagenes) con el corpus v2 y predice
   `N_VAL` imagenes; se toma la segunda epoca (la primera incluye el arranque). Resultado en
   `tesis_modelos/pipeline/tiempos/tiempos_<PC>.json`. Si ya existe para esta PC, no se repite.
2. **Estimacion** (sin GPU): con los tamanos de cada capa (de `revision_v3.csv`), las epocas del protocolo de la
   Actividad 12, 5 pliegues de validacion cruzada y 3 semillas finales, calcula las horas por capa y por PC. Incluye
   la TORRE con sus tiempos reales del modelo unificado y un control: la estimacion de esa corrida contra su duracion
   real.

Variables de entorno opcionales: `TESIS_DRIVE`, `TESIS_TRABAJO`, `TP_N_MED`, `TP_REPETIR=1`.
""")

code(r"""
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket
N_MED = int(os.environ.get("TP_N_MED", 320))       # imagenes por epoca en la medicion
N_VAL = 400                                        # imagenes de validacion predichas en cada epoca de la medicion
EPOCAS_CAPA2 = 5                                   # la region es una tarea facil: menos epocas
RAZON_CAPA1 = 3                                    # validas por cada anomalia en cada epoca de la capa 1
N_OTRA = 3750                                      # radiografias de otras regiones (FracAtlas: mano, pierna, hombro)
ESCENARIOS_ANOM = [0, 500, 1000]                   # anomalias nuevas que podria aportar la busqueda
K, N_SEMILLAS = 5, 3


def buscar_raiz():
    cands = [os.environ["TESIS_DRIVE"]] if os.environ.get("TESIS_DRIVE") else []
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "codigo", "entrenamiento.py")):
            return c
    raise FileNotFoundError("No se encontro Google Drive con tesis_modelos/codigo/entrenamiento.py (o define TESIS_DRIVE)")


RAIZ = buscar_raiz()
TRABAJO = os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")
CORPUS = os.path.join(RAIZ, "tesis_corpus", "v2")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v2")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
REVISION = os.path.join(CODIGO, "revision_v3.csv")
UNI_CV = os.path.join(RAIZ, "tesis_modelos", "unificado", "cv")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "pipeline", "tiempos")
PC = socket.gethostname()
os.makedirs(SALIDA, exist_ok=True)
os.makedirs(CORPUS_LOCAL, exist_ok=True)
print("PC %s | Drive %s | trabajo %s" % (PC, RAIZ, TRABAJO))
""")

code(r"""
import json, time, warnings
import numpy as np
import pandas as pd
import torch
sys.path.insert(0, CODIGO)
import entrenamiento as ent

warnings.filterwarnings("ignore")
ROCM = getattr(torch.version, "hip", None) is not None
torch.backends.cudnn.benchmark = not ROCM
ent.PESOS_DIR = PESOS_DIR
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = list(PROTO["modelos"])
PARTICIONES = ("entrenamiento", "validacion", "prueba", "prueba_externa")
DATOS = ent.preparar_datos(CORPUS, CORPUS_LOCAL, os.path.join(TRABAJO, "unificado_base_512.npz"), ["unificado"], PARTICIONES)
print({p: len(DATOS["DATOS"][("unificado", p)]["idx"]) for p in PARTICIONES})
""")

md("## 1. Medicion en la GPU de esta PC")

code(r"""
ARCH_MED = os.path.join(SALIDA, "tiempos_%s.json" % PC)
if os.path.exists(ARCH_MED) and os.environ.get("TP_REPETIR") != "1":
    MED = json.load(open(ARCH_MED, encoding="utf-8"))
    print("Medicion ya hecha en %s (%s)" % (PC, MED["gpu"]))
else:
    assert torch.cuda.is_available(), "No hay GPU disponible"
    d = dict(DATOS)
    d["DATOS"] = dict(DATOS["DATOS"])
    v = DATOS["DATOS"][("unificado", "validacion")]
    sel = np.random.default_rng(0).choice(len(v["idx"]), size=min(N_VAL, len(v["idx"])), replace=False)
    d["DATOS"][("unificado", "validacion")] = {c: (x[sel] if isinstance(x, np.ndarray) else x) for c, x in v.items()}
    MED = {"pc": PC, "gpu": torch.cuda.get_device_name(0), "rocm": ROCM, "torch": torch.__version__, "n_med": N_MED, "modelos": {}}
    for arq in MODELOS:
        cfg = {"nombre": "tiempo__" + arq, "arq": arq, "tarea": "unificado", "lr": PROTO["modelos"][arq]["lr"], "semilla": 42,
               "aumento": "politica", "epocas": 2, "por_epoca": N_MED}
        t0 = time.time()
        modelo, hist, _ = ent.entrenar(cfg, d, log=lambda m: None)
        h = hist[-1]
        MED["modelos"][arq] = {"s_img_entrenamiento": h["seg_entrenamiento"] / N_MED,
                               "ms_img_prediccion": h["ms_por_imagen_prediccion"],
                               "gb_memoria": torch.cuda.max_memory_allocated() / 2**30, "min_medicion": (time.time() - t0) / 60}
        print("%-16s %.3f s/img entrenamiento | %.1f ms/img prediccion | %.1f GB" % (arq, MED["modelos"][arq]["s_img_entrenamiento"],
              MED["modelos"][arq]["ms_img_prediccion"], MED["modelos"][arq]["gb_memoria"]))
        del modelo
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    json.dump(MED, open(ARCH_MED, "w", encoding="utf-8"), indent=1)
pd.DataFrame(MED["modelos"]).T.round(3)
""")

md(r"""
## 2. Estimacion por capa y por PC

Costo de una corrida = epocas × (imagenes por epoca × s/img + validacion × ms/img) + prediccion final de prueba y
prueba externa (solo modelos finales). Cada capa: 5 pliegues (80/20 de entrenamiento + validacion) y 3 semillas
finales, para las seis arquitecturas.
""")

code(r"""
R = pd.read_csv(REVISION)
R["tipo"] = np.where(R["clasif_claude"].isin(["metal", "pediatrico", "dudoso"]), "anomalia",
                     np.where(R["clasif_claude"] == "region", "sin_region", "valida"))
tv = R["particion"].isin(["entrenamiento", "validacion"])
cnt = lambda m, p: int((m & (R["particion"] == p)).sum())
print(pd.crosstab([R["region"], R["tipo"]], R["particion"]))


def capas(n_anom_nuevas=0):
    # Lista de (capa, imagenes de la poblacion de cv, imagenes por epoca en cv, validacion cv, por epoca final,
    # validacion final, prediccion extra final, factor de epocas). Las anomalias nuevas se reparten 70/15/15.
    out = []
    for reg in ("rodilla", "cadera", "mandibula"):
        m = (R["region"] == reg) & (R["tipo"] == "valida")
        u = int((m & tv).sum())
        out.append(("3 hallazgos (%s)" % reg, 0.8 * u, 0.2 * u, cnt(m, "entrenamiento"), cnt(m, "validacion"),
                    cnt(m, "prueba") + cnt(m, "prueba_externa"), None))
    todo = pd.Series(True, index=R.index)
    u2 = int(tv.sum()) + 0.85 * N_OTRA + 0.85 * n_anom_nuevas
    out.append(("2 region", 0.8 * u2, 0.2 * u2, cnt(todo, "entrenamiento") + 0.7 * (N_OTRA + n_anom_nuevas),
                cnt(todo, "validacion") + 0.15 * (N_OTRA + n_anom_nuevas),
                cnt(todo, "prueba") + cnt(todo, "prueba_externa") + 0.15 * (N_OTRA + n_anom_nuevas), EPOCAS_CAPA2))
    m1 = R["tipo"] != "sin_region"
    an = R["tipo"] == "anomalia"
    u1 = int((m1 & tv).sum()) + 0.85 * n_anom_nuevas
    a_cv = 0.8 * (int((an & tv).sum()) + 0.85 * n_anom_nuevas)
    a_fin = cnt(an, "entrenamiento") + 0.7 * n_anom_nuevas
    out.append(("1 anomalia", (1 + RAZON_CAPA1) * a_cv, 0.2 * u1, (1 + RAZON_CAPA1) * a_fin,
                cnt(m1, "validacion") + 0.15 * n_anom_nuevas, cnt(m1, "prueba") + cnt(m1, "prueba_externa") + 0.15 * n_anom_nuevas, None))
    return out


def horas(med, n_anom_nuevas=0):
    filas = {}
    for capa, ep_cv, val_cv, ep_fin, val_fin, extra, epocas in capas(n_anom_nuevas):
        h = 0.0
        for arq, t in med.items():
            e = epocas or PROTO["modelos"][arq]["epocas"]
            s, ms = t["s_img_entrenamiento"], t["ms_img_prediccion"] / 1000
            h += K * e * (ep_cv * s + val_cv * ms) + N_SEMILLAS * (e * (ep_fin * s + val_fin * ms) + extra * ms)
        c = capa.split(" (")[0]
        filas[c] = filas.get(c, 0) + h / 3600
    return filas


# Maquinas: mediciones de esta prueba + la TORRE con sus tiempos reales del modelo unificado (corpus v2)
MAQ = {}
for f in sorted(os.listdir(SALIDA)):
    if f.startswith("tiempos_") and f.endswith(".json"):
        m = json.load(open(os.path.join(SALIDA, f), encoding="utf-8"))
        MAQ["%s (%s)" % (m["pc"], m["gpu"])] = m["modelos"]
PLIEGUES = ent.pliegues(DATOS, "unificado", K, semilla=42)
n_tr = [len(p["DATOS"][("unificado", "entrenamiento")]["idx"]) for p in PLIEGUES]
hist, real = {}, []
for f in os.listdir(UNI_CV) if os.path.isdir(UNI_CV) else []:
    if f.startswith("res__") and f.endswith(".json"):
        r = json.load(open(os.path.join(UNI_CV, f), encoding="utf-8"))
        arq, k = r["cfg"]["arq"], int(r["cfg"]["nombre"].rsplit("__p", 1)[1])
        hist.setdefault(arq, {"s": [], "ms": []})
        hist[arq]["s"] += [h["seg_entrenamiento"] / n_tr[k] for h in r["historia"]]
        hist[arq]["ms"] += [h["ms_por_imagen_prediccion"] for h in r["historia"]]
        real.append((arq, r["minutos"], r.get("gpu", "")))
if hist:
    gpu_torre = real[0][2]
    MAQ["TORRE real v2 (%s)" % gpu_torre] = {a: {"s_img_entrenamiento": float(np.median(v["s"])),
                                                  "ms_img_prediccion": float(np.median(v["ms"]))} for a, v in hist.items()}
    # Control: la estimacion de la validacion cruzada del unificado contra su duracion real
    t = MAQ["TORRE real v2 (%s)" % gpu_torre]
    n_va = int(np.mean([len(p["DATOS"][("unificado", "validacion")]["idx"]) for p in PLIEGUES]))
    est = sum(K * PROTO["modelos"][a]["epocas"] * (np.mean(n_tr) * t[a]["s_img_entrenamiento"] + n_va * t[a]["ms_img_prediccion"] / 1000)
              for a in t) / 3600
    print("Control TORRE: validacion cruzada del unificado estimada %.2f h | real %.2f h" % (est, sum(x[1] for x in real) / 60))
print("Maquinas:", list(MAQ))
""")

code(r"""
for n_anom in ESCENARIOS_ANOM:
    T = pd.DataFrame({m: horas(v, n_anom) for m, v in MAQ.items()}).round(1)
    T.loc["total"] = T.sum()
    print("\n=== Horas por capa y por maquina (anomalias nuevas: %d) ===" % n_anom)
    print(T.to_string())
""")

code(r"""
# Repartos: cada capa completa en una sola maquina (tiempos comparables entre arquitecturas)
torre = [m for m in MAQ if "TORRE" in m.upper() or "AMD" in m.upper() or "RADEON" in m.upper()]
nv = [m for m in MAQ if "3050" in m]
if torre and nv:
    t_, n_ = torre[0], nv[0]
    for n_anom in ESCENARIOS_ANOM:
        H = {m: horas(MAQ[m], n_anom) for m in (t_, n_)}
        rep = {"A: TORRE capas 3+2, 3050 capa 1": (H[t_]["3 hallazgos"] + H[t_]["2 region"], H[n_]["1 anomalia"]),
               "B: TORRE capas 3+1, 3050 capa 2": (H[t_]["3 hallazgos"] + H[t_]["1 anomalia"], H[n_]["2 region"]),
               "C: todo en TORRE": (sum(H[t_].values()), 0.0)}
        print("\nAnomalias nuevas: %d" % n_anom)
        for k, (a, b) in rep.items():
            print("  %-34s TORRE %5.1f h | 3050 %5.1f h | reloj %5.1f h" % (k, a, b, max(a, b)))
else:
    print("Falta la medicion de alguna PC:", list(MAQ))
""")

nb = {"cells": celdas, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                    "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
json.dump(nb, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", len(celdas))
