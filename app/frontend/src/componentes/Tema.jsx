import { useEffect, useState } from "react";
import { useT } from "../idioma.jsx";

// Conmutador de dos estados (Modern Web Guidance, dark-mode-toggle): por defecto sigue al sistema; el botón elige el
// esquema opuesto al que se ve. Si ese esquema coincide con el del sistema, se borra la preferencia guardada.
const CLAVE = "color-scheme";
const sistema = () =>
  window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
const meta = () => document.querySelector('meta[name="color-scheme"]');

function guardado() {
  try {
    return localStorage.getItem(CLAVE);
  } catch {
    return null;
  }
}

const visible = () => guardado() || sistema();

export function aplicarTemaInicial() {
  const m = meta();
  if (m) m.content = guardado() ?? "light dark";
}

export default function BotonTema() {
  const t = useT();
  const [actual, setActual] = useState(visible);

  useEffect(() => {
    const sincronizar = () => {
      aplicarTemaInicial();
      setActual(visible());
    };
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    mq.addEventListener("change", sincronizar);
    window.addEventListener("storage", sincronizar);
    return () => {
      mq.removeEventListener("change", sincronizar);
      window.removeEventListener("storage", sincronizar);
    };
  }, []);

  const cambiar = () => {
    const destino = actual === "dark" ? "light" : "dark";
    try {
      if (destino === sistema()) localStorage.removeItem(CLAVE);
      else localStorage.setItem(CLAVE, destino);
    } catch {
      // Sin almacenamiento el tema solo dura esta visita.
    }
    meta().content = destino === sistema() ? "light dark" : destino;
    setActual(destino);
  };

  const aOscuro = actual !== "dark";
  return (
    <button
      className="boton-tema"
      type="button"
      onClick={cambiar}
      aria-label={
        aOscuro
          ? t("Cambiar a modo oscuro", "Switch to dark mode")
          : t("Cambiar a modo claro", "Switch to light mode")
      }
    >
      <svg
        className="icono"
        viewBox="0 0 24 24"
        width="22"
        height="22"
        aria-hidden="true"
      >
        {aOscuro ? (
          <path
            fill="currentColor"
            d="M20.5 14.6A8.8 8.8 0 0 1 9.4 3.5a9 9 0 1 0 11.1 11.1Z"
          />
        ) : (
          <g
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          >
            <circle cx="12" cy="12" r="4.5" fill="currentColor" />
            <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" />
          </g>
        )}
      </svg>
      <span className="lateral-texto">
        {aOscuro
          ? t("Modo oscuro", "Dark mode")
          : t("Modo claro", "Light mode")}
      </span>
    </button>
  );
}
