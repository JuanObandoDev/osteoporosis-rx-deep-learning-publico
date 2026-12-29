import { useEffect, useState } from "react";
import { num, pct, useT } from "../idioma.jsx";
import { useRegiones } from "./Graficos.jsx";

// Recorrido de la radiografía por las capas del pipeline. Mientras la API trabaja, las capas esperan; cuando llega la
// respuesta, se muestran una a una con los valores reales que midió cada capa (campo "traza" de la API) hasta la capa
// donde se detuvo. El pipeline real tarda milisegundos: el paso a paso es solo para poder leerlo.
const PAUSA = 650;

const ARQ = {
  efficientnet_b3: "EfficientNet-B3",
  resnet34_oai: "ResNet-34",
  swin_t: "Swin-T",
};

function Medidor({ valor, umbral, etiqueta, tono }) {
  const v = Math.min(Math.max(valor, 0), 1);
  return (
    <div className="medidor">
      <div className="medidor-barra" role="img" aria-label={etiqueta}>
        <span
          className={`medidor-relleno ${tono}`}
          style={{ width: `${v * 100}%` }}
        />
        {umbral !== undefined && (
          <span
            className="medidor-umbral"
            style={{ left: `${umbral * 100}%` }}
          />
        )}
      </div>
    </div>
  );
}

