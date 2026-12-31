import { useEffect, useRef, useState } from "react";
import Visor from "../componentes/Visor.jsx";
import Resultado from "../componentes/Resultado.jsx";
import Pipeline from "../componentes/Pipeline.jsx";
import { useT } from "../idioma.jsx";
import {
  analizarRadiografia,
  calcularLime,
  cargarImagenDeEjemplo,
  CASOS_DE_EJEMPLO,
  esDicom,
  FORMATOS_ACEPTADOS,
  validarArchivo,
} from "../servicios/analisis.js";

const SIN_LIME = { estado: null, calor: null };

export default function Inicio() {
  const t = useT();
  const entrada = useRef(null);
  const [archivo, setArchivo] = useState(null);
  const [urlImagen, setUrlImagen] = useState(null);
  const [error, setError] = useState(null);
  const [analizando, setAnalizando] = useState(false);
  const [respuesta, setRespuesta] = useState(null);
  const [caso, setCaso] = useState("");
  const [mapa, setMapa] = useState(null);
  const [lime, setLime] = useState(SIN_LIME);
  const turno = useRef(0); // descarta un LIME que llega cuando ya se cambió de radiografía
  const cancelarLime = useRef(null);
  const [opacidad, setOpacidad] = useState(0.6);

  useEffect(
    () => () => {
      if (urlImagen) URL.revokeObjectURL(urlImagen);
    },
    [urlImagen],
  );

  // Al salir de la página se cancela el LIME en curso
  useEffect(() => () => cancelarLime.current?.abort(), []);

  // En pantallas angostas el panel queda debajo del visor: al terminar el análisis se lleva a la vista
  const panel = useRef(null);
  useEffect(() => {
    if (
      !(respuesta || error) ||
      !window.matchMedia("(max-width: 860px)").matches
    )
      return;
    const suave = !window.matchMedia("(prefers-reduced-motion: reduce)")
      .matches;
    panel.current?.scrollIntoView({
      behavior: suave ? "smooth" : "auto",
      block: "start",
    });
  }, [respuesta, error]);

  const elegir = () => entrada.current.click();

  const limpiarMapas = () => {
    turno.current += 1;
    cancelarLime.current?.abort();
    setMapa(null);
    setLime(SIN_LIME);
  };

  // Grad-CAM y Grad-CAM++ llegan con el resultado; LIME se calcula la primera vez que se elige
  const elegirMapa = async (id) => {
    setMapa(id);
    if (id !== "lime" || ["cargando", "listo"].includes(lime.estado)) return;
    const mio = turno.current;
    const inicio = Date.now();
    cancelarLime.current = new AbortController();
    setLime({ estado: "cargando", calor: null });
    try {
      const calor = await calcularLime(
        archivo,
        (avance) => {
          if (mio !== turno.current) return;
          const restan = (((Date.now() - inicio) / 1000) * (1 - avance)) / avance;
          setLime({ estado: "cargando", calor: null, avance, restan });
        },
        cancelarLime.current.signal,
      );
      if (mio === turno.current) setLime({ estado: "listo", calor });
    } catch (e) {
      if (mio === turno.current)
        setLime({ estado: "error", calor: null, mensaje: e.message });
    }
  };

  const calor =
    mapa === "lime"
      ? lime.calor
      : mapa
        ? (respuesta?.mapa?.calores?.[mapa] ?? null)
        : null;

  const reiniciar = () => {
    setArchivo(null);
    setUrlImagen(null);
    setRespuesta(null);
    limpiarMapas();
    setError(null);
  };

  const recibirArchivo = (nuevo) => {
    const problema = validarArchivo(nuevo);
    if (problema) {
      setError(problema);
      return;
    }
    setError(null);
    setRespuesta(null);
    limpiarMapas();
    setArchivo(nuevo);
    setUrlImagen(esDicom(nuevo) ? null : URL.createObjectURL(nuevo));
  };

  // analizando sigue activo mientras el panel del pipeline repasa las capas; lo apaga su onFin
  const analizar = async () => {
    setAnalizando(true);
    setError(null);
    setRespuesta(null);
    limpiarMapas();
    try {
      const r = await analizarRadiografia(archivo);
      setRespuesta(r);
      if (!r.traza?.length) setAnalizando(false);
    } catch (e) {
      setError(e.message);
      setAnalizando(false);
    }
  };

  const elegirCaso = async (id) => {
    setCaso(id);
    setRespuesta(null);
    limpiarMapas();
    const elegido = CASOS_DE_EJEMPLO.find((c) => c.id === id);
    if (!elegido) return;
    const imagen = await cargarImagenDeEjemplo(elegido);
    if (imagen) recibirArchivo(imagen);
    else
      setError(
        t(
          "La imagen de este caso no está en este equipo. Sube una radiografía para verlo.",
          "The image for this case is not on this computer. Upload a radiograph to see it.",
        ),
      );
  };

  const pasoActual = archivo ? 2 : 1;

  return (
    <div className="inicio">
      <Visor
        archivo={archivo}
        urlImagen={urlImagen}
        analizando={analizando}
        mapa={!analizando ? respuesta?.mapa : null}
        calor={calor}
        segmentos={mapa === "lime"}
        calculando={mapa === "lime" && lime.estado === "cargando"}
        opacidad={opacidad}
        onArchivo={recibirArchivo}
        onElegir={elegir}
      />
      <input
        ref={entrada}
        className="oculto"
        type="file"
        accept={FORMATOS_ACEPTADOS}
        aria-label={t("Elegir radiografía", "Choose radiograph")}
        tabIndex={-1}
        onChange={(e) => {
          if (e.target.files[0]) recibirArchivo(e.target.files[0]);
          e.target.value = "";
        }}
      />

      <div className="panel" ref={panel}>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {analizando && (
          <Pipeline
            traza={respuesta?.traza ?? null}
            ms={respuesta?.ms}
            onFin={() => setAnalizando(false)}
          />
        )}
        {!analizando && respuesta && (
          <>
            <Resultado
              respuesta={respuesta}
              hayImagen={Boolean(respuesta.mapa)}
              mapa={mapa}
              opacidad={opacidad}
              calor={calor}
              lime={lime}
              onMapa={elegirMapa}
              onOpacidad={setOpacidad}
              onReiniciar={reiniciar}
            />
            {respuesta.traza?.length > 0 && (
              <details className="recorrido" open>
                <summary>
                  {t(
                    "Cómo llegó a este resultado",
                    "How it reached this result",
                  )}
                </summary>
                <Pipeline traza={respuesta.traza} ms={respuesta.ms} estatico />
              </details>
            )}
          </>
        )}
        {!analizando && !respuesta && (
          <section>
            <h1>
              {t(
                "Sube una radiografía y mira qué encontró la inteligencia artificial",
                "Upload a radiograph and see what the artificial intelligence found",
              )}
            </h1>
            <ol className="pasos">
              <li aria-current={pasoActual === 1 ? "step" : undefined}>
                {t(
                  "Sube una radiografía de rodilla, cadera o mandíbula",
                  "Upload a knee, hip or mandible radiograph",
                )}
              </li>
              <li aria-current={pasoActual === 2 ? "step" : undefined}>
                {t("Pulsa analizar", "Press analyze")}
              </li>
              <li>{t("Mira el resultado", "See the result")}</li>
            </ol>
            {archivo ? (
              <div className="acciones">
                <button className="boton" type="button" onClick={analizar}>
                  {t("Analizar radiografía", "Analyze radiograph")}
                </button>
                <button
                  className="boton boton-secundario"
                  type="button"
                  onClick={elegir}
                >
                  {t("Cambiar archivo", "Change file")}
                </button>
              </div>
            ) : (
              <button className="boton" type="button" onClick={elegir}>
                {t("Elegir radiografía", "Choose radiograph")}
              </button>
            )}
          </section>
        )}

        <aside className="demostracion">
          <p>
            <strong>
              {t("Prototipo en evaluación.", "Prototype under evaluation.")}
            </strong>{" "}
            {t(
              "El resultado viene del modelo, pero su desempeño todavía se está validando. No lo uses para tomar decisiones de salud.",
              "The result comes from the model, but its performance is still being validated. Do not use it to make health decisions.",
            )}
          </p>
          <label className="control">
            {t(
              "Probar con una radiografía de ejemplo: cada vez sale una al azar de la prueba del corpus (el nombre es la etiqueta del dataset)",
              "Try an example radiograph: each time a random one comes from the corpus test set (the name is the dataset label)",
            )}
            <select
              value={caso}
              disabled={analizando}
              onChange={(e) => elegirCaso(e.target.value)}
            >
              <option value="">{t("Elige un caso", "Choose a case")}</option>
              {CASOS_DE_EJEMPLO.map((c) => (
                <option key={c.id} value={c.id}>
                  {t(c.nombre, c.nombreEn)}
                </option>
              ))}
            </select>
          </label>
          {caso && (
            <button
              className="boton boton-secundario boton-otra"
              type="button"
              disabled={analizando}
              onClick={() => elegirCaso(caso)}
            >
              {t(
                "Otra radiografía de este caso",
                "Another radiograph of this case",
              )}
            </button>
          )}
        </aside>
      </div>
    </div>
  );
}
