# Prompts para el Claude de TORRE: pipeline de tres capas

Se corre **una capa a la vez**, en orden 1, 2 y 3. Cuando una capa termina y su reporte está revisado, se pega el
prompt de la siguiente. Cada prompt va completo en una conversación nueva de Claude Code en TORRE (o en la misma, uno
después de otro).

---

## Prompt 1: capa 1 (anomalía)

```
Vas a correr en esta PC (TORRE, GPU AMD con ROCm) la capa 1 del pipeline de mi tesis. Solo la capa 1: no corras la
capa 2 ni la 3 aunque el .bat lo permita.

Antes de empezar:
1. Lee la sección 9 de "G:\Mi unidad\tesis_modelos\codigo\LEEME_otra_pc.md" (si Drive no está en G:, búscalo y usa
   set TESIS_DRIVE=<letra>:\Mi unidad).
2. Comprueba que Drive tenga sincronizados y disponibles sin conexión: tesis_corpus\v3 (version_v3.json con
   "provisional": false), tesis_modelos\codigo (entrenamiento.py, capa1Anomalia.ipynb, pipeline_TORRE.bat),
   tesis_modelos\a12 y tesis_modelos\pesos.
3. Comprueba que C:\tesis_venv\Scripts\python exista y que torch vea la GPU.

Luego lanza en segundo plano, desde una consola cmd:
"G:\Mi unidad\tesis_modelos\codigo\pipeline_TORRE.bat" 1

Dura varias horas (estimado 4 a 6 h). No hagas sondeos seguidos: revisa el avance de vez en cuando en
G:\Mi unidad\tesis_modelos\pipeline\capa1\progreso_<PC>.txt.

Reglas:
- No edites los notebooks, entrenamiento.py ni el corpus. No borres nada.
- Si falla: abre capa1Anomalia_TORRE.ipynb, copia el error completo y repórtamelo; no intentes arreglar el código.
  Si se corta (apagón, Drive), vuelve a lanzar el mismo comando: continúa donde quedó.
- No corras otras capas ni otros notebooks.

Al terminar, repórtame:
- Si terminó sin errores y cuánto tardó.
- La tabla del resumen final de capa1Anomalia_TORRE.ipynb (exactitud balanceada, AUC, sensibilidad, especificidad,
  tiempos por arquitectura).
- Que los pesos estén en G:\Mi unidad\tesis_modelos\pipeline\capa1_pesos (debe haber 18 archivos .pt).
```

---

## Prompt 2: capa 2 (región)

```
Ya terminó la capa 1 del pipeline. Ahora corre en TORRE solo la capa 2 (región). No corras la capa 1 ni la 3.

Antes de empezar:
1. Lee la sección 9 de "G:\Mi unidad\tesis_modelos\codigo\LEEME_otra_pc.md".
2. Comprueba que esté en Drive tesis_modelos\codigo\capa2Region.ipynb y que entrenamiento.py tenga la tarea "capa2".
3. Comprueba que no quede ningún proceso de python de la capa 1 usando la GPU.

Luego lanza en segundo plano, desde una consola cmd:
"G:\Mi unidad\tesis_modelos\codigo\pipeline_TORRE.bat" 2

Revisa el avance de vez en cuando en G:\Mi unidad\tesis_modelos\pipeline\capa2\progreso_<PC>.txt.

Reglas:
- No edites los notebooks, entrenamiento.py ni el corpus. No borres nada (tampoco las salidas de la capa 1).
- Si falla: abre capa2Region_TORRE.ipynb, copia el error completo y repórtamelo; no intentes arreglar el código.
  Si se corta, vuelve a lanzar el mismo comando: continúa donde quedó.

Al terminar, repórtame:
- Si terminó sin errores y cuánto tardó.
- La tabla del resumen final de capa2Region_TORRE.ipynb (exactitud balanceada, AUC y tiempos por arquitectura) y la
  matriz de confusión entre regiones de cada arquitectura.
- Que los pesos estén en G:\Mi unidad\tesis_modelos\pipeline\capa2_pesos (debe haber 18 archivos .pt).
```

---

## Prompt 3: capa 3 (hallazgo por región)

```
Ya terminaron las capas 1 y 2 del pipeline. Ahora corre en TORRE solo la capa 3 (hallazgo por región: un modelo
binario por región). No corras las capas 1 ni 2.

Antes de empezar:
1. Lee la sección 9 de "G:\Mi unidad\tesis_modelos\codigo\LEEME_otra_pc.md".
2. Comprueba que esté en Drive tesis_modelos\codigo\capa3Hallazgo.ipynb y que entrenamiento.py tenga las tareas
   "capa3_rodilla", "capa3_cadera" y "capa3_mandibula".
3. Comprueba que no quede ningún proceso de python de la capa 2 usando la GPU.

Luego lanza en segundo plano, desde una consola cmd:
"G:\Mi unidad\tesis_modelos\codigo\pipeline_TORRE.bat" 3

Es la capa más larga (3 regiones x 6 arquitecturas). Revisa el avance de vez en cuando en
G:\Mi unidad\tesis_modelos\pipeline\capa3\progreso_<PC>.txt.

Reglas:
- No edites los notebooks, entrenamiento.py ni el corpus. No borres nada.
- Si falla: abre capa3Hallazgo_TORRE.ipynb, copia el error completo y repórtamelo; no intentes arreglar el código.
  Si se corta, vuelve a lanzar el mismo comando: continúa donde quedó.
- No elijas el mejor modelo de cada región: esa decisión la toma el equipo de investigación.

Al terminar, repórtame:
- Si terminó sin errores y cuánto tardó.
- Las tablas del resumen final de capa3Hallazgo_TORRE.ipynb, una por región (exactitud balanceada, sensibilidad,
  especificidad, MCC, F1, AUC-ROC, AUC-PR y tiempos por arquitectura, media y desviación).
- Que los pesos estén en G:\Mi unidad\tesis_modelos\pipeline\capa3_pesos, en una carpeta por región (18 archivos .pt
  en cada una).
```

