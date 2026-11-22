"""Genera cribadoModelos.ipynb (OE2 - Fase 3 - Actividad 10, paso 3: cribado empirico de modelos)."""
import json, sys, uuid

CELLS = []


def md(s):
    CELLS.append(("markdown", s.strip("\n") + "\n"))


def code(s):
    CELLS.append(("code", s.strip("\n") + "\n"))


md(r"""
# Cribado de modelos de aprendizaje profundo

**Objetivo especifico 2 · Fase 3 (Modelado) · Actividad 10 — Seleccion de modelos genericos. Paso 3:
cribado empirico.**

Solo se reutilizan modelos **publicados y con pesos oficiales**; no se crea ninguna arquitectura. Los 28
candidatos que pasaron el filtro documental (paso 2) se evaluan **congelados** sobre el corpus v1:

1. Cada modelo convierte cada imagen en un vector (embedding), sin ajustar sus pesos.
2. Una **sonda lineal** (regresion logistica) intenta predecir cada tarea a partir de esos vectores, con
   validacion cruzada agrupada (5 particiones por `grupo_particion`) sobre **entrenamiento + validacion**.
   La prueba y la prueba externa no se tocan.
3. Se mide la **senal** por tarea (exactitud balanceada con IC95 y AUC), la **huella de origen** (que tan
   facil es adivinar el dataset; menos es mejor) y el **costo** en la GPU T4 (parametros, GFLOPs,
   imagenes/s y un paso de entrenamiento con AMP).

| Region | Tareas | Huella de origen entre |
|---|---|---|
| Rodilla | osteoporosis (3 clases); KL 0-4 (control positivo, submuestra por paciente) | Zenodo y Kaggle |
| Cadera | fractura FracAtlas; PelviXNet (3 clases) | FracAtlas, Mendeley y PelviXNet |
| Mandibula | DENTEX: caries, caries profunda, lesion periapical, diente retenido | Mendeley-seg, Mendeley-pan y DENTEX |

**Entrada.** Imagen armonizada del corpus, llevada a un cuadrado de 512 px con relleno negro (sin
deformarla). Las CNN usan 512; los transformers que solo admiten su resolucion nativa usan 224 o 518.
Cada modelo recibe la normalizacion de su preentrenamiento.

**Sesiones.** Los embeddings y costos de cada modelo se guardan en Drive (`tesis_modelos/cribado/`): si
Colab corta la sesion, se vuelve a correr y continua donde quedo. `MODELOS_A_CORRER` permite repartir
los modelos entre sesiones. La seleccion final se hace en el paso 4 con estos resultados.
""")

md(r"""
## Configuracion
""")

code(r'''
# ============================================================
# CONFIGURACION
# ============================================================
VERSION_CORPUS = "v1"
SEED = 42
LADO = 512                  # lado del cuadrado de entrada (las CNN lo usan tal cual)
MAX_KL = 2000               # submuestra de kl_rodilla (pacientes completos)
MODELOS_A_CORRER = None     # None = todos; o una lista de claves, p. ej. ["resnet50", "vgg16_bn"]
MODELOS_SIMULADOS = False   # True SOLO para probar el notebook sin GPU (embeddings falsos)
MEDIR_ENTRENAMIENTO = True  # mide un paso de entrenamiento con AMP (tiempo y memoria en la T4)
BATCH_ENT, PASOS_ENT = 8, 6
N_FOLDS, C_SONDA, N_BOOT_IC = 5, 0.1, 200
VERIFICAR_IMAGENES = False  # True: verifica tambien la suma de cada imagen (mas lento)

# --- Rutas ---
CORPUS_DRIVE = "/content/drive/MyDrive/tesis_corpus/" + VERSION_CORPUS
CORPUS_LOCAL = "tesis_corpus_" + VERSION_CORPUS
SALIDA = "/content/drive/MyDrive/tesis_modelos/cribado"
PESOS_DIR = "/content/drive/MyDrive/tesis_modelos/pesos"   # pesos descargados una sola vez
''')

md(r"""
## Instalacion e imports
""")

code(r'''
import sys, os
IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    !pip install -q torchxrayvision open_clip_torch
    from google.colab import drive
    drive.mount("/content/drive")
print("Corpus:", CORPUS_DRIVE, "| salida:", SALIDA)
''')

code(r'''
import gc, json, time, zipfile, zlib, subprocess, warnings
import numpy as np
import pandas as pd
from PIL import Image
from tqdm.auto import tqdm
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
for d in (CORPUS_LOCAL, SALIDA, PESOS_DIR):
    os.makedirs(d, exist_ok=True)
if not MODELOS_SIMULADOS:
    import torch
    import torch.nn.functional as F
    from torchvision import models as tv_models
    torch.manual_seed(SEED)
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("Device:", DEVICE, torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
''')

md(r"""
## Catalogo: modelos que pasan al cribado y modelos descartados

Resultado del filtro documental (paso 2). Cada modelo lleva la razon por la que se incluye o se descarta.
""")

