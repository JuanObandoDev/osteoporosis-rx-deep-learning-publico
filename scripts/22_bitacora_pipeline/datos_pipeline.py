"""Datos y figuras para la bitacora OE2: resultados del pipeline (Actividad 13, tercera iteracion).
Solo validacion cruzada (fuera de pliegue); no lee predicciones de prueba.
Uso: python datos_pipeline.py <carpeta> (escribe datos.json y figuras/ para a13_pipeline_bitacora.py)"""
import sys, glob, os, json, shutil, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score

SP = sys.argv[1]  # carpeta de salida con ranking_capas.csv (de ranking_capas.py)
FIG = os.path.join(SP, "figuras")
os.makedirs(FIG, exist_ok=True)
D = "G:/Mi unidad"
R = D + "/tesis_modelos/pipeline"
ARQ = ["resnet50", "densenet121", "vgg19_bn", "efficientnet_b3", "swin_t", "resnet34_oai"]
NOMB = {"resnet50": "ResNet50", "densenet121": "DenseNet121", "vgg19_bn": "VGG19-BN", "efficientnet_b3": "EfficientNet-B3",
        "swin_t": "Swin-T", "resnet34_oai": "ResNet34-OAI", "ensamble": "Ensamble"}
COL = plt.cm.tab10.colors
OUT = {}
C = pd.read_csv(D + "/tesis_corpus/v3/corpus_v3.csv", dtype=str)
C["clave"] = C.dataset + "::" + C.path


def part(p):
    return {"prueba_externa": "prueba externa", "prueba": "prueba"}.get(p, "entrenamiento + validación")


# ---------- 1. corpus por capa ----------
def tabla_capa(col, por):
    x = C[C[col].notna()].drop_duplicates("clave")
    x = x.assign(P=x.particion.map(part))
    return x.groupby(por + ["P"]).size().unstack(fill_value=0).reset_index().to_dict("records")


OUT["c1"] = tabla_capa("etiqueta_capa1", ["region_pipeline", "etiqueta_capa1"])
OUT["c2"] = tabla_capa("etiqueta_capa2", ["etiqueta_capa2"])
OUT["c3"] = tabla_capa("hallazgo_capa3", ["region_pipeline", "hallazgo_capa3"])
c3 = C[C.hallazgo_capa3.notna()].drop_duplicates("clave")
c3 = c3[c3.particion.isin(["entrenamiento", "validacion"])]
OUT["c3_fuente"] = c3.groupby(["region_pipeline", "dataset", "hallazgo_capa3"]).size().reset_index(name="n").to_dict("records")

# ---------- 2. pipeline ----------
RK = pd.read_csv(os.path.join(SP, "ranking_capas.csv"))
OUT["ranking"] = RK.to_dict("records")
CARP = {"capa1": R + "/capa1/cv", "capa2": R + "/capa2/cv", "capa3_rodilla": R + "/capa3/rodilla/cv",
        "capa3_cadera": R + "/capa3/cadera/cv", "capa3_mandibula": R + "/capa3/mandibula/cv"}


def por_pliegue(carp):
    v = {}
    for f in glob.glob(carp + "/res__cv__*.json"):
        x = json.load(open(f, encoding="utf-8"))
        v.setdefault(x["cfg"]["arq"], []).append((x["final"].get("exactitud_balanceada", np.nan), x["tiempos"]["min_entrenamiento"]))
    return {a: {"sd": float(np.std([t[0] for t in l], ddof=1)), "min": float(np.mean([t[1] for t in l]))} for a, l in v.items()}


SD = {k: por_pliegue(v) for k, v in CARP.items()}
OUT["sd"] = SD
OUT["tiempos"] = json.load(open(R + "/tiempos/tiempos_DESKTOP-MCONSSA.json", encoding="utf-8"))

tareas = [("capa1", "Capa 1: anomalía"), ("capa2", "Capa 2: región"), ("capa3_rodilla", "Capa 3: rodilla"),
          ("capa3_cadera", "Capa 3: cadera"), ("capa3_mandibula", "Capa 3: mandíbula")]
fig, ax = plt.subplots(figsize=(11, 4.4))
w = 0.13
for j, a in enumerate(ARQ):
    vals = [RK[(RK.capa == t) & (RK.modelo == a)].bal.iloc[0] for t, _ in tareas]
    err = [0 if np.isnan(SD[t][a]["sd"]) else SD[t][a]["sd"] for t, _ in tareas]
    ax.bar(np.arange(5) + (j - 2.5) * w, vals, w, yerr=err, capsize=2, label=NOMB[a], color=COL[j])
ax.set_xticks(range(5)); ax.set_xticklabels([n for _, n in tareas]); ax.set_ylim(0.4, 1.0)
ax.set_ylabel("Exactitud balanceada"); ax.grid(axis="y", alpha=0.3)
ax.legend(ncol=6, fontsize=8, loc="lower center", bbox_to_anchor=(0.5, 1.0))
plt.tight_layout(); plt.savefig(FIG + "/p_exactitud_capas.png", dpi=170); plt.close()

casos = [("capa3_rodilla", "Rodilla"), ("capa3_cadera", "Cadera (todas las fuentes)"),
         ("capa3_cadera_pelvixnet", "Cadera (solo PelviXNet)"), ("capa3_mandibula", "Mandíbula")]
