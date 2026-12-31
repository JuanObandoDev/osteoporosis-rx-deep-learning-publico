# Interfaz web

Prototipo de investigación para leer radiografías de rodilla, cadera y mandíbula con el pipeline de la tesis. No es un dispositivo médico.
Está hecha con React y Vite; el análisis lo hace la API de `app/backend` (FastAPI).

## Uso

Desde la raíz del repositorio, con las dependencias de `requirements.txt` y `app/backend/requirements.txt`, y los pesos en
`resultados/tesis_modelos/pipeline` (no están en git; `PIPELINE_PESOS` cambia la ruta):

```
npm --prefix app/frontend install
npm --prefix app/frontend run build
python -m uvicorn app.backend.main:app --port 8000
```

La API entrega la interfaz compilada en http://localhost:8000. Para desarrollar, deja la API encendida y usa
`npm --prefix app/frontend run dev`. `npm --prefix app/frontend run lint` revisa el código.

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/paginas` | Una página por sección: inicio, resultados, modelos, datos, explicabilidad, especialistas, manual y glosario |
| `src/componentes` | Visor, resultado, pipeline, gráficos y marcado de zonas |
| `src/servicios` | Llamadas a la API |
| `src/contenido` | Cifras que exportan los scripts de `scripts/30_interfaz_datos` |
| `public/ejemplos` | Radiografías de ejemplo; no están en git, se crean con `scripts/30_interfaz_datos/exportar_ejemplos.py` |

La lectura de especialistas se explica en `scripts/32_lectura_especialistas/LEEME.md`.
