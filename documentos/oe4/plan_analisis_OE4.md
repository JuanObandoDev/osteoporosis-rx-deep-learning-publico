# Plan de análisis del OE4

Versión 1, 26 de diciembre de 2026. Fija el análisis antes de generar los mapas de este objetivo. Los parámetros que usa
el código están en `plan_analisis_OE4.json`. Cualquier cambio posterior se anota como enmienda.

## 1. Qué se conoce antes de este plan

- Los resultados de desempeño del OE3, incluido el atajo por fuente en cadera y la caída de rodilla en la prueba externa.
- Mapas preliminares de Grad-CAM de rodilla y cadera, vistos en la interfaz, algunos de radiografías de prueba. En cadera
  ya se observó calor fuera del hueso.
- En mandíbula la interfaz no muestra mapas y no se ha revisado ninguno.

Las tres regiones tienen desenlace principal, pero solo el de mandíbula se fija sin haber visto mapas. En rodilla y cadera
esto se declara como limitación.

## 2. Modelos y datos

| Región | Modelo | Semilla | Umbral | Prueba interna (normal / hallazgo) | Prueba externa |
|---|---|---|---|---|---|
| Rodilla | Swin-T | 44 | 0,6160 | 75 / 107 | 27 / 123 (Mendeley) |
| Cadera | EfficientNet-B3 | 43 | 0,1019 | 34 / 20 | No hay |
| Mandíbula | EfficientNet-B3 | 43 | 0,9968 | 10 / 113 | 5 / 107 (otras clínicas de Cluj-Napoca) |

Se usa la capa 3 con la región real, sobre las radiografías válidas, con la misma imagen que recibe el modelo.

**Lesiones anotadas.** Mandíbula: cajas de reabsorción ósea y periodontitis apical del dataset, llevadas al recorte que
recibe el modelo. La lesión queda visible en 112 de las 113 radiografías internas con hallazgo y en las 107 externas; la
restante no se puede medir. Ocupa una mediana del 0,8 % de la imagen en la prueba interna y del 2,1 % en la externa.
Cadera: máscaras de fractura de FracAtlas en 4 radiografías de prueba; PelviXNet no tiene. Rodilla: ninguna.

## 3. Técnicas

| Técnica | Papel | Configuración |
|---|---|---|
| Grad-CAM | Principal | Última capa con posición espacial; evidencia de «hallazgo» frente a «normal» (diferencia de logits) |
| Grad-CAM++ | Complementaria | Misma capa y misma salida |
| LIME | Complementaria | 1 000 muestras por imagen, segmentación SLIC, semilla 2026; se usan los pesos positivos |

- Los mapas se calculan **siempre para la clase hallazgo**, sea cual sea la predicción, para que todos respondan a la
  misma pregunta.
- Solo cuenta la evidencia a favor (valores positivos). El mapa se normaliza para que sume 1 dentro de la imagen, sin el
  relleno negro. Los mapas vacíos se cuentan y se reportan; en localización valen cero.
- **Parámetros de LIME**, elegidos solo con validación: 50, 100 o 200 segmentos y relleno con la media de la imagen o con
  negro, sobre 10 radiografías por región y 3 semillas. Se elige la combinación con mayor coincidencia entre semillas;
  en empate (diferencia menor de 0,02), la de mejor ajuste R². La misma combinación se usa en las tres regiones.

## 4. Pruebas de cordura

Se aleatorizan los pesos del modelo en cascada, desde la salida hasta la entrada, con 3 semillas. Se compara cada mapa
con el original mediante la correlación de Spearman y SSIM. Muestra: 30 radiografías por región de la prueba interna,
estratificadas por clase (en LIME, 10 por región).

**Criterio:** una técnica pasa en una región si, con todos los pesos aleatorizados, el límite superior del IC95 de la
mediana de la correlación de Spearman, en valor absoluto, es menor de 0,5. Si no pasa, sus mapas se reportan, pero no se
interpretan ni se llevan a la interfaz.

## 5. Desenlace principal, por región

**Proporción de la activación de Grad-CAM que cae dentro de la zona de interés**, en la prueba interna y sobre las
radiografías con hallazgo, acierte o no el modelo. Las tres regiones tienen desenlace principal; rodilla va primero por ser
la que contiene osteopenia y osteoporosis.

