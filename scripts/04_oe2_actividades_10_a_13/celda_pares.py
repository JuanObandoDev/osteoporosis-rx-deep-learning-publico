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