code(r'''
# ---------- Catalogo ----------
# clave, modelo, familia, preentrenamiento, dominio, fuente de los pesos, licencia, entrada, lado, razon
_C = [
    ("alexnet", "AlexNet", "CNN clasica", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Fue la mejor en el dataset de Wani y Arora (nuestra prueba externa de rodilla); referencia historica de la transferencia."),
    ("vgg16_bn", "VGG16-BN", "CNN clasica", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Usada en osteoporosis en rodilla y en panoramicas dentales (Lee et al., 2020); figura en el plan de la actividad."),
    ("vgg19_bn", "VGG19-BN", "CNN clasica", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Fue la mejor en osteoporosis de rodilla en 3 clases (IJCIS, 2024)."),
    ("inception_v3", "InceptionV3", "CNN clasica", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Comparada en osteoporosis multirregion; convoluciones multiescala; par ImageNet de RadImageNet-InceptionV3."),
    ("resnet18", "ResNet18", "ResNet", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "ResNet poco profunda, adecuada para datasets chicos; comparada en osteoporosis de rodilla (Sci. Rep., 2025)."),
    ("resnet50", "ResNet50", "ResNet", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Nombrada en la propuesta; la mas usada en osteoporosis (rodilla y mandibula); par ImageNet de RadImageNet y XRV."),
    ("resnet101", "ResNet101", "ResNet", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "ResNet profunda: mide si mas profundidad ayuda con pocos datos."),
    ("resnet34_oai", "ResNet34-OAI", "ResNet", "Radiografias de rodilla OAI (KL y protesis)", "medico", "Zenodo 11479344 (Leung et al., 2020)", "Pesos CC BY 4.0 (codigo AGPL-3.0, no se usa)", "oai", 512,
     "Unico preentrenamiento en radiografias de rodilla; fue el mejor en rodilla en la evidencia previa (registroSeleccionModelos)."),
    ("densenet121", "DenseNet121", "DenseNet", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Nombrada en la propuesta; la mejor en osteoporosis multirregion (2023); par ImageNet de XRV y RadImageNet."),
    ("densenet169", "DenseNet169", "DenseNet", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Arquitectura de referencia en radiografia musculoesqueletica (MURA), cuyos pesos medicos no se publicaron."),
    ("densenet121_xrv", "DenseNet121-XRV", "DenseNet", "Rayos X de torax (8 datasets)", "medico", "torchxrayvision (densenet121-res224-all)", "Apache-2.0", "xrv", 512,
     "Preentrenada en rayos X reales; fue la mejor en mandibula en la evidencia previa."),
    ("resnet50_xrv", "ResNet50-XRV", "ResNet", "Rayos X de torax (8 datasets)", "medico", "torchxrayvision (resnet50-res512-all)", "Apache-2.0", "xrv", 512,
     "Preentrenada en rayos X de forma nativa a 512, nuestra resolucion."),
    ("mobilenet_v3_large", "MobileNetV3-L", "CNN eficiente", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Muy liviana: mide cuanto se pierde con un modelo barato, util con la T4."),
    ("efficientnet_b0", "EfficientNet-B0", "CNN eficiente", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Escalado compuesto con buena relacion exactitud/costo; no hay estudios con ella en osteoporosis de rodilla."),
    ("efficientnet_b3", "EfficientNet-B3", "CNN eficiente", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Version mayor de EfficientNet: mide el efecto del escalado."),
    ("efficientnet_v2_s", "EfficientNetV2-S", "CNN eficiente", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Version mejorada de EfficientNet, de entrenamiento mas rapido."),
    ("regnet_y_3_2gf", "RegNetY-3.2GF", "CNN moderna", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Diseno obtenido por busqueda sistematica de arquitecturas; CNN moderna de costo medio."),
    ("convnext_tiny", "ConvNeXt-T", "CNN moderna", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "CNN moderna que iguala a los transformers usando solo convoluciones."),
    ("resnet50_rin", "RadImageNet-ResNet50", "ResNet", "RadImageNet (TC, RM y ecografia; 1,35 M)", "medico", "GitHub BMEII-AI/RadImageNet", "MIT", "radimagenet", 512,
     "Unico preentrenamiento radiologico amplio publicado; mejora con datasets chicos (Mei et al., 2022); misma arquitectura que ResNet50."),
    ("densenet121_rin", "RadImageNet-DenseNet121", "DenseNet", "RadImageNet (TC, RM y ecografia; 1,35 M)", "medico", "GitHub BMEII-AI/RadImageNet", "MIT", "radimagenet", 512,
     "Preentrenamiento radiologico con la misma arquitectura que DenseNet121: aisla el efecto del preentrenamiento."),
    ("inception_v3_rin", "RadImageNet-InceptionV3", "CNN clasica", "RadImageNet (TC, RM y ecografia; 1,35 M)", "medico", "GitHub BMEII-AI/RadImageNet", "MIT", "radimagenet", 512,
     "Preentrenamiento radiologico con la misma arquitectura que InceptionV3: aisla el efecto del preentrenamiento."),
    ("vit_b_16", "ViT-B/16", "Transformer", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 224,
     "Transformer de referencia: contraste directo con las CNN."),
    ("deit_small", "DeiT-S", "Transformer", "ImageNet-1k", "general", "timm (deit_small_patch16_224.fb_in1k)", "Apache-2.0", "imagenet", 224,
     "Transformer eficiente en datos (entrenado solo con ImageNet-1k) y liviano."),
    ("swin_t", "Swin-T", "Transformer", "ImageNet-1k", "general", "torchvision", "BSD-3 (pesos: terminos de ImageNet)", "imagenet", 512,
     "Transformer jerarquico por ventanas: acepta 512 y capta detalle local."),
    ("dinov2_vits14", "DINOv2 ViT-S/14", "Autosupervisado", "LVD-142M (imagenes naturales)", "general", "facebookresearch/dinov2", "Apache-2.0", "imagenet", 518,
     "Autosupervisado; sus embeddings funcionan bien congelados, incluso en radiologia (arXiv 2312.02366)."),
    ("dinov2_vitb14", "DINOv2 ViT-B/14", "Autosupervisado", "LVD-142M (imagenes naturales)", "general", "facebookresearch/dinov2", "Apache-2.0", "imagenet", 518,
     "Version mayor de DINOv2 y par general de RAD-DINO (misma arquitectura)."),
    ("rad_dino", "RAD-DINO", "Autosupervisado", "Rayos X de torax (883 k)", "medico", "Hugging Face microsoft/rad-dino", "MIT (solo investigacion)", "raddino", 518,
     "Autosupervisado en rayos X (Nature Machine Intelligence, 2025); misma arquitectura que DINOv2 ViT-B/14."),
    ("biomedclip", "BiomedCLIP", "Fundacional medico", "PMC-15M (figuras biomedicas con texto)", "medico", "Hugging Face microsoft/BiomedCLIP", "MIT (solo investigacion)", "clip", 224,
     "Modelo fundacional biomedico de imagen y texto (NEJM AI, 2024); se usa solo su encoder de imagen."),
]
CATALOGO = pd.DataFrame(_C, columns=["clave", "modelo", "familia", "preentrenamiento", "dominio", "fuente", "licencia",
                                     "entrada", "lado", "razon_inclusion"])
SPEC = CATALOGO.set_index("clave").to_dict("index")

DESCARTADOS = pd.DataFrame([
    ("RNN / LSTM", "Secuencial", "Procesan secuencias (texto, series de tiempo); cada caso es una radiografia estatica, sin dimension temporal."),
    ("CNN-LSTM", "Secuencial", "Solo aporta con secuencias de imagenes (video, cortes, seguimiento); no es el caso."),
    ("CNN propia desde cero", "CNN", "No se crean arquitecturas; solo se reutilizan modelos publicados y validados."),
    ("DenseNet169-MURA (Stanford)", "DenseNet", "No hay pesos oficiales publicados, solo replicas de terceros sin respaldo."),
    ("PelviXNet (Cheng et al., 2021)", "CNN", "No se encontraron pesos ni codigo publicos."),
    ("XRay-DINO / RayDINO (Meta)", "Autosupervisado", "Pesos por solicitud, licencia no comercial FAIR y ViT-L de 300 M parametros: no viable en la T4."),
    ("DINOv2 ViT-L / ViT-g", "Autosupervisado", "300 M y 1 100 M parametros: no viables en la T4 a 518."),
    ("MedSAM (encoder)", "Fundacional medico", "Preentrenado para segmentacion, entrada fija de 1024 y unas 20 veces el costo de una ResNet50: inviable de ajustar en la T4."),
    ("ViT con pesos SWAG (torchvision)", "Transformer", "Licencia CC BY-NC y muy pesados; ya esta ViT-B/16 con ImageNet estandar."),
], columns=["modelo", "familia", "razon_descarte"])

CATALOGO.to_csv(os.path.join(SALIDA, "catalogo_modelos.csv"), index=False)
DESCARTADOS.to_csv(os.path.join(SALIDA, "modelos_descartados.csv"), index=False)
CORRER = list(CATALOGO["clave"]) if MODELOS_A_CORRER is None else list(MODELOS_A_CORRER)
assert set(CORRER) <= set(SPEC), set(CORRER) - set(SPEC)
print("%d modelos en el catalogo (%d medicos), %d descartados; en esta sesion: %d" % (
    len(CATALOGO), (CATALOGO["dominio"] == "medico").sum(), len(DESCARTADOS), len(CORRER)))
with pd.option_context("display.width", 200, "display.max_colwidth", 60):
    print(CATALOGO[["clave", "familia", "dominio", "lado"]].to_string(index=False))
''')

