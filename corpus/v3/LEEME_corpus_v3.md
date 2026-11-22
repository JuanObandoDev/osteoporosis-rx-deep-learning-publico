# Corpus v3 — radiografias de rodilla, cadera, mandibula y otras regiones

Version v3 (2026-10-29, base: v2). Igual al v2 mas las fuentes nuevas (Emory MRKR y FracAtlas original) y las columnas del pipeline de tres capas:

- `etiqueta_capa1`: valida / anomalia (pediatrica, dudosa o con material metalico); `tipo_anomalia`.
- `etiqueta_capa2`: rodilla / cadera / mandibula / otra (solo validas); `region_pipeline` para todas.
- `etiqueta_capa3` (clase unificada) y `hallazgo_capa3` (0 normal / 1 hallazgo): solo validas con etiqueta de hallazgo.
- `ruta_capas12`: imagen de entrada de las capas 1 y 2 (G0+I0 en todas las regiones); `ruta_armonizada`: la de la capa 3.
- `peso_capa1`, `peso_capa2`, `peso_capa3`: pesos de muestreo en entrenamiento.

Las filas sin `etiqueta_capa1` son las del v2 que no se revisaron (KL de Kaggle, DENTEX, etc.) y no entran al pipeline. Criterios de anomalia en criterios_revision_v3.md.

Capa 1
```
particion                       entrenamiento  validacion  prueba  prueba_externa
region_pipeline etiqueta_capa1                                                   
cadera          anomalia                   76          18      13               0
                valida                    265          56      54               0
mandibula       anomalia                   43           8       4               0
                valida                    545         118     123             112
otra            anomalia                   32           7       7               0
                valida                   1049         220     225               0
rodilla         anomalia                  105          21      23               2
                valida                   1046         229     225             150
```

Capa 2
```
particion                        entrenamiento  validacion  prueba  prueba_externa
etiqueta_capa2 dataset                                                            
cadera         fracatlas_cadera            174          37      30               0
               pelvixnet_cadera             91          19      24               0
mandibula      cluj_mandibula              545         118     123             112
otra           fracatlas_hombro             71          15      15               0
               fracatlas_mano              839         180     180               0
               zenodo_rodilla              139          25      30               0
rodilla        mendeley_rodilla              0           0       0             150
               mrkr_rodilla                199          42      43               0
               zenodo_rodilla              847         187     182               0
```

Capa 3
```
particion                 entrenamiento  validacion  prueba  prueba_externa
region    etiqueta_capa3                                                   
cadera    fractura                   77          16      20               0
          normal                    188          40      34               0
mandibula lesion                    502         109     113             107
          normal                     43           9      10               5
rodilla   normal                    350          81      75              27
          osteopenia                157          34      34              85
          osteoporosis              340          72      73              38
```

---
(Ficha del v2 a continuacion; los conteos vigentes estan en version_v3.json.)


Corpus de la tesis *Comparacion de modelos de Deep Learning y metodos clinicos para la deteccion temprana
de osteoporosis en radiografias mediante armonizacion de datos e IA explicable (XAI)* (Ingenieria de
Sistemas, Universidad CESMAG). Construido en el objetivo especifico 2, Fase 2 (actividades 5 a 9).
Version v2, 2026-10-15 (base: v1).

## 0. Cambios respecto de v1
Version v2 (2026-10-15). Se agrega el dataset complementario de mandibula **Cluj-Napoca** (Departamento de Cirugia
Maxilofacial y Radiologia, Universidad de Medicina y Farmacia Iuliu Hatieganu; Zenodo 15487430; CC BY 4.0 con
acuerdo de uso solo no comercial) con la tarea `lesion_mandibula`:

- **normal**: sin hallazgos patologicos, sin dispositivos quirurgicos u ortodonticos y sin implantes (puede tener
  obturaciones, coronas o endodoncias);
- **lesion**: periodontitis apical o reabsorcion osea.

| etiqueta | entrenamiento | validacion | prueba | prueba_externa |
|---|---|---|---|---|
| lesion | 545 | 117 | 117 | 107 |
| normal | 43 | 9 | 10 | 5 |

Nueva columna `clase_unificada` (normal, osteopenia, osteoporosis, fractura, lesion) para el modelo unificado.
El resto del corpus v1 no cambia. Total: 14377 imagenes.

