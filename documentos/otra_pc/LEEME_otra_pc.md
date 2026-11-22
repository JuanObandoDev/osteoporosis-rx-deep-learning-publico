# Preparar otra PC para entrenar los modelos de la tesis

Este documento explica cómo dejar una segunda PC (en particular, la que tiene la **AMD Radeon RX 9070 XT**) lista
para correr el entrenamiento de la tesis con **el mismo código y el mismo protocolo** que la PC principal.

Si eres un asistente (por ejemplo, Claude Code) ayudando en esta PC: tu tarea es **solo** preparar el entorno y
ejecutar el notebook de verificación. **No modifiques** ningún archivo de `tesis_modelos/codigo/`,
`tesis_modelos/a12/`, `tesis_corpus/` ni los resultados existentes. Las decisiones de la tesis se toman en la PC
principal; si algo falla, reporta el error completo en lugar de cambiar el código.

---

## 1. Google Drive para escritorio

1. Instalar Google Drive para escritorio e iniciar sesión con **la misma cuenta donde están estas carpetas**
   (la cuenta que corre Colab Pro).
2. Anotar la letra de unidad (por ejemplo `G:`). La carpeta raíz se verá como `G:\Mi unidad` o `G:\My Drive`.
3. Clic derecho → **"Disponible sin conexión"** en estas carpetas, y esperar a que terminen de sincronizar:
   - `tesis_corpus/v1` (~0,8 GB)
   - `tesis_modelos/codigo`
   - `tesis_modelos/pesos` (basta con `resnet34_oai_best_weights.pth`)
   - `tesis_modelos/a12` (contiene `protocolo_a12.json`)
   - `tesis_corpus/v2` (~0,9 GB; lo usa el modelo unificado de la sección 6)

## 2. Driver y Python

1. Actualizar el driver de AMD (**AMD Software: Adrenalin Edition**) a la versión que AMD indica como compatible
   con PyTorch en Windows.
2. Instalar **Python 3.12** (por ejemplo: `winget install Python.Python.3.12`).

## 3. Entorno con PyTorch para la GPU

Crear el entorno **fuera de Google Drive**, por ejemplo en `C:\tesis_venv`:

```
py -3.12 -m venv C:\tesis_venv
C:\tesis_venv\Scripts\python -m pip install --upgrade pip
```

