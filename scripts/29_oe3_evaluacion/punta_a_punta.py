# Regla de errores del pipeline de punta a punta (plan de analisis, seccion 5), comun a las actividades 3 y 4.
import numpy as np
import pandas as pd
from metricas_oe3 import UMBRAL, REGIONES3, prop_ic


def destino_final(T):
    """Destino de cada radiografia: no_radiografia, anomalia, region_no_disponible o resultado:<region>:<0|1>.
    El hallazgo solo se conoce si la region predicha es la real (las predicciones guardan la capa 3 de la region real);
    si no coincide, la radiografia ya es un error por la regla del plan y el hallazgo no cambia el conteo."""
    dest = T["destino"].astype(object).copy()
    res = dest == "resultado"
    ok_reg = res & (T["region_predicha"] == T["etiqueta_capa2"])
    for r in REGIONES3:
        i = ok_reg & (T["region_predicha"] == r) & T["p_capa3_region_real"].notna()
        dest[i] = np.where(T.loc[i, "p_capa3_region_real"] >= UMBRAL[r], "resultado:%s:1" % r, "resultado:%s:0" % r)
    otras = res & ~ok_reg
    dest[otras] = "resultado:" + T.loc[otras, "region_predicha"] + ":?"
    sin_et = res & ok_reg & T["p_capa3_region_real"].isna()
    dest[sin_et] = "resultado:" + T.loc[sin_et, "region_predicha"] + ":sin_etiqueta"
    return dest


def evaluar_pap(T):
    T = T.reset_index(drop=True)
    dest = destino_final(T)
    g = T["grupo_particion"]
    out = {"destinos": pd.crosstab(T["etiqueta_capa2"].fillna("anomalia"), dest.str.split(":").str[:2].str.join(":")).to_dict()}
    an = T["etiqueta_capa1"] == "anomalia"
    if an.any():
        ok = dest[an].isin(["no_radiografia", "anomalia"])
        out["anomalias_detenidas"] = prop_ic(ok, g[an])
        llegan = an & ~dest.isin(["no_radiografia", "anomalia"])
        out["anomalias_que_llegan"] = T.loc[llegan, ["clave", "tipo_anomalia", "region_pipeline"]].assign(
            destino=dest[llegan]).to_dict("records")
    ot = T["etiqueta_capa2"] == "otra"
    if ot.any():
        out["otra_region_rechazada"] = prop_ic(dest[ot] == "region_no_disponible", g[ot])
    out["regiones"] = {}
    for r in REGIONES3:
        V = (T["etiqueta_capa2"] == r)
        if not V.any():
            continue
        sin_resultado = ~dest[V].str.startswith("resultado:%s:" % r)
        L = V & T["hallazgo_capa3"].notna()
        y = T.loc[L, "hallazgo_capa3"].astype(int)
        d = dest[L]
        pos_ok = d == "resultado:%s:1" % r
        neg_ok = d == "resultado:%s:0" % r
        sens = prop_ic(pos_ok[y == 1], g[L][y == 1])
        esp = prop_ic(neg_ok[y == 0], g[L][y == 0])
        tp, fn = int(pos_ok[y == 1].sum()), int((~pos_ok[y == 1]).sum())
        tn, fp = int(neg_ok[y == 0].sum()), int((~neg_ok[y == 0]).sum())
        out["regiones"][r] = {"sensibilidad": sens, "especificidad": esp,
                              "exactitud_balanceada": np.nanmean([sens["valor"], esp["valor"]]),
                              "tp": tp, "fn": fn, "tn": tn, "fp": fp,
                              "sin_resultado": prop_ic(sin_resultado, g[V]),
                              "sin_resultado_detalle": dest[V][sin_resultado].value_counts().to_dict()}
    return out, dest
