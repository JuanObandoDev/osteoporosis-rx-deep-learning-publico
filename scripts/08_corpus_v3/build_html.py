import sys, json, pandas as pd
W, D = sys.argv[1], sys.argv[2]
L = pd.read_csv(W + "/lista.csv", dtype=str); C = pd.read_csv(W + "/clasif.csv", dtype=str)
R = L.merge(C, on="id").rename(columns={"clasif": "clasif_claude"})
R["revisar"] = R.clasif_claude != "adulto"
R["clasif_revisor"] = ""; R["revisor"] = ""; R["fecha_revision"] = ""
R[["id","dataset","region","particion","path","ruta_armonizada","clasif_claude","motivo","revisar","clasif_revisor","revisor","fecha_revision"]].to_csv(D + "/revision_v3.csv", index=False)
import os; os.remove(D + "/revision_v3_parcial.csv") if os.path.exists(D + "/revision_v3_parcial.csv") else None
items = [{"id": r.id, "ds": r.dataset, "img": "file:///C:/tesis_datos/tesis_corpus_v2/" + r.ruta_armonizada.replace("\\", "/"),
          "c": r.clasif_claude, "m": r.motivo} for r in R[R.revisar].itertuples()]
html = open(W + "/plantilla.html", encoding="utf-8").read().replace("__DATOS__", json.dumps(items, ensure_ascii=False))
open(D + "/revision_v3.html", "w", encoding="utf-8").write(html)
print(len(items), R[R.revisar].clasif_claude.value_counts().to_dict())
