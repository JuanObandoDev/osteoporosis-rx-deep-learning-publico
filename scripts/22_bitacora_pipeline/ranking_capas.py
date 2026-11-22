"""Ranking de arquitecturas por capa con las predicciones fuera de pliegue de la validacion cruzada (umbral 0,5).
No lee predicciones de prueba. Uso: python ranking_capas.py <salida.csv>"""
import glob, os, json, numpy as np, pandas as pd, sys
from sklearn.metrics import roc_auc_score, matthews_corrcoef, recall_score, accuracy_score
R = "G:/Mi unidad/tesis_modelos/pipeline"
C = pd.read_csv("G:/Mi unidad/tesis_corpus/v3/corpus_v3.csv", dtype=str)
C["clave"] = C["dataset"] + "::" + C["path"]
def etiquetas(col, clases):
    d = C[C[col].notna()].drop_duplicates("clave").set_index("clave")[col]
    return d.map({c: i for i, c in enumerate(clases)}), C.drop_duplicates("clave").set_index("clave")["dataset"]
def cargar(carpeta):
    filas = {}
    for f in sorted(glob.glob(carpeta + "/pred__cv__*.npz")):
        arq = [a for a in ("resnet50","densenet121","vgg19_bn","efficientnet_b3","swin_t","resnet34_oai") if "__"+a+"__" in os.path.basename(f)][0]
        z = np.load(f, allow_pickle=True)
        filas.setdefault(arq, []).append(pd.DataFrame(z["proba"], index=z["claves"]))
    return {a: pd.concat(v) for a, v in filas.items()}
def medir(P, y):
    yy = y.loc[P.index].astype(int).values; pr = P.values; c = pr.argmax(1)
    if pr.shape[1] == 2:
        s = (c[yy==1]==1).mean(); e = (c[yy==0]==0).mean()
        return {"n": len(yy), "bal": (s+e)/2, "sens": s, "esp": e, "auc": roc_auc_score(yy, pr[:,1]), "mcc": matthews_corrcoef(yy, c)}
    rec = recall_score(yy, c, average=None)
    return {"n": len(yy), "bal": rec.mean(), "exactitud": accuracy_score(yy, c), **{"rec_"+k: r for k, r in zip(CL2, rec)},
            "auc": roc_auc_score(yy, pr, multi_class="ovr", average="macro")}
CL2 = ["rodilla", "cadera", "mandibula", "otra"]
casos = [("capa1", R+"/capa1/cv", "etiqueta_capa1", ["valida","anomalia"], None),
         ("capa2", R+"/capa2/cv", "etiqueta_capa2", CL2, None)]
for r in ("rodilla","cadera","mandibula"):
    casos.append(("capa3_"+r, R+"/capa3/%s/cv" % r, "hallazgo_capa3", ["0","1"], None))
casos.append(("capa3_cadera_pelvixnet", R+"/capa3/cadera/cv", "hallazgo_capa3", ["0","1"], "pelvixnet_cadera"))
T = []
for nom, carp, col, cl, fuente in casos:
    y, ds = etiquetas(col, cl)
    PS = cargar(carp)
    PS["ensamble"] = sum(PS.values()) / len(PS)
    for a, P in PS.items():
        if fuente: P = P[ds.loc[P.index].values == fuente]
        T.append({"capa": nom, "modelo": a, **medir(P, y)})
T = pd.DataFrame(T)
T.to_csv(sys.argv[1], index=False)
pd.set_option("display.width", 220)
for c, g in T.groupby("capa", sort=False):
    print("\n==", c); print(g.drop(columns="capa").sort_values(["bal","auc"], ascending=False).round(3).dropna(axis=1, how="all").to_string(index=False))
