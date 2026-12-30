# Objetivo específico 3 — Actividades desglosadas

> **OE3.** Aplicar un protocolo experimental de validación utilizando métricas de desempeño generales y para datos
> desbalanceados (exactitud, exactitud balanceada, sensibilidad, especificidad, F1-score, AUC-ROC, AUC-PR y MCC) para
> medir el rendimiento de los modelos y contrastar sus predicciones con la interpretación de uno o varios especialistas.

Corresponde a la fase de **Evaluación** de CRISP-DM. Parte de lo que entrega el OE2: el pipeline de tres capas con su
configuración fijada antes de abrir la prueba (bitácora OE2, «Pipeline formado»; parámetros en
`scripts/24_pipeline_formado/pipeline_formado.json`), y los pesos y las probabilidades de validación, prueba y prueba
externa de todas las arquitecturas, todavía sin evaluar en la prueba:

| Posición | Tarea | Arquitectura | Semilla | Umbral |
|---|---|---|---|---|
| Capa 0 | La imagen parece o no una radiografía (color, imagen casi uniforme, distancia a las radiografías de entrenamiento) | Características de la capa 2 | 44 | Distancia 0,050; color 5 %; desviación 8 (`scripts/26_capa0/capa0.json`) |
| Capa 1 | La radiografía cumple o no los criterios del estudio (anomalía: no adulto, osteosíntesis o prótesis) | EfficientNet-B3 | 44 | 0,5 |
| Capa 2 | Región: rodilla, cadera, mandíbula u otra (región no disponible) | ResNet34-OAI | 44 | Clase más probable |
| Capa 3, rodilla | Baja masa ósea frente a normal | Swin-T | 44 | Youden (0,6160) |
| Capa 3, cadera | Fractura frente a normal | EfficientNet-B3 | 43 | Youden (0,1019) |
| Capa 3, mandíbula | Lesión ósea (periodontitis apical o reabsorción) frente a normal | EfficientNet-B3 | 43 | Youden (0,9968) |

**Regla general:** nada de lo que se observe en la prueba o en la prueba externa se usa para cambiar los modelos, los
umbrales, las semillas ni el análisis. Cualquier cambio posterior se reporta como análisis posterior, no como resultado
principal.

---

## Actividad 1 — Plan de análisis estadístico (preregistro)

Escribir y versionar el plan **antes** de calcular cualquier métrica de prueba.

- Configuración evaluada: la de la tabla anterior, sin cambios.
- Predicciones de prueba: se regeneran con el módulo `src/pipeline` en un solo equipo (RTX 3050), el mismo que usa la
  interfaz, después de versionar este plan. No se usan las probabilidades de prueba calculadas en TORRE: en
  EfficientNet-B3 la diferencia de hardware cambia algunas decisiones (3 de 1 618 en validación; verificación en
  `scripts/25_verificacion_pipeline`).
- Desenlaces primarios: sensibilidad y especificidad de cada región (rodilla, cadera, mandíbula) en la prueba interna,
  con el umbral de Youden fijado en el OE2.
- Análisis secundario fijado de antemano: las mismas métricas con el umbral 0,5, para medir el efecto de Youden.
- Referencias de especialistas: cadera, C18 (radiólogos y ortopedistas en radiografía AP de pelvis); mandíbula, C21
  (pérdida ósea periodontal) y C22 (lesión periapical, solo sensibilidad); rodilla, C25 solo como referencia cercana
  (columna), porque no hay estudios de especialistas en radiografía de rodilla.
- Hipótesis de no inferioridad frente a los especialistas, con margen de 0,05 sobre la sensibilidad y la especificidad.
- Pruebas: McNemar para proporciones pareadas (cuando el especialista lee las mismas radiografías) o, con varios
  lectores, Obuchowski-Rockette. Frente a la literatura, comparación del IC95 del modelo con el valor publicado.
  Desenlace secundario: AUC-ROC, comparado con DeLong.
