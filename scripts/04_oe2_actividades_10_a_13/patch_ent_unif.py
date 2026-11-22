p = r"C:\Users\Ryzen 7\Downloads\INVEST\entrenamiento.py"
s = open(p, encoding="utf-8").read().replace("\r\n", "\n")
R = [
# --- tareas nuevas
('''    "pelvixnet_bin": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                      "clases": ["normal", "fractura"],
                      "mapa": {"normal": "normal", "fractura_cadera": "fractura", "fractura_pelvis": "fractura"}},
}''',
'''    "pelvixnet_bin": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                      "clases": ["normal", "fractura"],
                      "mapa": {"normal": "normal", "fractura_cadera": "fractura", "fractura_pelvis": "fractura"}},
    # Corpus v2: mandibula de Cluj-Napoca
    "lesion_mandibula": {"tarea": "lesion_mandibula", "region": "mandibula", "tipo": "multiclase", "clases": ["normal", "lesion"]},
    # Modelo unificado: una sola red por arquitectura con las tres regiones juntas (columna clase_unificada del corpus v2)
    "unificado": {"tareas_corpus": ["osteoporosis_rodilla", "fractura_fracatlas", "fractura_pelvixnet", "lesion_mandibula"],
                  "region": None, "tipo": "multiclase", "columna": "clase_unificada",
                  "clases": ["normal", "osteopenia", "osteoporosis", "fractura", "lesion"]},
}'''),
# --- seleccion de filas por tarea
('''    D = corpus[corpus["tarea"].isin([TAREAS[t]["tarea"] for t in tareas]) &
               corpus["particion"].isin(list(particiones))].reset_index(drop=True)''',
'''    tareas_corpus = sorted({tc for t in tareas for tc in TAREAS[t].get("tareas_corpus", [TAREAS[t]["tarea"]])})
    D = corpus[corpus["tarea"].isin(tareas_corpus) & corpus["particion"].isin(list(particiones))].reset_index(drop=True)'''),
('''            s = D[(D["tarea"] == v["tarea"]) & (D["particion"] == part)]
            if v["tipo"] == "multiclase":
                etiq = s["etiqueta"].map(v["mapa"]) if "mapa" in v else s["etiqueta"]''',
'''            s = D[D["tarea"].isin(v.get("tareas_corpus", [v.get("tarea")])) & (D["particion"] == part)]
            if v["tipo"] == "multiclase":
                etiq = s[v["columna"]] if "columna" in v else (s["etiqueta"].map(v["mapa"]) if "mapa" in v else s["etiqueta"])'''),
('''            if peso is not None and "mapa" in v:
                # los pesos del corpus balancean las clases originales; se recalculan para las clases agrupadas (x fuente)
                clave_cf = etiq.astype(str) + "|" + s["dataset"]
                peso = (1.0 / clave_cf.map(clave_cf.value_counts())).values.astype(float)
            datos[(t, part)] = {"idx": s.index.values, "y": y, "peso": peso, "grupos": s["grupo_particion"].values,
                                "claves": s["clave"].values}''',
'''            if peso is not None and "columna" in v:
                peso = pesos_jerarquicos(etiq.values, s["dataset"].values)
            elif peso is not None and "mapa" in v:
                # los pesos del corpus balancean las clases originales; se recalculan para las clases agrupadas (x fuente)
                clave_cf = etiq.astype(str) + "|" + s["dataset"]
                peso = (1.0 / clave_cf.map(clave_cf.value_counts())).values.astype(float)
            datos[(t, part)] = {"idx": s.index.values, "y": y, "peso": peso, "grupos": s["grupo_particion"].values,
                                "claves": s["clave"].values, "region": s["region"].values, "fuente": s["dataset"].values}'''),
# --- pesos jerarquicos y politica por imagen
('''def politica_aumento(cfg, datos):
    """'politica' = la de la Actividad 8 para la region; 'sin'; o un dict de parametros."""
    a = cfg.get("aumento", "politica")
    if a == "politica":
        return datos["POLITICA"][TAREAS[cfg["tarea"]]["region"]]
    return None if a == "sin" else a''',
'''def pesos_jerarquicos(clase, fuente):
    """Muestreo balanceado por clase y, dentro de cada clase, por fuente: cada clase pesa lo mismo en una epoca y,
    dentro de ella, cada dataset que la aporta tambien."""
    clase, fuente = np.asarray(clase).astype(str), np.asarray(fuente).astype(str)
    k = len(np.unique(clase))
    w = np.zeros(len(clase))
    for c in np.unique(clase):
        mc = clase == c
        fuentes = np.unique(fuente[mc])
        for f in fuentes:
            m = mc & (fuente == f)
            w[m] = 1.0 / (k * len(fuentes) * m.sum())
    return w


def politica_aumento(cfg, datos, region=None):
    """'politica' = la de la Actividad 8 para la region (en el modelo unificado, la region de cada imagen); 'sin'; o
    un dict de parametros."""
    a = cfg.get("aumento", "politica")
    if a == "politica":
        return datos["POLITICA"][region or TAREAS[cfg["tarea"]]["region"]]
    return None if a == "sin" else a


def pliegues(datos, tarea, k=5, semilla=42):
    """Validacion cruzada: junta entrenamiento y validacion y los reparte en k pliegues por grupo de particion (sin
    fuga), estratificados por clase y fuente. Devuelve una lista de datos, uno por pliegue (la prueba no se usa)."""
    from sklearn.model_selection import StratifiedGroupKFold
    tr, va = datos["DATOS"][(tarea, "entrenamiento")], datos["DATOS"][(tarea, "validacion")]
    U = {c: np.concatenate([tr[c], va[c]]) for c in ("idx", "y", "grupos", "claves", "region", "fuente")}
    estr = np.char.add(np.char.add(U["y"].astype(str), "|"), U["fuente"].astype(str))
    salida = []
    for a, b in StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=semilla).split(U["idx"], estr, U["grupos"]):
        d = dict(datos)
        d["DATOS"] = dict(datos["DATOS"])
        clases = np.array(TAREAS[tarea]["clases"])[U["y"][a]] if U["y"].ndim == 1 else U["y"][a]
        d["DATOS"][(tarea, "entrenamiento")] = {**{c: U[c][a] for c in U}, "peso": pesos_jerarquicos(clases, U["fuente"][a])}
        d["DATOS"][(tarea, "validacion")] = {**{c: U[c][b] for c in U}, "peso": None}
        salida.append(d)
    return salida'''),
# --- prediccion con tiempo
('''@torch.no_grad()
def predecir(modelo, cfg, datos, particion="validacion"):
    modelo.eval()
    t, dv, base = cfg["tarea"], datos["DATOS"][(cfg["tarea"], particion)], datos["BASE"]
    out = []''',
'''@torch.no_grad()
def predecir(modelo, cfg, datos, particion="validacion", tiempos=None):
    modelo.eval()
    t, dv, base = cfg["tarea"], datos["DATOS"][(cfg["tarea"], particion)], datos["BASE"]
    out = []
    if DEVICE.type == "cuda":
        torch.cuda.synchronize()
    t0 = time.time()'''),
('''        out.append((torch.softmax(z, 1) if TAREAS[t]["tipo"] == "multiclase" else torch.sigmoid(z)).cpu().numpy())
    return np.concatenate(out)''',
'''        out.append((torch.softmax(z, 1) if TAREAS[t]["tipo"] == "multiclase" else torch.sigmoid(z)).cpu().numpy())
    if DEVICE.type == "cuda":
        torch.cuda.synchronize()
    if tiempos is not None:
        tiempos.append((time.time() - t0, len(dv["idx"])))
    return np.concatenate(out)


def perdida_np(tipo, y, p):
    """Perdida de validacion (entropia cruzada) a partir de las probabilidades."""
    p = np.clip(p, 1e-7, 1 - 1e-7)
    if tipo == "multiclase":
        return float(-np.mean(np.log(p[np.arange(len(y)), y])))
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))'''),
# --- entrenamiento: aumento por imagen, perdida de validacion y tiempos
('''    pol = politica_aumento(cfg, datos)
    torch.manual_seed(cfg["semilla"])''',
'''    por_region = TAREAS[t].get("region") is None and cfg.get("aumento", "politica") == "politica"
    pol = None if por_region else politica_aumento(cfg, datos)
    torch.manual_seed(cfg["semilla"])'''),
('''        perdidas, omitidos = [], 0
        pos = rng.choice(len(dt["idx"]), size=n, replace=True, p=dt["peso"] / dt["peso"].sum())
        for k in range(0, n, batch):
            b = pos[k:k + batch]
            u8 = np.stack([aumentar(base[i], pol, rng) if pol else base[i] for i in dt["idx"][b]])''',
'''        perdidas, omitidos = [], 0
        if DEVICE.type == "cuda":
            torch.cuda.synchronize()
        t_ep = time.time()
        pos = rng.choice(len(dt["idx"]), size=n, replace=True, p=dt["peso"] / dt["peso"].sum())
        for k in range(0, n, batch):
            b = pos[k:k + batch]
            if por_region:
                pols = [politica_aumento(cfg, datos, r) for r in dt["region"][b]]
                u8 = np.stack([aumentar(base[i], pp, rng) if pp else base[i] for i, pp in zip(dt["idx"][b], pols)])
            else:
                u8 = np.stack([aumentar(base[i], pol, rng) if pol else base[i] for i in dt["idx"][b]])'''),
('''        ex, auc = metricas(tipo, dv["y"], predecir(modelo, cfg, datos))
        fila = {"epoca": ep, "min": (time.time() - t0) / 60, "perdida": float(np.mean(perdidas)) if perdidas else np.nan,
                "val_exactitud": ex, "val_auc": auc, "pasos_omitidos": omitidos}''',
'''        if DEVICE.type == "cuda":
            torch.cuda.synchronize()
        seg_fit = time.time() - t_ep
        tp = []
        pv = predecir(modelo, cfg, datos, tiempos=tp)
        ex, auc = metricas(tipo, dv["y"], pv)
        perd = float(np.mean(perdidas)) if perdidas else np.nan
        vperd = perdida_np(tipo, dv["y"], pv)
        fila = {"epoca": ep, "min": (time.time() - t0) / 60, "perdida": perd, "val_perdida": vperd, "brecha": vperd - perd,
                "val_exactitud": ex, "val_auc": auc, "pasos_omitidos": omitidos, "seg_entrenamiento": seg_fit,
                "seg_prediccion_val": tp[0][0], "ms_por_imagen_prediccion": 1000 * tp[0][0] / max(tp[0][1], 1)}'''),
('''        log("%s | ep %d/%d | %.1f min | perdida %.3f | val %.3f%s" % (cfg["nombre"], ep, cfg["epocas"], fila["min"],
            fila["perdida"], ex, " | omitidos %d" % omitidos if omitidos else ""))''',
'''        log("%s | ep %d/%d | %.1f min | perdida %.3f | val perdida %.3f | val %.3f%s" % (cfg["nombre"], ep, cfg["epocas"],
            fila["min"], fila["perdida"], vperd, ex, " | omitidos %d" % omitidos if omitidos else ""))'''),
# --- tiempos en el resultado
('''    res = {"cfg": cfg, "minutos": (time.time() - t0) / 60, "historia": historia,''',
'''    h = historia
    tiempos = {"min_entrenamiento": sum(f.get("seg_entrenamiento", 0) for f in h) / 60,
               "ms_por_imagen_prediccion": float(np.median([f["ms_por_imagen_prediccion"] for f in h if "ms_por_imagen_prediccion" in f]))
               if any("ms_por_imagen_prediccion" in f for f in h) else None}
    res = {"cfg": cfg, "minutos": (time.time() - t0) / 60, "historia": historia, "tiempos": tiempos,'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:80]
    s = s.replace(a, b)
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