md(r"""
## Corpus y muestra del cribado

Se carga con `cargar_corpus.py` (verifica sumas SHA-256 y que no haya fuga). Solo entrenamiento y
validacion; Mendeley rodilla (prueba externa) no entra.
""")

code(r'''
# ---------- Corpus ----------
sys.path.insert(0, CORPUS_DRIVE)
from cargar_corpus import cargar_corpus
CORPUS, INFO = cargar_corpus(CORPUS_DRIVE, verificar_imagenes=VERIFICAR_IMAGENES)
CORPUS["ruta_armonizada"] = CORPUS["ruta_armonizada"].str.replace("\\", "/", regex=False)
print("Corpus", INFO["version"]["version"], "verificado:", len(CORPUS), "imagenes")
for reg in ("rodilla", "cadera", "mandibula"):
    if not os.path.isdir(os.path.join(CORPUS_LOCAL, reg)):
        with zipfile.ZipFile(os.path.join(CORPUS_DRIVE, "corpus_%s.zip" % reg)) as z:
            z.extractall(CORPUS_LOCAL)

TV = CORPUS[CORPUS["particion"].isin(["entrenamiento", "validacion"])]
partes = [TV[TV["tarea"] == t] for t in ("osteoporosis_rodilla", "fractura_fracatlas", "fractura_pelvixnet", "diagnostico_dental")]
kl = TV[TV["tarea"] == "kl_rodilla"]
tam = kl.groupby("grupo_particion").size()
tam = tam.loc[tam.index.to_series().sample(frac=1, random_state=SEED)]
partes.append(kl[kl["grupo_particion"].isin(tam.index[tam.cumsum() <= MAX_KL])])
partes.append(TV[(TV["tarea"] == "sin_etiqueta") & TV["dataset"].isin(["mendeley_cadera", "mendeley_mandibula_seg", "mendeley_panoramica"])])
M = pd.concat(partes).reset_index(drop=True)
M["clave"] = M["dataset"] + "::" + M["path"]
assert M["clave"].is_unique

DIAGNOSTICOS = {"Caries": "caries", "Deep Caries": "caries profunda", "Periapical Lesion": "lesion periapical",
                "Impacted": "diente retenido"}
_diag = M["etiqueta"].fillna("").str.split(";")
OBJETIVOS = [  # (objetivo, region, tipo, filas, etiqueta)
    ("osteoporosis (3 clases)", "rodilla", "senal", M["tarea"] == "osteoporosis_rodilla", M["etiqueta"]),
    ("KL 0-4 (control positivo)", "rodilla", "control", M["tarea"] == "kl_rodilla", M["etiqueta"]),
    ("fractura FracAtlas", "cadera", "senal", M["tarea"] == "fractura_fracatlas", M["etiqueta"]),
    ("PelviXNet (3 clases)", "cadera", "senal", M["tarea"] == "fractura_pelvixnet", M["etiqueta"]),
] + [("DENTEX: " + nombre, "mandibula", "senal", M["tarea"] == "diagnostico_dental",
      _diag.apply(lambda v, d=d: str(d in v))) for d, nombre in DIAGNOSTICOS.items()] + [
    ("huella de origen", reg, "huella", M["region"] == reg, M["dataset"]) for reg in ("rodilla", "cadera", "mandibula")]

print("Muestra del cribado: %d imagenes" % len(M))
print(M.groupby(["region", "dataset", "tarea"]).size().to_string())
print("KL en la submuestra:", M.loc[M["tarea"] == "kl_rodilla", "etiqueta"].value_counts().sort_index().to_dict())
''')