---

## Prompt 4: mandíbula con negativos ampliados (experimento)

```
Vas a correr en esta PC (TORRE, GPU AMD con ROCm) un experimento de la capa 3 de mandíbula. Es solo validación cruzada:
no entrena modelos finales ni usa la prueba. Usa una extensión del corpus; el corpus v3 no cambia.

Antes de empezar:
1. Lee la sección 10 de "G:\Mi unidad\tesis_modelos\codigo\LEEME_otra_pc.md" (si Drive no está en G:, búscalo y usa
   set TESIS_DRIVE=<letra>:\Mi unidad).
2. Comprueba que Drive tenga sincronizados y disponibles sin conexión: tesis_corpus\v3, tesis_corpus\v3_ext_mandibula
   (corpus_ext.csv, corpus_ext.zip y version_ext.json), tesis_modelos\codigo (entrenamiento.py actualizado y
   capa3MandibulaAmpliada.ipynb), tesis_modelos\a12, tesis_modelos\pesos y tesis_modelos\pipeline\capa3\mandibula\cv.
3. Comprueba que C:\tesis_venv\Scripts\python exista, que torch vea la GPU y que no haya otro python usando la GPU.

Luego lanza en segundo plano, desde una consola cmd:
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output capa3MandibulaAmpliada_TORRE.ipynb capa3MandibulaAmpliada.ipynb

Dura unas 2 horas. Revisa el avance de vez en cuando en
G:\Mi unidad\tesis_modelos\pipeline\capa3_mandibula_ampliada\progreso_<PC>.txt.

Reglas:
- No edites los notebooks, entrenamiento.py ni el corpus. No borres nada.
- No sobrescribas ni muevas las salidas de tesis_modelos\pipeline\capa3.
- Si falla: abre capa3MandibulaAmpliada_TORRE.ipynb, copia el error completo y repórtamelo; no intentes arreglar el
  código. Si se corta, vuelve a lanzar el mismo comando: continúa donde quedó.
- No elijas el mejor modelo: esa decisión la toma el equipo de investigación.

Al terminar, repórtame:
- Si terminó sin errores y cuánto tardó.
- Las tres tablas del resumen final de capa3MandibulaAmpliada_TORRE.ipynb.
- Que haya 30 archivos res__*.json en tesis_modelos\pipeline\capa3_mandibula_ampliada\cv.
```

---

## Prompt 5: ajuste de la capa 3 en cadera y mandíbula (experimento)

```
Vas a correr en esta PC (TORRE, GPU AMD con ROCm) un experimento de ajuste de la capa 3 en cadera y mandíbula. Es solo
validación cruzada: no entrena modelos finales ni usa la prueba. El corpus v3 no cambia.

Antes de empezar:
1. Lee la sección 11 de "G:\Mi unidad\tesis_modelos\codigo\LEEME_otra_pc.md" (si Drive no está en G:, búscalo y usa
   set TESIS_DRIVE=<letra>:\Mi unidad).
2. Comprueba que Drive tenga sincronizados y disponibles sin conexión: tesis_corpus\v3, tesis_modelos\codigo
   (entrenamiento.py actualizado y capa3Ajuste.ipynb), tesis_modelos\a12, tesis_modelos\pesos y
   tesis_modelos\pipeline\capa3 (carpetas cadera\cv y mandibula\cv).
3. Comprueba que C:\tesis_venv\Scripts\python exista, que torch vea la GPU y que no haya otro python usando la GPU.

Luego lanza en segundo plano, desde una consola cmd:
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output capa3Ajuste_TORRE.ipynb capa3Ajuste.ipynb

Se estima en unas 5 horas. Revisa el avance de vez en cuando en
G:\Mi unidad\tesis_modelos\pipeline\capa3_ajuste\progreso_<PC>.txt.

Reglas:
- No edites los notebooks, entrenamiento.py ni el corpus. No borres nada.
- No sobrescribas ni muevas las salidas de tesis_modelos\pipeline\capa3.
- Si falla: abre capa3Ajuste_TORRE.ipynb, copia el error completo y repórtamelo; no intentes arreglar el código. Si se
  corta, vuelve a lanzar el mismo comando: continúa donde quedó. Si el error es de memoria de la GPU, repórtalo sin
  cambiar el tamaño de lote.
- No elijas el mejor modelo ni la mejor variante: esa decisión la toma el equipo de investigación.

Al terminar, repórtame:
- Si terminó sin errores y cuánto tardó.
- Las tablas del resumen final de capa3Ajuste_TORRE.ipynb.
- Que haya 120 archivos res__*.json en las carpetas cv de tesis_modelos\pipeline\capa3_ajuste (30 por variante, 4 variantes).
```
