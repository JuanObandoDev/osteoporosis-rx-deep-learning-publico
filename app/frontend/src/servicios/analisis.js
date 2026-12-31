// Capa de datos de la interfaz: envía la radiografía a la API del pipeline (app/backend) y devuelve su respuesta.
// Es un prototipo sin validar: el desempeño del pipeline se evalúa en el objetivo específico 3.

import { tx } from "../idioma.jsx";

const EXTENSIONES = ["jpg", "jpeg", "png", "dcm", "dicom"];
const TAMANO_MAXIMO_MB = 50;

export const FORMATOS_ACEPTADOS = ".jpg,.jpeg,.png,.dcm,.dicom";

const extension = (archivo) => archivo.name.split(".").pop().toLowerCase();

export const esDicom = (archivo) =>
  ["dcm", "dicom"].includes(extension(archivo));

export function validarArchivo(archivo) {
  if (!EXTENSIONES.includes(extension(archivo))) {
    return tx(
      "Ese formato no se puede leer. Sube un archivo JPG, JPEG, PNG o DICOM.",
      "That format cannot be read. Upload a JPG, JPEG, PNG or DICOM file.",
    );
  }
  if (archivo.size > TAMANO_MAXIMO_MB * 1024 * 1024) {
    return tx(
      `El archivo pesa más de ${TAMANO_MAXIMO_MB} MB. Sube uno más liviano.`,
      `The file is larger than ${TAMANO_MAXIMO_MB} MB. Upload a smaller one.`,
    );
  }
  return null;
}

// Radiografías del corpus para probar la interfaz: banco de imágenes de PRUEBA (corpus v3; rodilla, prueba externa), que el
// modelo no vio en el entrenamiento (scripts/30_interfaz_datos/exportar_ejemplos.py). Cada vez que se elige un caso
// se toma una al azar. El nombre indica la etiqueta del dataset, no el resultado del modelo: puede no coincidir.
// Fuera de este PC no se muestran los de mandíbula: su dataset no permite dar acceso a terceros (el servidor tampoco los entrega).
const EN_ESTE_PC = ["localhost", "127.0.0.1"].includes(location.hostname);

export const CASOS_DE_EJEMPLO = [
  {
    id: "rodilla_hallazgo",
    nombre: "Rodilla con hallazgo",
    nombreEn: "Knee with finding",
    imagen: "rodilla_hallazgo.png",
  },
  {
    id: "rodilla_sin",
    nombre: "Rodilla sin hallazgo",
    nombreEn: "Knee without finding",
    imagen: "rodilla_sin.png",
  },
  {
    id: "cadera_hallazgo",
    nombre: "Cadera con hallazgo",
    nombreEn: "Hip with finding",
    imagen: "cadera_hallazgo.png",
  },
  {
    id: "cadera_sin",
    nombre: "Cadera sin hallazgo",
    nombreEn: "Hip without finding",
    imagen: "cadera_sin.png",
  },
  {
    id: "mandibula_hallazgo",
    nombre: "Mandíbula con hallazgo",
    nombreEn: "Mandible with finding",
    imagen: "mandibula_hallazgo.png",
  },
  {
    id: "mandibula_sin",
    nombre: "Mandíbula sin hallazgo",
    nombreEn: "Mandible without finding",
    imagen: "mandibula_sin.png",
  },
  {
    id: "anomalia",
    nombre: "No cumple los criterios (prótesis, metal o niño)",
    nombreEn: "Does not meet the criteria (prosthesis, metal or child)",
    imagen: "anomalia.png",
  },
  {
    id: "region",
    nombre: "Región no disponible (otra parte del cuerpo)",
    nombreEn: "Region not available (another body part)",
    imagen: "region.png",
  },
].filter((c) => EN_ESTE_PC || !c.id.startsWith("mandibula"));

let banco = null;
const ultima = {};

async function leerBanco() {
  if (banco) return banco;
  try {
    const r = await fetch("/ejemplos/banco.json");
    banco = r.ok ? await r.json() : {};
  } catch {
    banco = {};
  }
  return banco;
}

// Elige al azar una imagen del banco para el caso (distinta de la anterior); si no hay banco, usa la imagen fija
export async function cargarImagenDeEjemplo(caso) {
  const lista = (await leerBanco())[caso.id] || [];
  let ruta = caso.imagen;
  if (lista.length) {
    let k = Math.floor(Math.random() * lista.length);
    if (lista.length > 1 && k === ultima[caso.id]) k = (k + 1) % lista.length;
    ultima[caso.id] = k;
    ruta = lista[k].imagen;
  }
  const respuesta = await fetch(`/ejemplos/${ruta}`);
  const tipo = respuesta.headers.get("content-type") || "";
  if (!respuesta.ok || !tipo.startsWith("image/")) return null;
  return new File([await respuesta.blob()], `${caso.id}.png`, { type: tipo });
}

// alAvanzar: para respuestas largas que llegan en varias líneas JSON; recibe cada una y la última es el resultado
async function enviar(ruta, archivo, { alAvanzar, signal } = {}) {
  const formulario = new FormData();
  formulario.append("archivo", archivo);
  const sinConexion = tx(
    "No hay conexión con el servicio de análisis. Revisa que esté encendido e inténtalo de nuevo.",
    "There is no connection to the analysis service. Check that it is on and try again.",
  );
  let respuesta;
  try {
    respuesta = await fetch(ruta, {
      method: "POST",
      body: formulario,
      signal,
    });
  } catch {
    throw new Error(sinConexion);
  }
  if (respuesta.ok && alAvanzar) {
    const lector = respuesta.body
      .pipeThrough(new TextDecoderStream())
      .getReader();
    let texto = "";
    let ultimo = {};
    try {
      for (;;) {
        const { value, done } = await lector.read();
        if (done) break;
        const lineas = (texto + value).split("\n");
        texto = lineas.pop();
        for (const linea of lineas) {
          ultimo = JSON.parse(linea);
          alAvanzar(ultimo);
        }
      }
    } catch {
      throw new Error(sinConexion);
    }
    if (ultimo.error) throw new Error(ultimo.error);
    if (!("calor" in ultimo)) throw new Error(sinConexion);
    return ultimo;
  }
  const datos = await respuesta.json().catch(() => ({}));
  if (!respuesta.ok) {
    if (!datos.detail && [502, 504].includes(respuesta.status))
      throw new Error(sinConexion);
    throw new Error(
      datos.detail ||
        tx(
          "El servicio de análisis no pudo procesar la radiografía. Inténtalo de nuevo.",
          "The analysis service could not process the radiograph. Try again.",
        ),
    );
  }
  return datos;
}

export const analizarRadiografia = (archivo) =>
  enviar("/api/analizar", archivo);

// Imagen del mapa, o null si LIME no encontró zonas a favor del resultado
// alAvanzar recibe la fracción calculada (0 a 1); signal lo cancela y el servidor deja de calcular
export const calcularLime = async (archivo, alAvanzar, signal) =>
  (
    await enviar("/api/lime", archivo, {
      alAvanzar: (x) => "avance" in x && alAvanzar(x.avance),
      signal,
    })
  ).calor;