- IC95 por bootstrap agrupado por radiografía o paciente.
- Resto de arquitecturas y semillas como análisis secundario con corrección de Holm.
- Regla para contar los errores del pipeline de punta a punta (Actividad 3), definida de antemano.
- Subgrupos, robustez, calibración y líneas base definidos de antemano (actividades 4 a 7).
- Registrar el commit y el hash del archivo del plan antes de la Actividad 2.

**Entregable:** `plan_analisis_OE3` (documento y JSON con los parámetros), versionado en git.

## Actividad 2 — Evaluación de cada capa en la prueba interna

- Aplicar los modelos elegidos de cada capa a la prueba interna, con su semilla y su umbral, mediante el módulo
  `src/pipeline` (predicciones regeneradas en este equipo).
- Capa 1: sensibilidad para detectar anomalías (la que más importa: una anomalía no detectada llega a la capa 3) y
  especificidad, por región y por tipo de anomalía (no adulto, osteosíntesis o prótesis).
- Capa 2: exactitud por región y desempeño en la clase «otra región» (cuántas placas de otra región se rechazan).
- Capa 3: métricas generales y para datos desbalanceados con IC95 por región (hallazgo frente a normal), solo sobre
  radiografías válidas, con el umbral de Youden y, como análisis secundario, con 0,5.
- Matrices de confusión, curvas ROC y precisión-sensibilidad.

**Entregable:** tablas y figuras de desempeño en prueba por capa (notebook de evaluación, sin GPU).

## Actividad 3 — Validación del pipeline de punta a punta

- Módulo `src/pipeline`, que encadena las tres capas y lee su configuración de `pipeline_formado.json`. Es el mismo
  código que usa la interfaz, para que lo evaluado y lo mostrado sean lo mismo. Ya verificado con la validación: el
  preprocesamiento reproduce el corpus píxel a píxel en 381 radiografías originales.
- Pasar cada radiografía de la prueba interna por las capas 0 a 3 en orden y registrar dónde termina: rechazada como no
  radiografía, rechazada por anomalía, región no disponible o resultado de hallazgo.
- Métricas del pipeline completo por región: una radiografía válida que se rechaza (en la capa 0 o la 1) o se envía a
  otra región cuenta como error, igual que una anomalía que llega a la capa 3. En validación, la capa 0 rechaza 4 de
  677 radiografías.
- Comparar el desempeño de la capa 3 sola (con la región real) con el del pipeline completo, para medir cuánto se pierde
  por los errores de las capas 1 y 2.
- Tiempo de predicción por radiografía del pipeline completo.

## Actividad 4 — Prueba externa y generalización

- Prueba externa de rodilla (Mendeley fxjm8fb6mw) y de mandíbula (panorámicas de otras clínicas de Cluj-Napoca), por
  capa y de punta a punta.
- Subgrupos por fuente (FracAtlas frente a PelviXNet) y, en rodilla, por tipo de placa (bilateral frente a una rodilla),
  para medir el efecto del atajo detectado en el OE2; en la capa 1, desempeño por fuente de las anomalías.
- Comparación del desempeño interno frente al externo.

## Actividad 5 — Calibración y estabilidad del umbral

- Curvas de calibración y puntuación de Brier por capa y por región.
- En cadera y mandíbula, cuánto cambian la sensibilidad y la especificidad de la prueba frente a las de validación,
  porque sus umbrales de Youden están en los extremos (0,10 y 0,997).
- Documentar cómo cambian la sensibilidad y la especificidad si las probabilidades se recalibran con la validación (sin
  usar la prueba para elegir nada), como análisis secundario.

## Actividad 6 — Robustez y reproducibilidad

- Perturbaciones controladas sobre la prueba: contraste, brillo, ruido y rotaciones leves; caída de desempeño por nivel,
  en cada capa y en el pipeline completo.