## 1. Motivacion
Reunir, sin duplicados ni fuga entre particiones, las radiografias publicas de tres regiones (rodilla,
cadera y mandibula) para entrenar y comparar modelos de aprendizaje profundo en la Fase 3. Solo la
rodilla trae etiqueta de osteoporosis; cadera y mandibula aportan tareas relacionadas (fractura,
diagnostico dental) y material sin etiqueta para preentrenamiento.

## 2. Composicion
13 424 imagenes: entrenamiento 9 635, validacion 1 582,
prueba 2 055 y prueba externa 152.

| region | dataset | tarea | entrenamiento | validacion | prueba | prueba_externa | total |
|---|---|---|---|---|---|---|---|
| rodilla | zenodo_rodilla | osteoporosis_rodilla | 986 | 212 | 212 | 0 | 1 410 |
| rodilla | mendeley_rodilla | osteoporosis_rodilla | 0 | 0 | 0 | 152 | 152 |
| rodilla | kaggle_rodilla_kl | kl_rodilla | 5 778 | 826 | 1 656 | 0 | 8 260 |
| cadera | fracatlas_cadera | fractura_fracatlas | 222 | 52 | 58 | 0 | 332 |
| cadera | mendeley_cadera | sin_etiqueta | 117 | 23 | 0 | 0 | 140 |
| cadera | pelvixnet_cadera | fractura_pelvixnet | 102 | 24 | 24 | 0 | 150 |
| mandibula | mendeley_mandibula_seg | sin_etiqueta | 98 | 17 | 0 | 0 | 115 |
| mandibula | mendeley_panoramica | sin_etiqueta | 127 | 22 | 0 | 0 | 149 |
| mandibula | dentex_mandibula | diagnostico_dental | 473 | 103 | 102 | 0 | 678 |
| mandibula | dentex_mandibula | sin_etiqueta | 1 732 | 303 | 3 | 0 | 2 038 |

Osteoporosis de rodilla por particion y clase:

| particion | normal | osteopenia | osteoporosis |
|---|---|---|---|
| entrenamiento | 436 | 158 | 392 |
| validacion | 94 | 34 | 84 |
| prueba | 94 | 34 | 84 |
| prueba_externa | 28 | 86 | 38 |

**Archivos.** `corpus_v1.csv` (una fila por imagen), `corpus_<region>.zip` (imagenes PNG de 8 bits,
lado mayor 1 024 px), `parametros_armonizacion.json`, `politica_aumento.json`, `aumento.py`,
`cargar_corpus.py`, `checksums_v1.csv`, `version_v1.json` y figuras.

**Columnas de `corpus_v1.csv`:** `dataset`, `region`; `path` (ruta original en el dataset
descargado); `ruta_armonizada` (ruta dentro del zip de la region); `tarea` (osteoporosis_rodilla,
kl_rodilla, fractura_fracatlas, fractura_pelvixnet, diagnostico_dental o sin_etiqueta); `etiqueta` (en
diagnostico_dental, los diagnosticos separados por punto y coma); `grupo_particion` (unidad que nunca se
separa: radiografia, sus copias y casi-duplicados y, en Kaggle, el paciente); `particion`;
`peso_muestreo` (solo en entrenamiento); `split_original`, `lote` (partes de 73n3kz2k4k) y `subconjunto`
(DENTEX).

## 3. Origen y licencias
| Region | Dataset | Repositorio | DOI | Licencia | Autoria |
|---|---|---|---|---|---|
| Rodilla | Multi-Class Knee Osteoporosis X-ray Dataset | Zenodo 20053147 | 10.5281/zenodo.20053147 | CC BY 4.0 | Sangula (2026) |
| Rodilla | Knee X-ray Osteoporosis Database | Mendeley Data fxjm8fb6mw v2 | 10.17632/fxjm8fb6mw.2 | CC BY 4.0 | Majeed Wani y Arora (2021) |
| Rodilla | Knee Osteoarthritis Dataset with Severity Grading | Kaggle (shashwatwork) | origen: 10.17632/56rmx5bjcr.1 (Chen, 2018; datos del estudio OAI) | CC BY 4.0 | Tiwari; Chen (2018) |
| Cadera | FracAtlas (subconjunto de cadera) | figshare 22363012 | 10.6084/m9.figshare.22363012 | CC BY 4.0 | Abedeen et al. (2023) |
| Cadera | X-ray images of the hip joints | Mendeley Data zm6bxzhmfz v1 | 10.17632/zm6bxzhmfz.1 | CC BY 4.0 | Gut (2021) |
| Cadera | Pelvic X-ray images for PelviXNet model | figshare 17185814 | 10.34747/f06m-m978 | CC BY 4.0 | Cheng, Wang y Liao (2022) |
| Mandibula | Panoramic Dental X-rays With Segmented Mandibles | Mendeley Data hxt48yk462 v2 | 10.17632/hxt48yk462.2 | CC BY-NC 3.0 (solo uso no comercial) | Abdi y Kasaei (2020) |
| Mandibula | Panoramic Dental Xray Dataset | Mendeley Data 73n3kz2k4k v3 | 10.17632/73n3kz2k4k.3 | CC BY 4.0 | Brahmi, Jdey y Drira (2025) |
| Mandibula | DENTEX (Dental Enumeration and Diagnosis on Panoramic X-rays) | Zenodo 7812323 | 10.5281/zenodo.7812323 | CC BY 4.0 | Sezgin Er (2023) |
| Mandibula | Panoramic radiography dataset, 14 classes (Cluj-Napoca) | Zenodo 15487430 | 10.5281/zenodo.15487430 | CC BY 4.0 (acuerdo de uso no comercial) | Universidad de Medicina y Farmacia Iuliu Hatieganu, Cluj-Napoca |

