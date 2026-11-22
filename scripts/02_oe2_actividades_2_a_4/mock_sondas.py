"""Tablas de sondas con la cobertura real de modelos y datasets (valores de la corrida en Colab)."""
import os, shutil
import pandas as pd
d = "reg_mock"
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
senal = {  # (dataset, modelo): (exactitud, ic_inf, ic_sup, azar)
    ("zenodo_rodilla", "DenseNet121-XRay"): (.666, .645, .682, 1/3), ("zenodo_rodilla", "ResNet34-OAI-Knee"): (.655, .64, .67, 1/3),
    ("zenodo_rodilla", "ResNet34-OAI-Knee-nativo512"): (.643, .62, .66, 1/3),
    ("mendeley_rodilla", "DenseNet121-XRay"): (.391, .30, .48, 1/3), ("mendeley_rodilla", "ResNet34-OAI-Knee"): (.364, .28, .44, 1/3),
    ("mendeley_rodilla", "ResNet34-OAI-Knee-nativo512"): (.356, .29, .44, 1/3),
    ("kaggle_rodilla_kl", "DenseNet121-XRay"): (.254, .24, .27, .2), ("kaggle_rodilla_kl", "ResNet34-OAI-Knee"): (.304, .29, .33, .2),
    ("kaggle_rodilla_kl", "ResNet34-OAI-Knee-nativo1024"): (.308, .29, .32, .2), ("kaggle_rodilla_kl", "ResNet34-OAI-Knee-nativo512"): (.357, .34, .38, .2),
    ("fracatlas_cadera", "DenseNet121-XRay"): (.734, .67, .80, .5), ("fracatlas_cadera", "ResNet34-OAI-Knee-nativo512"): (.747, .69, .82, .5),
    ("pelvixnet_cadera", "DenseNet121-XRay"): (.500, .41, .58, 1/3), ("pelvixnet_cadera", "ResNet34-OAI-Knee-nativo512"): (.493, .41, .58, 1/3),
}
filas = []
for (ds, m), (e, lo, hi, az) in senal.items():
    for arm, delta in [("identity", 0), ("clahe", -.01)]:
        filas.append(dict(dataset=ds, Sonda="senal", Objetivo="clase", Modelo=m, Armonizacion=arm, n=100, Azar=az,
                          Exactitud_balanceada=e + delta, IC95_inf=lo + delta, IC95_sup=hi + delta))
        filas.append(dict(dataset=ds, Sonda="huella", Objetivo="tamano_original", Modelo=m, Armonizacion=arm, n=100, Azar=1/3,
                          Exactitud_balanceada=.8, IC95_inf=.7, IC95_sup=.9))
for m in ("DenseNet121-XRay", "ResNet34-OAI-Knee-nativo512"):
    filas.append(dict(dataset="cadera_conjunto", Sonda="huella", Objetivo="dataset_origen", Modelo=m, Armonizacion="identity",
                      n=622, Azar=1/3, Exactitud_balanceada=.98, IC95_inf=.97, IC95_sup=.99))
    for ctrl in ("material_metalico", "otra_region"):
        filas.append(dict(dataset="fracatlas_cadera", Sonda="control", Objetivo=ctrl, Modelo=m, Armonizacion="identity",
                          n=332, Azar=.5, Exactitud_balanceada=.86, IC95_inf=.75, IC95_sup=.95))
df = pd.DataFrame(filas)
for ds, g in df.groupby("dataset"):
    g.to_csv(os.path.join(d, "sondas__%s.csv" % ds), index=False)
print("tablas simuladas:", sorted(os.listdir(d)))
