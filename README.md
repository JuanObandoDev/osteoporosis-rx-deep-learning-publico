# Detección de hallazgos radiográficos asociados a osteoporosis con Deep Learning, armonización de datos e IA explicable

Trabajo de grado — Ingeniería de Sistemas, Universidad CESMAG (Pasto, Colombia).
Investigador: Juan José Obando Patiño · Asesor: Héctor Andrés Mora Paz.

**Título:** Comparación de modelos de Deep Learning y métodos clínicos para la detección de hallazgos radiográficos
asociados a osteoporosis en rodilla, cadera y mandíbula mediante armonización de datos e Inteligencia Artificial
explicable (XAI).

## Objetivos

| Objetivo | Descripción | Fase CRISP-DM | Estado |
|---|---|---|---|
| OE1 | Caracterizar las limitaciones de la interpretación clínica de radiografías óseas | Comprensión del negocio | Completo |
| OE2 | Componer un conjunto de modelos de aprendizaje profundo con armonización de datos | Comprensión de datos, preparación y modelado | Completo |
| OE3 | Validar los modelos con métricas generales y para datos desbalanceados y contrastarlos con especialistas | Evaluación | En curso: faltan las actividades 9 y 10 ([actividades](documentos/oe3/actividades_OE3.md)) |
| OE4 | Analizar la interpretabilidad (XAI) y la coherencia clínica de las regiones de atención | Despliegue | En curso: falta la actividad 7, con especialistas ([actividades](documentos/oe4/actividades_OE4.md)) |

## Estructura del repositorio

```
documentos/
  propuesta/      Propuesta de investigación (v1 original; v2 y v3 con control de cambios y su versión limpia)
  bitacoras/      Bitácoras de investigación del OE1 y del OE2
  oe3/            Actividades desglosadas del OE3
  otra_pc/        Instrucciones para ejecutar los entrenamientos en la segunda PC
notebooks/
  oe2_fase1_comprension_datos/   Auditoría técnica, análisis exploratorio y síntesis de los nueve datasets (A1–A4)
  oe2_fase2_preparacion_datos/   Deduplicación, armonización, corpus, aumento y documentación (A5–A9; corpus v2)
  oe2_fase3_modelado/            Selección de modelos, estrategia, protocolo, entrenamiento y modelo unificado (A10–A13)
  ejecuciones_otra_pc/           Copias ejecutadas (con salidas) de los entrenamientos corridos en la segunda PC
  utilidades/                    Verificación de GPU y figuras de las bitácoras
src/              Código común de entrenamiento (entrenamiento.py)
corpus/
  v1/, v2/        Ficha del corpus, registro de cambios, versión con sumas SHA-256 y función de carga
resultados/       Salidas livianas de los notebooks (tablas, métricas, predicciones, figuras), copiadas de Drive
scripts/          Scripts de trabajo por etapa: generadores de notebooks, redacción de bitácoras y propuesta, pruebas
archivo/          Material exploratorio previo, conservado como referencia histórica
```

### Notebooks por actividad (OE2)

| Actividad | Notebook(s) |
|---|---|
| A2 Auditoría técnica | `auditoriaDataset{Rodilla,Cadera,Mandibula}{1,2,3}` |
| A3 Análisis exploratorio | `analisisExploratorioDataset*`, `analisisExploratorio{Cadera,Mandibula}Conjunto` |
| A4 Síntesis comparativa | `sintesisComparativaDatasets`, `registroSeleccionModelos` |
| A5 Deduplicación | `protocoloDeduplicacion` |
| A6 Armonización | `evaluacionArmonizacion` |
| A7 Corpus v1 | `corpusArmonizado` |
| A8 Aumento de datos | `aumentoDatos` |
| A9 Documentación del corpus | `documentacionCorpus` |
| Corpus v2 (mandíbula Cluj-Napoca) | `complementoMandibulaCluj`, `corpusV2` |
| A10 Selección de modelos | `cribadoModelos` |
| A11 Estrategia de modelos | `estrategiaModelos` |
| A12 Protocolo de entrenamiento | `protocoloEntrenamiento` |
| A13 Entrenamiento (primera iteración) | `entrenamientoModelos`, `resultadosEntrenamiento` |
| A13 Modelo unificado (segunda iteración) | `modeloUnificado`, `resultadosUnificado`, `diagnosticoEntrenamiento` |

## Datos

Las imágenes **no se incluyen** en este repositorio. Provienen de repositorios públicos (Zenodo, Mendeley Data,
figshare y Kaggle) y se usan según sus licencias: CC BY 4.0 en la mayoría y uso solo no comercial en Mendeley
hxt48yk462 y en el dataset de Cluj-Napoca (Zenodo 15487430). La procedencia, la licencia y las decisiones de cada
dataset están en `corpus/v1/LEEME_corpus_v1.md` y `corpus/v2/LEEME_corpus_v2.md`.

Los notebooks leen y escriben en Google Drive (carpetas `tesis_corpus/` y `tesis_modelos/`). El corpus armonizado se
reconstruye con los notebooks de la fase 2 y se verifica con `corpus/v*/cargar_corpus.py` (sumas SHA-256 por archivo y
por imagen).

## Entorno

Python 3.12 con las dependencias de `requirements.txt`. Los entrenamientos se ejecutaron en una NVIDIA RTX 3050 (6 GB)
y en una AMD Radeon RX 9070 XT (16 GB, PyTorch con ROCm); los análisis de resultados no requieren GPU.

## Uso

Solo con fines académicos y de investigación no comercial. Si se usa este material, deben citarse los datasets de
origen indicados en las fichas del corpus.