- Variabilidad entre las tres semillas y entre pliegues como medida de reproducibilidad.

## Actividad 7 — Líneas base

- Control negativo del atajo: clasificador que solo usa tamaño, brillo y contraste de la imagen.
- Línea base tradicional: descriptores de textura (GLCM, LBP o dimensión fractal) con un clasificador clásico.
- Ambas se entrenan solo con entrenamiento y validación y se evalúan en la prueba con el mismo protocolo.

## Actividad 8 — Comparación con los especialistas de la literatura

- Comparar la sensibilidad y la especificidad de cada región (capa 3 y pipeline completo) con las referencias de la
  Actividad 1, con el margen de 0,05.
- Declarar las diferencias entre estudios: población, estándar de referencia, prevalencia y tipo de placa. F1 y MCC no
  se comparan, porque dependen de la prevalencia de cada estudio.
- Esta comparación se hace siempre, haya o no lectores propios.

## Actividad 9 — Diseño y preparación de la lectura de especialistas

> **Actualización, 30 de diciembre de 2026:** el diseño quedó en la Enmienda 2 del plan de análisis (rodilla y cadera, 30 radiografías por
> región, la misma lista para todos). La página de lectura está en la interfaz, sección Especialistas.

> **En pausa:** sin respuesta de David hasta ahora. Las actividades 9 y 10 se retoman si hay un lector disponible; mientras
> tanto, la comparación con especialistas se hace con la literatura (Actividad 8).

- Definir los lectores: David como lector disponible y, si se consiguen, más especialistas (radiólogos para rodilla y
  cadera; odontólogo o radiólogo oral y maxilofacial para mandíbula).
- Seleccionar la muestra de lectura (prueba interna o submuestra estratificada por región, clase y fuente) y justificar
  su tamaño para el margen de no inferioridad.
- Preparar el formulario de lectura (hallazgo sí/no y confianza de 1 a 5), el instructivo, el orden aleatorio de las
  imágenes y el formato de la imagen que verá cada lector.
- Consentimiento informado de los lectores y aval del comité de ética de la Universidad CESMAG.

## Actividad 10 — Lectura de especialistas y comparación con el modelo

> **En pausa**, igual que la Actividad 9.

- Lectura independiente y a ciegas de la etiqueta y de la predicción del modelo.
- Con un solo lector: comparación pareada con McNemar y análisis de los casos en que discrepan; no se calcula
  concordancia entre lectores.
- Con dos o más lectores: concordancia con kappa (en relación con la variabilidad caracterizada en el OE1),
  Obuchowski-Rockette y curvas ROC de los lectores a partir de la escala de confianza.
- Contraste de la hipótesis de no inferioridad sobre la sensibilidad y la especificidad (y de superioridad solo si se
  cumple la primera), con el pipeline completo y con el modelo de hallazgos de cada región.

## Actividad 11 — Registro comparativo del OE3

- Tabla comparativa final: capas, pipeline completo, especialistas (lectores y literatura), líneas base, prueba interna
  y externa.
- Listas de verificación CLAIM 2024, TRIPOD+AI y STARD 2015 completadas para lo que corresponde al OE3.

---

### Orden sugerido

Las actividades 1 a 8 no dependen de lectores propios y pueden hacerse primero, en ese orden; la Actividad 1 va antes
de abrir la prueba. Las actividades 9 y 10 están en pausa hasta tener un lector disponible. La explicabilidad (Grad-CAM, LIME y pruebas de cordura) corresponde al OE4. La interfaz se
construye con el módulo del pipeline de la Actividad 3 y no muestra resultados como validados hasta terminar el OE3.

### Pendiente con el asesor

- Si la comparación con los especialistas se hace sobre el pipeline completo, sobre la capa 3 o sobre ambos (por ahora
  se plantean ambos).
- Si se retoma la lectura de especialistas: sobre toda la prueba interna o una submuestra, y en qué regiones.
