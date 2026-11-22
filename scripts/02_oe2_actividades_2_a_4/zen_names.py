import os, sys
from pathlib import Path
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")

rows = []
for p in Path("zen/Knee_Osteoporosis_Dataset").rglob("*"):
    if p.is_file():
        rows.append({"split": p.parent.parent.name, "clase": p.parent.name, "archivo": p.name, "path": str(p)})
df = pd.DataFrame(rows)
print(len(df))
df["patron"] = df.archivo.str.replace(r"\d+", "#", regex=True)
print(df.patron.value_counts().head(20).to_string())
m = df.archivo.str.extract(r"^([A-Za-z]+)(\d+)(?:_aug_(\d+))?\.(\w+)$")
df["pref"], df["num"], df["aug"], df["ext"] = m[0], m[1], m[2], m[3]
print("sin patron:", df.pref.isna().sum())
print(df.groupby(["clase", "pref"]).size().to_string())
df["base"] = df.clase + "/" + df.pref.fillna("?") + df.num.fillna("?")
print("bases distintas:", df.base.nunique())
print("copias por base:", df.groupby("base").size().value_counts().sort_index().to_dict())
cruz = df.groupby("base").split.nunique()
print("bases en >1 particion:", int((cruz > 1).sum()), "de", len(cruz))
print(pd.crosstab(df.clase, df.split))
print("fraccion con _aug por particion:", df.groupby("split")["aug"].apply(lambda s: s.notna().mean()).round(3).to_dict())
print("bases por clase:", df.groupby("clase").base.nunique().to_dict())
print(df.sample(12, random_state=1)[["split", "clase", "archivo"]].to_string())
df.to_csv("zen_names.csv", index=False)