function Capa0({ c }) {
  const t = useT();
  const filas = [
    [
      t("Color", "Color"),
      pct(c.color, 1),
      t(`máx. ${pct(c.limite_color)}`, `max. ${pct(c.limite_color)}`),
      c.color <= c.limite_color,
    ],
  ];
  if (c.desviacion !== undefined)
    filas.push([
      t("Contraste", "Contrast"),
      num(c.desviacion, 1),
      t(
        `mín. ${num(c.desviacion_minima, 0)}`,
        `min. ${num(c.desviacion_minima, 0)}`,
      ),
      c.desviacion >= c.desviacion_minima,
    ]);
  if (c.distancia !== undefined)
    filas.push([
      t("Distancia al corpus", "Distance to corpus"),
      num(Math.max(c.distancia, 0), 4),
      t(
        `máx. ${num(c.limite_distancia, 4)}`,
        `max. ${num(c.limite_distancia, 4)}`,
      ),
      c.distancia <= c.limite_distancia,
    ]);
  return (
    <dl className="lecturas">
      {filas.map(([k, v, lim, ok]) => (
        <div key={k} className={ok ? "" : "fuera"}>
          <dt>{k}</dt>
          <dd>
            {v} <small>{lim}</small>
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Capa2({ c }) {
  const REGIONES = useRegiones();
  return (
    <ul className="barras-region">
      {Object.entries(c.salidas).map(([r, p]) => (
        <li key={r} className={r === c.region ? "elegida" : ""}>
          <span>{REGIONES[r]}</span>
          <span className="barra-region">
            <span style={{ width: `${Math.max(p, 0.01) * 100}%` }} />
          </span>
          <span>{num(p, 2)}</span>
        </li>
      ))}
    </ul>
  );
}

export default function Pipeline({ traza, ms, onFin, estatico = false }) {
  const t = useT();
  const REGIONES = useRegiones();
  const reducido =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const [vistas, setVistas] = useState(estatico && traza ? traza.length : 0);
  const [pulso, setPulso] = useState(0);

  // Mientras se espera la respuesta, una luz recorre las capas
  useEffect(() => {
    if (traza) return;
    const reloj = setInterval(() => setPulso((p) => (p + 1) % 4), 450);
    return () => clearInterval(reloj);
  }, [traza]);

  // Con la respuesta, cada capa aparece en su turno
  useEffect(() => {
    if (!traza) return;
    if (reducido || estatico) {
      setVistas(traza.length);
      if (!estatico) onFin?.();
      return;
    }
    setVistas(0);
    let n = 0;
    const reloj = setInterval(() => {
      n += 1;
      setVistas(n);
      if (n >= traza.length) {
        clearInterval(reloj);
        setTimeout(() => onFin?.(), PAUSA);
      }
    }, PAUSA);
    return () => clearInterval(reloj);
  }, [traza]); // eslint-disable-line react-hooks/exhaustive-deps

  const capas = [
    {
      n: 0,
      nombre: t("¿Es una radiografía?", "Is it a radiograph?"),
      modelo: t("Filtro de imagen", "Image filter"),
    },
    {
      n: 1,
      nombre: t("¿Presenta anomalías?", "Does it show anomalies?"),
      modelo: "EfficientNet-B3",
    },
    {
      n: 2,
      nombre: t("¿Qué región es?", "Which region is it?"),
      modelo: "ResNet-34",
    },
    {
      n: 3,
      nombre: t("¿Hay hallazgo?", "Is there a finding?"),
      modelo: t("Modelo de la región", "Region model"),
    },
  ];
  const ultima = traza ? traza[traza.length - 1] : null;
  const detenida = ultima && !ultima.pasa ? ultima.capa : null;

  const salidaTexto = (c) => {
    if (c.capa === 0)
      return c.pasa
        ? t("Sí: sigue a la capa 1", "Yes: goes on to layer 1")
        : {
            color: t("No: la imagen tiene color", "No: the image has color"),
            uniforme: t(
              "No: la imagen es casi uniforme",
              "No: the image is almost uniform",
            ),
            fuera_de_lo_conocido: t(
              "No: no se parece a ninguna radiografía del corpus",
              "No: it does not look like any radiograph in the corpus",
            ),
          }[c.motivo];
    if (c.capa === 1)
      return c.pasa
        ? t("No: sigue a la capa 2", "No: goes on to layer 2")
        : t(
            "Sí: posible menor de edad, prótesis o metal",
            "Yes: possible minor, prosthesis or metal",
          );
    if (c.capa === 2)
      return c.pasa
        ? t(
            `${REGIONES[c.region]}: sigue a la capa 3`,
            `${REGIONES[c.region]}: goes on to layer 3`,
          )
        : t("Otra región: no disponible", "Other region: not available");
    return c.hallazgo
      ? t(
          "Hallazgo: la salida supera el límite de la región",
          "Finding: the output is above the region limit",
        )
      : t(
          "Sin hallazgo: la salida queda bajo el límite",
          "No finding: the output is below the limit",
        );
  };

  return (
    <section
      className="pipeline"
      aria-live="polite"
      aria-busy={!traza || vistas < traza.length}
    >
      {!estatico && (
        <h2 className="pipeline-titulo">
          {traza
            ? t("Recorrido por las capas", "Path through the layers")
            : t("Analizando tu radiografía", "Analyzing your radiograph")}
        </h2>
      )}
      <ol className="capas">
        {capas.map((k) => {
          const c = traza?.find((x) => x.capa === k.n);
          const visible = c && traza.indexOf(c) < vistas;
          let estado = "espera";
          if (!traza) estado = pulso === k.n ? "activa" : "espera";
          else if (visible) estado = c.pasa ? "pasa" : "detiene";
          else if (c) estado = "activa";
          else if (
            detenida !== null &&
            k.n > detenida &&
            vistas >= traza.length
          )
            estado = "omitida";
          const modelo = c?.arquitectura
            ? ARQ[c.arquitectura] || c.arquitectura
            : k.modelo;
          return (
            <li key={k.n} className={`capa capa-${estado}`}>
              <span className="capa-num" aria-hidden="true">
                {k.n}
              </span>
              <div className="capa-cuerpo">
                <p className="capa-nombre">
                  <strong>{t(`Capa ${k.n}`, `Layer ${k.n}`)}</strong> {k.nombre}{" "}
                  <small>{modelo}</small>
                </p>
                {visible && (
                  <>
                    {k.n === 0 && <Capa0 c={c} />}
                    {k.n === 1 && (
                      <>
                        <Medidor
                          valor={c.salida}
                          umbral={c.umbral}
                          tono={c.pasa ? "ok" : "alto"}
                          etiqueta={t(
                            `Salida ${num(c.salida, 2)}, límite ${num(c.umbral, 2)}`,
                            `Output ${num(c.salida, 2)}, limit ${num(c.umbral, 2)}`,
                          )}
                        />
                        <p className="capa-dato">
                          {t("Salida del modelo", "Model output")}{" "}
                          {num(c.salida, 3)}{" "}
                          <small>
                            {t(
                              `0 = sin anomalía, 1 = anomalía; límite ${num(c.umbral, 2)}`,
                              `0 = no anomaly, 1 = anomaly; limit ${num(c.umbral, 2)}`,
                            )}
                          </small>
                        </p>
                      </>
                    )}
                    {k.n === 2 && <Capa2 c={c} />}
                    {k.n === 3 && (
                      <>
                        <Medidor
                          valor={c.salida}
                          umbral={c.umbral}
                          tono={c.hallazgo ? "alto" : "ok"}
                          etiqueta={t(
                            `Salida ${num(c.salida, 3)}, límite ${num(c.umbral, 3)}`,
                            `Output ${num(c.salida, 3)}, limit ${num(c.umbral, 3)}`,
                          )}
                        />
                        <p className="capa-dato">
                          {t("Salida del modelo", "Model output")}{" "}
                          {num(c.salida, 3)}{" "}
                          <small>
                            {t(
                              `0 = sin hallazgo, 1 = hallazgo; límite de ${REGIONES[c.region].toLowerCase()} ${num(c.umbral, 3)}`,
                              `0 = no finding, 1 = finding; ${REGIONES[c.region].toLowerCase()} limit ${num(c.umbral, 3)}`,
                            )}
                          </small>
                        </p>
                      </>
                    )}
                    <p className={`capa-salida ${c.pasa ? "" : "detiene"}`}>
                      {salidaTexto(c)}
                    </p>
                  </>
                )}
                {estado === "omitida" && (
                  <p className="capa-salida omitida">
                    {t(
                      "No se ejecutó: la radiografía se detuvo antes.",
                      "Not run: the radiograph stopped earlier.",
                    )}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ol>
      {traza && vistas >= traza.length && (
        <p className="nota-umbral">
          {ms !== undefined &&
            t(
              `El análisis real tardó ${ms} ms; aquí se muestra paso a paso para poder leerlo. `,
              `The real analysis took ${ms} ms; it is shown step by step here so it can be read. `,
            )}
          {t(
            "Las salidas van de 0 a 1 y no son probabilidades.",
            "Outputs range from 0 to 1 and are not probabilities.",
          )}
        </p>
      )}
    </section>
  );
}
