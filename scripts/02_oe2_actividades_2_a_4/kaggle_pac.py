import sys
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
d = pd.read_csv("kaggle_names.csv", dtype=str)
m = d.archivo.str.extract(r"^(\d{7})(?:([LR])|_(\d))\.png$")
d["paciente"], d["lado"] = m[0], m[1].fillna("auto" + m[2].fillna(""))
print("sin ID de paciente:", int(d.paciente.isna().sum()))
o = d[d.split != "auto_test"]
g = o.groupby("paciente")
print("train/val/test: %d archivos, %d pacientes, %d rodillas (paciente+lado)" % (len(o), g.ngroups, o.groupby(["paciente","lado"]).ngroups))
print("archivos por rodilla:", o.groupby(["paciente","lado"]).size().value_counts().to_dict())
print("pacientes en >1 particion (train/val/test):", int((g.split.nunique() > 1).sum()))
print("pacientes con las dos rodillas:", int((g.lado.nunique() == 2).sum()))
print("pacientes con grados distintos entre rodillas:", int((g.clase.nunique() > 1).sum()))
a = d[d.split == "auto_test"]
pa = set(a.paciente); po = set(o.paciente)
print("\nauto_test: %d archivos, %d pacientes; de ellos en test: %d, en train: %d, en val: %d, en ninguno: %d"
      % (len(a), len(pa), len(pa & set(o[o.split=='test'].paciente)), len(pa & set(o[o.split=='train'].paciente)),
         len(pa & set(o[o.split=='val'].paciente)), len(pa - po)))