Mendeley hxt48yk462 tiene licencia CC BY-NC 3.0: el corpus se usa solo con fines de investigacion no
comercial. Quien use el corpus debe citar los datasets de origen.

## 4. Preparacion
1. **Deduplicacion y conflictos (Actividad 5).** Duplicados por correlacion de pixeles (>= 0,97); en
   rodilla, ademas, copias con giro arbitrario y zoom (umbral 0,977, percentil 99 de un modelo nulo).
   Se conserva un representante por radiografia y se excluye completo todo grupo con etiquetas
   distintas. Kaggle: unidad por rodilla y paciente; se excluye auto_test.
2. **Armonizacion (Actividad 6).** Rodilla y cadera sin armonizar (G0 + I0); mandibula, region de interes
   dental y z-score por fuente (G3 + I1), ajustado solo con entrenamiento.
3. **Particiones y balanceo (Actividad 7).** 70 / 15 / 15 por grupo de particion, estratificada por
   etiqueta y fuente; Kaggle con sus particiones originales; Mendeley fxjm8fb6mw completo como prueba
   externa de osteoporosis; pesos por clase x fuente en entrenamiento.
4. **Aumento (Actividad 8).** Al vuelo y solo en entrenamiento, con `aumento.py`: rodilla
   sin, cadera suave y mandibula
   moderada.

## 5. Usos
**Previstos:** entrenar y comparar modelos en la Fase 3; evaluar su generalizacion con la prueba externa;
estudiar la huella de origen y su control.

**No previstos:** afirmar que un modelo detecta osteoporosis por la densidad osea (la etiqueta se mezcla
con el tipo de placa y la fuente); uso clinico; uso comercial (por la licencia de hxt48yk462).

## 6. Limitaciones
- La etiqueta de osteoporosis viene en la practica de una sola fuente: Zenodo 20053147 contiene todas
  las radiografias de Mendeley fxjm8fb6mw (con otras clases en 62 de ellas).
- La fuente de cada imagen se adivina con 0,95 o mas aun con la mejor armonizacion: un modelo puede
  reconocer de que dataset viene cada imagen.
- En cadera la huella de origen viene de la parte del cuerpo que abarca la placa y no se pudo reducir.
- En Zenodo la clase va con el tipo de placa (bilateral girada frente a una sola rodilla).
- Rodilla queda sin aumento; se revisara en la Actividad 12 con modelos ajustados.
- Pruebas chicas en FracAtlas (8 fracturas) y PelviXNet (8 por clase); en DENTEX solo 55 de 678
  panoramicas con diagnosticos no tienen caries.
- Ningun dataset trae datos clinicos (edad, sexo, T-score); salvo Kaggle, no hay identificador de
  paciente.

- Mandibula (Cluj): solo 67 panoramicas normales de pacientes distintos (desbalance de ~1 a 13 con las
  lesiones); "normal" significa sin hallazgos patologicos, no boca intacta. El dataset original tenia copias
  repartidas entre sus particiones, por eso se reparticiono por grupo.

## 7. Mantenimiento y versionado
- La carpeta `v1` no se modifica. Cualquier cambio en datos, particiones, armonizacion o aumento
  crea una version nueva (`v2`, ...) con su ficha, sus sumas y una entrada en `CHANGELOG.md`.
- `cargar_corpus.py` verifica las sumas SHA-256 y la ausencia de fuga antes de usar el corpus.
- Los notebooks que lo generaron y sus commits estan en `version_v1.json`.
