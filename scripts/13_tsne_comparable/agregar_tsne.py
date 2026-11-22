"""Agrega a diagnosticoEntrenamiento.ipynb la seccion 8: t-SNE comparable de la penultima capa antes y despues del
ajuste (el mapa del modelo ajustado parte de las posiciones del preentrenado y se alinea con Procrustes).
Uso: python agregar_tsne.py <diagnosticoEntrenamiento.ipynb>"""
import json, sys

RUTA = sys.argv[1]
nb = json.load(open(RUTA, encoding="utf-8"))
assert not any("## 8. t-SNE comparable" in "".join(c["source"]) for c in nb["cells"]), "la seccion 8 ya existe"
i_res = [i for i, c in enumerate(nb["cells"]) if "".join(c["source"]).startswith("# ---------- Resumen para la bitacora")][0]

md = r"""## 8. t-SNE comparable: antes y después del ajuste

Los t-SNE de la sección 7 se calculan por separado y cada uno acomoda los puntos desde cero, así que la forma de los
mapas no se puede comparar. Aquí el mapa es **uno solo**: el t-SNE de la red **preentrenada** (el corpus armonizado tal
como llega a la red) fija las posiciones, y el t-SNE del **modelo ajustado** (semilla 42) arranca desde esas
posiciones, con la misma perplejidad y semilla; después se alinea con Procrustes (rotación, traslación y escala, sin
cambiar las distancias entre puntos). Lo que se mueve entre los dos paneles es lo que cambió con el ajuste.

- Figura principal: Swin-T (mejor exactitud balanceada en la validación cruzada); color por clase y por fuente.
- Figura adicional: las seis arquitecturas, color por clase.
- Medida del cambio: proporción de los 10 vecinos más cercanos de cada radiografía que se conservan entre antes y
  después, calculada en el espacio original de la penúltima capa (no en el mapa)."""

