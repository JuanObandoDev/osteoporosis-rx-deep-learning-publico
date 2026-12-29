import { createContext, useContext, useState } from "react";

// Idioma de la interfaz (español por defecto). tx(es, en) devuelve el texto del idioma actual; los componentes que
// usan useT() se vuelven a dibujar al cambiarlo.
const CLAVE = "idioma";

function leer() {
  try {
    return localStorage.getItem(CLAVE);
  } catch {
    return null;
  }
}

let actual = leer() === "en" ? "en" : "es";
if (typeof document !== "undefined") document.documentElement.lang = actual;

export const tx = (es, en) => (actual === "en" ? en : es);
export const idiomaActual = () => actual;

const Contexto = createContext({ idioma: actual, cambiar: () => {} });

export function ProveedorIdioma({ children }) {
  const [idioma, setIdioma] = useState(actual);
  const cambiar = () => {
    actual = idioma === "es" ? "en" : "es";
    document.documentElement.lang = actual;
    try {
      localStorage.setItem(CLAVE, actual);
    } catch {
      // Sin almacenamiento el idioma solo dura esta visita.
    }
    setIdioma(actual);
  };
  return (
    <Contexto.Provider value={{ idioma, cambiar }}>
      {children}
    </Contexto.Provider>
  );
}

export function useIdioma() {
  return useContext(Contexto);
}

// Suscribe el componente al idioma y devuelve tx
export function useT() {
  useContext(Contexto);
  return tx;
}

// Formato de números con coma decimal en español y punto en inglés
export function num(x, d = 3) {
  if (x === null || x === undefined || Number.isNaN(x)) return "—";
  const s = Number(x).toFixed(d);
  return actual === "en" ? s : s.replace(".", ",");
}

export const pct = (x, d = 0) =>
  x === null || x === undefined ? "—" : `${num(100 * x, d)} %`;