| Región | Zona de interés | Radiografías | Qué responde |
|---|---|---|---|
| Rodilla | Articulación marcada (sección 7) | 107 (34 osteopenia, 73 osteoporosis) | ¿Mira la articulación? |
| Cadera | Articulación marcada (sección 7) | 20 fracturas | ¿Mira la articulación, donde está el cuello femoral? |
| Mandíbula | Lesión anotada en el dataset | 112 con lesión visible | ¿Mira la lesión? |

La evidencia no es igual en las tres. En mandíbula se mide contra la lesión. En rodilla y cadera se mide contra una zona
anatómica: caer en ella es necesario para que el mapa sea plausible, pero no demuestra que el modelo reconozca la baja masa
ósea o la fractura.

La activación se compara con dos referencias:

1. **Área:** la activación esperada si el calor se repartiera por igual. *Enriquecimiento* = proporción dentro de la zona /
   proporción del área; 1 equivale al azar.
2. **Mapa intercambiado:** la activación que cae en la zona al usar el mapa de otra radiografía de la misma región.
   Controla que el modelo mire siempre el mismo lugar.

**Decisión, por región:** la activación se concentra en la zona más que el azar si el límite inferior del intervalo del
enriquecimiento medio es mayor de 1 **y** el de la diferencia media frente al mapa intercambiado es mayor de 0. Si solo se
cumple una, es no concluyente; si no se cumple ninguna, no hay evidencia. Se reporta también la magnitud, porque superar al
azar no equivale a ser útil en la clínica.

**Tres regiones, tres decisiones:** se usan intervalos del 98,3 % (Bonferroni, 0,05 / 3) para decidir, y se reportan además
los del 95 %. No se da un veredicto único para las tres.

**Limitaciones previstas:**

- Rodilla y cadera no son ciegas: ya se vieron mapas preliminares (sección 1). Mandíbula sí.
- En rodilla muchas placas de Zenodo son recortes donde la articulación ocupa gran parte de la imagen y siempre está en el
  centro. El enriquecimiento máximo posible es bajo y la segunda referencia es difícil de superar. Se reporta el máximo
  posible (1 / proporción del área).
- Cadera tiene 20 fracturas: lo más probable es que su resultado sea no concluyente.

## 6. Desenlaces secundarios y exploratorios

1. **Localización en mandíbula:** prueba externa; Grad-CAM++ y LIME; por tipo de lesión; aciertos frente a errores;
   acierto del punto máximo (dentro de la lesión, con una tolerancia de una celda del mapa).
2. **Rodilla, por clase original:** el desenlace principal por separado en osteopenia y en osteoporosis (interna 34 / 73;
   externa 85 / 38), y en la prueba externa. El modelo es binario y no distingue entre las dos: solo se compara dónde mira.
3. **Cadera, fracturas anotadas:** los cuatro casos, uno por uno, sin intervalos ni prueba.
4. **Zonas anatómicas (cadera y rodilla):** proporción de activación en la articulación, en el resto del hueso y fuera del
   hueso, frente a su área.
5. **Atajos:** activación fuera del hueso por fuente (FracAtlas y PelviXNet), en rodilla interna y externa, y entre
   aciertos y errores.
6. **Fidelidad:** se tapa el 10 % más activo de la imagen con la media y se mide la caída del logit de hallazgo, frente a
   10 zonas al azar de igual tamaño.
7. **Estabilidad de LIME:** 5 semillas en 30 radiografías por región; coincidencia (Jaccard) de los 5 segmentos
   principales.
8. **Acuerdo entre técnicas:** correlación de Spearman entre pares de mapas de la misma radiografía.

## 7. Zonas anatómicas

- **Cadera:** hueso (pelvis y fémur proximal) y articulación (cabeza y cuello femoral con el acetábulo).
- **Rodilla:** hueso (fémur, tibia, peroné y rótula) y articulación (cóndilos femorales, espacio articular y meseta
  tibial).

Se marcan en las 386 radiografías de prueba de cadera y rodilla, antes de generar los mapas y sin ver etiquetas ni
predicciones. El marcado se hace con asistencia de inteligencia artificial y sin revisión de un especialista. Una muestra
de 30 se marca dos veces para medir su consistencia (Dice). Es una **limitación declarada**: indica anatomía aproximada,
no una segmentación clínica.

**Revisión de una muestra por el investigador**, antes de generar los mapas: 30 radiografías (15 de rodilla y 15 de cadera,
semilla 2026) con las zonas dibujadas. Cada una se califica como *bien*, *ajustar* (el contorno se corre un poco) o *mal*
(incluye otra estructura o deja fuera la articulación). Lo señalado se corrige. Si en una región hay más de 2 *mal*, se
revisa el marcado de toda esa región y se saca otra muestra. Esta revisión controla errores evidentes; no reemplaza la de un
especialista.