code(r'''
# ---------- Imagen base: cuadrado de LADO px con relleno negro ----------
def cuadrado(u8, lado):
    h, w = u8.shape
    s = lado / max(h, w)
    nw, nh = max(1, round(w * s)), max(1, round(h * s))
    out = np.zeros((lado, lado), np.uint8)
    y0, x0 = (lado - nh) // 2, (lado - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = np.asarray(Image.fromarray(u8).resize((nw, nh), Image.BILINEAR))
    return out


_pb = os.path.join(CORPUS_LOCAL, "base_cribado_%d.npz" % LADO)
BASE = None
if os.path.exists(_pb):
    _d = np.load(_pb, allow_pickle=True)
    if list(_d["claves"]) == list(M["clave"]):
        BASE = _d["base"]
if BASE is None:
    BASE = np.stack([cuadrado(np.asarray(Image.open(os.path.join(CORPUS_LOCAL, r)).convert("L")), LADO)
                     for r in tqdm(M["ruta_armonizada"], desc="imagenes base")])
    np.savez(_pb, base=BASE, claves=np.array(M["clave"]))
print("Base:", BASE.shape, BASE.dtype, "%.2f GB" % (BASE.nbytes / 1e9))
''')

md(r"""
## Modelos

Cada modelo se carga con sus pesos oficiales y sin su capa de clasificacion: la salida es el embedding
(promedio global de la ultima capa convolucional en las CNN; token de clase en los transformers).
""")

code(r'''
# ---------- Entrada de cada modelo ----------
NORMAS = {"imagenet": ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
          "clip": ((0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711)),
          "raddino": ((0.5307, 0.5307, 0.5307), (0.2583, 0.2583, 0.2583))}   # se actualizan al cargar cada modelo


def redimensionar(u8, lado):
    return u8 if u8.shape[0] == lado else np.asarray(Image.fromarray(u8).resize((lado, lado), Image.BILINEAR))


def preprocesado_oai_nativo(u8, lado):
    """Entrada como la del repositorio original del ResNet34-OAI (denizlab/oai-xray-tkr-klg)."""
    a = u8.astype(np.float64)
    lo, hi = np.percentile(a, [5, 99])
    a = np.clip(a, lo, hi)
    a = a - a.mean()
    a = a / max(np.sqrt(10.0 + (a ** 2).mean()), 1e-8)
    a = np.asarray(Image.fromarray(a.astype(np.float32), mode="F").resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    c = int(round(lado * 896 / 1024))
    o = (lado - c) // 2
    return np.repeat(a[None, o:o + c, o:o + c], 3, axis=0)


def entrada(clave, u8):
    e, lado = SPEC[clave]["entrada"], int(SPEC[clave]["lado"])
    if e == "oai":
        return preprocesado_oai_nativo(u8, lado)
    a = redimensionar(u8, lado).astype(np.float32) / 255.0
    if e == "xrv":
        return (a * 2048.0 - 1024.0)[None]
    if e == "radimagenet":
        return np.repeat(((a * 255.0 - 127.5) * 2.0 / 255.0)[None], 3, axis=0)
    media, desv = (np.asarray(v, np.float32)[:, None, None] for v in NORMAS[e])
    return ((np.repeat(a[None], 3, axis=0) - media) / desv).astype(np.float32)
''')

