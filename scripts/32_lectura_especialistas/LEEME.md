# Lectura de especialistas

Diseño: Enmienda 2 de `documentos/oe3/plan_analisis_OE3.md` y Enmienda 8 de `documentos/oe4/plan_analisis_OE4.md`.

| Archivo | Para qué |
|---|---|
| `preparar_lista.py` | Sorteó las 60 radiografías. Se publicará al terminar la lectura, para no revelar la selección a los lectores |
| `usuarios.py` | Crear, listar y desactivar usuarios, o cambiarles la clave |
| `abrir_lectura.bat` | Encender el servidor y el túnel de Cloudflare |
| `comprobar_api.py` | Prueba del ingreso y la lectura con una base temporal |
| `analizar_lectura.py` | Comparación con el modelo y los mapas, y kappa. Con `comprobar`, usa lectores ficticios |

- Los datos viven en `C:\tesis_datos\lectura`, fuera de git: base de respuestas, imágenes, clave con las etiquetas y respaldos (uno por tanda
  cerrada, los 30 más recientes, en este mismo disco: conviene copiarlos también a otro lugar).
- `admin` solo entra desde este PC y sus respuestas no cuentan.
- Por el túnel no se entregan los ejemplos de mandíbula, por el acuerdo de uso de su dataset.
- La dirección del túnel cambia cada vez que se abre y puede tardar varios minutos en funcionar: no hay que cerrarlo antes. Para que sea fija hace falta un dominio propio.