fig, ax = plt.subplots(1, 4, figsize=(14, 3.9), sharey=True)
for a_, (t, n) in zip(ax, casos):
    g = RK[RK.capa == t]
    for j, a in enumerate(ARQ + ["ensamble"]):
        r = g[g.modelo == a].iloc[0]
        ens = a == "ensamble"
        a_.scatter(1 - r.esp, r.sens, s=110 if ens else 55, color="k" if ens else COL[j], marker="*" if ens else "o", label=NOMB[a])
    a_.plot([0, 1], [0, 1], ":", color="gray")
    a_.set_xlim(-0.02, 1); a_.set_ylim(0.5, 1.01); a_.set_title(n, fontsize=10); a_.set_xlabel("1 − especificidad"); a_.grid(alpha=0.3)
ax[0].set_ylabel("Sensibilidad"); ax[-1].legend(fontsize=7, loc="lower right")
plt.tight_layout(); plt.savefig(FIG + "/p_sens_esp_capa3.png", dpi=170); plt.close()

# ---------- 3. mandibula con negativos ampliados ----------
EXT = pd.read_csv(D + "/tesis_corpus/v3_ext_mandibula/corpus_ext.csv", dtype=str)
AG = set(EXT.dataset + "::" + EXT.path)
y = C[C.hallazgo_capa3.notna()].drop_duplicates("clave").set_index("clave").hallazgo_capa3.astype(int)


def oof(carp):
    P = {}
    for f in glob.glob(carp + "/pred__cv__*.npz"):
        a = [x for x in ARQ if "__" + x + "__" in os.path.basename(f)][0]
        z = np.load(f, allow_pickle=True)
        P.setdefault(a, []).append(pd.Series(z["proba"][:, 1], index=z["claves"]))
    P = {a: pd.concat(v) for a, v in P.items()}
    P["ensamble"] = pd.concat(P.values(), axis=1).mean(axis=1)
    return P


P0, P1 = oof(R + "/capa3/mandibula/cv"), oof(R + "/capa3_mandibula_ampliada/cv")
filas = []
for a in ARQ + ["ensamble"]:
    p0 = P0[a]; y0 = y.loc[p0.index]
    p1 = P1[a].dropna(); orig = p1[~p1.index.isin(AG)]; y1 = y.loc[orig.index]; ag = p1[p1.index.isin(AG)]
    filas.append({"modelo": a, "auc_ref": roc_auc_score(y0, p0), "auc_amp": roc_auc_score(y1, orig),
                  "sens_ref": float((p0[y0 == 1] >= 0.5).mean()), "sens_amp": float((orig[y1 == 1] >= 0.5).mean()),
                  "esp_ref": float((p0[y0 == 0] < 0.5).mean()), "esp_amp": float((orig[y1 == 0] < 0.5).mean()),
                  "esp_agregadas": float((ag < 0.5).mean()), "n_orig": len(orig), "n_ag": len(ag)})
OUT["ampliada"] = filas

# ---------- 4. armonizacion comun ----------
OUT["armon"] = pd.read_csv(D + "/tesis_modelos/armonizacion_comun/armonizacion_comun_resumen.csv").to_dict("records")
shutil.copy(D + "/tesis_modelos/armonizacion_comun/armonizacion_comun_mosaico.png", FIG + "/p_armonizacion_mosaico.png")

# ---------- 5. ajuste ----------
T = pd.read_csv(D + "/tesis_modelos/pipeline/capa3_ajuste/resumen_ajuste.csv")
OUT["ajuste"] = T.to_dict("records")
ET = {"referencia": "Referencia", "reg": "reg", "res": "res (768)", "res_reg": "res_reg (768)"}
fig, ax = plt.subplots(1, 3, figsize=(14, 4))
for a_, (r, f, n) in zip(ax, (("cadera", "todas", "Cadera (todas las fuentes)"), ("cadera", "pelvixnet", "Cadera (solo PelviXNet)"),
                               ("mandibula", "todas", "Mandíbula"))):
    g = T[(T.region == r) & (T.fuente == f)]
    vs = [v for v in ET if v in set(g.variante)]
    for j, a in enumerate(ARQ + ["ensamble"]):
        ens = a == "ensamble"
        gm = g[g.modelo == a].set_index("variante").loc[vs]
        a_.plot([ET[v] for v in vs], gm.auc, marker="*" if ens else "o", ms=11 if ens else 6, lw=2 if ens else 1,
                color="k" if ens else COL[j], label=NOMB[a])
    a_.set_title(n, fontsize=10); a_.grid(axis="y", alpha=0.3); a_.set_ylabel("AUC-ROC")
ax[1].legend(fontsize=7)
plt.tight_layout(); plt.savefig(FIG + "/p_ajuste_auc.png", dpi=170); plt.close()

json.dump(OUT, open(os.path.join(SP, "datos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
for k in ("c1", "c2", "c3", "c3_fuente", "ampliada"):
    print(k); print(pd.DataFrame(OUT[k]).round(3).to_string(index=False))
print({k: {a: round(v["min"], 1) for a, v in d.items()} for k, d in SD.items()})
print({k: {a: round(v["sd"], 3) for a, v in d.items()} for k, d in SD.items()})