code(r'''
# ---------- Carga de modelos ----------
RIN_DRIVE_ID = "1RHt2GnuOYlc_gcoTETtBDSW73mFyRAtR"     # pesos PyTorch de RadImageNet (README de BMEII-AI/RadImageNet)
OAI_URL = "https://zenodo.org/records/11479344/files/2020_03_DLTLMT_ModelWeights.zip?download=1"

if not MODELOS_SIMULADOS:
    class Envoltura(torch.nn.Module):
        """Devuelve siempre un embedding 2D."""
        def __init__(self, m, modo):
            super().__init__()
            self.m, self.modo = m, modo

        def forward(self, x):
            if self.modo == "gap":            # features convolucionales -> promedio global
                return torch.flatten(F.adaptive_avg_pool2d(self.m.features(x), 1), 1)
            if self.modo == "xrv_densenet":
                return torch.flatten(F.adaptive_avg_pool2d(F.relu(self.m.features(x)), 1), 1)
            if self.modo == "xrv_resnet":
                return self.m.features(x)
            if self.modo == "hf":
                return self.m(pixel_values=x).pooler_output
            out = self.m(x)
            out = out[0] if isinstance(out, (tuple, list)) else out
            return torch.flatten(out, 1)

    def sin_cabeza(arq, m):
        if arq.startswith(("resnet", "inception", "regnet")):
            m.fc = torch.nn.Identity()
        elif arq.startswith(("densenet", "mobilenet", "efficientnet")):
            m.classifier = torch.nn.Identity()
        elif arq.startswith("convnext"):
            m.classifier[2] = torch.nn.Identity()
        elif arq.startswith("swin"):
            m.head = torch.nn.Identity()
        elif arq.startswith("vit"):
            m.heads = torch.nn.Identity()
        return m

    def cargar_oai():
        destino = os.path.join(PESOS_DIR, "resnet34_oai_best_weights.pth")
        if not os.path.exists(destino):
            zp = "2020_03_DLTLMT_ModelWeights.zip"
            if not os.path.exists(zp) or os.path.getsize(zp) < 3_000_000_000:
                subprocess.run(["wget", "-c", "-q", "-O", zp, OAI_URL], check=True)
            with zipfile.ZipFile(zp) as z:
                cand = sorted(x for x in z.namelist() if x.endswith("best_weights.pth"))
                with z.open(cand[0]) as fi, open(destino, "wb") as fo:
                    fo.write(fi.read())

        class MultiOutputKneeModel(torch.nn.Module):
            def __init__(self, core, nf):
                super().__init__()
                self.resnet_model = core
                self.y1o = torch.nn.Linear(nf, 2)
                self.y2o = torch.nn.Linear(nf, 5)

            def forward(self, x):
                m = self.resnet_model
                x = m.maxpool(m.relu(m.bn1(m.conv1(x))))
                x = m.layer4(m.layer3(m.layer2(m.layer1(x))))
                return torch.flatten(F.adaptive_avg_pool2d(x, (1, 1)), 1)

        base = tv_models.resnet34(weights=None)
        nf = base.fc.in_features
        base.fc = torch.nn.Sequential()
        model = MultiOutputKneeModel(base, nf)
        try:
            st = torch.load(destino, map_location="cpu")
        except Exception:
            st = torch.load(destino, map_location="cpu", weights_only=False)
        model.load_state_dict(st)
        return model

    def cargar_radimagenet(arq):
        """Los pesos vienen de un nn.Sequential con los hijos de la red de torchvision ('backbone.<i>....'):
        se mapean los indices a los nombres de los hijos y se exige que cargue todo el extractor."""
        d = os.path.join(PESOS_DIR, "radimagenet")
        os.makedirs(d, exist_ok=True)
        buscar = lambda: [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs if f.endswith((".pt", ".pth"))]
        if not buscar():
            import gdown
            f = gdown.download(id=RIN_DRIVE_ID, output=os.path.join(d, "radimagenet_pytorch"), quiet=False)
            if zipfile.is_zipfile(f):
                with zipfile.ZipFile(f) as z:
                    z.extractall(d)
            elif not f.endswith((".pt", ".pth")):
                os.rename(f, f + ".pt")
        patron = {"resnet50": "resnet50", "densenet121": "densenet121", "inception_v3": "inception"}[arq]
        cand = [p for p in buscar() if patron in os.path.basename(p).lower()]
        assert len(cand) == 1, "pesos RadImageNet de %s: %s (hay %s)" % (arq, cand, buscar())
        st = torch.load(cand[0], map_location="cpu", weights_only=False)
        st = st.state_dict() if isinstance(st, torch.nn.Module) else st.get("state_dict", st)
        st = {k[len("backbone."):] if k.startswith("backbone.") else k: v for k, v in st.items()}
        st = {k[len("module."):] if k.startswith("module.") else k: v for k, v in st.items()}
        variantes = [{}] if arq != "inception_v3" else [{"aux_logits": True, "init_weights": False},
                                                       {"aux_logits": False, "init_weights": False}]
        for kw in variantes:
            m = getattr(tv_models, arq)(weights=None, **kw)
            sd = m.state_dict()
            contenedores = [("", m)] + ([("features.", m.features)] if hasattr(m, "features") else [])
            for prefijo, cont in contenedores:
                hijos = [n for n, _ in cont.named_children()]
                con_param = [n for n, h in cont.named_children() if len(h.state_dict())]
                indices = sorted({int(k.split(".")[0]) for k in st if k.split(".")[0].isdigit()})
                mapeos = [dict(zip(indices, [hijos[i] if i < len(hijos) else None for i in indices])),
                          dict(zip(indices, con_param))]
                for mp in mapeos:
                    if not indices:
                        continue
                    nuevo = {}
                    for k, v in st.items():
                        i, _, resto = k.partition(".")
                        if i.isdigit() and mp.get(int(i)):
                            nuevo[prefijo + mp[int(i)] + "." + resto] = v
                    ok = {k: v for k, v in nuevo.items() if k in sd and sd[k].shape == v.shape}
                    faltan = [k for k in sd if k not in ok and not k.split(".")[0] in ("fc", "classifier", "AuxLogits")]
                    if len(ok) == len(st) and not faltan:
                        m.load_state_dict(ok, strict=False)
                        print("   RadImageNet %s: %d tensores cargados de %s" % (arq, len(ok), os.path.basename(cand[0])))
                        return sin_cabeza(arq, m)
        raise RuntimeError("No se pudieron mapear los pesos RadImageNet de %s (%d tensores, ejemplo %s)" % (arq, len(st), list(st)[:3]))

    def cargar(clave):
        if clave == "resnet34_oai":
            return Envoltura(cargar_oai(), "directo")
        if clave == "densenet121_xrv":
            import torchxrayvision as xrv
            return Envoltura(xrv.models.DenseNet(weights="densenet121-res224-all"), "xrv_densenet")
        if clave == "resnet50_xrv":
            import torchxrayvision as xrv
            return Envoltura(xrv.models.ResNet(weights="resnet50-res512-all"), "xrv_resnet")
        if clave.endswith("_rin"):
            return Envoltura(cargar_radimagenet(clave[:-4]), "directo")
        if clave in ("alexnet", "vgg16_bn", "vgg19_bn"):
            return Envoltura(getattr(tv_models, clave)(weights="DEFAULT"), "gap")
        if clave == "deit_small":
            import timm
            return Envoltura(timm.create_model("deit_small_patch16_224.fb_in1k", pretrained=True, num_classes=0), "directo")
        if clave.startswith("dinov2"):
            return Envoltura(torch.hub.load("facebookresearch/dinov2", clave), "directo")
        if clave == "rad_dino":
            from transformers import AutoModel, AutoImageProcessor
            proc = AutoImageProcessor.from_pretrained("microsoft/rad-dino")
            NORMAS["raddino"] = (tuple(proc.image_mean), tuple(proc.image_std))
            return Envoltura(AutoModel.from_pretrained("microsoft/rad-dino"), "hf")
        if clave == "biomedclip":
            import open_clip
            m, _, _ = open_clip.create_model_and_transforms("hf-hub:microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224")
            cfg = getattr(m.visual, "preprocess_cfg", {}) or {}
            if "mean" in cfg and "std" in cfg:
                NORMAS["clip"] = (tuple(cfg["mean"]), tuple(cfg["std"]))
            return Envoltura(m.visual, "directo")
        return Envoltura(sin_cabeza(clave, getattr(tv_models, clave)(weights="DEFAULT")), "directo")
print("Cargadores listos", "(simulados)" if MODELOS_SIMULADOS else "")
''')

md(r"""
## Embeddings y costo de cada modelo

Se guardan en `SALIDA/emb__<clave>.npz` y `SALIDA/costo__<clave>.json`. Un modelo que falle al cargar se
registra en `errores` y el cribado sigue con los demas.
""")

