"""Selecciona el subconjunto de MRKR para la clase anomalia (capa 1): rodillas frontales con artroplastia (anomalia) y
rodillas adultas sin artroplastia (validas). Una placa por paciente, semilla fija. Se sobremuestrea la artroplastia
(130) porque la etiqueta es inferida por un modelo y se revisa a mano; quedan 110 tras la revision.
Uso: python seleccionar_mrkr.py <MRKR_image_metadata.csv> <salida.csv>"""
import sys
import pandas as pd

META, SALIDA = sys.argv[1:3]
SEMILLA, N_ART, N_VAL = 42, 130, 300
d = pd.read_csv(META, low_memory=False)
f = d[(d.view_position == "F") & (d.inverted == 0) & (d.laterality.isin(["B", "L", "R"]))].copy()
f["tipo_placa"] = f.laterality.map({"B": "bilateral", "L": "una", "R": "una"})


def una_por_paciente(x, seed):
    return x.sample(frac=1, random_state=seed).drop_duplicates("empi_anon")


# artroplastia: la protesis debe verse en la placa (bilateral con cualquier protesis, o lado coincidente)
art = f[(f.arthroplasty.isin(["B", "L", "R"])) &
        ((f.laterality == "B") | (f.laterality == f.arthroplasty))]
art = una_por_paciente(art, SEMILLA)
art = pd.concat([art[art.tipo_placa == t].head(N_ART // 2) for t in ("bilateral", "una")])
art["grupo"] = "anomalia_artroplastia"

# validas: sin artroplastia en ningun estudio del paciente, mitad bilateral, mitad una rodilla
con_art = set(d.loc[d.arthroplasty != "0", "empi_anon"])
val = una_por_paciente(f[(f.arthroplasty == "0") & (~f.empi_anon.isin(con_art | set(art.empi_anon)))], SEMILLA)
val = pd.concat([val[val.tipo_placa == t].head(N_VAL // 2) for t in ("bilateral", "una")])
val["grupo"] = "valida_adulto"

sel = pd.concat([art, val])
cols = ["grupo", "tipo_placa", "empi_anon", "laterality", "arthroplasty", "weight_bearing", "age_at_exam",
        "img_height", "img_width", "SOPInstanceUID_anon", "dicom_path"]
sel[cols].to_csv(SALIDA, index=False)
print(pd.crosstab(sel.grupo, sel.tipo_placa), "\nedad:", sel.groupby("grupo").age_at_exam.median().to_dict())
