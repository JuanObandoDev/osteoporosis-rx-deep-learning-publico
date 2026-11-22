import sys, os
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_umbral.py")
s = open(f, encoding="utf-8").read()
BS = "\\"
rep = [
    ('fig, axs = plt.subplots(len(MODELOS), 3, figsize=(13, 24))', 'fig, axs = plt.subplots(len(MODELOS), 3, figsize=(8.5, 15.5))'),
    ('            ax.set_xticklabels(ETIQUETAS[reg])\n            ax.set_yticklabels(ETIQUETAS[reg])',
     '            ax.set_xticklabels(ETIQUETAS[reg], fontsize=9.5)\n            ax.set_yticklabels(ETIQUETAS[reg], fontsize=9.5, rotation=90, va="center")'),
    ('textwrap.wrap(REGIONES[reg], 26))', 'textwrap.wrap(REGIONES[reg], 22))'),
    ('+ sub, fontsize=11)', '+ sub, fontsize=10.5)'),
    ('ax.set_ylabel("%s' + BS + 'nReal" % NOMBRE[m], fontsize=12)', 'ax.set_ylabel("%s' + BS + 'nReal" % NOMBRE[m], fontsize=11)'),
    ('    fig.suptitle(titulo, fontsize=14)\n    fig.tight_layout(rect=(0, 0, 1, 0.98))', '    fig.suptitle(titulo, fontsize=12)\n    fig.tight_layout(rect=(0, 0, 1, 0.97))'),
    ('fig, axs = plt.subplots(1, 3, figsize=(17, 6))\nfor ax, reg in zip(axs, REGIONES):',
     'fig, axs = plt.subplots(2, 2, figsize=(11, 10))\naxs.ravel()[-1].axis("off")\nfor ax, reg in zip(axs.ravel(), REGIONES):'),
    ('ax.legend(fontsize=9, loc="lower right", frameon=False)', 'ax.legend(fontsize=10, loc="lower right", frameon=False)'),
    ('"Curvas ROC por región (validación cruzada; círculo: umbral 0,5; estrella: umbral adoptado)", fontsize=14)',
     '"Curvas ROC por región (validación cruzada)' + BS + 'ncírculo: umbral 0,5; estrella: umbral adoptado", fontsize=13)'),
    ('fig, axs = plt.subplots(1, 3, figsize=(17, 5.5), sharey=True)\nfor ax, reg in zip(axs, REGIONES):',
     'fig, axs = plt.subplots(2, 2, figsize=(11, 9))\naxs.ravel()[-1].axis("off")\nfor ax, reg in zip(axs.ravel(), REGIONES):'),
    ('axs[0].set_ylabel("Ganancia en exactitud balanceada")\naxs[0].legend(frameon=False)',
     'for ax in axs[:, 0]:\n    ax.set_ylabel("Ganancia en exactitud balanceada")\naxs[0, 0].legend(frameon=False)'),
    ('"Ganancia del umbral de Youden frente a 0,5 (elegido con 4 pliegues, medido en el quinto; IC95 por bootstrap)", fontsize=13)\nfig.tight_layout(rect=(0, 0, 1, 0.93))',
     '"Ganancia del umbral de Youden frente a 0,5' + BS + 'n(elegido con 4 pliegues, medido en el quinto; IC95 por bootstrap)", fontsize=13)\nfig.tight_layout(rect=(0, 0, 1, 0.94))'),
]
for a, b in rep:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
open(f, "w", encoding="utf-8").write(s)
print("ok")
