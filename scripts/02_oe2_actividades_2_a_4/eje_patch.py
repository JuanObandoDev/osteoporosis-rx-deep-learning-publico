import json, sys
sys.stdout.reconfigure(encoding="utf-8")

def edit(f, reemplazos):
    raw = open(f, encoding="utf-8").read()
    nb = json.loads(raw)
    for anc, nuevo in reemplazos:
        hits = [c for c in nb["cells"] if anc in "".join(c["source"])]
        assert len(hits) == 1, (f, anc[:50], len(hits))
        s = "".join(hits[0]["source"]).replace(anc, nuevo, 1)
        L = s.split("\n"); hits[0]["source"] = [l + "\n" for l in L[:-1]] + [L[-1]]
    sang = 2 if raw.startswith('{\n  "') else 1
    open(f, "w", encoding="utf-8", newline="\n").write(json.dumps(nb, indent=sang, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f, "ok")

AUD = [
 ('''def fraccion_esquinas_negras(arr):
    """Fraccion de pixeles casi negros en las 4 esquinas. Alta = imagen rotada en un angulo
    arbitrario (artefacto de aumentacion) o placa con bordes negros."""
    a = to_uint8(arr)
    c = max(4, min(a.shape[:2]) // 12)
    esq = np.concatenate([a[:c, :c].ravel(), a[:c, -c:].ravel(), a[-c:, :c].ravel(), a[-c:, -c:].ravel()])
    return float((esq <= 2).mean())
''', '''def fraccion_esquinas_planas(arr):
    """Fraccion de pixeles de relleno (casi negros o casi blancos) en las 4 esquinas. Alta =
    imagen rotada en un angulo arbitrario (la aumentacion rellena en negro o en blanco) o placa
    con bordes de relleno."""
    a = to_uint8(arr)
    c = max(4, min(a.shape[:2]) // 12)
    esq = np.concatenate([a[:c, :c].ravel(), a[:c, -c:].ravel(), a[-c:, :c].ravel(), a[-c:, -c:].ravel()])
    return float(((esq <= 2) | (esq >= 253)).mean())


def angulo_eje_oseo(arr, lado=128):
    """Angulo (0-90 grados) entre el eje principal de las estructuras mas brillantes (hueso) y la
    vertical. ~0 = placa vertical (AP tipica); valores altos = placa inclinada u horizontal."""
    a = np.asarray(Image.fromarray(to_uint8(arr)).resize((lado, lado), Image.BILINEAR), dtype=np.float32)
    c = max(2, lado // 12)
    a[:c, :c] = a[:c, -c:] = a[-c:, :c] = a[-c:, -c:] = 0      # sin el relleno de las esquinas
    yy, xx = np.nonzero(a >= np.percentile(a, 80))
    if len(xx) < 10:
        return np.nan
    cov = np.cov(np.stack([xx - xx.mean(), yy - yy.mean()]))
    vals, vecs = np.linalg.eigh(cov)
    vx, vy = vecs[:, -1]
    return float(np.degrees(np.arctan2(abs(vx), abs(vy))))
'''),
 ('''FIRMAS, GRANDES, ESQUINAS = [], [], []''', '''FIRMAS, GRANDES, ESQUINAS, ANGULOS = [], [], [], []'''),
 ('''    ESQUINAS.append(fraccion_esquinas_negras(arr))
''', '''    ESQUINAS.append(fraccion_esquinas_planas(arr))
    ANGULOS.append(angulo_eje_oseo(arr))
'''),
 ('''df_index["esquinas_negras"] = ESQUINAS
''', '''df_index["esquinas_planas"] = ESQUINAS
df_index["angulo_eje"] = ANGULOS
'''),
 ('''_rot = df_index["esquinas_negras"] > 0.9
print("Imagenes con las 4 esquinas negras (rotadas o con bordes negros): %d (%.1f%%)"
      % (int(_rot.sum()), 100 * _rot.mean()))
print("  por clase:", df_index.assign(r=_rot).groupby("clase")["r"].mean().round(3).to_dict())
''', '''_rot = df_index["esquinas_planas"] > 0.9
print("Imagenes con las 4 esquinas de relleno (rotadas o con bordes): %d (%.1f%%)"
      % (int(_rot.sum()), 100 * _rot.mean()))
print("  por clase:", df_index.assign(r=_rot).groupby("clase")["r"].mean().round(3).to_dict())
print("Angulo del eje oseo respecto de la vertical (mediana por clase, grados):",
      df_index.groupby("clase")["angulo_eje"].median().round(1).to_dict())
print("  placas inclinadas u horizontales (> 30 grados) por clase:",
      df_index.assign(i=df_index["angulo_eje"] > 30).groupby("clase")["i"].mean().round(3).to_dict())
'''),
]
for i in (1, 2, 3):
    edit("auditoriaDatasetRodilla%d.ipynb" % i, AUD)

ANA = [
 ('''                         "esquinas_negras"]''', '''                         "esquinas_planas", "angulo_eje"]'''),
 ('''if "esquinas_negras" in df_index.columns:   # rotada en angulo arbitrario = artefacto de aumentacion
    PROC["rotada"] = np.where(df_index["esquinas_negras"] > 0.9, "rotada", "sin_rotar")
''', '''if "esquinas_planas" in df_index.columns:   # rotada en angulo arbitrario = artefacto de aumentacion
    PROC["rotada"] = np.where(df_index["esquinas_planas"] > 0.9, "rotada", "sin_rotar")
'''),
 ('''("procedencia", "solo formato y nombre de archivo")''', '''("procedencia", "solo formato, nombre de archivo y rotacion")'''),
]
for i in (1, 2, 3):
    edit("analisisExploratorioDatasetRodilla%d.ipynb" % i, ANA)