## 8. Plausibilidad clínica

> La Enmienda 8 reemplaza la calificación de 1 a 5 por las zonas que marca el especialista, en rodilla y cadera.

- **Muestra:** 30 radiografías por región (90), estratificadas por resultado (acierto o error) y clase, semilla 2026.
- **Qué ve el lector:** la radiografía y su mapa de la técnica principal, en orden aleatorio, sin la etiqueta real ni si
  el modelo acertó.
- **Escala:** 1, el mapa señala zonas sin relación con el hallazgo; 3, señala parte de la zona relevante; 5, señala la
  zona que miraría el especialista.
- **Análisis:** mediana y distribución por región. Con dos o más lectores, kappa ponderado.
- **Estado: pendiente** hasta conseguir especialistas.
- **Condición:** depende de conseguir lectores del área de cada región y de lo que indique la universidad sobre
  consentimiento y aval ético. Una región sin lector queda sin calificar y se declara.

## 9. Procedimientos

- IC95 por remuestreo de 2 000 réplicas por grupo de partición, semilla 2026, percentiles.
- No se excluye ninguna radiografía después de ver su mapa.
- Los ejemplos de las figuras se eligen por regla (mediana, mejor y peor caso del desenlace), no por su aspecto.
- **Orden:** (1) fijar este plan; (2) marcar las zonas y revisar la muestra; (3) elegir los parámetros de LIME con validación; (4) generar los
  mapas; (5) pruebas de cordura; (6) los demás desenlaces.

## 10. Qué no puede demostrar este análisis

Un mapa muestra qué zonas influyen en la salida, no la causa ni el razonamiento clínico. Que el calor caiga en el hueso no
prueba que el modelo mida la densidad ósea. En rodilla no hay lesión que localizar, porque la baja masa ósea es difusa.

## 11. Enmiendas

**Enmienda 1 (26 de diciembre de 2026), antes de marcar las zonas y de generar los mapas.**

1. **Zona trocantérica en cadera.** La articulación termina en la línea intertrocantérica, de modo que un mapa que señale una
   fractura trocantérica contaría como fuera de la zona. Se marca aparte la región trocantérica (trocánteres mayor y menor y el
   hueso entre ellos) y se usa solo en un análisis de sensibilidad: el desenlace de cadera se repite con la articulación más
   la región trocantérica. El desenlace principal no cambia.
2. **Muestra de revisión repartida por fuente.** Las 15 de rodilla son 8 de Zenodo y 7 de Mendeley, y las 15 de cadera son 8 de
   FracAtlas y 7 de PelviXNet, elegidas al azar dentro de cada fuente con la semilla 2026.

**Enmienda 2 (26 de diciembre de 2026), antes de elegir los parámetros de LIME y de generar los mapas.** Precisa lo que la
sección 3 no fijaba; las combinaciones y la regla de elección no cambian.

1. **Muestra de validación.** Por región, 5 radiografías normales y 5 con hallazgo, al azar con la semilla 2026, una sola por
   grupo de partición para no repetir copias de la misma placa.
2. **Salida explicada.** La diferencia de logits (hallazgo menos normal), igual que en Grad-CAM. La probabilidad está saturada en
   mandíbula, donde el umbral es 0,9968.
3. **Relleno negro del cuadrado.** No se segmenta ni se perturba; LIME trabaja solo sobre el contenido de la imagen.
4. **Segmentación.** SLIC de scikit-image sobre la imagen en tres canales, compacidad 10 y sigma 1, igual en las tres regiones. El
   número de segmentos es el solicitado; se reporta el obtenido.
5. **Coincidencia entre semillas.** Índice de Jaccard de los 5 segmentos con mayor peso positivo (o de los que haya, si son menos),
   promediado entre los pares de semillas, luego entre radiografías y luego entre regiones, con igual peso por región. El R² se
   promedia igual.
6. **Limitaciones.** Con menos segmentos es más fácil coincidir, lo que puede favorecer 50; se reporta también el Jaccard esperado
   por azar, sin cambiar la regla. Con 50 segmentos, cada uno ocupa cerca del 2 % de la imagen, más que la lesión interna mediana de
   mandíbula (0,8 %), de modo que LIME localiza con poca precisión en esa región.

