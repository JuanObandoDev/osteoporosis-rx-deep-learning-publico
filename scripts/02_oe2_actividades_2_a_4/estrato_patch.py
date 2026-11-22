import json, sys
sys.stdout.reconfigure(encoding="utf-8")
ANCLA = "df_sondas = pd.DataFrame(filas_sonda)\n"
NUEVO = '''# --- 5) Senal DENTRO de cada estrato de procedencia (sin armonizar) ---
# Si las clases vienen de fuentes distintas, la senal podria ser procedencia. Dentro de un estrato
# (mismo formato y misma convencion de nombre) ese atajo desaparece: si la senal se mantiene,
# no la explica el origen del archivo.
MIN_ESTRATO = 3 * MIN_POR_CLASE_SONDA
if PROC.shape[1]:
    _estrato = PROC.astype(str).agg(" | ".join, axis=1).values
    for est in sorted(set(_estrato)):
        m = SIN_CONFLICTO & (_estrato == est)
        _, cuentas = np.unique(np.asarray(Y_TRUE)[m].astype(str), return_counts=True)
        if len(cuentas) < len(CLASSES) or cuentas.min() < MIN_ESTRATO:
            continue
        for (model_name, method), X in sorted(EMBEDDINGS.items()):
            if method != "identity":
                continue
            r = evaluar_sonda(l2(X)[m], np.asarray(Y_TRUE)[m], GRUPOS[m])
            if r:
                filas_sonda.append({"Sonda": "senal_estrato", "Objetivo": "clase | " + est,
                                    "Modelo": model_name, "Armonizacion": method, **r})

'''
VER_ANCLA = '''    for _, h in base[base["Sonda"] == "huella"].iterrows():'''
VER_NUEVO = '''    for _, e in base[base["Sonda"] == "senal_estrato"].iterrows():
        print("Senal dentro del estrato '%s' (%s): exactitud balanceada %.3f %s | n=%d"
              % (e["Objetivo"].split(" | ", 1)[1], e["Modelo"], e["Exactitud_balanceada"], _ic(e), e["n"]))
''' + VER_ANCLA
for i in (1, 2, 3):
    f = "analisisExploratorioDatasetRodilla%d.ipynb" % i
    raw = open(f, encoding="utf-8").read()
    if "senal_estrato" in raw:
        print(f, "ya tiene la sonda por estrato"); continue
    nb = json.loads(raw)
    for anc, nuevo in ((ANCLA, NUEVO + ANCLA), (VER_ANCLA, VER_NUEVO)):
        hits = [c for c in nb["cells"] if anc in "".join(c["source"])]
        assert len(hits) == 1, (f, anc[:30], len(hits))
        s = "".join(hits[0]["source"]).replace(anc, nuevo, 1)
        L = s.split("\n"); hits[0]["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")
