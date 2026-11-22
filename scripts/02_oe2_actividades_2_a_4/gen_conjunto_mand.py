"""Crea analisisExploratorioMandibulaConjunto.ipynb copiando el conjunto de cadera (ya validado) y
cambiando los datasets y los textos. No toca el notebook de cadera."""
import json, sys, copy, uuid, re
sys.stdout.reconfigure(encoding="utf-8")
nb = copy.deepcopy(json.load(open("analisisExploratorioCaderaConjunto.ipynb", encoding="utf-8")))


def src(c):
    return "".join(c["source"])


def to_lines(t):
    L = t.split("\n")
    return [l + "\n" for l in L[:-1]] + [L[-1]]


MD0 = r'''# Analisis exploratorio conjunto de mandibula — huella de origen entre datasets

**Objetivo especifico 2 · Fase 1 (Comprension de los datos) · Actividad 3 — Analisis
exploratorio de la senal diagnostica y de los factores de confusion.**

Los tres notebooks de mandibula miden la huella de adquisicion **dentro** de cada dataset. Este mide
la huella **entre** datasets: si una sonda lineal puede adivinar **de cual de las tres fuentes viene
cada panoramica** (Mendeley hxt48yk462, Mendeley 73n3kz2k4k o DENTEX). Es la firma de origen que la
armonizacion de la Fase 2 tiene que reducir.

A diferencia de cadera, las tres fuentes muestran el **mismo encuadre** (radiografia panoramica
completa), asi que la huella de origen aqui se acerca mas a la del **equipo y el protocolo**
(Iran; Tunez, con dos equipos; y tres instituciones en DENTEX). La sonda de **atajo** (solo
tamano, forma, brillo y contraste, sin la imagen) separa cuanto de la fuente se adivina sin mirar
la anatomia.

**Requisito:** haber corrido `analisisExploratorioDatasetMandibula1-3.ipynb` (dejan los embeddings
en Drive). No necesita GPU ni imagenes: lee los embeddings del cache y los indices auditados.

**Salida:** `sondas__mandibula_conjunto.csv`, que lee tambien `registroSeleccionModelos.ipynb`.'''

nb["cells"][0]["source"] = to_lines(MD0)
for c in nb["cells"]:
    s = src(c)
    s = s.replace('DATASETS = ["fracatlas_cadera", "mendeley_cadera", "pelvixnet_cadera"]',
                  'DATASETS = ["mendeley_mandibula_seg", "mendeley_panoramica", "dentex_mandibula"]')
    s = s.replace('NOMBRE_CORTO = {"fracatlas_cadera": "FracAtlas", "mendeley_cadera": "Mendeley", "pelvixnet_cadera": "PelviXNet"}',
                  'NOMBRE_CORTO = {"mendeley_mandibula_seg": "Mendeley-seg", "mendeley_panoramica": "Mendeley-pan", "dentex_mandibula": "DENTEX"}')
    s = s.replace('SALIDA_ID = "cadera_conjunto"', 'SALIDA_ID = "mandibula_conjunto"')
    s = s.replace("TRES DATASETS DE CADERA", "TRES DATASETS DE MANDIBULA")
    s = s.replace("t-SNE de los tres datasets de cadera", "t-SNE de los tres datasets de mandibula")
    s = s.replace("(dataset, ruta)", "(dataset, ruta)")
    c["source"] = to_lines(s)
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
    c["id"] = uuid.uuid4().hex[:12]
restos = [n for n, c in enumerate(nb["cells"]) if re.search(r"cadera|FracAtlas|PelviXNet", src(c), re.I)]
open("analisisExploratorioMandibulaConjunto.ipynb", "w", encoding="utf-8", newline="\n").write(
    json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print("analisisExploratorioMandibulaConjunto.ipynb creado | celdas que aun mencionan cadera:", restos)