code = r"""if REP is not None:
    from scipy.linalg import orthogonal_procrustes
    from sklearn.neighbors import NearestNeighbors

    REG_MK = {"rodilla": "o", "cadera": "^", "mandibula": "D"}
    FU_COL = {"zenodo_rodilla": "#2a78d6", "fracatlas_cadera": "#eb6834", "pelvixnet_cadera": "#e34948",
              "cluj_mandibula": "#1baf7a"}

    def tsne(X, init="pca"):
        return TSNE(2, perplexity=30, random_state=0, init=init).fit_transform(StandardScaler().fit_transform(X))

    def alinear(Z, ref):
        zc, rc = Z - Z.mean(0), ref - ref.mean(0)
        R, _ = orthogonal_procrustes(zc, rc)
        # rotacion por Procrustes; escala que iguala la dispersion (no encoge un mapa que cambio mucho)
        return zc @ R * np.sqrt((rc ** 2).sum() / (zc ** 2).sum()) + ref.mean(0)

    def vecinos_conservados(X0, X1, k=10):
        v = [NearestNeighbors(n_neighbors=k + 1).fit(StandardScaler().fit_transform(X)).kneighbors(
             StandardScaler().fit_transform(X), return_distance=False)[:, 1:] for X in (X0, X1)]
        return float(np.mean([len(set(a) & set(b)) / k for a, b in zip(*v)]))

    MAPA, filas_t = {}, []
    for m in MODELOS:
        Z0 = tsne(EMB[(m, "preentrenado")])
        Z1 = alinear(tsne(EMB[(m, "ajustado")], init=Z0 / Z0[:, 0].std() * 1e-4), Z0)
        MAPA[m] = (Z0, Z1)
        filas_t.append({"modelo": m, "vecinos_conservados": vecinos_conservados(EMB[(m, "preentrenado")], EMB[(m, "ajustado")])})
    TSNE_C = pd.DataFrame(filas_t)
    TSNE_C.to_csv(os.path.join(SALIDA, "tsne_vecinos_conservados.csv"), index=False)
    pd.concat([VAL[["clave", "region", "dataset", "clase_unificada"]].assign(modelo=m, x0=Z0[:, 0], y0=Z0[:, 1], x1=Z1[:, 0], y1=Z1[:, 1])
               for m, (Z0, Z1) in MAPA.items()]).to_csv(os.path.join(SALIDA, "tsne_comparable.csv"), index=False)
    print(TSNE_C.round(3).to_string(index=False))

    def puntos(ax, Z, por):
        for reg, mk in REG_MK.items():
            grupos = CL_COL if por == "clase" else FU_COL
            for g, col in grupos.items():
                s = ((VAL.region == reg) & ((VAL.clase_unificada if por == "clase" else VAL.dataset) == g)).values
                if s.any():
                    ax.scatter(Z[s, 0], Z[s, 1], s=18, marker=mk, color=col, alpha=0.85, lw=0)
        ax.set_xticks([]); ax.set_yticks([]); ax.grid(False)
        for lado in ("top", "right", "bottom", "left"):
            ax.spines[lado].set_visible(True); ax.spines[lado].set_color("#d4d3cd")

    def lim(axs, Z0, Z1):
        Z = np.vstack([Z0, Z1]); pad = 0.05 * (Z.max(0) - Z.min(0))
        for ax in axs:
            ax.set_xlim(Z[:, 0].min() - pad[0], Z[:, 0].max() + pad[0]); ax.set_ylim(Z[:, 1].min() - pad[1], Z[:, 1].max() + pad[1])

    from matplotlib.lines import Line2D
    coma = lambda v: ("%.2f" % v).replace(".", ",")
    ley_reg = [Line2D([], [], ls="", marker=mk, color="#55544f", label=NREG[r]) for r, mk in REG_MK.items()]
    ley_cl = [Line2D([], [], ls="", marker="s", color=c, label={"lesion": "Lesión"}.get(k, k.capitalize())) for k, c in CL_COL.items()]
    ley_fu = [Line2D([], [], ls="", marker="s", color=c, label=FUENTE[k]) for k, c in FU_COL.items()]

    # ---------- Figura principal: Swin-T ----------
    m = "swin_t" if "swin_t" in MAPA else MODELOS[0]
    Z0, Z1 = MAPA[m]
    r0, r1 = (REP[(REP.modelo == m) & (REP.estado == e)].iloc[0] for e in ("preentrenado", "ajustado"))
    fig, axs = plt.subplots(2, 2, figsize=(12, 10.5))
    for c_, (Z, r, et) in enumerate([(Z0, r0, "Antes del ajuste (preentrenada)"), (Z1, r1, "Después del ajuste (modelo final)")]):
        puntos(axs[0, c_], Z, "clase")
        axs[0, c_].set_title("%s\nsonda hallazgo: rodilla %s · cadera %s" % (et, coma(r["hallazgo_rodilla"]), coma(r["hallazgo_cadera"])),
                             loc="left", fontsize=10.5)
        puntos(axs[1, c_], Z, "fuente")
        axs[1, c_].set_title("sonda de fuente en cadera: %s" % coma(r["fuente_cadera"]), loc="left", fontsize=10.5)
    lim(axs.ravel(), Z0, Z1)
    axs[0, 1].legend(handles=ley_cl + ley_reg, title="Color: clase · forma: región", loc="upper left",
                     bbox_to_anchor=(1.01, 1), fontsize=9, frameon=False)
    axs[1, 1].legend(handles=ley_fu + ley_reg, title="Color: fuente · forma: región", loc="upper left",
                     bbox_to_anchor=(1.01, 1), fontsize=9, frameon=False)
    vc = TSNE_C.set_index("modelo").loc[m, "vecinos_conservados"]
    fig.suptitle("%s — t-SNE comparable de la penúltima capa en validación (414 radiografías)\n"
                 "el mapa del modelo ajustado parte del mapa preentrenado; vecinos conservados: %.0f %%" % (NOMBRE[m], 100 * vc),
                 x=0.02, ha="left", fontsize=11.5)
    fig.tight_layout(); fig.savefig(os.path.join(SALIDA, "diag_tsne_comparable_%s.png" % m), dpi=170, bbox_inches="tight")
    plt.show()

    # ---------- Figura adicional: las seis arquitecturas ----------
    fig, axs = plt.subplots(3, 4, figsize=(15, 11.5))
    for k, m in enumerate(MODELOS):
        a0, a1 = axs[k // 2, 2 * (k % 2)], axs[k // 2, 2 * (k % 2) + 1]
        Z0, Z1 = MAPA[m]
        puntos(a0, Z0, "clase"); puntos(a1, Z1, "clase"); lim((a0, a1), Z0, Z1)
        vc = TSNE_C.set_index("modelo").loc[m, "vecinos_conservados"]
        a0.set_title("%s — antes" % NOMBRE[m], loc="left", fontsize=10)
        a1.set_title("después · vecinos conservados %.0f %%" % (100 * vc), loc="left", fontsize=10)
    fig.legend(handles=ley_cl + ley_reg, loc="lower center", ncol=8, fontsize=9.5, frameon=False, bbox_to_anchor=(0.5, -0.01))
    fig.suptitle("t-SNE comparable por arquitectura: color = clase, forma = región; cada par comparte el mapa", x=0.02,
                 ha="left", fontsize=11.5)
    fig.tight_layout(rect=(0, 0.035, 1, 1)); fig.savefig(os.path.join(SALIDA, "diag_tsne_comparable_6.png"), dpi=150, bbox_inches="tight")
    plt.show()"""

celda = lambda t, s: ({"cell_type": "markdown", "metadata": {}, "source": s} if t == "md" else
                      {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s})
nb["cells"][i_res:i_res] = [celda("md", md), celda("code", code)]
json.dump(nb, open(RUTA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", len(nb["cells"]))
