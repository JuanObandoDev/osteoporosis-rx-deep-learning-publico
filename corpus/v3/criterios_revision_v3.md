# Criterios de revisión de la población — corpus v3

Revisión imagen por imagen de las radiografías con clase unificada del corpus v2 (las que usa el modelo unificado), en
todas sus particiones, para excluir las que no corresponden a la población del estudio (adultos) o a la región que se
quiere evaluar. Es una revisión de **curación de datos**: solo se mira la imagen, sin etiquetas de clase ni
predicciones, y no evalúa ningún modelo.

## Categorías

| Categoría | Significado | Decisión en v3 |
|---|---|---|
| `adulto` | Esqueleto maduro, región correcta y sin material metálico | Se conserva |
| `pediatrico` | Al menos un signo claro de esqueleto o dentición inmaduros | Se excluye |
| `dudoso` | Signos en el límite (adolescente) o región sin estructuras evaluables | Se excluye |
| `metal` | Material de osteosíntesis o prótesis en la región (cadera, ambas clases) | Se excluye |
| `region` | La placa no muestra la región que se evalúa (p. ej., diáfisis de tibia sin rodilla) | Se excluye |

Si una imagen cumple varias, se registra la más fuerte en este orden: `pediatrico`, `metal`, `region`, `dudoso`.

## Criterios por región

### Cadera (FracAtlas, PelviXNet)
- **Pediátrico:** cartílago trirradiado del acetábulo abierto; fisis abierta de la cabeza femoral o del trocánter
  mayor; núcleos de osificación incompletos (cabeza femoral pequeña o sin osificar); proporciones infantiles
  (cabeza grande respecto del cuerpo, pelvis estrecha); placa de cuerpo entero o de un miembro completo propia de
  lactantes o niños.
- **Dudoso:** fisis en cierre (línea visible pero estrecha); apófisis de la cresta ilíaca o del isquion sin fusionar
  con el resto maduro (adolescente); recorte en el que no se ven la cabeza femoral ni el acetábulo.
- **Metal:** placas, tornillos, clavos, cerclajes o prótesis de cadera o de fémur proximal, en cualquier clase. En
  FracAtlas se usa además su marca `hardware`.

### Rodilla (Zenodo, Mendeley)
- **Pediátrico:** fisis abierta del fémur distal o de la tibia proximal (banda radiolúcida completa); rótula con
  osificación incompleta; epífisis pequeñas respecto de la metáfisis.
- **Dudoso:** fisis en cierre con línea visible; placa en la que no se distinguen las fisis.
- **Región:** la placa no incluye la articulación de la rodilla (diáfisis de tibia y peroné, fémur sin rodilla).

### Mandíbula (Cluj-Napoca)
- **Pediátrico:** dentición temporal o mixta (dientes de leche junto con permanentes); gérmenes de premolares o
  caninos permanentes sin erupcionar con raíces en formación.
- **Dudoso:** segundos molares permanentes sin erupcionar completamente; ápices abiertos en dientes distintos de los
  terceros molares.
- **No es criterio:** terceros molares en formación por sí solos (aparecen en adolescentes y adultos jóvenes).

## Procedimiento

1. Primera clasificación visual hecha por Claude, imagen por imagen, a la resolución del corpus, con el motivo
   registrado (`revision_v3.csv`, columnas `clasif_claude` y `motivo`).
2. Confirmación del investigador en la herramienta local (`revision_v3.html`) de las imágenes marcadas como
   `pediatrico`, `dudoso`, `metal` o `region`; las `adulto` claras quedan con la primera clasificación
   (columna `clasif_revisor`, `revisor`, `fecha_revision`).
3. El corpus v3 excluye todo lo que no quede como `adulto`. El v2 no se modifica.

## Limitación

La primera clasificación es visual y automática, y la confirma el investigador, no un radiólogo ni un odontólogo.
Ningún dataset trae la edad de los pacientes.
