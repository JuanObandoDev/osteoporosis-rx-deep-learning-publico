import { useState } from "react";
import { useT } from "../idioma.jsx";
import { useRegiones } from "./Graficos.jsx";

// Radiografías reales de la partición de entrenamiento (MRKR, FracAtlas/PelviXNet y Cluj-Napoca), solo decorativas
const PLACAS = [
  ["rodilla", "/portada/rodilla.webp", 209],
  ["cadera", "/portada/cadera.webp", 489],
  ["mandibula", "/portada/mandibula.webp", 783],
];

// En pantallas táctiles no se arrastra: se toca para elegir el archivo
const TACTIL =
  typeof window !== "undefined" &&
  window.matchMedia("(pointer: coarse)").matches;

export default function Visor({
  archivo,
  urlImagen,
  analizando,
  mapa,
  calor,
  segmentos,
  calculando,
  opacidad,
  onArchivo,
  onElegir,
}) {
  const [encima, setEncima] = useState(false);
  const t = useT();
  const N = useRegiones();

  const soltar = (e) => {
    e.preventDefault();
    setEncima(false);
    if (e.dataTransfer.files[0]) onArchivo(e.dataTransfer.files[0]);
  };

  return (
    <div
      className={`caja-luz${encima ? " encendida" : ""}`}
      onDragOver={(e) => {
        e.preventDefault();
        setEncima(true);
      }}
      onDragLeave={() => setEncima(false)}
      onDrop={soltar}
    >
      <div className="pelicula">
        {!archivo && (
          <button className="zona-subida" type="button" onClick={onElegir}>
            <span className="placas" aria-hidden="true">
              {PLACAS.map(([r, src, ancho], k) => (
                <span
                  className={`placa placa-${r}`}
                  key={r}
                  style={{ "--k": k }}
                >
                  <img
                    src={src}
                    width={ancho}
                    height="420"
                    alt=""
                    decoding="async"
                    fetchPriority={k === 2 ? "high" : "auto"}
                  />
                  <span className="placa-nombre">{N[r]}</span>
                </span>
              ))}
            </span>
            <span className="zona-titulo">
              {TACTIL
                ? t(
                    "Toca aquí para elegir tu radiografía",
                    "Tap here to choose your radiograph",
                  )
                : t(
                    "Arrastra aquí tu radiografía",
                    "Drag your radiograph here",
                  )}
            </span>
            <span className="zona-formatos">
              {TACTIL
                ? t("JPG, JPEG, PNG o DICOM.", "JPG, JPEG, PNG or DICOM.")
                : t(
                    "o haz clic para elegirla. JPG, JPEG, PNG o DICOM.",
                    "or click to choose it. JPG, JPEG, PNG or DICOM.",
                  )}
            </span>
          </button>
        )}
        {archivo && mapa && (
          // Lo que vio el modelo (recortada y armonizada) con el mapa encima, alineados pixel a pixel
          <div className="imagen-marco">
            <img
              src={mapa.imagen}
              alt={
                calor
                  ? t(
                      "Radiografía tal como la vio el modelo, con el mapa de calor encima",
                      "Radiograph as the model saw it, with the heat map on top",
                    )
                  : t(
                      "Radiografía tal como la vio el modelo",
                      "Radiograph as the model saw it",
                    )
              }
            />
            {calor && (
              <img
                className={segmentos ? "mapa mapa-segmentos" : "mapa"}
                src={calor}
                alt=""
                style={{ opacity: opacidad }}
              />
            )}
            {calculando && <div className="barrido" aria-hidden="true" />}
          </div>
        )}
        {archivo && !mapa && urlImagen && (
          <div className="imagen-marco">
            <img
              src={urlImagen}
              alt={t(
                `Radiografía subida: ${archivo.name}`,
                `Uploaded radiograph: ${archivo.name}`,
              )}
            />
            {analizando && <div className="barrido" aria-hidden="true" />}
          </div>
        )}
        {archivo && !mapa && !urlImagen && (
          <div className="sin-vista">
            <p className="zona-titulo">{archivo.name}</p>
            <p>
              {t(
                "El navegador no puede mostrar archivos DICOM, pero el servidor sí puede analizarlos.",
                "The browser cannot display DICOM files, but the server can analyze them.",
              )}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
