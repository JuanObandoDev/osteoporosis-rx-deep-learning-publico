import { useId, useLayoutEffect, useRef } from "react";
import { num, useT } from "../idioma.jsx";

export function useRegiones() {
  const t = useT();
  return {
    rodilla: t("Rodilla", "Knee"),
    cadera: t("Cadera", "Hip"),
    mandibula: t("Mandíbula", "Mandible"),
    otra: t("Otra región", "Other region"),
  };
}

export const conIC = (f) =>
  f ? `${num(f.v)} (${num(f.lo)}–${num(f.hi)})` : "—";

// Tarjeta de una cifra. Con 'medida' ({v, lo, hi} entre 0 y 1) dibuja una regla con el IC95 y el punto
export function Tarjeta({ titulo, valor, detalle, medida }) {
  return (
    <div className="tarjeta">
      <p className="tarjeta-titulo">{titulo}</p>
      <p className="tarjeta-valor">{valor}</p>
      {medida && (
        <span
          className="regla"
          aria-hidden="true"
          style={{
            "--lo": medida.lo ?? medida.v,
            "--hi": medida.hi ?? medida.v,
            "--v": medida.v,
          }}
        >
          <span className="regla-ic" />
          <span className="regla-punto" />
        </span>
      )}
      {detalle && <p className="tarjeta-detalle">{detalle}</p>}
    </div>
  );
}

export function Tabla({ cabecera, filas, titulo }) {
  return (
    <div className="tabla-marco" role="region" aria-label={titulo} tabIndex={0}>
      <table className="tabla">
        <thead>
          <tr>
            {cabecera.map((c) => (
              <th key={c} scope="col">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((f, i) => (
            <tr key={i}>
              {f.map((c, j) =>
                j === 0 ? (
                  <th key={j} scope="row">
                    {c}
                  </th>
                ) : (
                  <td key={j}>{c}</td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Puntos con su IC95 sobre una escala de 0 a 1, con líneas de referencia opcionales por fila
export function Intervalos({ filas, titulo, leyenda }) {
  const id = useId();
  const alto = 34;
  const izq = 190;
  const ancho = 560;
  const x = (v) => izq + v * (ancho - izq - 16);
  return (
    <figure className="grafico">
      <svg
        viewBox={`0 0 ${ancho} ${filas.length * alto + 30}`}
        role="img"
        aria-labelledby={id}
      >
        <title id={id}>{titulo}</title>
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line
              x1={x(v)}
              x2={x(v)}
              y1={4}
              y2={filas.length * alto + 6}
              className="eje-guia"
            />
            <text
              x={x(v)}
              y={filas.length * alto + 22}
              className="eje-texto"
              textAnchor="middle"
            >
              {num(v, 2)}
            </text>
          </g>
        ))}
        {filas.map((f, i) => {
          const y = i * alto + alto / 2 + 4;
          return (
            <g key={i}>
              <text
                x={izq - 10}
                y={y + 4}
                className="fila-texto"
                textAnchor="end"
              >
                {f.etiqueta}
              </text>
              {f.ref !== undefined && (
                <line
                  x1={x(f.ref)}
                  x2={x(f.ref)}
                  y1={y - 12}
                  y2={y + 12}
                  className="linea-ref"
                />
              )}
              {f.limite !== undefined && (
                <line
                  x1={x(f.limite)}
                  x2={x(f.limite)}
                  y1={y - 12}
                  y2={y + 12}
                  className="linea-limite-ni"
                />
              )}
              {f.lo !== null && f.hi !== null && (
                <line
                  x1={x(f.lo)}
                  x2={x(f.hi)}
                  y1={y}
                  y2={y}
                  className={`ic ${f.clase || ""}`}
                />
              )}
              <circle
                cx={x(f.v)}
                cy={y}
                r="5.5"
                className={`punto ${f.clase || ""}`}
              />
            </g>
          );
        })}
      </svg>
      {leyenda && <figcaption>{leyenda}</figcaption>}
    </figure>
  );
}

// Pestañas (Modern Web Guidance, tabs): una fila desplazable, subrayado además del color, flechas del teclado
export function Pestanas({ opciones, actual, onCambio, etiqueta }) {
  const mover = (e, i) => {
    const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    let n = d ? (i + d + opciones.length) % opciones.length : null;
    if (e.key === "Home") n = 0;
    if (e.key === "End") n = opciones.length - 1;
    if (n === null) return;
    e.preventDefault();
    onCambio(opciones[n][0]);
    const b = e.currentTarget.parentElement.children[n];
    b.focus();
    b.scrollIntoView({ block: "nearest", inline: "nearest" });
  };
  return (
    <div className="pestanas" role="tablist" aria-label={etiqueta}>
      {opciones.map(([id, texto], i) => (
        <button
          key={id}
          type="button"
          role="tab"
          id={`pestana-${id}`}
          aria-selected={actual === id}
          tabIndex={actual === id ? 0 : -1}
          onClick={() => onCambio(id)}
          onKeyDown={(e) => mover(e, i)}
        >
          {texto}
        </button>
      ))}
    </div>
  );
}

// Panel de una pestaña: los no elegidos quedan con hidden="until-found", así la búsqueda del navegador los encuentra
// y, al encontrar algo, se elige su pestaña
export function PanelPestana({ id, activo, onEncontrado, children }) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return undefined;
    if (activo) el.removeAttribute("hidden");
    else el.setAttribute("hidden", "until-found");
    const encontrado = () => onEncontrado(id);
    el.addEventListener("beforematch", encontrado);
    return () => el.removeEventListener("beforematch", encontrado);
  }, [activo, id, onEncontrado]);
  return (
    <div
      ref={ref}
      className="panel-pestana"
      role="tabpanel"
      id={`panel-${id}`}
      aria-labelledby={`pestana-${id}`}
    >
      {children}
    </div>
  );
}

export function Nota({ tipo = "nota", titulo, children }) {
  return (
    <div className={`nota nota-${tipo}`}>
      {titulo && <p className="nota-titulo">{titulo}</p>}
      <div>{children}</div>
    </div>
  );
}
