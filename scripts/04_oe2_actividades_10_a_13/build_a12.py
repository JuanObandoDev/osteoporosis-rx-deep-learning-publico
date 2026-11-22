"""Genera protocoloEntrenamiento.ipynb (OE2 - Fase 3 - Actividad 12: protocolo de entrenamiento)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Protocolo de entrenamiento

**Objetivo especifico 2 · Fase 3 (Modelado) · Actividad 12 — Protocolo de entrenamiento.**

Fija, antes de entrenar los modelos definitivos (Actividad 13), lo que falta del protocolo. Un modelo por
tarea (Actividad 11); solo validacion (la prueba y la prueba externa no se tocan). El codigo de
entrenamiento esta en `entrenamiento.py`, el mismo que usara la Actividad 13.

**Ya fijado:** imagen armonizada en un cuadrado de 512 px con relleno; preprocesado propio de cada modelo
(ImageNet; nativo en ResNet34-OAI); solo se cambia la ultima capa; AdamW con calentamiento y coseno, cabeza
con 10 veces la tasa del backbone, decaimiento 1e-4; precision mixta con proteccion contra desbordes; lotes
de 8; muestreo con los pesos del corpus; aumento de cadera suave y de mandibula moderado; se reporta la
ultima epoca.

**Exp. A — Aumento en rodilla** (osteoporosis; ResNet50 y EfficientNet-B3; semillas 42 y 43; 15 epocas;
tasa 1e-4): sin aumento, suave sin espejo y suave con espejo.
*Regla:* se mantiene "sin aumento" salvo que otra condicion mejore la osteoporosis en mas de 0,02 (promedio
sobre modelos y semillas) con un IC95 pareado que no alcance a "sin aumento"; si las dos cumplen, la de mayor
mejora. La politica elegida se aplica tambien al grado KL.

**Exp. B — Tasa de aprendizaje y epocas** (los seis modelos; osteoporosis; tasas del backbone 1e-4 y 3e-5;
25 epocas; semilla 42; aumento de rodilla elegido en el Exp. A).
*Regla por modelo:* tasa = la de mayor exactitud media en las ultimas 5 epocas; epocas = la primera en que
la curva suavizada (media movil de 3 epocas) llega a 0,01 de su maximo, redondeada hacia arriba a multiplo
de 5, con un minimo de 15.

**Salida:** `tesis_modelos/a12/protocolo_a12.json`, que lee la Actividad 13.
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
TAREA = "osteoporosis"
EXP_A = {"modelos": ["resnet50", "efficientnet_b3"], "semillas": [42, 43], "epocas": 15, "lr": 1e-4,
         "condiciones": ["sin", "suave_sin_espejo", "suave"]}
EXP_B = {"modelos": ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"],
         "lrs": [1e-4, 3e-5], "epocas": 25, "semilla": 42}
MARGEN, N_BOOT = 0.02, 1000
SEMILLAS_A13 = [42, 43, 44]
PRUEBA_RAPIDA = os.environ.get("A12_PRUEBA") == "1"   # 1 epoca con pocas imagenes (tiempo y memoria)

# --- Rutas ---
RAIZ = "/content/drive/MyDrive" if IN_COLAB else r"G:\Mi unidad"
TRABAJO = "/content" if IN_COLAB else r"C:\tesis_datos"
CORPUS_DRIVE = os.path.join(RAIZ, "tesis_corpus", VERSION_CORPUS)
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")          # entrenamiento.py (copia del repositorio)
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "a12")
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_" + VERSION_CORPUS)
''')

md(r"""
## Imports y datos
""")

code(r'''
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
if PRUEBA_RAPIDA:
    SALIDA += "_prueba"
    EXP_A["epocas"], EXP_B["epocas"] = 1, 1
for d in (SALIDA, CORPUS_LOCAL):
    os.makedirs(d, exist_ok=True)

import json, math, time, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
sys.path.insert(0, CODIGO)
import entrenamiento as ent

warnings.filterwarnings("ignore")
torch.backends.cudnn.benchmark = True
ent.PESOS_DIR = PESOS_DIR
LOG = os.path.join(SALIDA, "progreso.txt")


def log(msg):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(linea, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(linea + "\n")


DATOS = ent.preparar_datos(CORPUS_DRIVE, CORPUS_LOCAL, os.path.join(TRABAJO, "a12_base_512.npz"), [TAREA])
if PRUEBA_RAPIDA:
    for k, v in DATOS["DATOS"].items():
        m = 32 if k[1] == "entrenamiento" else 64
        for c in v:
            if v[c] is not None:
                v[c] = v[c][:m]
DV = DATOS["DATOS"][(TAREA, "validacion")]
RM = ent.remuestreos(DV["grupos"], N_BOOT)
log("Inicio A12 | %s | entrenamiento %d, validacion %d | salida %s" % (
    torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
    len(DATOS["DATOS"][(TAREA, "entrenamiento")]["idx"]), len(DV["idx"]), SALIDA))
''')

md(r"""
## Exp. A — Aumento en rodilla
""")

code(r'''
# ---------- Exp. A: corridas ----------
SUAVE = dict(DATOS["POLITICA"]["cadera"])          # politica suave de la Actividad 8
assert SUAVE["giro"] == 5 and SUAVE["espejo"] == 0.5, SUAVE
CONDICION = {"sin": "sin", "suave_sin_espejo": {**SUAVE, "espejo": 0.0}, "suave": SUAVE}


def nombre_a(cond, arq, s):
    return "A__%s__%s__s%d" % (cond, arq, s)


for arq in EXP_A["modelos"]:
    for s in EXP_A["semillas"]:
        for cond in EXP_A["condiciones"]:
            ent.correr({"nombre": nombre_a(cond, arq, s), "arq": arq, "tarea": TAREA, "epocas": EXP_A["epocas"],
                        "lr": EXP_A["lr"], "semilla": s, "aumento": CONDICION[cond]}, DATOS, SALIDA, log)
log("Exp. A completo")
''')

code(r'''
# ---------- Exp. A: regla ----------
def pred(nombre):
    return np.load(os.path.join(SALIDA, "pred__%s.npz" % nombre))["proba"]


tipo = ent.TAREAS[TAREA]["tipo"]
filas, BOOT_A = [], {}
for arq in EXP_A["modelos"]:
    for s in EXP_A["semillas"]:
        for cond in EXP_A["condiciones"]:
            p = pred(nombre_a(cond, arq, s))
            ex, auc = ent.metricas(tipo, DV["y"], p)
            BOOT_A[(cond, arq, s)] = ent.exactitud_boot(tipo, DV["y"], p, RM)
            lo, hi = np.quantile(BOOT_A[(cond, arq, s)], [0.025, 0.975])
            filas.append({"condicion": cond, "modelo": arq, "semilla": s, "exactitud": ex, "ic_inf": lo, "ic_sup": hi, "auc": auc})
RA = pd.DataFrame(filas)
RA.to_csv(os.path.join(SALIDA, "expA_resultados.csv"), index=False)
print(RA.pivot_table(index=["modelo", "semilla"], columns="condicion", values="exactitud").reindex(columns=EXP_A["condiciones"]).round(3))

DEC_A, candidatas = [], []
pares = [(a, s) for a in EXP_A["modelos"] for s in EXP_A["semillas"]]
for cond in EXP_A["condiciones"][1:]:
    obs = np.mean([RA[(RA.condicion == cond) & (RA.modelo == a) & (RA.semilla == s)]["exactitud"].item() -
                   RA[(RA.condicion == "sin") & (RA.modelo == a) & (RA.semilla == s)]["exactitud"].item() for a, s in pares])
    boot = np.mean([BOOT_A[(cond, a, s)] - BOOT_A[("sin", a, s)] for a, s in pares], axis=0)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    cumple = obs > MARGEN and lo > 0
    if cumple:
        candidatas.append((obs, cond))
    DEC_A.append({"condicion": cond, "diferencia": obs, "ic_inf": lo, "ic_sup": hi, "cumple": cumple})
DEC_A = pd.DataFrame(DEC_A)
DEC_A.to_csv(os.path.join(SALIDA, "expA_decision.csv"), index=False)
AUMENTO_RODILLA = max(candidatas)[1] if candidatas else "sin"
print(DEC_A.round(3).to_string(index=False))
log("Exp. A: aumento de rodilla elegido = %s" % AUMENTO_RODILLA)
''')

md(r"""
## Exp. B — Tasa de aprendizaje y epocas
""")

code(r'''
# ---------- Exp. B: corridas ----------
def nombre_b(arq, lr):
    return "B__%s__lr%g" % (arq, lr)


for arq in EXP_B["modelos"]:
    for lr in EXP_B["lrs"]:
        ent.correr({"nombre": nombre_b(arq, lr), "arq": arq, "tarea": TAREA, "epocas": EXP_B["epocas"], "lr": lr,
                    "semilla": EXP_B["semilla"], "aumento": CONDICION[AUMENTO_RODILLA]}, DATOS, SALIDA, log)
log("Exp. B completo")
''')

code(r'''
# ---------- Exp. B: regla ----------
def historia(nombre):
    return pd.DataFrame(json.load(open(os.path.join(SALIDA, "res__%s.json" % nombre), encoding="utf-8"))["historia"])


filas, PROTO = [], {}
for arq in EXP_B["modelos"]:
    ult = {}
    for lr in EXP_B["lrs"]:
        h = historia(nombre_b(arq, lr))
        ult[lr] = h["val_exactitud"].tail(5).mean()
        filas.append({"modelo": arq, "lr": lr, "final": h["val_exactitud"].iloc[-1], "media_ult5": ult[lr],
                      "maximo": h["val_exactitud"].max(), "minutos": h["min"].iloc[-1]})
    lr_el = max(ult, key=ult.get)
    h = historia(nombre_b(arq, lr_el))
    suave = h["val_exactitud"].rolling(3).mean()
    e_star = int(h["epoca"][suave >= suave.max() - 0.01].iloc[0]) if suave.notna().any() else EXP_B["epocas"]
    epocas = max(15, int(math.ceil(e_star / 5) * 5))
    PROTO[arq] = {"lr": lr_el, "epocas": epocas, "epoca_meseta": e_star, "media_ult5": float(ult[lr_el])}
RB = pd.DataFrame(filas)
RB.to_csv(os.path.join(SALIDA, "expB_resultados.csv"), index=False)
print(RB.to_string(index=False, float_format=lambda v: "%.3g" % v))
print(pd.DataFrame(PROTO).T)

PROTOCOLO = {
    "version_corpus": VERSION_CORPUS, "lado": ent.LADO, "batch": 8, "wd": 1e-4, "factor_lr_cabeza": 10,
    "optimizador": "AdamW, calentamiento lineal (5 % de los pasos, maximo 200) y coseno hasta 0",
    "precision": "mixta (fp16) con proteccion contra desbordes", "muestreo": "pesos de muestreo del corpus",
    "seleccion_epoca": "ultima epoca", "semillas": SEMILLAS_A13,
    "aumento": {"rodilla": AUMENTO_RODILLA, "parametros_rodilla": CONDICION[AUMENTO_RODILLA] if AUMENTO_RODILLA != "sin" else None,
                "cadera": "politica de la Actividad 8 (suave)", "mandibula": "politica de la Actividad 8 (moderada)"},
    "modelos": PROTO,
}
with open(os.path.join(SALIDA, "protocolo_a12.json"), "w", encoding="utf-8") as f:
    json.dump(PROTOCOLO, f, indent=1, ensure_ascii=False)
log("Protocolo guardado: %s" % json.dumps(PROTO))
''')

code(r'''
# ---------- Figuras ----------
COL = {"sin": "#1f5aa6", "suave_sin_espejo": "#e3a21a", "suave": "#d1495b"}
NOM = {"sin": "sin aumento", "suave_sin_espejo": "suave sin espejo", "suave": "suave con espejo"}
fig, ax = plt.subplots(figsize=(8, 3.6))
filas_y = [(a, s) for a in EXP_A["modelos"] for s in EXP_A["semillas"]]
for k, cond in enumerate(EXP_A["condiciones"]):
    for i, (a, s) in enumerate(filas_y):
        r = RA[(RA.condicion == cond) & (RA.modelo == a) & (RA.semilla == s)].iloc[0]
        ax.errorbar(r["exactitud"], i + (k - 1) * 0.22, xerr=[[r["exactitud"] - r["ic_inf"]], [r["ic_sup"] - r["exactitud"]]],
                    fmt="o", ms=5, color=COL[cond], mec="white", mew=0.6, capsize=1.5, lw=1, label=NOM[cond] if i == 0 else None)
ax.set_yticks(range(len(filas_y)))
ax.set_yticklabels(["%s · semilla %d" % (a, s) for a, s in filas_y], fontsize=8)
ax.invert_yaxis()
ax.set_xlabel("Osteoporosis: exactitud balanceada en validacion (IC95)", fontsize=8)
ax.set_title("Exp. A: aumento en rodilla (elegido: %s)" % NOM[AUMENTO_RODILLA], fontsize=9)
ax.grid(axis="x", alpha=0.25, linewidth=0.5)
ax.tick_params(labelsize=7)
ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "a12_expA.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()

fig, axs = plt.subplots(2, 3, figsize=(12, 6), sharey=True)
for ax, arq in zip(axs.ravel(), EXP_B["modelos"]):
    for lr, c in zip(EXP_B["lrs"], ["#1f5aa6", "#d1495b"]):
        h = historia(nombre_b(arq, lr))
        ax.plot(h["epoca"], h["val_exactitud"], color=c, lw=1, alpha=0.45)
        ax.plot(h["epoca"], h["val_exactitud"].rolling(3).mean(), color=c, lw=1.8, label="tasa %g" % lr)
    ax.axvline(PROTO[arq]["epocas"], color="#888888", ls="--", lw=0.8)
    ax.set_title("%s (elegida %g, %d epocas)" % (arq, PROTO[arq]["lr"], PROTO[arq]["epocas"]), fontsize=9)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=7)
for ax in axs[1]:
    ax.set_xlabel("Epoca", fontsize=8)
for ax in axs[:, 0]:
    ax.set_ylabel("Osteoporosis: exactitud (validacion)", fontsize=8)
axs[0, 0].legend(fontsize=7, frameon=False, loc="lower right")
fig.suptitle("Exp. B: curvas de validacion por tasa de aprendizaje (linea gruesa: media movil de 3 epocas)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "a12_expB.png"), dpi=150, bbox_inches="tight", facecolor="white")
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
