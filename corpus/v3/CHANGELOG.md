# Registro de cambios del corpus

## v3 — 2026-10-29
- Etiquetas por capa del pipeline (capa 1 anomalia, capa 2 region, capa 3 hallazgo) sobre las 2997 imagenes revisadas del v2 y 1779 de fuentes nuevas (Emory MRKR, FracAtlas original): 4417 validas y 359 anomalias.
- Las placas pediatricas, dudosas o con metal pasan a ser anomalia; las que no muestran la region, 'otra' region.
- Entrada comun de las capas 1 y 2 (G0+I0, columna ruta_capas12); en mandibula se agrega la version G0+I0.
- Particiones del v2 conservadas salvo FracAtlas, reparticionado; fuentes nuevas 70/15/15 por grupo; pesos por capa; v2 sin cambios.

## v2 — 2026-10-15
- Se agrega el dataset complementario de mandibula Cluj-Napoca (Zenodo 15487430): 953 panoramicas
  (886 con lesion, 67 normales), tarea lesion_mandibula, auditado, deduplicado (sin copias del corpus v1) y armonizado
  con la cadena de mandibula de la Actividad 6. Las panoramicas de otras clinicas son la prueba externa.
- Nueva columna clase_unificada (normal, osteopenia, osteoporosis, fractura, lesion).
- El resto del corpus v1 no cambia (imagenes, particiones y pesos).

## v1 — 2026-10-09
- Primera version: 13 424 imagenes de 9 datasets publicos (rodilla, cadera y mandibula),
  deduplicadas (Actividad 5), armonizadas por region (Actividad 6), particionadas sin fuga y con pesos
  (Actividad 7) y con politica de aumento por region (Actividad 8).