**Enmienda 3 (28 de diciembre de 2026), antes de las pruebas de cordura.** Los mapas de prueba ya estaban generados, pero no se
habían visto ni medido. Precisa lo que la sección 4 no fijaba; el criterio no cambia.

1. **Muestra.** 15 radiografías normales y 15 con hallazgo por región, una por grupo de partición, semilla 2026. En mandíbula solo
   hay 10 normales, así que son 10 y 20. LIME usa 5 y 5 de esa misma muestra.
2. **Etapas.** Seis, de la salida a la entrada: la cabeza y después los bloques del modelo, del último al primero. En la sexta no
   queda ningún peso entrenado, y es la que decide.
3. **Pesos al azar.** Una inicialización nueva de la arquitectura por semilla (2026, 2027 y 2028). Se comprobó con validación que
   no produce mapas vacíos con todos los pesos al azar. Barajar los pesos entrenados se descartó porque dispara las activaciones y
   deja vacía una parte de los mapas.
4. **Qué se compara.** El mapa positivo que se interpretaría, sin el relleno negro.
5. **Resumen.** Se promedia el Spearman absoluto de las 3 semillas en cada radiografía y se toma la mediana entre radiografías.
6. **Mapas vacíos.** No se pueden comparar. Se cuentan aparte y, si superan el 20 % de las comparaciones de la sexta etapa, el
   resultado es no concluyente.
7. **LIME.** Mismos segmentos, semilla y número de muestras que en los mapas de prueba. En EfficientNet se calcula en 32 bits, porque
   la salida con pesos al azar es tan pequeña que se pierde en 16.

**Enmienda 4 (28 de diciembre de 2026), antes de medir la estabilidad de LIME y el acuerdo entre técnicas.** Precisa los puntos 7 y 8
de la sección 6. Ambos son descriptivos: no tienen umbral para aprobar.

1. **Estabilidad de LIME.** Se usan las 30 radiografías por región de las pruebas de cordura y las semillas 2026 a 2030; la primera es
   la de los mapas de prueba. El Jaccard se calcula como en la Enmienda 2, con el esperado por azar al lado.
2. **Acuerdo entre técnicas.** Se calcula en todas las radiografías de prueba, por región y con la interna y la externa por separado.
   Los mapas vacíos se cuentan y no se comparan.
3. **Referencia del acuerdo.** Dos mapas pueden parecerse solo porque el modelo mira siempre el mismo lugar. Por eso se compara también
   cada mapa con el de la otra técnica en otra radiografía de la misma región y partición, de otro grupo, elegida con la semilla 2026.

**Enmienda 5 (29 de diciembre de 2026), antes de medir la localización.** Precisa lo que las secciones 5 y 6 no fijaban; las zonas, las
muestras y la decisión no cambian. Hasta aquí solo se habían visto tres mapas de prueba, los de los ejemplos de la Actividad 3.

1. **Zonas en la imagen del modelo.** Las zonas y las cajas congeladas se dibujan sobre la imagen de 512 que recibe el modelo, sin el
   relleno negro. El área se calcula sobre ese mismo contenido.
2. **Mapa intercambiado.** Para cada radiografía se promedia la activación que cae en su zona al usar los mapas de todas las demás del
   mismo análisis y de otro grupo, ajustados al tamaño de su contenido. No depende de elegir una al azar. Queda fijo en el remuestreo.
3. **Enriquecimiento medio.** Es el promedio del enriquecimiento de cada radiografía. En mandíbula puede depender de unas pocas
   lesiones muy pequeñas; por eso se reportan también la mediana y el cociente entre la activación media y el área media, sin
   cambiar la decisión.
4. **Punto máximo.** Acierta si está dentro de la zona o a una celda del mapa de su borde. Se compara con la proporción de la imagen que
   daría acierto. En LIME se usa el punto del segmento principal más cercano a su centro.
5. **Desenlaces secundarios.** Intervalos del 95 %, sin decisión. Grad-CAM++ y LIME se miden también en rodilla y cadera. Las zonas
   anatómicas (articulación, resto del hueso y fuera del hueso) se miden aquí; su comparación por fuente queda para la Actividad 6.

**Enmienda 6 (29 de diciembre de 2026), antes de medir atajos y fidelidad.** Precisa los puntos 5 y 6 de la sección 6. De la Actividad 5
ya se conocía la proporción de calor fuera del hueso en las radiografías con hallazgo, sin separarla por fuente. Todo es descriptivo,
con IC95.

