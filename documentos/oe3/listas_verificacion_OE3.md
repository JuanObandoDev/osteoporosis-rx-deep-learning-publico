# Listas de verificación del OE3 (CLAIM 2024, TRIPOD+AI y STARD 2015)

Estado al 17 de noviembre de 2026, para lo que corresponde al OE3 (evaluación). Cada fila resume, con nuestras
palabras, lo que pide la guía y dónde lo cumplimos.

**Estados**
- **Cumplido**: documentado en la bitácora, en el repositorio o en la propuesta.
- **Parcial**: hay evidencia, pero falta algo, que se indica.
- **Pendiente A9–A10**: depende de la lectura de especialistas propios, en pausa.
- **Documento final**: se redacta en el informe de la tesis (título, resumen, discusión).
- **OE4**: corresponde a la explicabilidad.
- **No disponible**: los repositorios públicos no traen el dato; se declara como limitación.

> **Numeración.** STARD 2015 se lista con su numeración oficial. CLAIM 2024 y TRIPOD+AI se agrupan por sección, porque
> no pudimos consultar en línea el texto oficial de sus listas. Antes del documento final hay que verificar la
> numeración de cada ítem contra las listas oficiales: CLAIM 2024 (Radiology: Artificial Intelligence) y TRIPOD+AI
> (BMJ 2024;385:e078378, tabla suplementaria 2).

## STARD 2015 (exactitud diagnóstica)

| Ítem | Qué pide | Dónde | Estado |
|---|---|---|---|
| 1 | Identificar el estudio como de exactitud diagnóstica, con al menos una medida | Título de la tesis | Documento final |
| 2 | Resumen estructurado | — | Documento final |
| 3 | Antecedentes y uso clínico previsto de la prueba | Propuesta v3 (planteamiento y justificación) | Cumplido |
| 4 | Objetivos e hipótesis | Propuesta v3 (hipótesis de no inferioridad) y plan OE3 A1 | Cumplido |
| 5 | Datos prospectivos o retrospectivos | Bitácora OE2 A1 (repositorios públicos, retrospectivo) | Cumplido |
| 6 | Criterios de elegibilidad | Propuesta v3 (población) y OE2 A13, tercera iteración (anomalías) | Cumplido |
| 7 | Cómo se identificaron los participantes | Bitácora OE2 A1–A2 (búsqueda y auditoría de datasets) | Cumplido |
| 8 | Lugar, entorno y fechas | Bitácora OE2 A1 (origen de cada repositorio); fechas de adquisición no disponibles | Parcial |
| 9 | Muestra consecutiva, aleatoria o por conveniencia | Bitácora OE2 A1 y A7 (conveniencia: repositorios públicos) | Cumplido |
| 10a | Prueba índice con detalle suficiente para replicarla | OE2 (pipeline formado), `src/pipeline`, `pipeline_formado.json` | Cumplido |
| 10b | Estándar de referencia con detalle | Propuesta v3 (etiqueta del repositorio) y OE2 A3 | Cumplido |
| 11 | Justificación del estándar de referencia | Propuesta v3 (validez); limitación: no hay DXA | Parcial |
| 12a | Umbrales de la prueba índice, preespecificados o exploratorios | Plan OE3 A1 (Youden fijado en el OE2; 0,5 secundario) | Cumplido |
| 12b | Umbrales del estándar de referencia | Etiquetas binarias del repositorio (OE2 A13) | Cumplido |
| 13a | Cegamiento de la prueba índice frente a la referencia | El modelo no ve la etiqueta; predicciones regeneradas antes de abrirla (A1–A2) | Cumplido |
| 13b | Cegamiento del estándar de referencia | Etiquetas previas al estudio (repositorios) | Cumplido |
| 14 | Métodos para estimar y comparar la exactitud | Plan OE3 A1, A2 y A8 (IC95 por remuestreo agrupado, Wilson, DeLong, Holm) | Cumplido |
| 15 | Manejo de resultados indeterminados | A3 (destinos del pipeline: rechazos de las capas 0–2 cuentan como error) | Cumplido |
| 16 | Datos faltantes | OE2 A2 y fuentes nuevas (JPG truncados leídos y marcados) | Cumplido |
| 17 | Análisis de variabilidad (preespecificados o exploratorios) | A4 (subgrupos), A6 (semillas, pliegues, perturbaciones), C3 (exploratorio) | Cumplido |
| 18 | Tamaño de muestra previsto y cómo se calculó | Análisis complementario 1 (potencia, posterior a la prueba) | Parcial |
| 19 | Diagrama de flujo de participantes | A3 (tabla de destinos); falta dibujarlo como diagrama | Parcial |
| 20 | Características basales demográficas y clínicas | Edad y sexo no vienen en la mayoría de los repositorios | No disponible |
| 21a | Distribución de la gravedad en los positivos | OE2 (clases por región; rodilla junta osteopenia y osteoporosis) | Parcial |
| 21b | Diagnósticos alternativos en los negativos | OE2 A3 y A13 (normales; anomalías separadas en la capa 1) | Parcial |
| 22 | Intervalo de tiempo entre la prueba índice y la referencia | No aplica: misma imagen | Cumplido |
| 23 | Tabla cruzada de resultados por estándar de referencia | A2 (matrices de confusión por capa y región) | Cumplido |
| 24 | Estimaciones de exactitud con su precisión | A2–A4 y A8 (IC95) | Cumplido |
| 25 | Eventos adversos | No aplica (estudio retrospectivo sin intervención) | Cumplido |
| 26 | Limitaciones | Bitácoras OE2 y OE3 (observaciones); sección de la tesis | Documento final |
| 27 | Implicaciones para la práctica | — | Documento final |
| 28 | Registro del estudio | Sin registro externo; preregistro versionado en git con hash (A1) | Parcial |
| 29 | Dónde consultar el protocolo | `documentos/oe3/plan_analisis_OE3.md` y `.json` | Cumplido |
| 30 | Financiación | — | Documento final |

