# Resultados

Copia de las salidas livianas que los notebooks guardan en Google Drive, con la misma estructura de carpetas:

| Carpeta | Contenido |
|---|---|
| `tesis_clustering_cache/` | Índices auditados, tablas de sondas y comparativas de las actividades 2, 3, 6 y 8. |
| `tesis_corpus/` | Índices de los corpus v1 y v2 (`corpus_v*.csv`), manifiestos, parámetros de armonización, política de aumento, fichas y sumas de verificación. Las imágenes no se incluyen. |
| `tesis_complemento/` | Selección y análisis del dataset complementario de mandíbula (Cluj-Napoca). |
| `tesis_modelos/` | Cribado de modelos, estrategia, protocolo, entrenamiento por tarea y modelo unificado: métricas, historias de entrenamiento, predicciones (`pred__*.npz`), figuras y el diagnóstico del entrenamiento (`unificado/diagnostico`); lo del umbral de Youden, retirado, queda en `unificado/archivo_umbral_youden`. |
| `tesis_figuras_legibles/` | Versiones ampliadas de las figuras de la bitácora del OE2. |

No se incluyen los pesos de los modelos ni las cachés de embeddings (`emb__*.npz`, `a6v1__*.npz`, etc.), que se
regeneran con los notebooks; tampoco los archivos de más de 5 MB.
