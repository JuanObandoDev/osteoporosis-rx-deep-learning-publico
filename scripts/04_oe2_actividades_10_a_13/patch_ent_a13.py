p = "entrenamiento.py"
s = open(p, encoding="utf-8").read().replace("\r\n", "\n")
R = [
# docstring
('"""Entrenamiento de un modelo por tarea (OE2, Fase 3, actividades 12 y 13).\n',
 '"""Entrenamiento de un modelo por tarea (OE2, Fase 3, actividades 12 y 13).\n\nTareas binarias de la Actividad 13 (enfoque acordado con el asesor el 2026-10-14): hallazgo asociado a osteoporosis\nfrente a normal en cada region (rodilla: baja masa osea; cadera: fractura; mandibula: exploratoria con DENTEX).\n'),
# import metricas
("from sklearn.metrics import balanced_accuracy_score, roc_auc_score\n",
 "from sklearn.metrics import (average_precision_score, balanced_accuracy_score, f1_score, matthews_corrcoef,\n                             roc_auc_score)\n"),
# tareas binarias
('''    "dental": {"tarea": "diagnostico_dental", "region": "mandibula", "tipo": "multietiqueta",
               "clases": ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"]},
}''',
'''    "dental": {"tarea": "diagnostico_dental", "region": "mandibula", "tipo": "multietiqueta",
               "clases": ["Caries", "Deep Caries", "Periapical Lesion", "Impacted"]},
    # Binarias (Actividad 13): la clase positiva es la segunda; "mapa" agrupa las etiquetas del corpus
    "osteoporosis_bin": {"tarea": "osteoporosis_rodilla", "region": "rodilla", "tipo": "multiclase",
                         "clases": ["normal", "baja_masa_osea"],
                         "mapa": {"normal": "normal", "osteopenia": "baja_masa_osea", "osteoporosis": "baja_masa_osea"}},
    "pelvixnet_bin": {"tarea": "fractura_pelvixnet", "region": "cadera", "tipo": "multiclase",
                      "clases": ["normal", "fractura"],
                      "mapa": {"normal": "normal", "fractura_cadera": "fractura", "fractura_pelvis": "fractura"}},
}'''),
# mapa en preparar_datos
('''            if v["tipo"] == "multiclase":
                assert set(s["etiqueta"]) <= set(v["clases"]), (t, set(s["etiqueta"]) - set(v["clases"]))
                y = s["etiqueta"].map({c: i for i, c in enumerate(v["clases"])}).values.astype(np.int64)''',
'''            if v["tipo"] == "multiclase":
                etiq = s["etiqueta"].map(v["mapa"]) if "mapa" in v else s["etiqueta"]
                assert set(etiq) <= set(v["clases"]), (t, set(etiq) - set(v["clases"]))
                y = etiq.map({c: i for i, c in enumerate(v["clases"])}).values.astype(np.int64)'''),
('''            peso = s["peso_muestreo"].values.astype(float) if part == "entrenamiento" else None''',
'''            peso = s["peso_muestreo"].values.astype(float) if part == "entrenamiento" else None
            if peso is not None and "mapa" in v:
                # los pesos del corpus balancean las clases originales; se recalculan para las clases agrupadas (x fuente)
                clave_cf = etiq.astype(str) + "|" + s["dataset"]
                peso = (1.0 / clave_cf.map(clave_cf.value_counts())).values.astype(float)'''),
]
for a, b in R:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)

# metricas completas para tareas binarias
a = '''def remuestreos(grupos, n=1000, seed=42):'''
b = '''def metricas_binarias(y, p):
    """Metricas para datos desbalanceados (clase positiva = 1, umbral 0,5)."""
    pos = p[:, 1] if p.ndim == 2 else p
    pred = (pos >= 0.5).astype(int)
    tp, tn = int(((pred == 1) & (y == 1)).sum()), int(((pred == 0) & (y == 0)).sum())
    fp, fn = int(((pred == 1) & (y == 0)).sum()), int(((pred == 0) & (y == 1)).sum())
    return {"exactitud_balanceada": float(balanced_accuracy_score(y, pred)),
            "sensibilidad": tp / max(tp + fn, 1), "especificidad": tn / max(tn + fp, 1),
            "f1": float(f1_score(y, pred, zero_division=0)), "mcc": float(matthews_corrcoef(y, pred)),
            "auc_roc": float(roc_auc_score(y, pos)) if 0 < y.sum() < len(y) else float("nan"),
            "auc_pr": float(average_precision_score(y, pos)) if y.sum() > 0 else float("nan"),
            "prevalencia": float(y.mean()), "vp": tp, "vn": tn, "fp": fp, "fn": fn}


def remuestreos(grupos, n=1000, seed=42):'''
assert s.count(a) == 1
s = s.replace(a, b)

# correr: predicciones en varias particiones y pesos en carpeta aparte
a = '''def correr(cfg, datos, salida, log=print, guardar_pesos=False):
    """Entrena una configuracion si no estaba hecha. Guarda res__<nombre>.json (configuracion, historia y metricas
    finales), pred__<nombre>.npz (probabilidades de validacion) y, si se pide, pesos__<nombre>.pt."""'''
b = '''def correr(cfg, datos, salida, log=print, guardar_pesos=False, particiones_pred=("validacion",)):
    """Entrena una configuracion si no estaba hecha. Guarda res__<nombre>.json (configuracion, historia y metricas
    finales de validacion), pred__<nombre>.npz (probabilidades de validacion), pred__<nombre>__<particion>.npz para las
    demas particiones pedidas y, si se pide, pesos__<nombre>.pt (guardar_pesos=True: en salida; o una carpeta)."""'''
assert s.count(a) == 1
s = s.replace(a, b)
a = '''    np.savez_compressed(os.path.join(salida, "pred__%s.npz" % cfg["nombre"]), proba=proba, claves=dv["claves"])
    if guardar_pesos:
        torch.save(modelo.state_dict(), os.path.join(salida, "pesos__%s.pt" % cfg["nombre"]))
    res = {"cfg": cfg, "minutos": (time.time() - t0) / 60, "historia": historia,
           "final": {"exactitud": ex, "auc": auc}, "version_corpus": datos["version"]["version"],'''
b = '''    np.savez_compressed(os.path.join(salida, "pred__%s.npz" % cfg["nombre"]), proba=proba, claves=dv["claves"])
    for part in particiones_pred:
        if part != "validacion" and (cfg["tarea"], part) in datos["DATOS"]:
            np.savez_compressed(os.path.join(salida, "pred__%s__%s.npz" % (cfg["nombre"], part)),
                                proba=predecir(modelo, cfg, datos, part), claves=datos["DATOS"][(cfg["tarea"], part)]["claves"])
    if guardar_pesos:
        carpeta = salida if guardar_pesos is True else guardar_pesos
        os.makedirs(carpeta, exist_ok=True)
        torch.save(modelo.state_dict(), os.path.join(carpeta, "pesos__%s.pt" % cfg["nombre"]))
    final = {"exactitud": ex, "auc": auc}
    if TAREAS[cfg["tarea"]]["tipo"] == "multiclase" and len(TAREAS[cfg["tarea"]]["clases"]) == 2:
        final.update(metricas_binarias(dv["y"], proba))
    res = {"cfg": cfg, "minutos": (time.time() - t0) / 60, "historia": historia,
           "final": final, "version_corpus": datos["version"]["version"],'''
assert s.count(a) == 1
s = s.replace(a, b)
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
