import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)


# F1: mas espacio entre filas
rep('    fig, axs = plt.subplots(2, 4, figsize=(9, 5))\n    for ax in axs.ravel():\n        ax.axis("off")',
    '    fig, axs = plt.subplots(2, 4, figsize=(9, 5.6), layout="constrained")\n    for ax in axs.ravel():\n        ax.axis("off")')
rep('    fig.tight_layout()\n    guardar(fig, "F1_copias_zenodo_mendeley")', '    guardar(fig, "F1_copias_zenodo_mendeley")')

# F2: leyenda con todas las series
rep('''        ax.errorbar(r["valor"], y, xerr=[[lo], [hi]], fmt="o", color=c, ms=5, capsize=2,
                    label=tipo if i == 0 else None)''',
    '''        ax.errorbar(r["valor"], y, xerr=[[lo], [hi]], fmt="o", color=c, ms=5, capsize=2)''')
rep('''    ax.plot([az, az], [i - 0.4, i + 0.4], color="gray", ls=":", lw=1.2, label="Azar" if i == 0 else None)''',
    '''    ax.plot([az, az], [i - 0.4, i + 0.4], color="gray", ls=":", lw=1.2)''')
rep('''ax.legend(loc="lower right", fontsize=8, frameon=False)''',
    '''from matplotlib.lines import Line2D
ax.legend(handles=[Line2D([], [], color=c, marker="o", ls="-", label=t) for t, c in colores.items()]
          + [Line2D([], [], color="gray", ls=":", label="Azar")], loc="lower right", fontsize=8, frameon=False)''')

# F3: dos filas por clase y descripcion corregida
rep('''La osteopenia es casi siempre una placa frontal vertical; la normal y la osteoporosis, placas
inclinadas u horizontales.''',
    '''La osteopenia es casi siempre una placa frontal de las dos rodillas, girada por la aumentacion; la
normal y la osteoporosis son placas de una sola rodilla, en buena parte laterales u oblicuas.''')
rep('''    N = 7
    fig, axs = plt.subplots(len(clases), N, figsize=(10, 4.6))
    for i, c in enumerate(clases):
        sel = z[z["etiqueta_final"] == c].sample(N, random_state=SEED)
        for j, r in enumerate(sel.itertuples()):
            mostrar(axs[i, j], r.dataset, r.path, "")
        axs[i, 0].text(-0.08, 0.5, c, transform=axs[i, 0].transAxes, rotation=90, va="center", ha="right", fontsize=9)''',
    '''    N, FILAS = 8, 2                       # FILAS filas de N radiografias por clase
    fig, axs = plt.subplots(len(clases) * FILAS, N, figsize=(10, 7.8))
    for i, c in enumerate(clases):
        sel = z[z["etiqueta_final"] == c].sample(N * FILAS, random_state=SEED)
        for k, r in enumerate(sel.itertuples()):
            mostrar(axs[i * FILAS + k // N, k % N], r.dataset, r.path, "")
        axs[i * FILAS, 0].text(-0.08, 0.0, c, transform=axs[i * FILAS, 0].transAxes, rotation=90, va="center",
                               ha="right", fontsize=9)''')

# F4: por tamano original
rep('''**F4.** Mendeley fxjm8fb6mw: unas placas son bilaterales (las dos rodillas) y otras de una sola
rodilla. Por eso la imagen delata casi perfectamente su tamano original.''',
    '''**F4.** Mendeley fxjm8fb6mw: ejemplos de los tres tamanos originales mas comunes. Las placas vienen en
formatos distintos (horizontales y verticales, de las dos rodillas o de una sola), y la imagen delata
casi perfectamente su tamano original.''')
i0 = s.index("# ---------- F4) Mendeley rodilla")
i1 = s.index("''')", i0)
NUEVO_F4 = '''# ---------- F4) Mendeley rodilla: tamanos originales ----------
if CACHE_ONLY:
    print("CACHE_ONLY: F4 omitida.")
else:
    m = MAN[(MAN["dataset"] == "mendeley_rodilla") & (MAN["decision"] != "excluir_duplicado")].copy()
    m["tamano"] = ["%d×%d" % Image.open(ruta(r.dataset, r.path)).size[::-1] for r in m.itertuples()]
    comunes = m["tamano"].value_counts().head(3)
    N = 4
    fig, axs = plt.subplots(len(comunes), N, figsize=(9, 2.7 * len(comunes)), layout="constrained")
    for i, (t, n) in enumerate(comunes.items()):
        sel = m[m["tamano"] == t].sample(min(N, n), random_state=SEED)
        for j in range(N):
            axs[i, j].axis("off")
        for j, r in enumerate(sel.itertuples()):
            mostrar(axs[i, j], r.dataset, r.path, r.etiqueta_original)
        axs[i, 0].text(-0.08, 0.5, "%s (%d placas)" % (t, n), transform=axs[i, 0].transAxes, rotation=90,
                       va="center", ha="right", fontsize=8.5)
    fig.suptitle("Mendeley fxjm8fb6mw: los tres tamanos originales mas comunes (alto × ancho en pixeles)", fontsize=10)
    guardar(fig, "F4_mendeley_tamanos")
'''
s = s[:i0] + NUEVO_F4 + s[i1:]

# decimales con coma
rep('''ax.set_title("%s%s" % (reg.capitalize(), "" if so is None else " — sonda de origen %.3f (azar 0,333)" % so))''',
    '''ax.set_title("%s%s" % (reg.capitalize(), "" if so is None else
                           (" — sonda de origen %.3f (azar 0,333)" % so).replace(".", ",")))''')
rep('ax.text(UMBRAL - 0.002, ax.get_ylim()[1] * 0.92, "umbral', 'ax.text(UMBRAL - 0.002, ax.get_ylim()[1] * 0.92, ("umbral')
rep('% UMBRAL, ha="right"', '% UMBRAL).replace(".", ","), ha="right"')
open(p, "w", encoding="utf-8").write(s)
print("ok")
