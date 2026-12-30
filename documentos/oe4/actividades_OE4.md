# Objetivo específico 4 — Actividades desglosadas

> **OE4.** Incorporar técnicas de inteligencia artificial explicable (XAI) para analizar la interpretabilidad de las
> predicciones y determinar la coherencia clínica de las regiones de atención identificadas por los modelos.

Corresponde a la fase de **Despliegue** de CRISP-DM. Parte de los tres modelos de la capa 3 fijados en el OE2 y
evaluados en el OE3 (rodilla, Swin-T; cadera y mandíbula, EfficientNet-B3).

**Regla general:** los modelos, los umbrales y las semillas no cambian. Los parámetros de las técnicas se eligen con la
validación. Los resultados desfavorables se reportan igual que los favorables.

## Actividad 1 — Plan de análisis
Fijar las técnicas, los parámetros, las métricas y los criterios antes de generar los mapas de este objetivo.
**Entregable:** `plan_analisis_OE4` (documento y JSON).

## Actividad 2 — Zonas anatómicas y generación de los mapas
- Marcar el hueso y la articulación en cadera y rodilla **antes** de generar los mapas y sin mirar etiquetas ni
  predicciones.
- Revisar una muestra de 30 radiografías con las zonas dibujadas (*bien*, *ajustar* o *mal*) y corregir lo señalado.
- Elegir los parámetros de LIME con la validación.
- Generar los mapas de Grad-CAM (principal), Grad-CAM++ y LIME (complementarios) en la prueba interna y la externa.

## Actividad 3 — Pruebas de cordura
Aleatorizar los pesos de cada modelo y comprobar que los mapas cambian. Una técnica que no pasa se reporta, pero no se
interpreta.

## Actividad 4 — Estabilidad y acuerdo entre técnicas
Repetir LIME con varias semillas y medir cuánto coinciden las tres técnicas entre sí.

## Actividad 5 — Localización (desenlace principal, por región)
- Rodilla: activación dentro de la articulación, en conjunto y por separado en osteopenia y osteoporosis; no hay lesiones
  anotadas.
- Cadera: activación dentro de la articulación, y los cuatro casos con fractura anotada en FracAtlas, uno por uno.
- Mandíbula: activación dentro de la lesión anotada, en la prueba interna y la externa.

## Actividad 6 — Atajos y fidelidad
- Comparar el calor fuera del hueso por fuente y entre aciertos y errores.
- Tapar la zona más activa y medir cuánto cambia la predicción frente a tapar una zona al azar.

## Actividad 7 — Plausibilidad clínica
Los especialistas marcan a ciegas las zonas que los llevaron a decidir, en la misma lectura del OE3, y se mide cuánto coinciden
con los mapas (Enmienda 8). Rodilla y cadera. **Pendiente hasta conseguir especialistas.**

## Actividad 8 — Síntesis y despliegue
Resumen por región, limitaciones y mapas en la interfaz, solo con las técnicas que pasen las pruebas de cordura.

### Orden
Las actividades 1 a 6 no dependen de especialistas. La muestra y el formulario de la Actividad 7 se preparan en cuanto
haya mapas, para no retrasar la calificación.
