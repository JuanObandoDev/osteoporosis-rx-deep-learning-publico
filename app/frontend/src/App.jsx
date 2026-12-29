import { Route, Routes } from "react-router-dom";
import Inicio from "./paginas/Inicio.jsx";
import Especialistas from "./paginas/Especialistas.jsx";
import Resultados from "./paginas/Resultados.jsx";
import Modelos from "./paginas/Modelos.jsx";
import DatosMetodo from "./paginas/DatosMetodo.jsx";
import Manual from "./paginas/Manual.jsx";
import Glosario from "./paginas/Glosario.jsx";
import Lateral from "./componentes/Lateral.jsx";
import { useT } from "./idioma.jsx";

export default function App() {
  const t = useT();
  return (
    <div className="marco">
      <Lateral />
      <div className="contenido">
        <main>
          <Routes>
            <Route path="/" element={<Inicio />} />
            <Route path="/resultados" element={<Resultados />} />
            <Route path="/modelos" element={<Modelos />} />
            <Route path="/datos" element={<DatosMetodo />} />
            <Route path="/manual" element={<Manual />} />
            <Route path="/glosario" element={<Glosario />} />
            <Route path="/especialistas" element={<Especialistas />} />
          </Routes>
        </main>
        <footer className="pie">
          {t(
            "Prototipo de investigación. No es una herramienta de diagnóstico y no reemplaza la valoración de un profesional de la salud.",
            "Research prototype. It is not a diagnostic tool and does not replace assessment by a health professional.",
          )}
        </footer>
      </div>
    </div>
  );
}
