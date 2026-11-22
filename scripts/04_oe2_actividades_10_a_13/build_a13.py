"""Genera entrenamientoModelos.ipynb (OE2 - Fase 3 - Actividad 13: entrenamiento y ajuste fino, corpus v1)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Entrenamiento y ajuste fino de los modelos

**Objetivo especifico 2 · Fase 3 (Modelado) · Actividad 13 — Entrenamiento y ajuste fino.** Corpus v1.

Los seis modelos seleccionados (Actividad 10) se ajustan en las tres regiones, un modelo por tarea
(Actividad 11), con el protocolo de la Actividad 12 (`protocolo_a12.json`). Enfoque del estudio:
detectar, en cada region, hallazgos asociados a osteoporosis frente a casos normales.

| Region | Tarea | Clases (positiva al final) | Semillas |
|---|---|---|---|
| Rodilla | `osteoporosis_bin` | normal / baja masa osea (osteopenia + osteoporosis) | 42, 43, 44 |
| Cadera | `fracatlas` | sin fractura / fractura | 42, 43, 44 |
| Cadera | `pelvixnet_bin` | normal / fractura (cadera o pelvis) | 42, 43, 44 |
| Mandibula | `dental` | DENTEX, cuatro diagnosticos (exploratoria) | 42, 43, 44 |
| Rodilla | `kl` | grado KL 0-4 (control positivo, entrenamiento completo) | 42 |

FracAtlas y PelviXNet se entrenan por separado para que el modelo no aprenda la fuente (sus proporciones de
fractura son muy distintas). Se guardan las probabilidades de validacion, prueba y prueba externa (esta ultima
solo existe en rodilla) para la Actividad 14; las metricas de prueba **no se miran aqui**. Los pesos de cada
modelo quedan en la carpeta local de trabajo (no en Drive, por espacio).

Corre en cualquier PC con GPU (CUDA o ROCm) y Google Drive para escritorio; la carpeta de Drive se busca sola.
Cada corrida terminada se guarda en `tesis_modelos/a13/` y la ejecucion continua donde quedo. Para repartir
entre dos PCs: variable de entorno `A13_TAREAS` (por ejemplo `kl` en una y `osteoporosis_bin,fracatlas,pelvixnet_bin,dental`
en la otra).
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, string, socket
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
PLAN = {"osteoporosis_bin": [42, 43, 44], "fracatlas": [42, 43, 44], "pelvixnet_bin": [42, 43, 44],
        "dental": [42, 43, 44], "kl": [42]}                 # en este orden
TAREAS_A_CORRER = [t for t in os.environ.get("A13_TAREAS", ",".join(PLAN)).split(",") if t]
MODELOS_A_CORRER = [m for m in os.environ.get("A13_MODELOS", "").split(",") if m] or None
PRUEBA_RAPIDA = os.environ.get("A13_PRUEBA") == "1"        # 1 epoca con pocas imagenes (verificar la tuberia)


def buscar_raiz():
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    if os.environ.get("TESIS_DRIVE"):
        cands.insert(0, os.environ["TESIS_DRIVE"])
    cands += ["%s:\\%s" % (l, sub) for l in string.ascii_uppercase[3:] for sub in ("Mi unidad", "My Drive")]
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "codigo", "entrenamiento.py")):
            return c
    raise FileNotFoundError("No se encontro Google Drive con tesis_modelos/codigo/entrenamiento.py (o define TESIS_DRIVE)")


RAIZ = buscar_raiz()
TRABAJO = "/content" if IN_COLAB else os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")
CORPUS_DRIVE = os.path.join(RAIZ, "tesis_corpus", "v1")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "a13" + ("_prueba" if PRUEBA_RAPIDA else ""))
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v1")
PESOS_LOCAL = os.path.join(TRABAJO, "a13_pesos" + ("_prueba" if PRUEBA_RAPIDA else ""))
PC = socket.gethostname()
for d in (SALIDA, CORPUS_LOCAL, PESOS_LOCAL):
    os.makedirs(d, exist_ok=True)
print("PC %s | Drive %s | trabajo %s | tareas %s | modelos %s" % (PC, RAIZ, TRABAJO, TAREAS_A_CORRER, MODELOS_A_CORRER or "todos"))
''')

code(r'''
import json, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
sys.path.insert(0, CODIGO)
import entrenamiento as ent

warnings.filterwarnings("ignore")
ROCM = getattr(torch.version, "hip", None) is not None
# Con ROCm en Windows la busqueda exhaustiva de algoritmos (MIOpen) puede colgar la GPU: solo se activa con CUDA
torch.backends.cudnn.benchmark = not ROCM
ent.PESOS_DIR = PESOS_DIR
PROTO = json.load(open(PROTOCOLO, encoding="utf-8"))
MODELOS = [m for m in PROTO["modelos"] if MODELOS_A_CORRER is None or m in MODELOS_A_CORRER]
LOG = os.path.join(SALIDA, "progreso_%s.txt" % PC)


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


assert torch.cuda.is_available(), "No hay GPU disponible"
log("Inicio A13 | %s | %s | ROCm %s | tareas %s | modelos %s" % (PC, torch.cuda.get_device_name(0), ROCM, TAREAS_A_CORRER, MODELOS))
''')

code(r'''
# ---------- Datos (corpus v1 verificado) ----------
PARTICIONES = ("entrenamiento", "validacion", "prueba", "prueba_externa")
DATOS = ent.preparar_datos(CORPUS_DRIVE, CORPUS_LOCAL, os.path.join(TRABAJO, "a13_base_512.npz"), list(PLAN), PARTICIONES)
if PRUEBA_RAPIDA:
    for k, v in DATOS["DATOS"].items():
        m = 32 if k[1] == "entrenamiento" else 48
        for c in v:
            if v[c] is not None:
                v[c] = v[c][:m]
for t in PLAN:
    partes = {p: len(DATOS["DATOS"][(t, p)]["idx"]) for p in PARTICIONES if (t, p) in DATOS["DATOS"] and len(DATOS["DATOS"][(t, p)]["idx"])}
    y = DATOS["DATOS"][(t, "entrenamiento")]["y"]
    dist = dict(zip(ent.TAREAS[t]["clases"], (np.bincount(y, minlength=len(ent.TAREAS[t]["clases"])) if y.ndim == 1 else y.sum(0).astype(int)).tolist()))
    print("%-17s %s | entrenamiento: %s" % (t, partes, dist))
''')

md(r"""
## Corridas
""")

code(r'''
# ---------- Corridas ----------
for t in [x for x in PLAN if x in TAREAS_A_CORRER]:
    for arq in MODELOS:
        p = PROTO["modelos"][arq]
        for s in PLAN[t]:
            cfg = {"nombre": "%s__%s__s%d" % (t, arq, s), "arq": arq, "tarea": t, "lr": p["lr"], "semilla": s,
                   "epocas": 1 if PRUEBA_RAPIDA else p["epocas"], "aumento": "politica", "pc": PC}
            ent.correr(cfg, DATOS, SALIDA, log, guardar_pesos=PESOS_LOCAL,
                       particiones_pred=("validacion", "prueba", "prueba_externa"))
log("A13: corridas de esta PC completas (%s)" % TAREAS_A_CORRER)
''')

md(r"""
## Resumen en validacion

