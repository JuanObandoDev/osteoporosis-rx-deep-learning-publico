import sys
import pandas as pd
sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("zen_names.csv")
df = df[df.clase.isin(["Normal","Osteopenia","Osteoporosis"])].copy()
m = df.archivo.str.extract(r"^(?:(N|OP|OS)|(Normal|Osteopenia|Osteoporosis) )(\d+)(?:_aug_(\d+))?\.(\w+)$")
df["familia"] = m[0].notna().map({True: "corta (N/OP/OS)", False: "larga (Clase N)"})
df["num"], df["aug"], df["ext"] = m[2], m[3], m[4]
print("sin patron:", int(m[2].isna().sum()))
df["base"] = df.familia + "|" + df.clase + "|" + df.num
g = df.groupby(["familia", "clase"])
print(pd.DataFrame({"archivos": g.size(), "bases": g.base.nunique(),
                    "con_aug": g.aug.apply(lambda s: s.notna().sum())}).to_string())
print("\ncopias por base (familia corta):", df[df.familia.str.startswith("corta")].groupby("base").size().value_counts().sort_index().to_dict())
print("copias por base (familia larga):", df[df.familia.str.startswith("larga")].groupby("base").size().value_counts().sort_index().to_dict())
sp = df.groupby("base").split.nunique()
print("\nbases repartidas en >1 particion:", int((sp > 1).sum()), "de", len(sp))
print(df.groupby("familia").apply(lambda d: (d.groupby("base").split.nunique() > 1).sum()).to_dict())
print(pd.crosstab([df.familia, df.clase], df.split).to_string())
print("\nnumeros de la familia larga por clase: min/max", df[df.familia.str.startswith("larga")].assign(n=lambda d: d.num.astype(int)).groupby("clase").n.agg(["min","max","nunique"]).to_string())
print("extensiones por familia:", df.groupby("familia").ext.value_counts().to_dict())
df.to_csv("zen_names2.csv", index=False)
