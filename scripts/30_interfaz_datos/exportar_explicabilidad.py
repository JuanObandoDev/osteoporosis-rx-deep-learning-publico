# Exporta a la interfaz (app/frontend/src/contenido/explicabilidad.json) las cifras del OE4. Solo lee resultados ya calculados.
import json, os
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
L = lambda *f: json.load(open(os.path.join(RAIZ, "resultados", "oe4", *f), encoding="utf-8"))
C, E, P = L("cordura", "resumen_cordura.json"), L("estabilidad", "resumen_estabilidad.json"), L("localizacion", "resumen_localizacion.json")
F, N = L("atajos_fidelidad", "resumen_atajos_fidelidad.json"), L("mapas_normal", "resumen_mapas_normal.json")
REG, TEC = ("rodilla", "cadera", "mandibula"), ("gradcam", "gradcam_pp", "lime")
red = lambda x: round(float(x), 4)
v3 = lambda v: {"v": red(v[0]), "lo": red(v[1]), "hi": red(v[2])}
uno = lambda lista, **k: next(d for d in lista if all(d[a] == b for a, b in k.items()))
sal = {}
for r in REG:
    p = uno(P["principal"], region=r); f = {t: uno(F["fidelidad"], region=r, particion="prueba", hallazgo=1, tecnica=t) for t in TEC}
    est = uno(E["estabilidad_lime"], region=r)
    sal[r] = {
        "cordura": {"hallazgo": {t: v3([c["spearman_abs_mediana"], *c["ic95"]]) for t in TEC for c in [uno(C["por_etapa"], region=r, tecnica=t, etapa=6)]},
                    "normal": {t: v3(uno(N["cordura"], region=r, tecnica=t, etapa=6)["spearman_abs"]) for t in TEC}},
        "pasa": {t: [uno(C["por_etapa"], region=r, tecnica=t, etapa=6)["decision"], uno(N["cordura"], region=r, tecnica=t, etapa=6)["decision"]] for t in TEC},
        "estabilidad": {**v3(est["jaccard"]), "azar": red(est["azar"])},
        "acuerdo": red(uno([a for a in E["acuerdo"] if a["particion"] == "prueba" and set(a["par"].split("|")) == {"gradcam", "lime"}], region=r)["spearman"][0]),
        "localizacion": {"n": p["n"], "calor": red(p["activacion"]["valor"]), "area": red(p["area"]["valor"]),
                         "enriquecimiento": {"v": red(p["enriquecimiento"]["valor"]), "lo": red(p["enriquecimiento"]["ic98"][0]), "hi": red(p["enriquecimiento"]["ic98"][1])}},
        "fidelidad": {t: {"n": g["n"], "activa": red(g["mediana"]["caida_activa"][0]), "azar": red(g["mediana"]["caida_azar"][0])} for t, g in f.items()},
        "fidelidad_normal": {t: {"n": g["n"], "activa": red(g["mediana"]["caida_activa"][0]), "azar": red(g["mediana"]["caida_azar"][0]), "fiel": g["fiel"]}
                             for t in TEC for g in [uno(N["fidelidad"], region=r, tecnica=t)]},
    }
sal["hueso_tapado"] = {k: {"completa": red(h["auc_original"][0]), "solo_hueso": red(h["auc_solo_hueso"][0]), "sin_hueso": red(h["auc_sin_hueso"][0])}
                       for k, (r, g) in {"cadera": ("cadera", "prueba"), "rodilla": ("rodilla", "prueba"), "rodilla_externa": ("rodilla", "prueba_externa")}.items()
                       for h in [uno(F["tapar_hueso"], region=r, grupo=g)]}
json.dump(sal, open(os.path.join(RAIZ, "app", "frontend", "src", "contenido", "explicabilidad.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, separators=(",", ":"))
print(json.dumps(sal, ensure_ascii=False, indent=0)[:6000])
