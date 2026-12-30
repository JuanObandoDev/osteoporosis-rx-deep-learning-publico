# Plan de análisis estadístico del OE3 (preregistro)

Versión 1, 12 de noviembre de 2026. Se versiona en git **antes** de calcular cualquier métrica de prueba. Los
parámetros que usa el código están en `plan_analisis_OE3.json`. Cualquier cambio posterior a la primera métrica de
prueba se reporta como análisis posterior, no como resultado principal.

## 1. Qué se evalúa

El pipeline fijado en el OE2 (bitácora OE2, «Pipeline formado» y «Capa 0»), sin cambios:

| Posición | Tarea | Modelo | Semilla | Decisión |
|---|---|---|---|---|
| Capa 0 | ¿Parece una radiografía? | Color, uniformidad y distancia con las características de la capa 2 | 44 | Límites de `scripts/26_capa0/capa0.json` |
| Capa 1 | Válida o anomalía | EfficientNet-B3 | 44 | Umbral 0,5 |
| Capa 2 | Rodilla, cadera, mandíbula u otra | ResNet34-OAI | 44 | Clase más probable |
| Capa 3, rodilla | Baja masa ósea frente a normal | Swin-T | 44 | Youden 0,6160 |
| Capa 3, cadera | Fractura frente a normal | EfficientNet-B3 | 43 | Youden 0,1019 |
| Capa 3, mandíbula | Lesión ósea frente a normal | EfficientNet-B3 | 43 | Youden 0,9968 |

Las predicciones se generan una sola vez con el módulo `src/pipeline`, en la RTX 3050, a partir de las imágenes
armonizadas del corpus v3: las mismas que usó el entrenamiento, con un preprocesamiento verificado píxel a píxel en
`scripts/25_verificacion_pipeline`. El filtro de color de la capa 0 no se aplica a estas imágenes, que ya están en
gris; en las radiografías originales de validación no rechazó ninguna.

## 2. Datos de prueba

Corpus v3, particiones `prueba` y `prueba_externa`, sin uso previo en entrenamiento, selección de modelos ni umbrales.
Unidad de análisis: la radiografía. Los IC95 se remuestrean por grupo de partición (`grupo_particion`), para no tratar
como independientes las placas del mismo grupo.

| Conjunto | Capa 1 (válidas / anomalías) | Capa 2 | Capa 3: normal / hallazgo |
|---|---|---|---|
| Prueba interna | 627 / 47 (665 grupos) | rodilla 225, cadera 54, mandíbula 123, otra 225 | rodilla 75 / 107; cadera 34 / 20 (FracAtlas 26 / 4, PelviXNet 8 / 16); mandíbula 10 / 113 |
| Prueba externa | 262 / 2 | rodilla 150, mandíbula 112 | rodilla (Mendeley) 27 / 123; mandíbula (otras clínicas de Cluj-Napoca) 5 / 107 |

**Tamaño previsto como limitación:** con 34 normales de cadera, 20 fracturas y 10 normales de mandíbula, los IC95 de
la especificidad y la sensibilidad en esas regiones serán anchos (del orden de ±0,15 a ±0,30). Lo declaramos de
antemano: en esas regiones el resultado más probable de la prueba de no inferioridad es «no concluyente».

## 3. Desenlaces primarios

**Sensibilidad y especificidad de la capa 3 de cada región en la prueba interna**, sobre las radiografías válidas de
esa región y con el umbral de Youden fijado en el OE2. La capa 3 se aplica con la región real, para medir el modelo de
hallazgos por sí mismo, que es lo comparable con la lectura de un especialista sobre una radiografía ya clasificada.

### Hipótesis de no inferioridad frente a la literatura

Para cada región y cada métrica (sensibilidad y especificidad), con la referencia publicada R y el margen δ = 0,05:

- H0: métrica del modelo ≤ R − δ. H1: métrica del modelo > R − δ.
- Decisión con el IC95 bilateral por remuestreo (equivale a una prueba unilateral con α = 0,025):
  - **No inferior** si el límite inferior del IC95 supera R − δ.
  - **Inferior** si el límite superior del IC95 queda por debajo de R − δ.
  - **No concluyente** en los demás casos.
- Una región es no inferior solo si lo es en sensibilidad **y** en especificidad (unión-intersección, sin corrección
  adicional dentro de la región).
- Entre las regiones con prueba formal (cadera y mandíbula) se aplica la corrección de Holm sobre los valores p
  unilaterales de cada región; el valor p de la región es el mayor de sus dos métricas.

