import { Link } from "react-router-dom";
import { useT } from "../idioma.jsx";
import { Nota } from "../componentes/Graficos.jsx";

export default function Manual() {
  const t = useT();
  return (
    <div className="pagina pagina-texto">
      <h1>{t("Manual", "Guide")}</h1>
      <p className="entrada">
        {t(
          "Cómo usar el analizador y cómo leer lo que muestra.",
          "How to use the analyzer and how to read what it shows.",
        )}
      </p>

      <h2>{t("Analizar una radiografía", "Analyze a radiograph")}</h2>
      <ol className="lista">
        <li>
          {t("Abre ", "Open ")}
          <Link to="/">{t("Analizar", "Analyze")}</Link>
          {t(
            ". Arrastra la radiografía a la caja de luz o haz clic para elegirla (en el celular, tócala).",
            ". Drag the radiograph onto the light box or click to choose it (on a phone, tap it).",
          )}
        </li>
        <li>
          {t(
            "Formatos: JPG, JPEG, PNG o DICOM, de hasta 50 MB. La imagen no se guarda: se analiza y se descarta.",
            "Formats: JPG, JPEG, PNG or DICOM, up to 50 MB. The image is not stored: it is analyzed and discarded.",
          )}
        </li>
        <li>
          {t(
            "Pulsa «Analizar radiografía». La respuesta tarda menos de un segundo con el servidor encendido.",
            'Press "Analyze radiograph". The answer takes less than a second with the server on.',
          )}
        </li>
        <li>
          {t(
            "Si solo quieres probar, elige una radiografía de ejemplo en la lista de abajo.",
            "If you just want to try it, choose an example radiograph from the list below.",
          )}
        </li>
      </ol>

      <h2>{t("Qué puede responder", "What it can answer")}</h2>
      <dl className="definiciones">
        <dt>
          {t(
            "Esta imagen no parece una radiografía",
            "This image does not look like a radiograph",
          )}
        </dt>
        <dd>
          {t(
            "La capa 0 la rechazó: es una foto, tiene color, es casi uniforme o es muy distinta a las radiografías de entrenamiento.",
            "Layer 0 rejected it: it is a photo, has color, is almost uniform or is very different from the training radiographs.",
          )}
        </dd>
        <dt>
          {t(
            "Esta radiografía no se puede analizar",
            "This radiograph cannot be analyzed",
          )}
        </dt>
        <dd>
          {t(
            "La capa 1 detectó que no cumple los criterios: persona no adulta, prótesis, osteosíntesis u otro metal.",
            "Layer 1 detected that it does not meet the criteria: non-adult, prosthesis, osteosynthesis or other metal.",
          )}
        </dd>
        <dt>
          {t(
            "Esta región todavía no está disponible",
            "This region is not available yet",
          )}
        </dt>
        <dd>
          {t(
            "La capa 2 la clasificó como otra región del cuerpo.",
            "Layer 2 classified it as another body region.",
          )}
        </dd>
        <dt>{t("Aviso de sesgo en mandíbula", "Mandible bias warning")}</dt>
        <dd>
          {t(
            "El resultado de mandíbula se muestra, pero es variable y sesgado: el modelo aprendió con 502 panorámicas con lesión y solo 43 normales, así que tiende a ver lesiones donde no las hay.",
            "The mandible result is shown, but it is variable and biased: the model learned from 502 panoramics with lesions and only 43 normal ones, so it tends to see lesions where there are none.",
          )}
        </dd>
        <dt>
          {t(
            "Se detectó / no se detectó un hallazgo",
            "A finding was / was not detected",
          )}
        </dt>
        <dd>
          {t(
            "Resultado de la capa 3 para rodilla, cadera o mandíbula. Debajo, «Cómo llegó a este resultado» muestra lo que midió cada capa.",
            'Layer 3 result for knee, hip or mandible. Below, "How it reached this result" shows what each layer measured.',
          )}
        </dd>
      </dl>

      <h2>{t("Cómo leer el resultado", "How to read the result")}</h2>
      <p>
        {t(
          "La barra muestra de qué lado del límite del modelo quedó la radiografía. No es una probabilidad: las probabilidades del modelo no están calibradas.",
          "The bar shows which side of the model's limit the radiograph fell on. It is not a probability: the model's probabilities are not calibrated.",
        )}
      </p>
      <p>
        {t(
          "«Cerca del límite» significa que la marca quedó en la zona central. Ahí el modelo acierta bastante menos (64–73 % en validación cruzada, frente a 90–92 % fuera de esa zona).",
          '"Close to the limit" means the mark fell in the central zone. There the model is right much less often (64–73% in cross-validation, versus 90–92% outside that zone).',
        )}
      </p>
      <p>
        {t(
          "Debajo puedes elegir un mapa: Grad-CAM, Grad-CAM++ o LIME, uno a la vez. Muestra las zonas que más empujaron al modelo hacia el resultado que dio, sea «hallazgo» o «sin hallazgo». LIME se calcula al elegirlo y tarda unos segundos.",
          'Below you can choose a map: Grad-CAM, Grad-CAM++ or LIME, one at a time. It shows the areas that pushed the model most towards the result it gave, either "finding" or "no finding". LIME is computed when you choose it and takes a few seconds.',
        )}
      </p>
      <Nota
        tipo="aviso"
        titulo={t("No es un diagnóstico", "It is not a diagnosis")}
      >
        <p>
          {t(
            "Es un prototipo de investigación. Su desempeño cae con radiografías de otras instituciones y ante ruido en la imagen. Comparte cualquier resultado con un profesional de la salud.",
            "It is a research prototype. Its performance drops with radiographs from other institutions and with image noise. Share any result with a health professional.",
          )}
        </p>
      </Nota>

      <h2>{t("Las otras secciones", "The other sections")}</h2>
      <ul className="lista">
        <li>
          <Link to="/resultados">{t("Resultados", "Results")}</Link>
          {t(
            ": métricas de validación cruzada y de prueba, por capa y por región.",
            ": cross-validation and test metrics, by layer and region.",
          )}
        </li>
        <li>
          <Link to="/modelos">
            {t("Modelos y pipeline", "Models and pipeline")}
          </Link>
          {t(
            ": qué hace cada capa y qué modelo usa.",
            ": what each layer does and which model it uses.",
          )}
        </li>
        <li>
          <Link to="/datos">{t("Datos y método", "Data and method")}</Link>
          {t(
            ": fuentes, particiones, preprocesamiento y limitaciones.",
            ": sources, partitions, preprocessing and limitations.",
          )}
        </li>
        <li>
          <Link to="/glosario">{t("Glosario", "Glossary")}</Link>
          {t(": significado de cada término.", ": meaning of each term.")}
        </li>
      </ul>
    </div>
  );
}
