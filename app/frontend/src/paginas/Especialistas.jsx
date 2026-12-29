import { useState } from "react";
import { Cadera } from "../componentes/Huesos.jsx";
import { useT } from "../idioma.jsx";

export default function Especialistas() {
  const [enviado, setEnviado] = useState(false);
  const t = useT();

  return (
    <div className="acceso">
      <div className="acceso-pelicula" aria-hidden="true">
        <Cadera />
      </div>
      <div className="acceso-formulario">
        <h1>{t("Acceso de especialistas", "Specialist access")}</h1>
        <p className="entrada">
          {t(
            "Ingresa para leer las radiografías del estudio y calificar los mapas de calor.",
            "Sign in to read the study radiographs and rate the heat maps.",
          )}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setEnviado(true);
          }}
        >
          <label className="campo">
            {t("Usuario", "Username")}
            <input name="usuario" autoComplete="username" required />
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
          <button className="boton" type="submit">
            {t("Ingresar", "Sign in")}
          </button>
        </form>
        {enviado && (
          <p className="error" role="status">
            {t(
              "El ingreso aún no está activo: la lectura de especialistas está en pausa. Lo escrito no se guardó ni se envió.",
              "Sign-in is not active yet: specialist reading is on hold. What you typed was not saved or sent.",
            )}
          </p>
        )}
      </div>
    </div>
  );
}
