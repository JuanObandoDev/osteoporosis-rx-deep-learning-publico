"""Genera verificacionGPU.ipynb: verifica una PC (GPU, entorno, corpus) y estima la duracion de la Actividad 13."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Verificacion de una PC para el entrenamiento (OE2, Fase 3)

Comprueba que esta PC puede correr la Actividad 13 con el mismo codigo y protocolo (`entrenamiento.py`,
`protocolo_a12.json`) y estima cuanto tardaria. No modifica nada del corpus ni de los resultados: solo
escribe un reporte en `tesis_modelos/verificacion/<nombre de la PC>/`.

1. Entorno: Python, PyTorch, GPU (CUDA o ROCm) y memoria.
2. Precision mixta: un calculo en fp16 contra fp32 y un paso con `GradScaler`.
3. Corpus y pesos: verificacion SHA-256 del corpus v1 y presencia de los pesos del ResNet34-OAI.
4. Velocidad: un paso de entrenamiento (lote de 8, 512 px, precision mixta) con los seis modelos.
5. Entrenamiento corto real: ResNet50, osteoporosis, 2 epocas, con `entrenamiento.py`.
6. Estimacion de la Actividad 13 en esta PC.

No hace falta editar nada: la carpeta de Google Drive se busca sola (Colab o Drive para escritorio).
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
import os, sys, socket, string, json, time, platform
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")


def buscar_raiz():
    """Carpeta raiz de Google Drive que contiene tesis_modelos/codigo/entrenamiento.py."""
    cands = ["/content/drive/MyDrive"] if IN_COLAB else []
    if os.environ.get("TESIS_DRIVE"):
        cands.insert(0, os.environ["TESIS_DRIVE"])
    for letra in string.ascii_uppercase[3:]:
        for sub in ("Mi unidad", "My Drive"):
            cands.append("%s:\\%s" % (letra, sub))
    for c in cands:
        if os.path.exists(os.path.join(c, "tesis_modelos", "codigo", "entrenamiento.py")):
            return c
    raise FileNotFoundError("No se encontro Google Drive con tesis_modelos/codigo/entrenamiento.py. "
                            "Revisa que Drive para escritorio use la cuenta correcta o define la variable TESIS_DRIVE.")


RAIZ = buscar_raiz()
TRABAJO = "/content" if IN_COLAB else os.environ.get("TESIS_TRABAJO", os.path.join(os.path.expanduser("~"), "tesis_datos"))
PC = socket.gethostname()
CODIGO = os.path.join(RAIZ, "tesis_modelos", "codigo")
CORPUS_DRIVE = os.path.join(RAIZ, "tesis_corpus", "v1")
PESOS_DIR = os.path.join(RAIZ, "tesis_modelos", "pesos")
PROTOCOLO = os.path.join(RAIZ, "tesis_modelos", "a12", "protocolo_a12.json")
SALIDA = os.path.join(RAIZ, "tesis_modelos", "verificacion", PC)
CORPUS_LOCAL = os.path.join(TRABAJO, "tesis_corpus_v1")
for d in (SALIDA, CORPUS_LOCAL):
    os.makedirs(d, exist_ok=True)
REPORTE = {"pc": PC, "fecha": time.strftime("%Y-%m-%d %H:%M"), "raiz_drive": RAIZ}
print("PC:", PC, "| Drive:", RAIZ, "| trabajo:", TRABAJO)
''')

md(r"""
## 1. Entorno
""")

code(r'''
import numpy as np
import torch
REPORTE.update({"python": platform.python_version(), "so": platform.platform(), "torch": torch.__version__,
                "cuda": torch.version.cuda, "hip": getattr(torch.version, "hip", None),
                "gpu_disponible": torch.cuda.is_available()})
assert torch.cuda.is_available(), "PyTorch no ve ninguna GPU: revisa la instalacion (CUDA en NVIDIA, ROCm en AMD)."
prop = torch.cuda.get_device_properties(0)
REPORTE.update({"gpu": prop.name, "vram_gb": round(prop.total_memory / 1e9, 1)})
print(json.dumps(REPORTE, indent=1))
''')

md(r"""
## 2. Precision mixta
""")

code(r'''
torch.manual_seed(0)
a, b = torch.randn(1024, 1024, device="cuda"), torch.randn(1024, 1024, device="cuda")
with torch.autocast("cuda", dtype=torch.float16):
    c16 = (a @ b).float()
err = ((c16 - a @ b).abs().max() / (a @ b).abs().max()).item()
lin = torch.nn.Linear(64, 2).cuda()
opt = torch.optim.AdamW(lin.parameters(), 1e-3)
scaler = torch.amp.GradScaler("cuda")
with torch.autocast("cuda", dtype=torch.float16):
    perdida = torch.nn.functional.cross_entropy(lin(torch.randn(8, 64, device="cuda")).float(), torch.randint(0, 2, (8,), device="cuda"))
scaler.scale(perdida).backward()
scaler.step(opt)
scaler.update()
REPORTE["fp16_error_relativo"] = err
assert err < 1e-2 and torch.isfinite(perdida), "La precision mixta no funciona bien en esta GPU"
print("fp16 OK | error relativo %.2e | perdida %.3f" % (err, perdida.item()))
''')

md(r"""
## 3. Corpus y pesos
""")

code(r'''
sys.path.insert(0, CODIGO)
import entrenamiento as ent
ent.PESOS_DIR = PESOS_DIR
assert os.path.exists(os.path.join(PESOS_DIR, "resnet34_oai_best_weights.pth")), \
    "Faltan los pesos del ResNet34-OAI en tesis_modelos/pesos (marca la carpeta como disponible sin conexion)"
t0 = time.time()
DATOS = ent.preparar_datos(CORPUS_DRIVE, CORPUS_LOCAL, os.path.join(TRABAJO, "verif_base_512.npz"), ["osteoporosis"])
REPORTE["corpus"] = "v1 verificado (SHA-256) en %.0f s" % (time.time() - t0)
print(REPORTE["corpus"], "| osteoporosis: entrenamiento %d, validacion %d" % (
    len(DATOS["DATOS"][("osteoporosis", "entrenamiento")]["idx"]), len(DATOS["DATOS"][("osteoporosis", "validacion")]["idx"])))
''')

md(r"""
## 4. Velocidad con los seis modelos