code(r'''
# ---------- Embeddings y costo ----------
BATCH_INF = {"vgg16_bn": 16, "vgg19_bn": 16, "dinov2_vitb14": 16, "rad_dino": 16}   # el resto: 32


def ruta_emb(clave):
    return os.path.join(SALIDA, "emb__%s.npz" % clave)


def emb_valido(clave):
    p = ruta_emb(clave)
    if not os.path.exists(p):
        return False
    return list(np.load(p, allow_pickle=True)["claves"]) == list(M["clave"])


def lote_tensor(clave, idx):
    return torch.from_numpy(np.stack([entrada(clave, BASE[i]) for i in idx])).float().to(DEVICE)


def medir_entrenamiento(m, clave):
    """Pasos de entrenamiento con AMP sobre un lote de BATCH_ENT imagenes (solo para medir tiempo y memoria;
    el modelo se descarta despues)."""
    m.train()
    for p in m.parameters():
        p.requires_grad_(True)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-5)
    scaler = torch.cuda.amp.GradScaler()
    x = lote_tensor(clave, [i % len(M) for i in range(BATCH_ENT)])
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    tiempos = []
    try:
        for _ in range(PASOS_ENT):
            torch.cuda.synchronize()
            t = time.time()
            with torch.autocast("cuda", dtype=torch.float16):
                perdida = m(x).float().pow(2).mean()
            opt.zero_grad(set_to_none=True)
            scaler.scale(perdida).backward()
            scaler.step(opt)
            scaler.update()
            torch.cuda.synchronize()
            tiempos.append(time.time() - t)
        s_img = float(np.median(tiempos[1:])) / BATCH_ENT
        return {"ent_cabe_t4": True, "ent_vram_gb": torch.cuda.max_memory_allocated() / 1e9, "ent_s_por_img": s_img,
                "ent_min_epoca_kl": s_img * 5778 / 60, "ent_min_epoca_osteo": s_img * 986 / 60}
    except torch.cuda.OutOfMemoryError:
        return {"ent_cabe_t4": False, "ent_vram_gb": np.nan, "ent_s_por_img": np.nan,
                "ent_min_epoca_kl": np.nan, "ent_min_epoca_osteo": np.nan}
    finally:
        del opt
        m.eval()
        torch.cuda.empty_cache()


def gflops(m, clave):
    try:
        from torch.utils.flop_counter import FlopCounterMode
        with torch.no_grad(), FlopCounterMode(display=False) as fc:
            m(lote_tensor(clave, [0]))
        return fc.get_total_flops() / 2e9          # multiplicacion-suma, como torchvision
    except Exception as e:
        print("   GFLOPs no medidos:", repr(e)[:120])
        return np.nan


def procesar(clave):
    if emb_valido(clave):
        return "en cache"
    if MODELOS_SIMULADOS:
        rng = np.random.default_rng(zlib.crc32(clave.encode()))
        P = rng.normal(size=(16 * 16, 24))
        x = np.stack([np.asarray(Image.fromarray(BASE[i]).resize((16, 16)), np.float32).ravel() / 255 for i in range(len(M))])
        X = np.maximum(x @ P, 0) + rng.normal(scale=0.5, size=(len(M), 24))
        costo = {"parametros_M": np.nan, "gflops": np.nan, "img_s": np.nan, "vram_inf_gb": np.nan, "ent_cabe_t4": True,
                 "ent_vram_gb": np.nan, "ent_s_por_img": np.nan, "ent_min_epoca_kl": np.nan, "ent_min_epoca_osteo": np.nan}
    else:
        m = cargar(clave).eval().to(DEVICE)
        bs = BATCH_INF.get(clave, 32)
        X, t_inf = [], 0.0
        torch.cuda.reset_peak_memory_stats()
        for k in tqdm(range(0, len(M), bs), desc=clave, leave=False):
            x = lote_tensor(clave, range(k, min(k + bs, len(M))))
            torch.cuda.synchronize()
            t = time.time()
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
                f = m(x)
            torch.cuda.synchronize()
            t_inf += time.time() - t
            X.append(f.float().cpu().numpy())
        X = np.concatenate(X)
        costo = {"parametros_M": sum(p.numel() for p in m.parameters()) / 1e6, "gflops": gflops(m, clave),
                 "img_s": len(M) / t_inf, "vram_inf_gb": torch.cuda.max_memory_allocated() / 1e9}
        costo.update(medir_entrenamiento(m, clave) if MEDIR_ENTRENAMIENTO else {})
        del m
        gc.collect()
        torch.cuda.empty_cache()
    assert X.ndim == 2 and len(X) == len(M) and np.isfinite(X).all(), (clave, X.shape)
    np.savez_compressed(ruta_emb(clave), X=X.astype(np.float32), claves=np.array(M["clave"]))
    with open(os.path.join(SALIDA, "costo__%s.json" % clave), "w", encoding="utf-8") as f:
        json.dump({"clave": clave, "dim": int(X.shape[1]), **{k: (None if pd.isna(v) else v) for k, v in costo.items()}}, f, indent=1)
    return "dim %d" % X.shape[1]


errores = {}
for clave in CORRER:
    t0 = time.time()
    try:
        estado = procesar(clave)
        print("%-20s %-12s (%.0f s)" % (clave, estado, time.time() - t0))
    except Exception as e:
        errores[clave] = repr(e)
        print("%-20s ERROR: %s" % (clave, repr(e)[:300]))
        if not MODELOS_SIMULADOS:
            gc.collect()
            torch.cuda.empty_cache()
LISTOS = [c for c in CATALOGO["clave"] if emb_valido(c)]
print("\nCon embeddings: %d de %d | errores en esta sesion: %s" % (len(LISTOS), len(CATALOGO), errores or "ninguno"))
print("Faltan:", [c for c in CATALOGO["clave"] if c not in LISTOS] or "ninguno")
''')

md(r"""
## Sondas

Regresion logistica sobre los embeddings (normalizados), con validacion cruzada agrupada y pesos por
clase. Exactitud balanceada con IC95 por bootstrap de grupos; AUC (macro, uno contra el resto) con las
probabilidades fuera de la particion. **Ganancia** = (exactitud - azar) / (1 - azar): 0 es azar y 1 es
perfecto, comparable entre tareas con distinto numero de clases.
""")

