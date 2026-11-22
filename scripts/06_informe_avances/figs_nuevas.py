"""Figuras nuevas del informe de avances (diagramas y embudos)."""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "Arial", "font.size": 10})
TXT, TXT2 = "#0b0b0b", "#52514e"
AZUL, AZUL_C = "#2a78d6", "#cde2fb"
NAR, NAR_C = "#eb6834", "#fbd9c8"
AQUA, AQUA_C = "#1baf7a", "#c9eedf"
GRIS = "#8a8984"


def caja(ax, x, y, w, h, texto, borde=AZUL, fondo=AZUL_C, fs=9.5, peso="normal", estilo="-"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", lw=1.4,
                       ec=borde, fc=fondo, ls=estilo)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=fs, color=TXT,
            fontweight=peso, linespacing=1.25)


def flecha(ax, x1, y1, x2, y2, color=TXT2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.3, shrinkA=0, shrinkB=0))


def nota(ax, x, y, t, ha="center", fs=8.3):
    ax.text(x, y, t, ha=ha, va="center", fontsize=fs, color=TXT2, linespacing=1.2)


def lienzo(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def guardar(fig, nombre):
    fig.savefig(os.path.join(OUT, nombre), dpi=200, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)


def fila(ax, textos, y, h, x0=0.01, paso=0.198, w=0.172, fs=9, colores=None, estilos=None, pesos="normal"):
    for i, t in enumerate(textos):
        x = x0 + i * paso
        b, f = (colores[i] if colores else (AZUL, AZUL_C))
        caja(ax, x, y, w, h, t, borde=b, fondo=f, fs=fs, estilo=(estilos[i] if estilos else "-"), peso=pesos)
        if i < len(textos) - 1:
            flecha(ax, x + w, y + h / 2, x + paso, y + h / 2)


# 1. CRISP-DM y objetivos
fig, ax = lienzo(10, 3.4)
fases = ["Comprensión\ndel negocio", "Comprensión\nde los datos", "Preparación\nde los datos", "Modelado", "Evaluación", "Explicabilidad\n(XAI)"]
oes = ["OE1", "OE2 · Fase 1", "OE2 · Fase 2", "OE2 · Fase 3", "OE3", "OE4"]
hecho = [True] * 4 + [False] * 2
fila(ax, fases, 0.36, 0.34, x0=0.005, paso=0.166, w=0.14, fs=9.5,
     colores=[(AZUL, AZUL_C) if h else (GRIS, "white") for h in hecho],
     estilos=["-" if h else "--" for h in hecho], pesos="bold")
for i, (o, h) in enumerate(zip(oes, hecho)):
    x = 0.005 + i * 0.166 + 0.07
    ax.text(x, 0.28, o, ha="center", fontsize=9.5, color=TXT)
    ax.text(x, 0.19, "completado" if h else "pendiente", ha="center", fontsize=8.5, color=TXT2, style="italic")
ax.annotate("", xy=(0.075, 0.72), xytext=(0.74, 0.72),
            arrowprops=dict(arrowstyle="-|>", color=TXT2, lw=1.1, ls="--", connectionstyle="arc3,rad=0.10"))
nota(ax, 0.41, 0.97, "Iteración: lo encontrado en los datos ajustó el enfoque del estudio (tareas por región)", fs=8.5)
nota(ax, 0.5, 0.05, "Recuadro continuo: fase completada en este informe · recuadro discontinuo: fase prevista (OE3 y OE4)", fs=8)
guardar(fig, "n01_crisp.png")

# 2. Proceso diagnóstico y limitaciones
fig, ax = lienzo(10, 4.0)
pasos = ["Persona con riesgo\n(edad, menopausia)\no fractura por\nfragilidad", "Consulta con\nmedicina general",
         "Solicitud de\nestudio:\nDXA o radiografía", "Lectura de la\nimagen por el\nradiólogo", "Diagnóstico\nconfirmado o\nsubdiagnóstico"]
fila(ax, pasos, 0.60, 0.34, fs=9)
lim = [(1, "Oportunidad", "barreras de tiempo,\ncosto y prioridad\nen la consulta"),
       (2, "Oportunidad", "DXA poco disponible;\nla guía nacional\nprevé alternativas"),
       (3, "Consistencia y\nprecisión", "variación entre\nobservadores; carga\nlaboral y fatiga"),
       (4, "Oportunidad", "fracturas vertebrales\ninadvertidas; baja\nprevalencia registrada")]
for i, dim, t in lim:
    x = 0.01 + i * 0.198
    caja(ax, x, 0.02, 0.172, 0.38, "", borde=NAR, fondo=NAR_C)
    ax.text(x + 0.086, 0.31, dim, ha="center", va="center", fontsize=9, fontweight="bold", color=TXT)
    ax.text(x + 0.086, 0.13, t, ha="center", va="center", fontsize=8.3, color=TXT, linespacing=1.2)
    flecha(ax, x + 0.086, 0.40, x + 0.086, 0.60, color=NAR)
nota(ax, 0.096, 0.21, "Recuadros naranja:\nlimitación documentada\ny dimensión que\nafecta", fs=8.5)
guardar(fig, "n02_proceso.png")

# 3. Nivel 0
fig, ax = lienzo(10, 3.8)
caja(ax, 0.37, 0.28, 0.26, 0.44, "0\nSistema de detección de\nhallazgos radiográficos\nasociados a osteoporosis\n(modelos armonizados)",
     peso="bold", fs=10)
caja(ax, 0.0, 0.66, 0.23, 0.30, "Repositorios públicos de\nradiografías (10 datasets:\nrodilla, cadera y\nmandíbula)", borde=AQUA, fondo=AQUA_C, fs=9)
caja(ax, 0.0, 0.04, 0.23, 0.30, "Radiografía nueva\n+ región examinada\n(rodilla, cadera o\nmandíbula)", borde=AQUA, fondo=AQUA_C, fs=9)
caja(ax, 0.77, 0.66, 0.23, 0.30, "Especialistas\n(comparación, OE3)", borde=AQUA, fondo=AQUA_C, fs=9)
caja(ax, 0.77, 0.04, 0.23, 0.30, "Análisis de\nexplicabilidad (OE4)", borde=AQUA, fondo=AQUA_C, fs=9)
flecha(ax, 0.23, 0.78, 0.37, 0.62); nota(ax, 0.30, 0.90, "imágenes y\netiquetas")
flecha(ax, 0.23, 0.22, 0.37, 0.38); nota(ax, 0.30, 0.10, "imagen y\nregión")
flecha(ax, 0.63, 0.62, 0.77, 0.78); nota(ax, 0.70, 0.90, "hallazgo o normal\n+ probabilidad")
flecha(ax, 0.63, 0.38, 0.77, 0.22); nota(ax, 0.70, 0.10, "pesos y\npredicciones")
guardar(fig, "n03_nivel0.png")

# 4. Nivel 1
fig, ax = lienzo(10, 4.6)
proc = ["1.0\nComprensión\nde los datos", "2.0\nPreparación\nde los datos", "3.0\nModelado", "4.0\nEvaluación\n(OE3)", "5.0\nExplicabilidad\n(OE4)"]
h5 = [True, True, True, False, False]
fila(ax, proc, 0.56, 0.30, colores=[(AZUL, AZUL_C) if h else (GRIS, "white") for h in h5],
     estilos=["-" if h else "--" for h in h5], pesos="bold", fs=9.5)
alm = ["D1  Índices auditados\ny embeddings", "D2  Manifiesto de\ndeduplicación\nD3  Corpus v1 y v2",
       "D4  Pesos, historias y\npredicciones\nD5  Umbrales por región", "D6  Métricas de\nprueba (previsto)", "D7  Mapas de\nexplicabilidad\n(previsto)"]
for i, t in enumerate(alm):
    x = 0.01 + i * 0.198
    caja(ax, x, 0.08, 0.172, 0.28, t, borde=NAR if h5[i] else GRIS, fondo=NAR_C if h5[i] else "white",
         estilo="-" if h5[i] else "--", fs=8.5)
    flecha(ax, x + 0.086, 0.56, x + 0.086, 0.36)
nota(ax, 0.01, 0.95, "Procesos (azul) y almacenes de datos (naranja); recuadro discontinuo = previsto", ha="left", fs=9)
guardar(fig, "n04_nivel1.png")

# 5. Nivel 2
fig, axs = plt.subplots(2, 1, figsize=(10, 4.4))
paneles = [("2.0 Preparación de los datos", ["2.1\nDeduplicación y\nconflictos de\netiqueta", "2.2\nArmonización\npor región",
                                            "2.3\nParticiones sin\nfuga y pesos", "2.4\nAumento\ncontrolado", "2.5\nDocumentación\ny versionado\n(SHA-256)"]),
           ("3.0 Modelado", ["3.1\nCatálogo, filtro y\ncribado (28 → 6)", "3.2\nEstrategia de\norganización", "3.3\nProtocolo de\nentrenamiento",
                             "3.4\nModelo unificado\n+ validación\ncruzada", "3.5\nUmbral de\ndecisión por\nregión"])]
for ax, (tit, cajas) in zip(axs, paneles):
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    ax.text(0.01, 0.94, tit, fontsize=10.5, fontweight="bold", color=TXT, va="center")
    fila(ax, cajas, 0.04, 0.72, fs=9)
guardar(fig, "n05_nivel2.png")

# 6. Nivel 3 (inferencia del unificado)
fig, ax = lienzo(10, 2.8)
et = ["Radiografía\n+ región", "Armonización\nde la región\n(G0+I0 o G3+I1)", "Cuadrado de\n512 px con\nrelleno",
      "Red base\n(1 de 6\narquitecturas)", "Cabeza lineal\n5 clases\n(softmax)", "Regla por región:\nhallazgo si\n1 − p(normal)\n≥ 0,5"]
fila(ax, et, 0.30, 0.62, x0=0.005, paso=0.166, w=0.142, fs=8.8, colores=[(AZUL, AZUL_C)] * 5 + [(NAR, NAR_C)])
nota(ax, 0.5, 0.11, "Clases: normal, osteopenia, osteoporosis (rodilla) · fractura (cadera) · lesión (mandíbula).\n"
     "Umbral fijo de 0,5 en las tres regiones.", fs=8.5)
guardar(fig, "n06_nivel3.png")

# 7. Despliegue
fig, ax = lienzo(10, 4.6)
caja(ax, 0.17, 0.64, 0.38, 0.30, "Google Drive (cuenta del proyecto)\ncorpus versionado, código común,\nresultados y pesos",
     borde=NAR, fondo=NAR_C, peso="bold", fs=9.5)
caja(ax, 0.69, 0.64, 0.31, 0.30, "Repositorio git (GitHub, privado)\nnotebooks, módulo de entrenamiento,\nfichas, bitácoras y copia\nliviana de los resultados",
     borde=AQUA, fondo=AQUA_C, fs=8.8)
nodos = ["Google Colab · GPU NVIDIA T4\nauditorías, análisis exploratorio,\narmonización, corpus v1, cribado",
         "PC principal\nRyzen 7 · RTX 3050 6 GB · CUDA\nestrategia, protocolo, corpus v2,\nanálisis y pruebas cortas",
         "Segunda PC\nRyzen 5 · RX 9070 XT 16 GB · ROCm\nentrenamiento por tarea y\nmodelo unificado"]
xs = [0.0, 0.345, 0.69]
for x, t in zip(xs, nodos):
    caja(ax, x, 0.04, 0.31, 0.32, t, fs=8.8)
for x, xd in zip(xs, [0.25, 0.36, 0.47]):
    flecha(ax, x + 0.155, 0.36, xd, 0.64)
flecha(ax, 0.58, 0.36, 0.80, 0.64, color=AQUA)
nota(ax, 0.02, 0.52, "corpus, código\ny resultados", ha="left")
nota(ax, 0.73, 0.50, "versiones del código\ny documentos", ha="left")
guardar(fig, "n07_despliegue.png")


# 8-9. Embudos
def embudo(nombre, et, val, eje, xmax, alto):
    fig, ax = plt.subplots(figsize=(9, alto))
    y = list(range(len(val)))[::-1]
    ax.barh(y, val, color=AZUL, height=0.55)
    for yi, v in zip(y, val):
        ax.text(v + xmax * 0.012, yi, f"{v:,}".replace(",", " "), va="center", fontsize=10, color=TXT)
    ax.set_yticks(y); ax.set_yticklabels(et, fontsize=10, color=TXT)
    ax.set_xlim(0, xmax); ax.set_xlabel(eje, color=TXT2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c9c8c2")
    ax.tick_params(colors=TXT2); ax.grid(axis="x", color="#e6e5e0", lw=0.6); ax.set_axisbelow(True)
    guardar(fig, nombre)


embudo("n08_embudo_datos.png", ["Archivos en los 9 datasets", "Radiografías conservadas (corpus v1)",
       "Corpus v2 (+ Cluj-Napoca)", "Con clase unificada (modelo unificado)"], [20096, 13424, 14377, 2997], "Imágenes", 23500, 3.0)
embudo("n09_embudo_modelos.png", ["Catálogo de candidatos", "Pasan el filtro documental", "Seleccionados"], [37, 28, 6],
       "Modelos", 42, 2.3)
print("ok")
