import { useEffect, useRef, useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Marca } from "./Huesos.jsx";
import BotonTema from "./Tema.jsx";
import { useIdioma, useT } from "../idioma.jsx";

const I = {
  analizar: <path d="M4 4h16v16H4zM8 15l3-4 2 3 2-2 3 3" />,
  resultados: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />,
  modelos: (
    <path d="M5 6h4v4H5zM15 6h4v4h-4zM10 15h4v4h-4zM7 10v2h10v-2M12 12v3" />
  ),
  datos: (
    <path d="M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" />
  ),
  manual: <path d="M5 4h10l4 4v12H5zM15 4v4h4M8 12h8M8 16h6" />,
  glosario: (
    <path d="M4 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H4zM20 5h-4a2 2 0 0 0-2 2" />
  ),
  especialistas: (
    <path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0" />
  ),
  plegar: <path d="M15 6l-6 6 6 6" />,
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  cerrar: <path d="M6 6l12 12M18 6L6 18" />,
};

export const Icono = ({ nombre }) => (
  <svg
    className="icono"
    viewBox="0 0 24 24"
    width="22"
    height="22"
    aria-hidden="true"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.8"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    {I[nombre]}
  </svg>
);

function leerPlegada() {
  try {
    return localStorage.getItem("lateral") === "plegada";
  } catch {
    return false;
  }
}

export default function Lateral() {
  const t = useT();
  const { idioma, cambiar } = useIdioma();
  const [plegada, setPlegada] = useState(leerPlegada);
  const [abierta, setAbierta] = useState(false);
  const panel = useRef(null);
  const disparador = useRef(null);

  // Menú del celular: Escape lo cierra, el resto de la página queda inerte y el foco vuelve al botón al cerrar
  useEffect(() => {
    const contenido = document.querySelector(".contenido");
    if (!abierta) {
      contenido?.removeAttribute("inert");
      return undefined;
    }
    contenido?.setAttribute("inert", "");
    panel.current?.querySelector("a")?.focus();
    const tecla = (e) => {
      if (e.key === "Escape") {
        setAbierta(false);
        disparador.current?.focus();
      }
    };
    window.addEventListener("keydown", tecla);
    return () => {
      window.removeEventListener("keydown", tecla);
      contenido?.removeAttribute("inert");
    };
  }, [abierta]);

  const plegar = () => {
    setPlegada(!plegada);
    try {
      localStorage.setItem("lateral", plegada ? "abierta" : "plegada");
    } catch {
      /* solo esta visita */
    }
  };
  const cerrar = () => setAbierta(false);

  const grupos = [
    [t("Usar", "Use"), [["/", "analizar", t("Analizar", "Analyze")]]],
    [
      t("Investigación", "Research"),
      [
        ["/resultados", "resultados", t("Resultados", "Results")],
        ["/modelos", "modelos", t("Modelos y pipeline", "Models and pipeline")],
        ["/datos", "datos", t("Datos y método", "Data and method")],
      ],
    ],
    [
      t("Ayuda", "Help"),
      [
        ["/manual", "manual", t("Manual", "Guide")],
        ["/glosario", "glosario", t("Glosario", "Glossary")],
      ],
    ],
    [
      t("Acceso", "Access"),
      [["/especialistas", "especialistas", t("Especialistas", "Specialists")]],
    ],
  ];

  return (
    <>
      <header className="barra-movil">
        <Link to="/" className="marca" viewTransition>
          <Marca />
          {t("Radiografías óseas", "Bone radiographs")}
        </Link>
        <button
          ref={disparador}
          className="boton-icono"
          type="button"
          aria-expanded={abierta}
          aria-controls="lateral"
          onClick={() => setAbierta(true)}
          aria-label={t("Abrir el menú", "Open menu")}
        >
          <Icono nombre="menu" />
        </button>
      </header>
      {abierta && <div className="velo" onClick={cerrar} aria-hidden="true" />}
      <aside
        id="lateral"
        ref={panel}
        className={`lateral${plegada ? " plegada" : ""}${abierta ? " abierta" : ""}`}
        aria-label={t("Navegación principal", "Main navigation")}
      >
        <div className="lateral-cabeza">
          <Link
            to="/"
            onClick={cerrar}
            viewTransition
            className="marca lateral-marca"
            title={t(
              "Lectura de radiografías óseas",
              "Bone radiograph reading",
            )}
          >
            <Marca />
            <span className="lateral-texto">
              {t("Lectura de radiografías óseas", "Bone radiograph reading")}
            </span>
          </Link>
          <button
            className="boton-icono lateral-cerrar"
            type="button"
            onClick={() => {
              cerrar();
              disparador.current?.focus();
            }}
            aria-label={t("Cerrar el menú", "Close menu")}
          >
            <Icono nombre="cerrar" />
          </button>
        </div>
        <nav aria-label={t("Secciones", "Sections")}>
          {grupos.map(([titulo, enlaces]) => (
            <div className="lateral-grupo" key={titulo}>
              <p className="lateral-titulo lateral-texto">{titulo}</p>
              <ul className="lateral-lista">
                {enlaces.map(([a, icono, texto]) => (
                  <li key={a}>
                    <NavLink
                      to={a}
                      end={a === "/"}
                      viewTransition
                      className="lateral-enlace"
                      title={plegada ? texto : undefined}
                      onClick={cerrar}
                    >
                      <Icono nombre={icono} />
                      <span className="lateral-texto">{texto}</span>
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
        <div className="lateral-pie">
          <BotonTema />
          <button
            className="boton-tema"
            type="button"
            onClick={cambiar}
            aria-label={
              idioma === "es" ? "Switch to English" : "Cambiar a español"
            }
          >
            <span className="idioma-sigla" aria-hidden="true">
              {idioma === "es" ? "EN" : "ES"}
            </span>
            <span
              className="lateral-texto"
              lang={idioma === "es" ? "en" : "es"}
            >
              {idioma === "es" ? "English" : "Español"}
            </span>
          </button>
          <button
            className="boton-tema boton-plegar"
            type="button"
            onClick={plegar}
            aria-expanded={!plegada}
            aria-label={
              plegada
                ? t("Desplegar la barra lateral", "Expand sidebar")
                : t("Plegar la barra lateral", "Collapse sidebar")
            }
          >
            <Icono nombre="plegar" />
            <span className="lateral-texto">{t("Plegar", "Collapse")}</span>
          </button>
        </div>
      </aside>
    </>
  );
}