code(r'''
# ---------- Sondas ----------
def l2(X):
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


def ic_por_grupos(y, pred, grupos, n_boot=N_BOOT_IC, seed=SEED):
    _, inv = np.unique(grupos, return_inverse=True)
    orden = np.argsort(inv, kind="stable")
    miembros = np.split(orden, np.cumsum(np.bincount(inv))[:-1])
    r = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = np.concatenate([miembros[k] for k in r.integers(0, len(miembros), len(miembros))])
        if len(np.unique(y[idx])) > 1:
            vals.append(balanced_accuracy_score(y[idx], pred[idx]))
    return (float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))) if vals else (np.nan, np.nan)


def sonda(X, y, grupos):
    y, grupos = np.asarray(y).astype(str), np.asarray(grupos).astype(str)
    clases = np.unique(y)
    if len(clases) < 2 or min(len(set(grupos[y == c])) for c in clases) < N_FOLDS:
        return None
    pred = np.empty(len(y), dtype=object)
    proba = np.zeros((len(y), len(clases)))
    for tr, te in StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED).split(X, y, grupos):
        m = make_pipeline(StandardScaler(), LogisticRegression(C=C_SONDA, max_iter=3000, class_weight="balanced"))
        m.fit(X[tr], y[tr])
        pred[te] = m.predict(X[te])
        proba[np.ix_(te, np.searchsorted(clases, m.classes_))] = m.predict_proba(X[te])
    pred = pred.astype(str)
    try:
        auc = roc_auc_score(y, proba[:, 1]) if len(clases) == 2 else roc_auc_score(y, proba, multi_class="ovr", average="macro", labels=clases)
    except ValueError:
        auc = np.nan
    exact = float(balanced_accuracy_score(y, pred))
    lo, hi = ic_por_grupos(y, pred, grupos)
    azar = 1 / len(clases)
    return {"n": len(y), "clases": len(clases), "azar": azar, "exactitud": exact, "ic_inf": lo, "ic_sup": hi,
            "auc": float(auc), "ganancia": (exact - azar) / (1 - azar)}


FILAS = []
G = M["grupo_particion"].values
for clave in tqdm(LISTOS, desc="sondas"):
    X = l2(np.load(ruta_emb(clave))["X"])
    for objetivo, reg, tipo, filas, y in OBJETIVOS:
        ok = (filas & y.notna()).values
        s = sonda(X[ok], y.values[ok], G[ok])
        if s:
            FILAS.append({"clave": clave, "region": reg, "tipo": tipo, "objetivo": objetivo, **s})
T = pd.DataFrame(FILAS)
T.to_csv(os.path.join(SALIDA, "cribado_resultados.csv"), index=False)
print("Sondas:", len(T), "| objetivos sin evaluar (pocos grupos por clase):",
      sorted({o[0] for o in OBJETIVOS} - set(T["objetivo"])) or "ninguno")
''')

md(r"""
## Resumen por modelo

- **Rodilla**: ganancia en osteoporosis (la tarea principal de la tesis). **KL**: el control positivo.
- **Cadera** y **mandibula**: ganancia media de sus tareas.
- **Huella**: exactitud balanceada al adivinar el dataset de origen en cada region (menos es mejor).
""")

code(r'''
# ---------- Resumen ----------
def g(objetivos, col="ganancia"):
    return T[T["objetivo"].isin(objetivos)].groupby("clave")[col].mean()


COSTO = pd.DataFrame([json.load(open(os.path.join(SALIDA, "costo__%s.json" % c), encoding="utf-8")) for c in LISTOS]).set_index("clave")
R = pd.DataFrame({
    "rodilla_osteoporosis": g(["osteoporosis (3 clases)"]),
    "rodilla_auc": g(["osteoporosis (3 clases)"], "auc"),
    "control_kl": g(["KL 0-4 (control positivo)"]),
    "cadera": g(["fractura FracAtlas", "PelviXNet (3 clases)"]),
    "mandibula": g(["DENTEX: " + n for n in DIAGNOSTICOS.values()]),
    "huella_rodilla": T[(T["tipo"] == "huella") & (T["region"] == "rodilla")].set_index("clave")["exactitud"],
    "huella_cadera": T[(T["tipo"] == "huella") & (T["region"] == "cadera")].set_index("clave")["exactitud"],
    "huella_mandibula": T[(T["tipo"] == "huella") & (T["region"] == "mandibula")].set_index("clave")["exactitud"],
})
R["senal_media"] = R[["rodilla_osteoporosis", "cadera", "mandibula"]].mean(axis=1)
R = CATALOGO.set_index("clave")[["modelo", "familia", "dominio", "lado"]].join(R, how="inner").join(
    COSTO[["dim", "parametros_M", "gflops", "img_s", "ent_cabe_t4", "ent_vram_gb", "ent_min_epoca_kl"]])
R = R.sort_values("rodilla_osteoporosis", ascending=False)
R.to_csv(os.path.join(SALIDA, "cribado_resumen.csv"))
with pd.option_context("display.width", 260, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
    print(R.drop(columns=["lado"]).to_string())
''')

code(r'''
# ---------- Detalle por tarea (exactitud balanceada [IC95] | AUC) ----------
D = T[T["tipo"] != "huella"].copy()
D["celda"] = D.apply(lambda r: "%.3f [%.2f-%.2f] | %.3f" % (r["exactitud"], r["ic_inf"], r["ic_sup"], r["auc"]), axis=1)
with pd.option_context("display.width", 300, "display.max_columns", 30, "display.max_colwidth", 30):
    print(D.pivot(index="clave", columns="objetivo", values="celda").reindex(R.index).to_string())
''')

md(r"""
## Figuras
""")

