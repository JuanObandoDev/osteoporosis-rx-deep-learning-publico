# Scripts de trabajo

Scripts auxiliares escritos durante el desarrollo, organizados por etapa. Se conservan para que el proceso sea
trazable: muestran cómo se generaron los notebooks, cómo se redactaron y editaron las bitácoras y la propuesta, y las
pruebas que se hicieron antes de cada corrida.

| Carpeta | Contenido |
|---|---|
| `01_oe1_y_auditorias` | Bitácora del OE1, primeras auditorías y figuras. |
| `02_oe2_actividades_2_a_4` | Generadores y pruebas de las auditorías, los análisis exploratorios, la síntesis y el registro de selección de modelos. |
| `03_oe2_actividades_5_a_9` | Generadores de los notebooks de deduplicación, armonización, corpus, aumento y documentación, y la redacción de esas actividades. |
| `04_oe2_actividades_10_a_13` | Generadores de los notebooks de selección, estrategia, protocolo y entrenamiento; redacción de las actividades 10 a 13; propuesta v2. |
| `05_modelo_unificado_y_documentos` | Análisis del modelo unificado y del umbral, ajustes de las bitácoras, propuesta v3, verificación de referencias y figuras propias. |
| `06_informe_avances` | Generador del informe de avances de Investigación II (OE1 y OE2): contenido, referencias IEEE verificadas, diagramas, capturas de notebooks y actualización de campos con Word. Las figuras de las bitácoras se extraen con `dump.py`. |
| `07_diagnostico_entrenamiento` | Generador de diagnosticoEntrenamiento.ipynb (OE2, A13 segunda iteración) y redacción de la subsección «Diagnóstico del entrenamiento» en la bitácora OE2. |
| `08_corpus_v3` | Revisión de población (láminas, registro de la clasificación, herramienta HTML) y generador de corpusV3.ipynb. |

Prefijos habituales: `build_*` genera un notebook, `*_bitacora` redacta una actividad en la bitácora, `patch_*` corrige
un notebook o documento ya generado, `test_*`/`prep_*` preparan pruebas locales con datos sustitutos.

Los scripts usan rutas absolutas del equipo en que se ejecutaron y no están pensados para correrse tal cual: el código
reproducible está en `src/` y en los notebooks.
