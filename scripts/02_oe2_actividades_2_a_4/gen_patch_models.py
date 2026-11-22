import sys
sys.stdout.reconfigure(encoding="utf-8")
p = "gen_cadera.py"
s = open(p, encoding="utf-8").read()

# 1) configuracion de modelos
old_cfg = s[s.index("# --- Modelos ---\n# No existe un modelo publico"):s.index("BATCH_SIZE = 16\n") + len("BATCH_SIZE = 16\n")]
new_cfg = '''# --- Modelos (los mismos dos que en rodilla, para que las regiones sean comparables) ---
# No hay un modelo publico entrenado en radiografias de cadera con pesos descargables. Se usa:
#   - ResNet34-OAI: entrenado en radiografias de RODILLA (estudio OAI). Es un modelo
#     musculoesqueletico de otra region: mide cuanto transfiere un modelo oseo entre regiones.
#     Se usa con su preprocesado nativo a 512 px, la mejor variante en rodilla.
#   - DenseNet121-XRay: entrenado en radiografias de torax (NIH). Generalista de rayos X.
USE_OAI_KNEE = True      # descarga 3.3 GB la primera vez
OAI_LADO = 512
USE_XRV_DENSENET = True
XRV_INPUT_SIZE = 224
BATCH_SIZE = 8
'''
s = s.replace(old_cfg, new_cfg)
s = s.replace('HARMONIZATIONS_OAI = HARMONIZATIONS   # sin uso en cadera (no hay modelo OAI); se deja por compatibilidad',
              'HARMONIZATIONS_OAI = HARMONIZATIONS   # el OAI se evalua con todas (los datasets de cadera son chicos)')

# 2) celda de modelos: clase + carga del OAI de la plantilla, y registro nuevo
a = s.index("MODELS_CELL = r'''")
b = s.index("'''", a + len("MODELS_CELL = r'''")) + 3
s = s[:a] + '''OAI_REG = r\'\'\'MODELS = {}

if CACHE_ONLY:
    print("[CACHE_ONLY] Carga de modelos omitida: los embeddings ya estan en el cache.")
else:
    if USE_OAI_KNEE:
        try:
            m, wp = load_oai_model()
            # Solo el preprocesado nativo (percentiles 5-99, contraste global, recorte 896/1024,
            # sin ImageNet), que fue el mejor en rodilla.
            MODELS["ResNet34-OAI-Knee-nativo%d" % OAI_LADO] = {"model": m, "kind": "oai_nativo", "size": OAI_LADO}
            print("ResNet34-OAI-Knee cargado desde:", wp)
        except Exception as e:
            print("No se pudo cargar el modelo OAI:", e)

    if USE_XRV_DENSENET:
        try:
            import torchxrayvision as xrv
            m = xrv.models.DenseNet(weights="densenet121-res224-nih").eval().to(DEVICE)
            MODELS["DenseNet121-XRay"] = {"model": m, "kind": "xrv", "size": XRV_INPUT_SIZE}
            print("DenseNet121-XRay cargado.")
        except Exception as e:
            print("No se pudo cargar el DenseNet de torchxrayvision:", e)

    if not MODELS:
        raise RuntimeError("Ningun modelo se pudo cargar. No se puede continuar.")
    print("\nModelos disponibles:", list(MODELS.keys()))\'\'\'''' + s[b:]

# usar la clase y la carga del OAI de la plantilla
s = s.replace('''    setc(cells, find(cells, lambda s: s.startswith("class MultiOutputKneeModel"), "modelos"), MODELS_CELL)''',
              '''    k = find(cells, lambda s: s.startswith("class MultiOutputKneeModel"), "modelos")
    base_oai = src(cells[k])
    setc(cells, k, base_oai[:base_oai.index("MODELS = {}")] + OAI_REG)''')

# 3) quitar los ajustes de ResNet50-ImageNet
s = s.replace('''    rep(cells, '        if self.kind == "oai":\n', '        if self.kind in ("oai", "imagenet"):\n', "dataset kind")
    rep(cells, '        if kind.startswith("oai"):\n', '        if kind.startswith("oai") or kind == "imagenet":\n', "extract kind")
''', '')

# 4) textos
md_a = s.index("MODELS_MD = r'''")
md_b = s.index("'''", md_a + len("MODELS_MD = r'''")) + 3
s = s[:md_a] + """MODELS_MD = r'''## FASE 1b — Modelos extractores de embeddings

Son los mismos dos modelos del analisis de rodilla, para que las regiones sean comparables. No
existe un modelo publico entrenado en radiografias de cadera con pesos descargables.

- **ResNet34-OAI-Knee** (repositorio `denizlab/oai-xray-tkr-klg`): entrenado en radiografias de
  **rodilla** del estudio OAI. Es un modelo **musculoesqueletico de otra region**: sirve para medir
  cuanto transfiere a la cadera un modelo entrenado en hueso. Se usa con su preprocesado nativo
  (percentiles 5-99, normalizacion de contraste global, recorte central 896/1024, sin ImageNet) a
  512 px, la variante que mejor funciono en rodilla.
- **DenseNet121-XRay** (torchxrayvision): entrenado en radiografias de **torax** (NIH). Generalista
  de rayos X.'''""" + s[md_b:]
assert "USE_RESNET50_IMAGENET" not in s and "imagenet\\"" not in s
open(p, "w", encoding="utf-8").write(s)
print("generador actualizado")