## CLAIM 2024 (inteligencia artificial en imágenes médicas), por sección

| Sección | Qué pide | Dónde | Estado |
|---|---|---|---|
| Título y resumen | Identificar el uso de IA y el tipo de tarea | — | Documento final |
| Introducción | Contexto clínico, objetivos e hipótesis | Propuesta v3 | Cumplido |
| Diseño | Prospectivo o retrospectivo; objetivo del modelo (detección o clasificación) | Propuesta v3; OE2 A13 | Cumplido |
| Datos: fuentes | Origen, licencias y fechas de cada conjunto | OE2 A1 y A9; fichas en `corpus/` | Cumplido |
| Datos: elegibilidad y selección | Criterios de inclusión y exclusión, cuántos casos en cada paso | OE2 A5 (deduplicación), A13 tercera iteración, corpus v3 | Cumplido |
| Datos: preprocesamiento | Pasos de preparación y armonización | OE2 A6 (recetas por región); `src/pipeline/preprocesamiento.py` | Cumplido |
| Datos: anonimización y faltantes | Desidentificación y manejo de datos faltantes | Repositorios ya anonimizados; OE2 A2 | Cumplido |
| Estándar de referencia | Definición, justificación, quién etiquetó, variabilidad entre anotadores | Etiqueta del repositorio (OE2 A3); 112 conflictos excluidos (A5); sin anotadores propios | Parcial |
| Particiones | Asignación por paciente o grupo, sin fuga; prueba aparte | OE2 A7 y corpus v3 (partición por grupo); verificaciones | Cumplido |
| Modelo | Arquitecturas, software, inicialización (preentrenamiento) | OE2 A10–A12; `src/entrenamiento.py`; `requirements.txt` | Cumplido |
| Entrenamiento | Hiperparámetros, aumento, selección del modelo final | OE2 A8, A12 y A13 (protocolo, validación cruzada de 5 pliegues, selección) | Cumplido |
| Evaluación: métricas | Métricas, umbrales y pruebas estadísticas preespecificadas | Plan OE3 A1; A2 | Cumplido |
| Evaluación: robustez | Sensibilidad a perturbaciones y a semillas | A6; análisis complementario 2 | Cumplido |
| Evaluación: validación externa | Desempeño en datos de otra institución | A4 (rodilla y mandíbula); cadera sin externa, solo por fuente | Parcial |
| Evaluación: explicabilidad | Métodos de interpretabilidad y su validación | Grad-CAM preliminar sin validar en la interfaz | OE4 |
| Evaluación: comparación con lectores | Lectores humanos sobre los mismos casos | Literatura (A8); lectores propios en pausa | Pendiente A9–A10 |
| Resultados: flujo y características | Diagrama de flujo; demografía | A3 (destinos); demografía no disponible | Parcial |
| Resultados: desempeño | Métricas con IC95 por subgrupo; análisis de errores | A2–A4, A7 y A8; casos que fallan en A2 (anomalías no detectadas) | Cumplido |
| Resultados: calibración | Calibración de las probabilidades | A5 (curvas, Brier, Platt en validación) | Cumplido |
| Discusión | Limitaciones, sesgos, generalización, uso previsto | Observaciones de las bitácoras; C2 y C3 | Documento final |
| Otra información | Registro, protocolo, código y datos disponibles, financiación | Plan A1 en git; repositorio privado (abrir al publicar); financiación en el documento final | Parcial |

