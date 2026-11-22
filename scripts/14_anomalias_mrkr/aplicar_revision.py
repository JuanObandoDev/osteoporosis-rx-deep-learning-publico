"""Aplica la revision visual de las hojas de MRKR (indices = fila de seleccion_mrkr.csv) y deja 110 artroplastias
(55 bilaterales y 55 de una rodilla, semilla fija). Uso: python aplicar_revision.py <seleccion_mrkr.csv> <salida.csv>"""
import sys
import pandas as pd

SEL, SALIDA = sys.argv[1:3]
s = pd.read_csv(SEL)
s["revision"] = s.grupo.map({"anomalia_artroplastia": "artroplastia", "valida_adulto": "valida"})

# artroplastia: lateral u oblicua (91, 95, 111), solo componente patelar (67), placa casi negra (116)
s.loc[[67, 91, 95, 111, 116], "revision"] = "excluida"
# validas: osteosintesis evidente (placa o clavo) -> anomalia
s.loc[[130, 140, 189, 301, 317, 406], "revision"] = "osteosintesis"
# validas: tornillos o grapas aislados (reconstruccion de ligamento u otros) -> anomalia (metal, como en cadera)
s.loc[[151, 186, 192, 196, 201, 223, 278, 307, 349], "revision"] = "metal_menor"
# validas: proyeccion oblicua
s.loc[[359], "revision"] = "excluida"

art = s[s.revision == "artroplastia"]
quedan = pd.concat([art[art.tipo_placa == t].sample(55, random_state=42) for t in ("bilateral", "una")]).index
s.loc[(s.revision == "artroplastia") & (~s.index.isin(quedan)), "revision"] = "artroplastia_reserva"
s["etiqueta_capa1"] = s.revision.map({"artroplastia": "anomalia", "osteosintesis": "anomalia", "metal_menor": "anomalia",
                                      "valida": "valida"}).fillna("fuera")
s.to_csv(SALIDA, index_label="idx")
print(pd.crosstab(s.revision, s.tipo_placa, margins=True))