code(r'''
# ---------- Figuras ----------
NOMBRE = CATALOGO.set_index("clave")["modelo"].to_dict()
COLOR = {"general": "#1f5aa6", "medico": "#d1495b"}
MARCA = {"general": "o", "medico": "s"}

# Mapa de ganancias por modelo y tarea
cols = ["osteoporosis (3 clases)", "KL 0-4 (control positivo)", "fractura FracAtlas", "PelviXNet (3 clases)"] + \
       ["DENTEX: " + n for n in DIAGNOSTICOS.values()]
H = T[T["tipo"] != "huella"].pivot(index="clave", columns="objetivo", values="ganancia").reindex(index=R.index, columns=cols)
fig, ax = plt.subplots(figsize=(10, 0.32 * len(H) + 1.8))
im = ax.imshow(H.values.astype(float), cmap="Blues", vmin=0, vmax=max(0.6, float(np.nanmax(H.values))), aspect="auto")
for i in range(H.shape[0]):
    for j in range(H.shape[1]):
        v = H.values[i, j]
        if pd.notna(v):
            ax.text(j, i, "%.2f" % v, ha="center", va="center", fontsize=6.5,
                    color="white" if v > 0.45 * im.norm.vmax else "#222222")
ax.set_xticks(range(len(cols)))
ax.set_xticklabels([c.replace("DENTEX: ", "DENTEX:\n").replace(" (", "\n(") for c in cols], fontsize=7)
ax.set_yticks(range(len(H)))
ax.set_yticklabels(["%s%s" % (NOMBRE[c], " *" if R.loc[c, "dominio"] == "medico" else "") for c in H.index], fontsize=7)
ax.set_title("Ganancia sobre el azar de la sonda lineal por modelo y tarea (* preentrenamiento medico)", fontsize=9)
fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02).ax.tick_params(labelsize=7)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "cribado_mapa.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()

# Senal frente a huella por region
pares = [("rodilla_osteoporosis", "huella_rodilla", "Rodilla (osteoporosis)"), ("cadera", "huella_cadera", "Cadera"),
         ("mandibula", "huella_mandibula", "Mandibula")]
fig, axs = plt.subplots(1, 3, figsize=(15, 4.8))
for ax, (cs, ch, titulo) in zip(axs, pares):
    for dom in ("general", "medico"):
        u = R[R["dominio"] == dom]
        ax.scatter(u[ch], u[cs], s=34, c=COLOR[dom], marker=MARCA[dom], edgecolor="white", linewidth=0.8,
                   label="preentrenamiento %s" % ("medico" if dom == "medico" else "general"), zorder=3)
    for c in R[cs].nlargest(5).index:
        ax.annotate(NOMBRE[c], (R.loc[c, ch], R.loc[c, cs]), fontsize=6.5, xytext=(4, 2), textcoords="offset points", color="#222222")
    ax.set_xlabel("Huella de origen (exactitud balanceada; menos es mejor)", fontsize=8)
    ax.set_ylabel("Ganancia sobre el azar", fontsize=8)
    ax.set_title(titulo, fontsize=9)
    ax.grid(alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=7)
axs[0].legend(fontsize=7, frameon=False, loc="lower left")
fig.suptitle("Senal de la tarea frente a huella de origen (sondas lineales sobre modelos congelados)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, "cribado_senal_huella.png"), dpi=150, bbox_inches="tight", facecolor="white")
plt.show()
print("Guardado en", SALIDA, ": catalogo_modelos.csv, modelos_descartados.csv, cribado_resultados.csv, cribado_resumen.csv y figuras")
''')


code(r'''
# ---------- Preentrenamiento general frente a medico con la misma arquitectura ----------
PARES = [("ResNet50", ["resnet50", "resnet50_rin", "resnet50_xrv"]),
         ("DenseNet121", ["densenet121", "densenet121_rin", "densenet121_xrv"]),
         ("InceptionV3", ["inception_v3", "inception_v3_rin"]),
         ("ViT-B/14", ["dinov2_vitb14", "rad_dino"])]
PREENT = {"resnet50": "ImageNet", "densenet121": "ImageNet", "inception_v3": "ImageNet", "dinov2_vitb14": "DINOv2 (natural)",
          "resnet50_rin": "RadImageNet", "densenet121_rin": "RadImageNet", "inception_v3_rin": "RadImageNet",
          "resnet50_xrv": "Rayos X de torax", "densenet121_xrv": "Rayos X de torax", "rad_dino": "RAD-DINO (rayos X)"}
PANELES = [("osteoporosis (3 clases)", 1 / 3), ("KL 0-4 (control positivo)", 0.2), ("fractura FracAtlas", 0.5),
           ("DENTEX: diente retenido", 0.5)]
filas = []
for arq, claves in PARES:
    for c in claves:
        filas.append((arq, c))
    filas.append(None)
filas = filas[:-1]
ypos = {f: i for i, f in enumerate(filas) if f}
fig, axs = plt.subplots(1, len(PANELES), figsize=(13, 0.34 * len(filas) + 1.4), sharey=True)
for ax, (obj, azar) in zip(axs, PANELES):
    u = T[T["objetivo"] == obj].set_index("clave")
    for (arq, c), y in ypos.items():
        dom = "general" if PREENT[c] in ("ImageNet", "DINOv2 (natural)") else "medico"
        r = u.loc[c]
        ax.errorbar(r["exactitud"], y, xerr=[[r["exactitud"] - r["ic_inf"]], [r["ic_sup"] - r["exactitud"]]],
                    fmt=MARCA[dom], ms=6, color=COLOR[dom], mec="white", mew=0.8, capsize=2, lw=1.2)
    ax.axvline(azar, color="#888888", ls="--", lw=0.8)
    ax.set_title(obj, fontsize=9)
    ax.set_xlabel("Exactitud balanceada (IC95)", fontsize=8)
    ax.grid(axis="x", alpha=0.25, linewidth=0.5)
    ax.tick_params(labelsize=7)
axs[0].set_yticks(list(ypos.values()))
axs[0].set_yticklabels(["%s · %s" % (arq, PREENT[c]) for (arq, c) in ypos], fontsize=7.5)
axs[0].invert_yaxis()
h = [plt.Line2D([], [], marker="o", ls="", color=COLOR["general"], label="preentrenamiento general"),
     plt.Line2D([], [], marker="s", ls="", color=COLOR["medico"], label="preentrenamiento medico"),
     plt.Line2D([], [], ls="--", color="#888888", lw=0.8, label="azar")]
fig.legend(handles=h, fontsize=7.5, frameon=False, loc="lower center", ncol=3, bbox_to_anchor=(0.58, -0.01))
fig.suptitle("Misma arquitectura, distinto preentrenamiento: sondas lineales sobre modelos congelados", fontsize=10)
fig.subplots_adjust(left=0.17, right=0.99, top=0.88, bottom=0.2, wspace=0.12)
fig.savefig(os.path.join(SALIDA, "cribado_preentrenamiento.png"), dpi=150, bbox_inches="tight", facecolor="white")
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