## TRIPOD+AI (modelos de predicción con IA), por sección

| Sección | Qué pide | Dónde | Estado |
|---|---|---|---|
| Título y resumen | Desarrollo o evaluación del modelo, población y desenlace | — | Documento final |
| Introducción | Contexto, uso previsto, usuarios y desigualdades en salud conocidas | Propuesta v3; desigualdades no analizables sin datos demográficos | Parcial |
| Objetivos | Desarrollo, evaluación o ambos | Propuesta v3 (OE2 desarrollo, OE3 evaluación) | Cumplido |
| Fuentes de datos | Origen, fechas y representatividad de los datos | OE2 A1, A9 y fichas del corpus | Cumplido |
| Participantes | Entorno, elegibilidad, tratamientos | Propuesta v3 (población); OE2 | Cumplido |
| Preparación de datos | Preprocesamiento y control de calidad | OE2 A2, A5 y A6 | Cumplido |
| Desenlace | Definición y cómo se evaluó; cegamiento | OE2 A13 (tareas binarias); A1–A2 | Cumplido |
| Predictores | Imagen de entrada y su preparación | OE2 A6; `src/pipeline` | Cumplido |
| Tamaño de muestra | Justificación para el desarrollo y la evaluación | Análisis complementario 1 (posterior) | Parcial |
| Datos faltantes | Manejo | OE2 A2 | Cumplido |
| Métodos analíticos | Arquitectura, entrenamiento, ajuste, validación interna | OE2 A10–A13 | Cumplido |
| Desbalance de clases | Cómo se trató | OE2 A7 y A13 (pesos jerárquicos); métricas para desbalance | Cumplido |
| Equidad | Análisis por subgrupos sociodemográficos | Sin variables demográficas; subgrupos por fuente (A4) | No disponible |
| Salida del modelo | Probabilidad, umbral y cómo se presenta | Youden del OE2; interfaz con puntaje reescalado | Cumplido |
| Desarrollo frente a evaluación | Diferencias entre los datos de entrenamiento y de evaluación | A4 (prueba externa) y C2 (huella de la fuente) | Cumplido |
| Medidas de desempeño | Discriminación, calibración y utilidad | A2, A5; utilidad clínica (curva de decisión) no evaluada | Parcial |
| Actualización del modelo | Recalibración o ajuste en otro entorno | C3 (ajuste local del umbral, exploratorio) | Cumplido |
| Ética | Aprobación y consentimiento | Propuesta v3 (Res. 8430/1993; datos públicos anonimizados); aval para lectores pendiente | Parcial |
| Ciencia abierta | Financiación, conflictos, protocolo, registro, datos y código | Protocolo en git; código en el repositorio; datos públicos con sus licencias | Parcial |
| Participación de pacientes y público | Si hubo y cómo | No hubo | Documento final |
| Resultados: participantes y flujo | Número de casos en cada etapa | A3 (destinos) y OE2 (conteos del corpus) | Cumplido |
| Resultados: desempeño | Con IC95, en todos los conjuntos y subgrupos | A2–A4, A8, C1–C3 | Cumplido |
| Discusión | Interpretación, limitaciones, uso y trabajo futuro | — | Documento final |

## Pendientes que surgen de las listas

1. Lectores propios (A9–A10): CLAIM «comparación con lectores» y aval de ética para los lectores.
2. Explicabilidad validada (OE4).
3. Diagrama de flujo del pipeline (STARD 19). Ya están los datos de A3; falta dibujarlo.
4. Registro externo del estudio. Hoy solo existe el preregistro en git.
5. Curva de decisión (utilidad clínica). Es opcional, porque el modelo no está pensado para decidir tratamientos.
6. Verificar la numeración de CLAIM 2024 y TRIPOD+AI contra las listas oficiales.