Instalar **PyTorch con ROCm para Windows** siguiendo la página oficial de AMD ("Install PyTorch for Radeon GPUs on
Windows"), para la versión de ROCm más reciente que soporte la RX 9070 XT (gfx1201) y Python 3.12:

- Notas de la versión: https://www.amd.com/en/resources/support-articles/release-notes/RN-AMDGPU-WINDOWS-PYTORCH-7-2.html
- Compatibilidad: https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html

(En una PC con GPU NVIDIA, en cambio: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`.)

Después, en el mismo entorno:

```
C:\tesis_venv\Scripts\python -m pip install pandas scikit-learn matplotlib tqdm pillow nbconvert ipykernel
```

Comprobar que PyTorch ve la GPU (debe imprimir `True` y el nombre de la tarjeta):

```
C:\tesis_venv\Scripts\python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

(Con ROCm, PyTorch usa igualmente el nombre `cuda` para la GPU; es normal.)

## 4. Verificación (5 a 10 minutos)

Ejecutar el notebook de verificación desde la carpeta de código. Cambiar la letra de unidad si no es `G:`:

```
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output verificacionGPU_resultado.ipynb verificacionGPU.ipynb
```

Qué hace (no cambia nada existente):

1. Comprueba Python, PyTorch y la GPU.
2. Prueba la precisión mixta (fp16).
3. Verifica el corpus v1 (sumas SHA-256) y los pesos del ResNet34-OAI. La primera vez extrae las imágenes del corpus
   en `C:\Users\<usuario>\tesis_datos` (se puede cambiar con la variable de entorno `TESIS_TRABAJO`).
4. Mide la velocidad de los seis modelos.
5. Entrena 2 épocas de ResNet50 en osteoporosis.
6. Estima cuánto tardaría la Actividad 13 en esta PC.

El resultado queda en `tesis_modelos/verificacion/<nombre de la PC>/reporte_verificacion.json` y en
`tesis_modelos/codigo/verificacionGPU_resultado.ipynb`. Desde la PC principal se leen directamente por Drive:
**no hace falta copiar nada ni enviar capturas**. Si falla, el error queda dentro de `verificacionGPU_resultado.ipynb`.

## 5. Actividad 13: entrenamiento de los modelos (corpus v1)

Requisitos: haber pasado la verificación (paso 4) y tener `tesis_modelos/a12` y `tesis_modelos/codigo` sincronizados.

Notas para esta PC (AMD con ROCm):
- El notebook detecta ROCm y desactiva solo `cudnn.benchmark`, que en la verificación colgaba la RX 9070 XT.
  **Debe correrse el notebook original de Drive, sin modificarlo** (no una copia local editada).
- Si durante la verificación se copió el código a otra carpeta local, no usarla: el notebook importa
  `entrenamiento.py` directamente desde `tesis_modelos/codigo` de Drive.

Comando (cambiar la letra de unidad si no es `G:`). Tarda unas 4 a 5 horas; se puede interrumpir y volver a lanzar
con el mismo comando: continúa donde quedó.

```
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output entrenamientoModelos_TORRE.ipynb entrenamientoModelos.ipynb
```

Qué produce:
- En `tesis_modelos/a13/` (Drive): por cada corrida, `res__<tarea>__<modelo>__s<semilla>.json` y las probabilidades
  `pred__...npz` de validación, prueba y prueba externa; el avance en `progreso_TORRE.txt`; al final,
  `a13_resultados_validacion.csv` y `a13_validacion.png`.
- En `C:\Users\<usuario>\tesis_datos\a13_pesos\` (disco local): los pesos de cada modelo (`pesos__...pt`, varios GB).
  **No borrar esa carpeta**: se usará en la evaluación y en la explicabilidad (XAI).
- `tesis_modelos/codigo/entrenamientoModelos_TORRE.ipynb`: el notebook con sus salidas.

Si falla: abrir `entrenamientoModelos_TORRE.ipynb`, buscar la celda con error y reportar el error completo. No editar el
código; volver a lanzar el mismo comando continúa desde la última corrida terminada.

Opcional, para repartir con otra PC: antes del comando, `set A13_TAREAS=kl` (solo el grado KL) o
`set A13_TAREAS=osteoporosis_bin,fracatlas,pelvixnet_bin,dental` (el resto). Sin esa variable corre todo.

## 6. Modelo unificado (corpus v2)

Requisitos: `tesis_corpus/v2`, `tesis_modelos/codigo`, `tesis_modelos/a12` y `tesis_modelos/pesos` sincronizados y
disponibles sin conexión. Debe correrse el notebook **original** de Drive, sin modificarlo; detecta ROCm solo.

Comando (cambiar la letra de unidad si no es `G:`). Tarda unas 6 horas (validación cruzada de 5 pliegues y modelos
finales de los seis modelos); se puede interrumpir y volver a lanzar con el mismo comando: continúa donde quedó.

```
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output modeloUnificado_TORRE.ipynb modeloUnificado.ipynb
```

Qué produce:
- En `tesis_modelos/unificado/cv/` y `tesis_modelos/unificado/final/` (Drive): resultados por corrida (`res__...json`,
  con historia por época, pérdida de validación, brecha y tiempos) y probabilidades (`pred__...npz`); el avance en
  `tesis_modelos/unificado/progreso_TORRE.txt`.
- En `C:\Users\<usuario>\tesis_datos\unificado_pesos\` (disco local): los pesos de los modelos finales. No borrar.
- `tesis_modelos/codigo/modeloUnificado_TORRE.ipynb`: el notebook con sus salidas.

Si falla: abrir `modeloUnificado_TORRE.ipynb`, buscar la celda con error y reportar el error completo, sin editar el código.

## 7. Modelo unificado con el corpus v3 (reentrenamiento)

**NO CORRER: reemplazada por el pipeline de tres capas (sección 9).** El corpus v3 ahora tiene etiquetas por capa; la capa 3 reemplaza este reentrenamiento.

El corpus v3 es el v2 sin las radiografías pediátricas, dudosas, con material metálico u osteosíntesis o sin la región
evaluada. Se reentrena el **mismo** modelo unificado, con el **mismo** protocolo y las **mismas** semillas que en la
sección 6 (validación cruzada de 5 pliegues con semillas 2026 a 2030 y modelos finales con semillas 42, 43 y 44), para
que la única diferencia con la corrida del v2 sean los datos.

Requisitos: `tesis_corpus/v3` (debe contener `version_v3.json` con `"provisional": false`), `tesis_modelos/codigo`,
`tesis_modelos/a12` y `tesis_modelos/pesos` sincronizados y disponibles sin conexión. **No correr si `tesis_corpus/v3`
no existe o si `version_v3.json` dice `"provisional": true`**: avisar al investigador. Debe correrse el notebook
**original** de Drive, sin modificarlo; por defecto ya usa el corpus v3.

Comando (cambiar la letra de unidad si no es `G:`). Tarda unas 6 a 7 horas; se puede interrumpir y volver a lanzar con
el mismo comando: continúa donde quedó.

```
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output modeloUnificado_v3_TORRE.ipynb modeloUnificado.ipynb
```

Qué produce (carpetas nuevas; **no** toca los resultados del v2):
- `tesis_modelos/unificado_v3/cv/` y `tesis_modelos/unificado_v3/final/`: resultados y probabilidades por corrida; el
  avance en `tesis_modelos/unificado_v3/progreso_TORRE.txt`.
- `C:\Users\<usuario>\tesis_datos\unificado_pesos_v3\` (disco local): los pesos de los 18 modelos finales. No borrar;
  al terminar, copiarlos a `tesis_modelos/unificado_v3_pesos` en Drive.
- `tesis_modelos/codigo/modeloUnificado_v3_TORRE.ipynb`: el notebook con sus salidas.

Si falla: abrir `modeloUnificado_v3_TORRE.ipynb`, buscar la celda con error y reportar el error completo, sin editar el
código.

## 8. Prueba de tiempos del pipeline (corta)

Mide cuánto tarda cada una de las seis arquitecturas en esta GPU para planificar el reparto del pipeline entre PCs.
Usa el corpus v2, que ya está en el disco local por la sección 6. No entrena modelos para usar, no guarda pesos y no
toca otros resultados. Tarda unos 10 a 20 minutos.

Requisitos: `tesis_corpus/v2`, `tesis_modelos/codigo` (con `pruebaTiemposPipeline.ipynb` y `revision_v3.csv`),
`tesis_modelos/a12`, `tesis_modelos/pesos` y `tesis_modelos/unificado` sincronizados y disponibles sin conexión. Correr
el notebook **original** de Drive, sin modificarlo.

```
cd /d "G:\Mi unidad\tesis_modelos\codigo"
C:\tesis_venv\Scripts\python -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output pruebaTiemposPipeline_TORRE.ipynb pruebaTiemposPipeline.ipynb
```

Qué produce:
- `tesis_modelos/pipeline/tiempos/tiempos_<nombre de la PC>.json`: segundos por imagen de entrenamiento, milisegundos
  por imagen de predicción y memoria de la GPU de cada arquitectura.
- `tesis_modelos/codigo/pruebaTiemposPipeline_TORRE.ipynb`: el notebook con sus salidas (incluye las tablas de horas
  estimadas por capa y por reparto).

Si falla: abrir `pruebaTiemposPipeline_TORRE.ipynb`, buscar la celda con error y reportar el error completo, sin editar
el código.

## 9. Pipeline de tres capas (capas 1, 2 y 3)

Entrena las tres capas del pipeline con el **corpus v3**, **una a la vez**: primero la 1 y, cuando termine y se revise
su reporte, la 2 y luego la 3. Los prompts para el Claude de TORRE están en `prompts_TORRE_pipeline.md` (uno por capa).

| Capa | Notebook | Qué decide | Corridas |
|---|---|---|---|
| 1 | `capa1Anomalia.ipynb` | placa válida o anomalía (pediátrica, dudosa o con metal) | 6 × (5 + 3) |
| 2 | `capa2Region.ipynb` | región de la placa válida (rodilla, cadera, mandíbula u otra) | 6 × (5 + 3), 5 épocas |
| 3 | `capa3Hallazgo.ipynb` | normal o hallazgo, un modelo por región (rodilla, cadera, mandíbula) | 3 regiones × 6 arquitecturas × (5 pliegues + 3 finales) |

Cada capa usa las seis arquitecturas con el protocolo de la Actividad 12: validación cruzada de 5 pliegues (semillas
2026 a 2030) y modelos finales (semillas 42, 43 y 44). Ninguna capa necesita los resultados de otra.

Requisitos (sincronizados y disponibles sin conexión en Drive):
- `tesis_corpus/v3`, con `version_v3.json` que diga `"provisional": false` (los notebooks se detienen si no).
- `tesis_modelos/codigo` actualizado: `entrenamiento.py` (con las tareas `capa1`, `capa2` y `capa3_*`; los notebooks
  lo comprueban), los tres notebooks y `pipeline_TORRE.bat`.
- `tesis_modelos/a12` y `tesis_modelos/pesos`.

Comando: ejecutar el `.bat` desde una consola (si Drive no está en `G:`, definir antes `set TESIS_DRIVE=X:\Mi unidad`).
Corre el notebook **original** de la capa pedida, sin modificarlo, y al terminar copia sus pesos a Drive. Se puede interrumpir y volver a lanzar: continúa donde quedó.

```
"G:\Mi unidad\tesis_modelos\codigo\pipeline_TORRE.bat" 1
```

El número al final es la capa que se corre (1, 2 o 3). Sin número corre las tres seguidas, lo que no se hace en este
estudio.

La primera vez descomprime el corpus v3 en `C:\Users\<usuario>\tesis_datos\tesis_corpus_v3_pipeline` (unos 1,3 GB) y
arma un `capaN_base_512.npz` por capa (de 0,5 a 1,3 GB cada uno).

Qué produce, para cada capa N:
- `tesis_modelos/pipeline/capaN/` (Drive): `cv/` y `final/` con `res__...json` (historia por época, métricas de
  validación y tiempos) y `pred__...npz` (probabilidades); en la capa 3, una carpeta por región. El avance queda en
  `tesis_modelos/pipeline/capaN/progreso_<PC>.txt`.
- `C:\Users\<usuario>\tesis_datos\pipeline_pesos\capaN\` (disco local) y su copia en
  `tesis_modelos/pipeline/capaN_pesos` (Drive): los pesos de los modelos finales. No borrar.
- `tesis_modelos/codigo/<notebook>_TORRE.ipynb`: cada notebook con sus salidas.

Si falla: abrir el `_TORRE.ipynb` de la capa que falló, buscar la celda con error y reportar el error completo, sin
editar el código. Si el `.bat` se corta, volver a lanzarlo.

## 10. Capa 3 de mandíbula con negativos ampliados (experimento, ya corrido y descartado)

Repite la validación cruzada de mandíbula sumando 231 placas de Cluj sin lesión ósea a entrenamiento y validación. El
prompt es el 4 de `prompts_TORRE_pipeline.md`. Son 30 corridas (6 arquitecturas × 5 pliegues), unas 2 horas, sin modelos
finales y sin usar la prueba. Primero deben estar terminadas las capas de la sección 9, porque compara contra ellas.

En mandíbula, `normal` significa sin periodontitis apical ni reabsorción ósea. La placa puede presentar caries, dientes
impactados, fragmentos radiculares o restauraciones, porque el modelo no evalúa esas condiciones.

Requisitos: `tesis_corpus/v3_ext_mandibula` en Drive (no modifica `tesis_corpus/v3`) y `entrenamiento.py` actualizado
(el notebook lo comprueba).

Qué produce:
- `tesis_modelos/pipeline/capa3_mandibula_ampliada/cv/`: `res__...json` y `pred__...npz`; el avance en
  `progreso_<PC>.txt`, en la carpeta anterior a `cv/`.
- `tesis_modelos/codigo/capa3MandibulaAmpliada_TORRE.ipynb`: el notebook con sus salidas.
- `capa3_mandibula_ampliada_512.npz` en `C:\Users\<usuario>\tesis_datos`.

## 11. Ajuste de la capa 3 en cadera y mandíbula (experimento)

Prueba una lista cerrada de ajustes frente a la corrida de la sección 9. El prompt es el 5 de
`prompts_TORRE_pipeline.md`. Son 120 corridas (6 arquitecturas × 5 pliegues × 4 variantes), unas 5 horas según los tiempos de
la capa 3, sin modelos finales y sin usar la prueba. Primero debe estar terminada la capa 3, porque usa sus pliegues y
compara contra ella.

| Variante | Lado | Suavizado de etiquetas | Mixup (alfa) | Weight decay |
|---|---|---|---|---|
| `cadera__reg` y `mandibula__reg` | 512 | 0,1 | 0,2 | 0,01 |
| `cadera__res` | 768 | 0 | 0 | 0,0001 |
| `cadera__res_reg` | 768 | 0,1 | 0,2 | 0,01 |

Requisito: `entrenamiento.py` actualizado (el notebook lo comprueba). El notebook también comprueba que los pliegues sean los
de la corrida de referencia.

Qué produce:
- `tesis_modelos/pipeline/capa3_ajuste/<variante>/cv/`: `res__...json` y `pred__...npz`; el avance en `progreso_<PC>.txt` y el
  resumen en `resumen_ajuste.csv`, en `capa3_ajuste/`.
- `tesis_modelos/codigo/capa3Ajuste_TORRE.ipynb`: el notebook con sus salidas.
- `capa3_ajuste_<region>_<lado>.npz` en `C:\Users\<usuario>\tesis_datos`.