| Región | Referencia principal | Sensibilidad | Especificidad | Referencias secundarias |
|---|---|---|---|---|
| Cadera | C18, radiólogos y ortopedistas | 0,993 | 0,877 | C18, médicos de primer contacto (0,956 / 0,822) |
| Mandíbula | C21, odontólogos (pérdida ósea periodontal) | 0,92 | 0,63 | C22, cirujanos maxilofaciales (solo sensibilidad, 0,51) |
| Rodilla | C25, radiografía convencional de columna | 0,86 | 0,36 | C25, radiografía digital (0,72 / 0,47) |

Rodilla no tiene estudios de especialistas sobre radiografía de rodilla; su comparación con C25 es **descriptiva** y
queda fuera de la corrección de Holm. F1 y MCC no se comparan con la literatura, porque dependen de la prevalencia de
cada estudio.

La comparación pareada con lectores propios (McNemar u Obuchowski-Rockette) queda en pausa mientras no haya un lector
disponible (actividades 9 y 10).

## 4. Desenlaces secundarios

1. **Capa 3, otras métricas:** exactitud, exactitud balanceada, F1 macro, MCC, AUC-ROC (IC95 de DeLong) y AUC-PR, por
   región, con IC95 por remuestreo.
2. **Umbral 0,5:** las mismas métricas de la capa 3 con 0,5, para medir el efecto de Youden.
3. **Cada capa por separado:**
   - Capa 0: fracción de radiografías reales rechazadas, por región y fuente.
   - Capa 1: sensibilidad para detectar anomalías (prioritaria) y especificidad, por región y por tipo de anomalía.
   - Capa 2: exactitud por región y sensibilidad de «otra región».
4. **Pipeline de punta a punta**, por región, con la regla de errores de la sección 5.
5. **Prueba externa:** capa 3 y punta a punta en rodilla (Mendeley) y mandíbula (otras clínicas de Cluj-Napoca); la
   diferencia frente a la prueba interna con IC95.
6. **Subgrupos:** cadera por fuente (FracAtlas y PelviXNet) y anomalías por tipo. Son descriptivos, sin pruebas de
   hipótesis, por su tamaño.
7. **Otras arquitecturas y semillas:** sus métricas de capa 3 con las probabilidades de prueba calculadas en TORRE.
   Son descriptivas y se rotulan como calculadas en otro equipo.
8. **Calibración:** curvas de confiabilidad, puntuación de Brier y error de calibración esperado (10 tramos) por
   región. Como análisis aparte, recalibración de Platt ajustada **solo con validación**, sin cambiar las decisiones del
   análisis principal.
9. **Robustez:** contraste ±20 %, brillo ±20 %, ruido gaussiano (σ = 5 y 10 en escala 0–255) y rotación ±5°; cambio
   en sensibilidad y especificidad por nivel, en cada capa y de punta a punta.
10. **Líneas base** (actividad 7): un control del atajo con tamaño, brillo y contraste, y descriptores de textura con
    un clasificador clásico, entrenados solo con entrenamiento y validación.

## 5. Regla de errores del pipeline de punta a punta

Cada radiografía de prueba recorre las capas 0 a 3 y termina en uno de cinco destinos: no radiografía, anomalía, región
no disponible, o resultado (hallazgo o sin hallazgo) en una región.

- **Anomalía real:** es acierto si termina en «no radiografía» o en «anomalía»; es error si llega a la capa 3.
- **Radiografía válida de otra región:** es acierto si termina en «región no disponible».
- **Radiografía válida de rodilla, cadera o mandíbula:** es acierto solo si pasa las capas 0 y 1, la capa 2 acierta la
  región y la capa 3 acierta el hallazgo. Para la sensibilidad y la especificidad de punta a punta, una placa con
  hallazgo que se rechaza o se envía a otra región cuenta como **falso negativo**, y una placa normal en el mismo caso
  cuenta como **falso positivo**. Es el criterio conservador: cualquier fallo de las capas previas penaliza.
- Además se reporta la **tasa de radiografías sin resultado** por región (rechazadas o mal enrutadas).

## 6. Procedimientos

- **Remuestreo:** 2 000 réplicas por grupo de partición, semilla 2026, intervalos por percentiles. Se usa Wilson en
  vez del remuestreo cuando una clase tiene menos de 10 radiografías.
- **Valores p unilaterales de no inferioridad:** fracción de réplicas con la métrica ≤ R − δ.
- **Imágenes ilegibles o con error:** se cuentan y se reportan; no se excluye ninguna después de ver resultados.
- **Orden de trabajo:** (1) versionar este plan y registrar su commit y hash; (2) generar las predicciones de prueba sin
  calcular métricas; (3) calcular los desenlaces en el orden de las secciones 3 y 4.
- **Normas de reporte:** CLAIM 2024, TRIPOD+AI y STARD 2015, en lo que corresponde al OE3.

