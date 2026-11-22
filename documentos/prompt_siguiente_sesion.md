Continuamos con mi tesis. Trabajo en C:\Users\Ryzen 7\Downloads\INVEST (repositorio git, rama master, último commit
a8965df). Responde en español. Forma de trabajo: actividad por actividad; me propones el plan, lo reviso y confirmo, y
recién ahí implementas. No hagas commit si no te lo pido. Antes de editar un .docx verifica que no esté abierto (~$) y
haz un respaldo. Bitácoras en primera persona plural y presente ("preparamos", "elegimos"), con un párrafo
"Interpretación." debajo de cada figura; nunca "el asesor dijo". La propuesta NO menciona nada del desarrollo ni
resultados (se escribe como plan, en futuro). Revisa tu memoria (MEMORY.md y sus archivos) y el estado real en git y en
los archivos antes de actuar.

## Estructura del repositorio (nueva)
documentos/{propuesta (v1, v2, v3 + limpias), bitacoras (Bitacora_OE1.docx, Bitacora_OE2.docx), oe3/actividades_OE3.md,
otra_pc/LEEME_otra_pc.md}, notebooks/{oe2_fase1_comprension_datos, oe2_fase2_preparacion_datos, oe2_fase3_modelado,
ejecuciones_otra_pc, utilidades}, src/entrenamiento.py (igual a la copia de Drive tesis_modelos/codigo), corpus/{v1,v2},
resultados/ (copia liviana de Drive), scripts/01..05 (scripts de sesiones), archivo/. Drive (cuenta B) en G:\Mi unidad;
imágenes de trabajo en C:\tesis_datos; entorno .venv_gpu (Python 3.12, torch cu128, RTX 3050). TORRE = segunda PC
(RX 9070 XT, ROCm) con un Claude de otra cuenta sin contexto, que sigue las instrucciones de
tesis_modelos/codigo/LEEME_otra_pc.md en Drive; yo leo sus resultados por Drive.

## Estado
OE1 y OE2 completos (OE2 = comprensión, preparación y modelado; la evaluación con prueba y prueba externa es el OE3).
Modelo unificado (6 arquitecturas, 5 clases, corpus v2) entrenado en TORRE; umbrales por región en
tesis_modelos/unificado/umbrales.json. Propuesta v3 lista (111 referencias verificadas; falta el enlace del repositorio
CESMAG para la referencia de Rivera Rosero). OE3 solo tiene la lista de actividades; no hay bitácora OE3 ni se ha
evaluado la prueba.

## Tarea de esta sesión: placas pediátricas en FracAtlas (cadera)
En la revisión visual de las 332 placas de cadera de FracAtlas del corpus v2 vimos unas 50 claramente pediátricas
(lactantes y niños, a veces de cuerpo entero o de un miembro) y muchas dudosas de adolescentes; varias fracturas parecen
pediátricas. Contradice el criterio de población adulta. Decidí la opción A:
1. Proponme el plan y, cuando lo apruebe, prepara una revisión imagen por imagen a resolución completa: tú haces una
   primera clasificación (adulto / pediátrico / dudoso) con criterios explícitos (fisis o cartílagos de crecimiento
   abiertos, cartílago trirradiado, proporciones corporales, campo de visión no centrado en la cadera) y una herramienta
   o mosaicos para que yo (o un especialista) confirme. Guarda la clasificación en un CSV versionado.
2. Revisa también si hay pediátricos en las demás fuentes del corpus v2 (PelviXNet, Zenodo/Mendeley rodilla, Cluj).
3. Construye el corpus v3 excluyendo pediátricos y dudosos (mismas reglas de las actividades 5 a 9: deduplicación,
   particiones por grupo sin fuga, pesos, SHA-256, ficha y CHANGELOG; v2 no se modifica).
4. Genera las instrucciones para que el Claude de TORRE reentrene el modelo unificado con el corpus v3 (validación
   cruzada de 5 pliegues, semillas 2026–2030, y modelos finales con semillas 42–44): actualiza LEEME_otra_pc.md en Drive
   (sección nueva) y el notebook que deba correr, probado antes en la RTX 3050 con una corrida corta.
5. Después de que TORRE termine: rehacer resultadosUnificado y umbralUnificado con el corpus v3 y documentar en la
   bitácora OE2 la corrección (sección nueva, como decisión propia con sus razones, con figuras e interpretaciones).
Los mosaicos de la primera revisión están en el scratchpad de la sesión 0f65e69c (carpeta fracatlas/), con el índice
fracatlas/indice.csv; si no están, regenéralos desde G:/Mi unidad/tesis_corpus/v2/corpus_v2.csv y C:/tesis_datos.

Empieza revisando el estado (git, memoria, Drive) y proponme el plan de la tarea.
