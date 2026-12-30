import { useLayoutEffect, useRef, useState } from "react";
import { useT } from "../idioma.jsx";

export const MAXIMO_ZONAS = 5;
const RADIO_TOQUE = 0.06;
const RADIO_MINIMO = 0.015;
const limitar = (v, a, b) => Math.min(b, Math.max(a, v));

// Radiografía con círculos. Centro en fracción del ancho y del alto; radio en fracción del lado mayor.
export default function PlacaZonas({ src, zonas, onZonas, bloqueada }) {
  const t = useT();
  const [tam, setTam] = useState(null);
  const [zoom, setZoom] = useState(1);
  const [brillo, setBrillo] = useState(100);
  const [contraste, setContraste] = useState(100);
  const [mover, setMover] = useState(false);
  const [nueva, setNueva] = useState(null);
  const [falla, setFalla] = useState(false);
  const svg = useRef(null);
  const ventana = useRef(null);
  const agarre = useRef(null);
  const centro = useRef([0.5, 0.5]);
  const mayor = tam ? Math.max(tam.w, tam.h) : 1;
  const llena = zonas.length >= MAXIMO_ZONAS;
  const moviendo = zoom > 1 && (mover || bloqueada);
  const marcando = !bloqueada && !moviendo && !llena;

  // Al cambiar el zoom se conserva el centro de lo que se estaba viendo
  const acercar = (z) => {
    const v = ventana.current;
    centro.current = [
      (v.scrollLeft + v.clientWidth / 2) / v.scrollWidth,
      (v.scrollTop + v.clientHeight / 2) / v.scrollHeight,
    ];
    if (z === 1) setMover(false);
    setZoom(z);
  };
  useLayoutEffect(() => {
    const v = ventana.current;
    v.scrollLeft = centro.current[0] * v.scrollWidth - v.clientWidth / 2;
    v.scrollTop = centro.current[1] * v.scrollHeight - v.clientHeight / 2;
  }, [zoom]);

  const punto = (e) => {
    const c = svg.current.getBoundingClientRect();
    return {
      x: limitar((e.clientX - c.left) / c.width, 0, 1),
      y: limitar((e.clientY - c.top) / c.height, 0, 1),
    };
  };
  const radio = (a, b) =>
    Math.hypot((a.x - b.x) * tam.w, (a.y - b.y) * tam.h) / mayor;

  const bajar = (e) => {
    if (moviendo && e.pointerType === "mouse" && e.button === 0) {
      // En pantallas táctiles el navegador ya desplaza la imagen
      const v = ventana.current;
      e.preventDefault();
      svg.current.setPointerCapture(e.pointerId);
      agarre.current = [e.clientX + v.scrollLeft, e.clientY + v.scrollTop];
      return;
    }
    if (!marcando || !tam || e.button > 0 || nueva) return;
    e.preventDefault();
    svg.current.setPointerCapture(e.pointerId);
    setNueva({ ...punto(e), r: 0 });
  };
  const arrastrar = (e) => {
    if (agarre.current) {
      ventana.current.scrollLeft = agarre.current[0] - e.clientX;
      ventana.current.scrollTop = agarre.current[1] - e.clientY;
      return;
    }
    if (nueva) setNueva({ ...nueva, r: Math.min(0.5, radio(nueva, punto(e))) });
  };
  const soltar = () => {
    agarre.current = null;
    if (!nueva) return;
    // Un toque sin arrastrar deja un círculo de tamaño medio
    const r = nueva.r < RADIO_MINIMO ? RADIO_TOQUE : nueva.r;
    onZonas([...zonas, { ...nueva, r }]);
    setNueva(null);
  };

  const cambiar = (k, c) =>
    onZonas(zonas.map((z, i) => (i === k ? { ...z, ...c } : z)));
  const teclas = (e, k) => {
    const z = zonas[k];
    const p = 0.01;
    const c = {
      ArrowLeft: { x: limitar(z.x - p, 0, 1) },
      ArrowRight: { x: limitar(z.x + p, 0, 1) },
      ArrowUp: { y: limitar(z.y - p, 0, 1) },
      ArrowDown: { y: limitar(z.y + p, 0, 1) },
      "+": { r: limitar(z.r + p, RADIO_MINIMO, 0.5) },
      "-": { r: limitar(z.r - p, RADIO_MINIMO, 0.5) },
    }[e.key];
    if (c) {
      e.preventDefault();
      cambiar(k, c);
    } else if (e.key === "Delete" || e.key === "Backspace") {
      e.preventDefault();
      onZonas(zonas.filter((_, i) => i !== k));
    }
  };

  const todas = nueva ? [...zonas, nueva] : zonas;
  return (
    <div className="placa-zonas">
      <div className="placa-ventana" ref={ventana}>
        <div
          className="placa-lienzo"
          style={{ "--zoom": zoom, "--prop": tam ? tam.w / tam.h : 1 }}
        >
          <img
            src={src}
            alt={t("Radiografía por leer", "Radiograph to read")}
            draggable="false"
            style={{ filter: `brightness(${brillo}%) contrast(${contraste}%)` }}
            onLoad={(e) =>
              setTam({
                w: e.currentTarget.naturalWidth,
                h: e.currentTarget.naturalHeight,
              })
            }
            onError={() => setFalla(true)}
          />
          {tam && (
            <svg
              ref={svg}
              className={marcando ? "marcando" : moviendo ? "moviendo" : ""}
              viewBox={`0 0 ${tam.w} ${tam.h}`}
              role="group"
              aria-label={t("Zonas marcadas", "Marked areas")}
              onPointerDown={bajar}
              onPointerMove={arrastrar}
              onPointerUp={soltar}
              onPointerCancel={() => {
                agarre.current = null;
                setNueva(null);
              }}
            >
              {todas.map((z, k) => (
                <g
                  key={k}
                  tabIndex={bloqueada || k >= zonas.length ? undefined : 0}
                  role="img"
                  aria-label={t(
                    `Zona ${k + 1}. Flechas para moverla, más y menos para el tamaño, Suprimir para quitarla.`,
                    `Area ${k + 1}. Arrows to move it, plus and minus to resize, Delete to remove.`,
                  )}
                  onKeyDown={(e) => teclas(e, k)}
                >
                  {["borde", "linea"].map((c) => (
                    <circle
                      key={c}
                      className={`zona-${c}`}
                      cx={z.x * tam.w}
                      cy={z.y * tam.h}
                      r={z.r * mayor}
                    />
                  ))}
                  <text
                    x={z.x * tam.w}
                    y={z.y * tam.h}
                    fontSize={mayor / 22}
                    strokeWidth={mayor / 180}
                  >
                    {k + 1}
                  </text>
                </g>
              ))}
            </svg>
          )}
        </div>
      </div>
      {falla && (
        <p className="error" role="alert">
          {t(
            "No se pudo cargar la radiografía. Recarga la página.",
            "The radiograph could not be loaded. Reload the page.",
          )}
        </p>
      )}
      <div className="placa-controles">
        <div className="grupo-zoom">
          <button
            type="button"
            aria-label={t("Alejar", "Zoom out")}
            disabled={zoom <= 1}
            onClick={() => acercar(Math.max(1, zoom - 0.5))}
          >
            −
          </button>
          <output>{Math.round(zoom * 100)} %</output>
          <button
            type="button"
            aria-label={t("Acercar", "Zoom in")}
            disabled={zoom >= 4}
            onClick={() => acercar(Math.min(4, zoom + 0.5))}
          >
            +
          </button>
        </div>
        {!bloqueada && zoom > 1 && (
          <button
            type="button"
            aria-pressed={mover}
            onClick={() => setMover(!mover)}
          >
            {t("Mover la imagen", "Pan the image")}
          </button>
        )}
        <label>
          {t("Brillo", "Brightness")}
          <input
            type="range"
            min="50"
            max="250"
            value={brillo}
            onChange={(e) => setBrillo(+e.target.value)}
          />
        </label>
        <label>
          {t("Contraste", "Contrast")}
          <input
            type="range"
            min="50"
            max="250"
            value={contraste}
            onChange={(e) => setContraste(+e.target.value)}
          />
        </label>
      </div>
    </div>
  );
}
