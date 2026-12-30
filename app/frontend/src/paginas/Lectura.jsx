import { useEffect, useRef, useState } from "react";
import PlacaZonas, { MAXIMO_ZONAS } from "../componentes/PlacaZonas.jsx";
import { useT } from "../idioma.jsx";
import {
  cerrarTanda,
  guardarRespuesta,
  leerTanda,
  urlImagen,
} from "../servicios/lectura.js";

const VACIA = {
  hallazgo: null,
  confianza: null,
  calidad_limita: false,
  zonas: [],
  comentario: "",
};

export const preguntaDe = (region, t) =>
  region === "rodilla"
    ? t(
        "¿Ves hallazgos compatibles con baja masa ósea (osteopenia u osteoporosis)?",
        "Do you see findings compatible with low bone mass (osteopenia or osteoporosis)?",
      )
    : t(
        "¿Ves una fractura de cadera o de pelvis?",
        "Do you see a hip or pelvic fracture?",
      );

function Formulario({ region, radiografia, bloqueada, ultima, onGuardada, onError }) {
  const t = useT();
  const [r, setR] = useState({ ...VACIA, ...radiografia.respuesta });
  const [aviso, setAviso] = useState(null);
  const [guardando, setGuardando] = useState(false);
  const inicio = useRef(0);
  useEffect(() => {
    inicio.current = Date.now();
  }, []);
  const cambiar = (c) => {
    setR((x) => ({ ...x, ...c }));
    setAviso(null);
  };

  const guardar = async (e) => {
    e.preventDefault();
    if (r.hallazgo === null)
      return setAviso(t("Responde si ves el hallazgo.", "Answer whether you see the finding."));
    if (r.hallazgo && !r.zonas.length)
      return setAviso(
        t(
          "Marca sobre la radiografía al menos una zona que te llevó a decidir.",
          "Mark on the radiograph at least one area that led to your decision.",
        ),
      );
    if (r.confianza === null)
      return setAviso(t("Elige qué tan seguro estás.", "Choose how confident you are."));
    setGuardando(true);
    try {
      const segundos = Math.min(86400, (Date.now() - inicio.current) / 1000);
      await guardarRespuesta({ codigo: radiografia.codigo, ...r, segundos });
      onGuardada(r);
    } catch (x) {
      if (x.estado === 401) onError(x);
      setAviso(x.message);
      setGuardando(false);
    }
  };

  return (
    <form className="lector" onSubmit={guardar}>
      <PlacaZonas
        src={urlImagen(radiografia.codigo)}
        zonas={r.zonas}
        onZonas={(zonas) => cambiar({ zonas })}
        bloqueada={bloqueada}
      />
      <fieldset className="lector-preguntas" disabled={bloqueada || guardando}>
        <legend className="solo-lector">{t("Tu lectura", "Your reading")}</legend>
        <div role="radiogroup" aria-labelledby="p-hallazgo">
          <p className="pregunta" id="p-hallazgo">
            {preguntaDe(region, t)}
          </p>
          <div className="opciones">
            {[
              [true, t("Sí", "Yes")],
              [false, "No"],
            ].map(([v, n]) => (
              <label key={n}>
                <input
                  type="radio"
                  name="hallazgo"
                  checked={r.hallazgo === v}
                  onChange={() => cambiar({ hallazgo: v })}
                />
                {n}
              </label>
            ))}
          </div>
        </div>
        <div>
          <p className="pregunta">
            {r.hallazgo === false
              ? t("Zonas que miraste para decidir (opcional)", "Areas you looked at to decide (optional)")
              : t("¿Qué zonas te llevaron a decidir?", "Which areas led to your decision?")}
          </p>
          <p className="ayuda">
            {t(
              `Toca la radiografía o arrastra desde el centro para dibujar un círculo. Máximo ${MAXIMO_ZONAS}.`,
              `Tap the radiograph, or drag from the center, to draw a circle. Maximum ${MAXIMO_ZONAS}.`,
            )}
          </p>
          {r.zonas.length > 0 && (
            <ul className="lista-zonas">
              {r.zonas.map((_, k) => (
                <li key={k}>
                  {t("Zona", "Area")} {k + 1}
                  <button
                    type="button"
                    aria-label={t(`Quitar la zona ${k + 1}`, `Remove area ${k + 1}`)}
                    onClick={() =>
                      cambiar({ zonas: r.zonas.filter((_z, i) => i !== k) })
                    }
                  >
                    {t("Quitar", "Remove")}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div role="radiogroup" aria-labelledby="p-confianza">
          <p className="pregunta" id="p-confianza">
            {t("¿Qué tan seguro estás?", "How confident are you?")}
          </p>
          <div className="opciones escala">
            {[1, 2, 3, 4, 5].map((n) => (
              <label key={n}>
                <input
                  type="radio"
                  name="confianza"
                  checked={r.confianza === n}
                  onChange={() => cambiar({ confianza: n })}
                />
                {n}
              </label>
            ))}
          </div>
          <p className="extremos">
            <span>{t("1: nada seguro", "1: not at all")}</span>
            <span>{t("5: muy seguro", "5: very")}</span>
          </p>
        </div>
        <label className="casilla">
          <input
            type="checkbox"
            checked={r.calidad_limita}
            onChange={(e) => cambiar({ calidad_limita: e.target.checked })}
          />
          {t(
            "La calidad de la imagen limita mi lectura",
            "Image quality limits my reading",
          )}
        </label>
        <label className="campo">
          {t("Comentario (opcional)", "Comment (optional)")}
          <textarea
            rows="2"
            maxLength="500"
            value={r.comentario}
            onChange={(e) => cambiar({ comentario: e.target.value })}
          />
        </label>
        {aviso && (
          <p className="error" role="alert">
            {aviso}
          </p>
        )}
        {!bloqueada && (
          <button className="boton" type="submit">
            {guardando
              ? t("Guardando…", "Saving…")
              : ultima
                ? t("Guardar", "Save")
                : t("Guardar y seguir", "Save and continue")}
          </button>
        )}
      </fieldset>
    </form>
  );
}

export default function Lectura({ region, tanda, nombre, onVolver, onSesion }) {
  const t = useT();
  const [d, setD] = useState(null);
  const [k, setK] = useState(0);
  const [error, setError] = useState(null);
  const titulo = useRef(null);

  useEffect(() => {
    let viva = true;
    leerTanda(region, tanda)
      .then((x) => {
        if (!viva) return;
        const falta = x.radiografias.findIndex((q) => !q.respuesta);
        setD(x);
        setK(falta < 0 && !x.cerrada ? x.radiografias.length : Math.max(0, falta));
      })
      .catch((x) => viva && (x.estado === 401 ? onSesion(x) : setError(x.message)));
    return () => {
      viva = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [region, tanda]);

  const ir = (n) => {
    setError(null);
    setK(n);
    titulo.current?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  };

  const guardada = (r) => {
    const radiografias = d.radiografias.map((q, i) =>
      i === k ? { ...q, respuesta: r } : q,
    );
    setD({ ...d, radiografias });
    // La siguiente sin responder; si no queda ninguna, el cierre de la tanda
    const orden = [...radiografias.keys()].map((i) => (k + 1 + i) % radiografias.length);
    ir(orden.find((i) => !radiografias[i].respuesta) ?? radiografias.length);
  };

  const cerrar = async () => {
    try {
      await cerrarTanda(region, tanda);
      onVolver();
    } catch (x) {
      if (x.estado === 401) onSesion(x);
      else setError(x.message);
    }
  };

  const total = d?.radiografias.length;
  const faltan = d?.radiografias.filter((q) => !q.respuesta).length;
  return (
    <div className="lectura">
      <div className="lectura-cabeza">
        <button className="boton boton-secundario" type="button" onClick={onVolver}>
          {t("Volver a las tandas", "Back to the sets")}
        </button>
        <h1 ref={titulo} tabIndex="-1">
          {nombre}, {t("tanda", "set")} {tanda}
        </h1>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {d && (
        <>
          <nav className="pasos" aria-label={t("Radiografías de la tanda", "Radiographs in the set")}>
            {d.radiografias.map((q, i) => (
              <button
                key={q.codigo}
                type="button"
                aria-current={i === k ? "step" : undefined}
                className={q.respuesta ? "hecha" : ""}
                onClick={() => ir(i)}
                aria-label={t(
                  `Radiografía ${i + 1}${q.respuesta ? ", respondida" : ""}`,
                  `Radiograph ${i + 1}${q.respuesta ? ", answered" : ""}`,
                )}
              >
                {i + 1}
                {q.respuesta && <span aria-hidden="true"> ✓</span>}
              </button>
            ))}
          </nav>
          {d.cerrada && (
            <p className="ayuda">
              {t(
                "Esta tanda está cerrada: puedes ver tus respuestas, pero no cambiarlas.",
                "This set is closed: you can see your answers but not change them.",
              )}
            </p>
          )}
          {k < total ? (
            <Formulario
              key={d.radiografias[k].codigo}
              region={region}
              radiografia={d.radiografias[k]}
              bloqueada={d.cerrada}
              ultima={faltan === 0 || (faltan === 1 && !d.radiografias[k].respuesta)}
              onGuardada={guardada}
              onError={onSesion}
            />
          ) : (
            <section className="cierre">
              <h2>{t("Respondiste toda la tanda", "You answered the whole set")}</h2>
              <p>
                {t(
                  "Puedes revisar cualquiera con los números de arriba. Al cerrarla ya no se puede cambiar, y se abre la siguiente.",
                  "You can review any of them with the numbers above. Once closed it cannot be changed, and the next one opens.",
                )}
              </p>
              <button className="boton" type="button" onClick={cerrar}>
                {t("Cerrar la tanda", "Close the set")}
              </button>
            </section>
          )}
        </>
      )}
    </div>
  );
}
