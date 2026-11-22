# Umbral de Youden (retirado)

`umbralUnificado.ipynb` elegía un umbral de decisión por región con el índice de Youden sobre la validación cruzada del
modelo unificado. Se retiró: en mandíbula el umbral quedaba en 0,996–0,9998, un parche al desequilibrio del muestreo y a
la sobreconfianza de las probabilidades (ver el diagnóstico del entrenamiento en la Bitácora OE2), que se corrigen en el
reentrenamiento. Todas las métricas usan un umbral fijo de 0,5. Las salidas del notebook se movieron a
`tesis_modelos/unificado/archivo_umbral_youden/` (Drive) y a `resultados/tesis_modelos/unificado/archivo_umbral_youden/`.