Solo validacion (la prueba y la prueba externa se evaluan en la Actividad 14). Media y desviacion entre
semillas.
""")

code(r'''
# ---------- Resumen ----------
filas = []
for f in sorted(os.listdir(SALIDA)):
    if f.startswith("res__") and f.endswith(".json"):
        r = json.load(open(os.path.join(SALIDA, f), encoding="utf-8"))
        filas.append({"tarea": r["cfg"]["tarea"], "modelo": r["cfg"]["arq"], "semilla": r["cfg"]["semilla"],
                      "pc": r["cfg"].get("pc", ""), "gpu": r.get("gpu", ""), "minutos": r["minutos"], **r["final"]})
R = pd.DataFrame(filas)
if len(R):
    R.to_csv(os.path.join(SALIDA, "a13_resultados_validacion.csv"), index=False)
    cols = [c for c in ["exactitud", "auc", "sensibilidad", "especificidad", "f1", "auc_pr", "mcc"] if c in R]
    resumen = R.groupby(["tarea", "modelo"])[cols].agg(["mean", "std"]).round(3)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(resumen.to_string())
    print("\nCorridas terminadas: %d de %d" % (len(R), sum(len(v) for v in PLAN.values()) * len(PROTO["modelos"])))
''')

code(r'''
# ---------- Figura ----------
if len(R):
    tareas = [t for t in PLAN if t in set(R["tarea"])]
    fig, axs = plt.subplots(1, len(tareas), figsize=(3.2 * len(tareas), 3.8), sharey=False)
    for ax, t in zip(np.atleast_1d(axs), tareas):
        u = R[R.tarea == t]
        mods = [m for m in PROTO["modelos"] if m in set(u.modelo)]
        for i, m in enumerate(mods):
            v = u[u.modelo == m]["exactitud"]
            ax.scatter(np.full(len(v), i), v, s=18, color="#1f5aa6", alpha=0.7, zorder=3)
            ax.plot([i - 0.25, i + 0.25], [v.mean()] * 2, color="#d1495b", lw=2)
        ax.set_xticks(range(len(mods)))
        ax.set_xticklabels(mods, rotation=45, ha="right", fontsize=7)
        ax.set_title(t, fontsize=9)
        ax.grid(axis="y", alpha=0.25, linewidth=0.5)
        ax.tick_params(axis="y", labelsize=7)
    np.atleast_1d(axs)[0].set_ylabel("Exactitud balanceada en validacion", fontsize=8)
    fig.suptitle("Actividad 13: exactitud balanceada en validacion por modelo (puntos: semillas; linea: media)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(SALIDA, "a13_validacion.png"), dpi=150, bbox_inches="tight", facecolor="white")
    plt.show()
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
