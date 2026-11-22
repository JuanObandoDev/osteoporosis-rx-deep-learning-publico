"""Media y desvio globales por acumulacion (memoria constante) en todos los analisis exploratorios."""
import glob, json, sys
sys.stdout.reconfigure(encoding="utf-8")
OLD = '''    vals = [load_gray(paths[i]).ravel() for i in sel]
    allv = np.concatenate(vals)
    return float(allv.mean()), float(allv.std() + 1e-8)'''
NEW = '''    # Se acumulan sumas imagen por imagen: concatenar 300 imagenes grandes (p. ej. panoramicas de
    # 1500 x 2900) ocupa mas de 10 GB y hace que Colab se quede sin RAM y reinicie la sesion.
    suma, suma2, n = 0.0, 0.0, 0
    for i in sel:
        a = load_gray(paths[i]).astype(np.float64).ravel()
        suma += float(a.sum())
        suma2 += float(np.dot(a, a))
        n += a.size
    media = suma / n
    return float(media), float(np.sqrt(max(suma2 / n - media ** 2, 0.0)) + 1e-8)'''
for f in sorted(glob.glob("analisisExploratorioDataset*.ipynb")):
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    n = 0
    for c in nb["cells"]:
        s = "".join(c["source"])
        if OLD in s:
            L = s.replace(OLD, NEW).split("\n")
            c["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
            n += 1
    if n:
        sang = 2 if raw.startswith('{\n  "') else 1
        open(f, "w", encoding="utf-8", newline="\n").write(
            json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "celdas corregidas:", n)
