"""Lista los nombres de archivo del dataset de Kaggle (solo metadatos, sin imagenes) y analiza el ID."""
import json, sys, time, urllib.parse, urllib.request
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")

URL = "https://www.kaggle.com/api/v1/datasets/list/shashwatwork/knee-osteoarthritis-dataset-with-severity"
nombres, token = [], None
for _ in range(200):
    q = {"pageSize": 1000}
    if token:
        q["pageToken"] = token
    with urllib.request.urlopen(URL + "?" + urllib.parse.urlencode(q), timeout=60) as r:
        d = json.load(r)
    nombres += [f["name"] for f in d.get("datasetFiles", [])]
    token = d.get("nextPageTokenNullable") or d.get("nextPageToken")
    if not token:
        break
    time.sleep(0.3)
print("archivos listados:", len(nombres))
df = pd.DataFrame({"name": nombres})
df = df[df.name.str.endswith(".png")]
p = df.name.str.split("/", expand=True)
df["split"], df["clase"], df["archivo"] = p[0], p[1], p[2]
m = df.archivo.str.extract(r"^(\d+)_(\d+)\.png$")
df["paciente"], df["sufijo"] = m[0], m[1]
print("sin patron ID_sufijo:", int(df.paciente.isna().sum()))
print("sufijos:", df.sufijo.value_counts().to_dict())
print(pd.crosstab(df.clase, df.split))
df.to_csv("kaggle_names.csv", index=False)
g = df.groupby("paciente")
print("\npacientes distintos:", g.ngroups)
print("imagenes por paciente:", g.size().value_counts().sort_index().to_dict())
print("pacientes en >1 particion:", int((g.split.nunique() > 1).sum()))
sin_auto = df[df.split != "auto_test"].groupby("paciente")
print("pacientes en >1 particion SIN contar auto_test:", int((sin_auto.split.nunique() > 1).sum()))
print("combinaciones de particiones:", df.groupby("paciente").split.apply(lambda s: "+".join(sorted(set(s)))).value_counts().head(8).to_dict())
# misma rodilla (paciente+sufijo) en varias carpetas
gk = df.groupby(["paciente", "sufijo"])
print("\n(paciente, sufijo) distintos:", gk.ngroups)
print("archivos por (paciente, sufijo):", gk.size().value_counts().sort_index().to_dict())
print("(paciente, sufijo) con grados KL distintos:", int((gk.clase.nunique() > 1).sum()))
print("(paciente, sufijo) en >1 particion:", int((gk.split.nunique() > 1).sum()),
      "| sin auto_test:", int((df[df.split != "auto_test"].groupby(["paciente", "sufijo"]).split.nunique() > 1).sum()))
at = df[df.split == "auto_test"].set_index(["paciente", "sufijo"])
te = df[df.split == "test"].set_index(["paciente", "sufijo"])
comun = at.index.intersection(te.index)
print("\nauto_test: %d archivos; %d coinciden en (paciente, sufijo) con test; misma clase en %d"
      % (len(at), len(comun), int((at.loc[comun, "clase"] == te.loc[comun, "clase"]).sum())))