## 7. Enmienda 1: referencia de rodilla (versión 2, 20 de noviembre de 2026)

**Qué cambia.** La referencia principal de rodilla pasa de C25 (radiografía de columna) a **C28**: Xie et al. (2024),
seis radiólogos (tres júnior y tres sénior) que clasifican radiografías anteroposteriores de rodilla en normal,
osteopenia y osteoporosis frente a densitometría (DXA y, en parte de las imágenes, ultrasonido cuantitativo), cohorte 1,
282 radiografías por lector (79 normales y 203 con baja masa ósea). El artículo publica la matriz de confusión de cada
lector; agrupando osteopenia y osteoporosis como hallazgo, calculamos:

| Referencia | Sensibilidad | Especificidad |
|---|---|---|
| C28, seis radiólogos (principal) | 0,768 (935 / 1 218) | 0,662 (314 / 474) |
| C28, tres radiólogos sénior (secundaria) | 0,810 (493 / 609) | 0,692 (164 / 237) |
| C25, radiografía convencional de columna (secundaria, antes principal) | 0,86 | 0,36 |
| C25, radiografía digital de columna (secundaria) | 0,72 | 0,47 |

**Por qué.** La búsqueda del OE1 no encontró estudios de especialistas que lean baja masa ósea en radiografía de
rodilla y por eso se usó columna. Una búsqueda posterior encontró C28, que mide exactamente la tarea de rodilla.

**Qué no cambia.** Rodilla sigue fuera de la corrección de Holm (la familia confirmatoria preregistrada es cadera y
mandíbula), el margen sigue en 0,05 y no cambia ningún modelo, umbral ni dato de prueba. La enmienda se hace **después**
de conocer los resultados de la prueba: con la referencia anterior el veredicto ya era no inferior, y la nueva referencia
es más exigente en especificidad, así que el cambio no favorece al modelo. Los valores binarios de C28 los calculamos
nosotros a partir de las matrices publicadas (los lectores clasificaron en tres clases).

C28: H. Xie et al., «A few-shot learning framework for the diagnosis of osteopenia and osteoporosis using knee X-ray
images», J. Int. Med. Res., vol. 52, n.º 9, 2024, doi: 10.1177/03000605241274576 (tablas 1 a 3).

## 8. Enmienda 2: lectura con especialistas propios (versión 3, 30 de diciembre de 2026)

Se anota **antes de la primera lectura** y después de conocer los resultados de la prueba. No cambia modelos, umbrales ni resultados.

**Regiones.** Rodilla y cadera. **La mandíbula no se lee:** el acuerdo de uso del dataset de Cluj-Napoca no permite dar acceso a terceros. Se
declara como limitación y su comparación queda con la literatura (Actividad 8).

**Radiografías.** 30 por región de la prueba interna, 15 normales y 15 con hallazgo, una por grupo de partición, semilla 2026. Se sortean sin
mirar la predicción del modelo. La lista es la misma para todos los lectores y va en 6 tandas de 5; el orden dentro de la tanda cambia por lector.
- **Rodilla:** en cada clase, 9 originales y 6 copias aumentadas por el dataset, porque solo hay 9 originales con hallazgo. Las originales van
  primero. Todas miden 224 × 224, como las publica el dataset.
- **Cadera:** 12 fracturas de PelviXNet y 3 de FracAtlas; 8 normales de PelviXNet (todas) y 7 de FracAtlas. «Hallazgo» es fractura de cadera o de
  pelvis, como en la etiqueta del corpus.

**Qué responde el lector.** Hallazgo sí o no, confianza de 1 a 5, si la calidad limita la lectura y las zonas que lo llevaron a decidir (obligatorias
si responde sí). No ve la etiqueta, la fuente, la predicción ni el mapa. Puede declarar que una región no es de su área. Una tanda cerrada no se cambia
y solo las tandas cerradas entran al análisis. Las cuentas de prueba no entran.

**Análisis.**
- **Lectores entre sí:** acuerdo y kappa sobre las radiografías leídas por todos (Cohen con dos lectores, Fleiss con tres o más), IC95 por
  remuestreo de radiografías, por región.
- **Modelo y cada lector:** sensibilidad y especificidad frente a la etiqueta con intervalo de Wilson, McNemar exacto sobre los aciertos y kappa entre
  ambos. El modelo usa las decisiones del OE3.
- **Lectura descriptiva.** Con 30 radiografías por región no se prueba la no inferioridad. En una simulación con un kappa real de 0,70 y tres
  lectores, el estimado cae entre 0,50 y 0,87.

**Limitaciones previstas.** Baja resolución en rodilla, prevalencia fijada en 50 %, pocos lectores y lectura en la pantalla de cada uno.
