// Lectura a ciegas de los especialistas (app/backend/lectura.py). La sesión va en una cookie que el navegador maneja solo.
import { tx } from "../idioma.jsx";

// El servidor responde en español; estos son los mismos avisos en inglés
const EN = {
  "Tu sesión terminó. Ingresa de nuevo.": "Your session ended. Sign in again.",
  "El usuario o la contraseña no son correctos.":
    "The username or password is not correct.",
  "Demasiados intentos. Espera cinco minutos e inténtalo de nuevo.":
    "Too many attempts. Wait five minutes and try again.",
  "Primero termina la tanda anterior.": "Finish the previous set first.",
  "Esta tanda ya está cerrada y no se puede cambiar.":
    "This set is already closed and cannot be changed.",
  "Marca al menos una zona que te llevó a decidir.":
    "Mark at least one area that led to your decision.",
  "Todavía faltan radiografías por responder en esta tanda.":
    "Some radiographs in this set are still unanswered.",
  "Ya cerraste una tanda de esta región.":
    "You already closed a set for this region.",
};

async function pedir(ruta, datos) {
  let r;
  try {
    r = await fetch(`/api/lectura/${ruta}`, {
      method: datos ? "POST" : "GET",
      headers: datos ? { "Content-Type": "application/json" } : undefined,
      body: datos ? JSON.stringify(datos) : undefined,
      cache: "no-store",
    });
  } catch {
    r = null;
  }
  const cuerpo = r ? await r.json().catch(() => null) : null;
  if (r?.ok && cuerpo) return cuerpo;
  const detalle = typeof cuerpo?.detail === "string" ? cuerpo.detail : null;
  const error = new Error(
    detalle
      ? tx(detalle, EN[detalle] || detalle)
      : tx(
          "No hay conexión con el servidor. Tu respuesta sigue en la pantalla: inténtalo de nuevo.",
          "There is no connection to the server. Your answer is still on screen: try again.",
        ),
  );
  error.estado = r?.status;
  throw error;
}

export const entrar = (usuario, clave) => pedir("entrar", { usuario, clave });
export const salir = () => pedir("salir", {});
export const leerEstado = () => pedir("estado");
export const leerTanda = (region, tanda) => pedir(`tanda/${region}/${tanda}`);
export const guardarRespuesta = (r) => pedir("respuesta", r);
export const cerrarTanda = (region, tanda) => pedir("cerrar", { region, tanda });
export const marcarArea = (region, fuera) => pedir("area", { region, fuera });
export const urlImagen = (codigo) => `/api/lectura/imagen/${codigo}`;