Un paso de entrenamiento como el del protocolo: lote de 8 imagenes de 512 px, precision mixta. Referencia
medida en la RTX 3050 de 6 GB.
""")

code(r'''
REF_3050 = {"resnet50": 0.0272, "densenet121": 0.0318, "vgg19_bn": 0.0723, "efficientnet_b3": 0.0304,
            "swin_t": 0.0492, "resnet34_oai": 0.0142}          # segundos por imagen
torch.backends.cudnn.benchmark = True
VEL = {}
for arq in ent.BACKBONES:
    m = ent.Clasificador(arq, 3).to(ent.DEVICE)
    opt = torch.optim.AdamW(m.parameters(), 1e-4)
    sc = torch.amp.GradScaler("cuda")
    x = ent.entrada(torch.randint(0, 255, (8, 512, 512), dtype=torch.uint8, device=ent.DEVICE), arq)
    y = torch.randint(0, 3, (8,), device=ent.DEVICE)
    torch.cuda.reset_peak_memory_stats()
    for i in range(13):
        if i == 3:
            torch.cuda.synchronize()
            t = time.time()
        with torch.autocast("cuda", dtype=torch.float16):
            l = torch.nn.functional.cross_entropy(m(x).float(), y)
        opt.zero_grad()
        sc.scale(l).backward()
        sc.step(opt)
        sc.update()
    torch.cuda.synchronize()
    s = (time.time() - t) / 10 / 8
    VEL[arq] = {"s_por_img": s, "vram_gb": torch.cuda.max_memory_allocated() / 1e9, "veces_3050": REF_3050[arq] / s}
    print("%-16s %.4f s/img | %.2f GB | %.1f veces la RTX 3050" % (arq, s, VEL[arq]["vram_gb"], VEL[arq]["veces_3050"]))
    del m, opt
    torch.cuda.empty_cache()
REPORTE["velocidad"] = VEL
''')

md(r"""
## 5. Entrenamiento corto real

ResNet50, osteoporosis, 2 epocas, con el codigo y la tasa del protocolo. Comprueba que el entrenamiento
completo (carga, aumento, precision mixta, validacion y guardado) funciona en esta PC.
""")

code(r'''
res = ent.correr({"nombre": "verif__resnet50__2ep__%s" % time.strftime("%H%M%S"), "arq": "resnet50", "tarea": "osteoporosis",
                  "epocas": 2, "lr": 1e-4, "semilla": 42, "aumento": "sin"}, DATOS, SALIDA)
omitidos = sum(h["pasos_omitidos"] for h in res["historia"])
REPORTE["entrenamiento_corto"] = {"minutos": res["minutos"], "val_exactitud": res["final"]["exactitud"], "pasos_omitidos": omitidos}
assert np.isfinite(res["final"]["exactitud"]) and res["final"]["exactitud"] > 0.5, "El entrenamiento corto no aprendio"
print(REPORTE["entrenamiento_corto"])
''')

md(r"""
## 6. Estimacion de la Actividad 13 en esta PC
""")

code(r'''
proto = json.load(open(PROTOCOLO, encoding="utf-8"))["modelos"]
PLAN = {"osteoporosis": (986, 212, 3), "kl": (5778, 826, 1), "fracatlas": (222, 52, 3), "pelvixnet": (102, 24, 3),
        "dental": (473, 103, 3)}                      # imagenes de entrenamiento y validacion por epoca, semillas
AJUSTE = 1.1                                           # carga, aumento y validacion (calibrado con la Actividad 12)


def horas(vel):
    out = {}
    for t, (ntr, nva, sem) in PLAN.items():
        out[t] = sum(sem * p["epocas"] * (ntr + nva / 3) * vel[a] for a, p in proto.items()) * AJUSTE / 3600
    return out


H_PC = horas({a: v["s_por_img"] for a, v in VEL.items()})
H_REF = horas(REF_3050)
EST = [{"tarea": t, "horas_esta_pc": round(H_PC[t], 1), "horas_rtx3050": round(H_REF[t], 1)} for t in PLAN]
REPORTE["estimacion_a13_horas"] = {"esta_pc": round(sum(H_PC.values()), 1), "rtx3050": round(sum(H_REF.values()), 1),
                                   "por_tarea": EST}
for e in EST:
    print("%-13s esta PC %5.1f h | RTX 3050 %5.1f h" % (e["tarea"], e["horas_esta_pc"], e["horas_rtx3050"]))
print("TOTAL         esta PC %5.1f h | RTX 3050 %5.1f h" % (sum(H_PC.values()), sum(H_REF.values())))
with open(os.path.join(SALIDA, "reporte_verificacion.json"), "w", encoding="utf-8") as f:
    json.dump(REPORTE, f, indent=1, ensure_ascii=False)
print("\nVERIFICACION COMPLETA. Reporte en", os.path.join(SALIDA, "reporte_verificacion.json"))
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
