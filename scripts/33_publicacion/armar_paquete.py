"""Reune en una carpeta fuera del repositorio solo lo que necesita el servicio publicado.

Van la interfaz compilada, la API, el pipeline y los pesos de los modelos elegidos. No van el corpus, la clave de la lectura de
especialistas, los demas modelos ni los ejemplos de mandibula. Antes: npm --prefix app/frontend run build
Uso: python scripts/33_publicacion/armar_paquete.py
"""
import hashlib, json, os, shutil, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SALIDA = os.environ.get("PAQUETE_DIR", "C:/tesis_datos/paquete_nube")
MARCA = os.path.join(SALIDA, "manifiesto.json")
sys.path.insert(0, os.path.join(RAIZ, "src"))
from pipeline.pipeline import ARQ, CONFIG, PESOS, POSICION, _ruta_pesos  # noqa: E402


def main():
    if os.path.isdir(SALIDA):
        assert os.path.exists(MARCA) or not os.listdir(SALIDA), "la carpeta %s tiene otra cosa: no se borra" % SALIDA
        shutil.rmtree(SALIDA)
    va = {}

    def copiar(origen, destino):
        d = os.path.join(SALIDA, destino); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(origen, d)
        va[destino.replace(os.sep, "/")] = hashlib.sha256(open(d, "rb").read()).hexdigest()

    for r in ("app/__init__.py", "app/backend/__init__.py", "app/backend/main.py", "app/backend/lectura.py", "app/backend/lime_ejemplos.json", "src/entrenamiento.py",
              "scripts/24_pipeline_formado/pipeline_formado.json", "scripts/26_capa0/capa0.json"):
        if os.path.exists(os.path.join(RAIZ, r)):
            copiar(os.path.join(RAIZ, r), r)
    for f in os.listdir(os.path.join(RAIZ, "src", "pipeline")):
        if f.endswith(".py"):
            copiar(os.path.join(RAIZ, "src", "pipeline", f), "src/pipeline/" + f)
    for f in ("Dockerfile", "requirements.txt"):
        copiar(os.path.join(RAIZ, "scripts", "33_publicacion", f), f)

    pesos = [_ruta_pesos(POSICION[c["posicion"]], ARQ[c["arquitectura"]], c["semilla"]) for c in json.load(open(CONFIG, encoding="utf-8"))]
    for p in pesos + [os.path.join(PESOS, "capa0", "referencia.npz")]:
        copiar(p, os.path.join("resultados", "tesis_modelos", "pipeline", os.path.relpath(p, PESOS)))

    dist = os.path.join(RAIZ, "app", "frontend", "dist")
    for carpeta, _, archivos in os.walk(dist):
        for f in archivos:
            r = os.path.relpath(os.path.join(carpeta, f), dist)
            if r.split(os.sep)[0] == "ejemplos" and "mandibula" in f.lower():
                continue
            copiar(os.path.join(carpeta, f), os.path.join("app", "frontend", "dist", r))
    b = "app/frontend/dist/ejemplos/banco.json"
    banco = {k: v for k, v in json.load(open(os.path.join(SALIDA, b), encoding="utf-8")).items() if not k.startswith("mandibula")}
    json.dump(banco, open(os.path.join(SALIDA, b), "w", encoding="utf-8"), ensure_ascii=False)
    va[b] = hashlib.sha256(open(os.path.join(SALIDA, b), "rb").read()).hexdigest()

    json.dump(va, open(MARCA, "w", encoding="utf-8"), indent=1)
    malos = [r for r in va if any(x in r.lower() for x in ("clave", "lectura.db", "corpus", ".zip")) or ("ejemplos" in r and "mandibula" in r.lower())]
    assert not malos, malos
    mb = sum(os.path.getsize(os.path.join(SALIDA, r)) for r in va) / 1e6
    print("%d archivos, %.0f MB en %s; %d modelos" % (len(va), mb, SALIDA, len(pesos)))


if __name__ == "__main__":
    main()