1. **Calor fuera del hueso.** Se comparan las fuentes dentro de cada clase, porque la fuente y la clase están mezcladas. Se reportan la
   proporción de activación y el enriquecimiento frente al área. Los mapas vacíos se cuentan y no entran.
2. **Zona más activa.** El 10 % de los píxeles del contenido con más activación positiva. En LIME los segmentos se toman en orden de peso
   y el último entra en parte. Se tapa con la media de la imagen y se mide la caída de la diferencia de logits, la salida que explican
   los mapas, en 32 bits.
3. **Zonas al azar.** La misma forma, reflejada y desplazada al azar dentro del contenido (10 veces, semilla 2026). Así tienen el mismo
   tamaño y una forma similar.
4. **Control por cantidad de cambio.** Tapar fondo negro cambia menos la imagen que tapar hueso. Se repite con 10 zonas elegidas entre 300
   por tener un cambio medio de intensidad similar al de la zona activa (diferencia de hasta 10 %, o las 10 más cercanas).
5. **Lectura.** Una técnica es fiel en una región si el límite inferior del IC95 de la diferencia media con las zonas al azar es mayor de
   0, también con el control. Se reporta cuántas predicciones de hallazgo cambian a normal.
6. **Análisis exploratorio añadido.** En rodilla y cadera se tapa todo lo que está fuera del hueso, o todo el hueso, y se mide el AUC. Si
   el modelo separa las clases sin ver el hueso, hay un atajo. Es una imagen artificial que el modelo no vio en el entrenamiento, y la
   silueta tapada conserva parte de la forma.

**Enmienda 7 (29 de diciembre de 2026), antes de generar o medir mapas de la clase normal.** La interfaz mostrará el mapa de la clase que el
modelo eligió, también cuando es «sin hallazgo». Hasta ahora solo se evaluaron los mapas de hallazgo. Los resultados anteriores no cambian.

1. **Mapa de normal.** Las mismas tres técnicas y la misma salida con el signo contrario (logit de normal menos logit de hallazgo). En
   Grad-CAM y LIME es la parte negativa de lo ya calculado; Grad-CAM++ se calcula de nuevo.
2. **Cordura.** La misma muestra, semillas y criterio de la Enmienda 3, en la primera etapa y en la sexta, que decide. Las radiografías cuyo
   mapa original está vacío no entran, porque no hay nada que mostrar; se cuentan. Con menos de 5 radiografías, el resultado es no
   concluyente.
3. **Fidelidad.** El procedimiento de la Enmienda 6 en las radiografías que el modelo clasifica como normales en el OE3, internas y externas:
   se tapa el 10 % más activo y se mide cuánto baja la evidencia de normal. Como ya se conoce una radiografía de mandíbula inestable, la
   lectura usa la mediana de la diferencia; se reporta también la media.
4. **Estabilidad de LIME.** Jaccard de los 5 segmentos principales a favor de normal, con las explicaciones de la Actividad 4.
5. **Consecuencia.** Una técnica que no pase la cordura en una región no muestra su mapa de normal en la interfaz.

**Enmienda 8 (30 de diciembre de 2026), antes de la primera lectura de especialistas.** Reemplaza la calificación de 1 a 5 de la sección 8.

1. **Una sola lectura a ciegas.** El especialista marca las zonas que lo llevaron a decidir, en la misma lectura del OE3 (Enmienda 2 de ese plan), y
   nunca ve el mapa. Así el mapa no influye en su respuesta. Es una medida de coincidencia, no la opinión del especialista sobre el mapa.
2. **Regiones.** Rodilla y cadera, 30 radiografías cada una. Mandíbula queda sin calificar y se declara: el acuerdo de uso de su dataset no permite dar
   acceso a terceros.
3. **Medida principal.** Grad-CAM de hallazgo frente a las zonas marcadas, en las radiografías donde el lector ve un hallazgo: enriquecimiento
   (proporción del calor dentro de las zonas dividida por la proporción del área que ocupan), mediana por lector y región, IC95 por remuestreo de
   radiografías.
4. **Referencia.** El mapa de las demás radiografías de la misma región sobre las mismas zonas, como en la Actividad 5. También se reporta si el punto
   más activo cae dentro de una zona. Grad-CAM++ y LIME son secundarios.
5. **Zonas en respuestas «sin hallazgo».** Son opcionales y solo se describen.
6. **Lectura descriptiva.** Los mapas vacíos se cuentan y no entran al enriquecimiento.
