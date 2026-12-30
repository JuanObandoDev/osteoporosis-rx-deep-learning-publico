import { useCallback, useEffect, useState } from "react";
import { useRegiones } from "../componentes/Graficos.jsx";
import { Cadera } from "../componentes/Huesos.jsx";
import { useT } from "../idioma.jsx";
import { entrar, leerEstado, marcarArea, salir } from "../servicios/lectura.js";
import Lectura, { preguntaDe } from "./Lectura.jsx";

function Ingreso({ aviso, onEntrar }) {
  const t = useT();
  const [error, setError] = useState(aviso);
  const [enviando, setEnviando] = useState(false);

  const enviar = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setEnviando(true);
    setError(null);
    try {
      await entrar(f.get("usuario"), f.get("clave"));
      await onEntrar();
    } catch (x) {
      setError(x.message);
      setEnviando(false);
    }
  };

  return (
    <div className="acceso">
      <div className="acceso-pelicula" aria-hidden="true">
        <Cadera />
      </div>
      <div className="acceso-formulario">
        <h1>{t("Acceso de especialistas", "Specialist access")}</h1>
        <p className="entrada">
          {t(
            "Ingresa para leer las radiografías del estudio. El equipo del proyecto te entrega el usuario y la contraseña.",
            "Sign in to read the study radiographs. The project team gives you the username and password.",
          )}
        </p>
        <form onSubmit={enviar}>
          <label className="campo">
            {t("Usuario", "Username")}
            <input
              name="usuario"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck="false"
              required
            />
          </label>
          <label className="campo">
            {t("Contraseña", "Password")}
            <input
              name="clave"
              type="password"
              autoComplete="current-password"
              required
            />
          </label>
          <button className="boton" type="submit" disabled={enviando}>
            {enviando ? t("Ingresando…", "Signing in…") : t("Ingresar", "Sign in")}
          </button>
        </form>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </div>
    </div>
  );
}

function Region({ r, nombre, onLeer, onArea }) {
  const t = useT();
  const cerradas = r.tandas.filter((x) => x.cerrada).length;
  const actual = r.tandas.find((x) => !x.cerrada);
  return (
    <section className="region-lectura">
      <h2>{nombre}</h2>
      {r.fuera ? (
        <>
          <p>
            {t(
              "Marcaste que esta región no es de tu área.",
              "You marked this region as outside your field.",
            )}
          </p>
          <button className="boton boton-secundario" type="button" onClick={() => onArea(false)}>
            {t("Sí quiero leerla", "I do want to read it")}
          </button>
        </>
      ) : (
        <>
          <p>{preguntaDe(r.region, t)}</p>
          <ol className="tandas">
            {r.tandas.map((x) => {
              const abierta = x.cerrada || x === actual;
              return (
                <li key={x.tanda}>
                  <button
                    type="button"
                    disabled={!abierta}
                    className={x.cerrada ? "cerrada" : ""}
                    onClick={() => onLeer(x.tanda)}
                  >
                    <strong>
                      {t("Tanda", "Set")} {x.tanda}
                    </strong>
                    <span>
                      {x.cerrada
                        ? t("Cerrada ✓", "Closed ✓")
                        : abierta
                          ? t(
                              `${x.hechas} de ${x.total} respondidas`,
                              `${x.hechas} of ${x.total} answered`,
                            )
                          : t("Después de la anterior", "After the previous one")}
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
          <div className="acciones">
            {actual ? (
              <button className="boton" type="button" onClick={() => onLeer(actual.tanda)}>
                {actual.hechas
                  ? t(`Continuar la tanda ${actual.tanda}`, `Continue set ${actual.tanda}`)
                  : t(`Empezar la tanda ${actual.tanda}`, `Start set ${actual.tanda}`)}
              </button>
            ) : (
              <p>
                {t(
                  "Terminaste esta región. ¡Gracias!",
                  "You finished this region. Thank you!",
                )}
              </p>
            )}
            {cerradas === 0 && (
              <button className="boton boton-secundario" type="button" onClick={() => onArea(true)}>
                {t("No es de mi área", "Not my field")}
              </button>
            )}
          </div>
        </>
      )}
    </section>
  );
}

export default function Especialistas() {
  const t = useT();
  const N = useRegiones();
  const [estado, setEstado] = useState(undefined); // undefined: cargando; null: sin sesión
  const [leyendo, setLeyendo] = useState(null);
  const [aviso, setAviso] = useState(null);

  const cargar = useCallback(async () => {
    const e = await leerEstado();
    setAviso(null);
    setEstado(e);
  }, []);
  const sinSesion = useCallback((x) => {
    setLeyendo(null);
    setEstado(null);
    setAviso(x?.message || null);
  }, []);
  useEffect(() => {
    // Sin sesión al abrir la página es lo normal: no se muestra como error
    leerEstado()
      .then(setEstado)
      .catch((x) => sinSesion(x.estado === 401 ? null : x));
  }, [sinSesion]);

  const accion = async (f) => {
    try {
      await f();
      await cargar();
    } catch (x) {
      if (x.estado === 401) sinSesion(x);
      else setAviso(x.message);
    }
  };

  if (estado === undefined) return <div className="lectura" aria-busy="true" />;
  if (estado === null) return <Ingreso key={aviso} aviso={aviso} onEntrar={cargar} />;
  if (leyendo)
    return (
      <Lectura
        {...leyendo}
        nombre={N[leyendo.region]}
        onSesion={sinSesion}
        onVolver={() => {
          setLeyendo(null);
          accion(async () => {});
        }}
      />
    );
  return (
    <div className="lectura">
      <div className="lectura-cabeza">
        <h1>{t("Lectura de radiografías", "Radiograph reading")}</h1>
        <p className="sesion">
          {estado.usuario}
          <button
            className="boton boton-secundario"
            type="button"
            onClick={async () => {
              await salir().catch(() => {});
              sinSesion(null);
            }}
          >
            {t("Salir", "Sign out")}
          </button>
        </p>
      </div>
      {estado.prueba && (
        <p className="nota-prueba">
          {t(
            "Cuenta de prueba: estas respuestas no entran al estudio.",
            "Test account: these answers are not part of the study.",
          )}
        </p>
      )}
      <ul className="indicaciones">
        <li>
          {t(
            "Lee las tandas en orden, hasta donde puedas. Son 5 radiografías por tanda y puedes parar y seguir otro día.",
            "Read the sets in order, as far as you can. There are 5 radiographs per set, and you can stop and continue another day.",
          )}
        </li>
        <li>
          {t(
            "Decide solo con la imagen, sin consultar a otra persona ni usar el analizador de esta página.",
            "Decide from the image alone, without asking anyone else or using the analyzer on this site.",
          )}
        </li>
        <li>
          {t(
            "Si puedes, usa un computador. Las radiografías de rodilla tienen baja resolución: así las publica el dataset.",
            "Use a computer if you can. The knee radiographs have low resolution: that is how the dataset publishes them.",
          )}
        </li>
        <li>
          {t(
            "Guardamos tus respuestas y el tiempo de lectura junto a tu usuario.",
            "We store your answers and reading time with your username.",
          )}
        </li>
      </ul>
      {aviso && (
        <p className="error" role="alert">
          {aviso}
        </p>
      )}
      <div className="regiones-lectura">
        {estado.regiones.map((r) => (
          <Region
            key={r.region}
            r={r}
            nombre={N[r.region]}
            onLeer={(tanda) => setLeyendo({ region: r.region, tanda })}
            onArea={(fuera) => accion(() => marcarArea(r.region, fuera))}
          />
        ))}
      </div>
    </div>
  );
}
