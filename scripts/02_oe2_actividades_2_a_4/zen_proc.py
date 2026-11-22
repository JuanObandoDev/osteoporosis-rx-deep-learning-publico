import sys
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import balanced_accuracy_score
sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_csv("zen_names2.csv").reset_index(drop=True)
df["formato"] = df.ext.str.lower().replace({"jpeg": "jpeg", "jpg": "jpg"}) + np.where(df.ext.str.isupper(), "(MAY)", "")
df["aug"] = df.aug.notna()
print(pd.crosstab([df.familia, df.formato], df.clase).to_string())
keep = np.load("zen_keep_idx.npy")
d = df.iloc[keep]
X = pd.get_dummies(d[["familia", "formato"]].astype(str)).values.astype(float)
y = d.clase.astype(str).values
p = cross_val_predict(LogisticRegression(max_iter=2000, class_weight="balanced"), X, y,
                      cv=StratifiedKFold(5, shuffle=True, random_state=42))
print("\nClase predicha SOLO con familia de nombre + formato de archivo (tras dedup por hash): exactitud balanceada %.3f (azar 0.333)"
      % balanced_accuracy_score(y, p))
