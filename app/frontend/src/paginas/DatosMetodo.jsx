import R from "../contenido/resultados.json";
import { useT } from "../idioma.jsx";
import { Nota, Tabla, useRegiones } from "../componentes/Graficos.jsx";

const FUENTES = {
  kaggle_rodilla_kl: ["Kaggle (Kellgren-Lawrence)", "rodilla"],
  zenodo_rodilla: ["Zenodo", "rodilla"],
  mendeley_rodilla: ["Mendeley (fxjm8fb6mw)", "rodilla"],
  mrkr_rodilla: ["MRKR", "rodilla"],
  fracatlas_cadera: ["FracAtlas", "cadera"],
  pelvixnet_cadera: ["PelviXNet", "cadera"],
  cluj_mandibula: ["Cluj-Napoca (Zenodo)", "mandibula"],
  dentex_mandibula: ["DENTEX", "mandibula"],
  fracatlas_mano: ["FracAtlas", "otra"],
  fracatlas_hombro: ["FracAtlas", "otra"],
  fracatlas_pierna: ["FracAtlas", "otra"],
};

export default function DatosMetodo() {
  const t = useT();
  const N = useRegiones();
  const P = ["entrenamiento", "validacion", "prueba", "prueba_externa"];
  const NP = [
    t("Entrenamiento", "Training"),
    t("Validación", "Validation"),
    t("Prueba", "Test"),
    t("Prueba externa", "External test"),
  ];
  const parte = {
    mano: t("mano", "hand"),
    hombro: t("hombro", "shoulder"),
    pierna: t("pierna", "leg"),
  };
  const nombre = (ds) => {
    const [f, r] = FUENTES[ds] || [ds, ""];
    const extra =
      ds.startsWith("fracatlas_") && r === "otra"
        ? ` (${parte[ds.split("_")[1]]})`
        : "";
    return [f + extra, N[r] || r];
  };
  const filas = R.datos.map((d) => [
    ...nombre(d.dataset),
    ...P.map((p) => d[p] || 0),
  ]);
  const c3 = ["rodilla", "cadera", "mandibula"].map((r) => [
    N[r],
    ...P.map((p) => {
      const x = R.capa3_por_particion.find(
        (y) => y.region === r && y.particion === p,
      );
      return x ? `${x.normal} / ${x.hallazgo}` : "—";
    }),
  ]);
  return (
    <div className="pagina">
      <h1>{t("Datos y método", "Data and method")}</h1>
      <p className="entrada">
        {t(
          "Todas las radiografías vienen de conjuntos de datos públicos. El estudio sigue la metodología CRISP-DM y reporta según CLAIM 2024, TRIPOD+AI y STARD 2015.",
          "All radiographs come from public datasets. The study follows the CRISP-DM methodology and reports according to CLAIM 2024, TRIPOD+AI and STARD 2015.",
        )}
      </p>
      <h2>{t("Fuentes y particiones", "Sources and partitions")}</h2>
      <Tabla
        titulo={t("Radiografías por fuente", "Radiographs by source")}
        cabecera={[t("Fuente", "Source"), t("Región", "Region"), ...NP]}
        filas={filas}
      />
      <p className="pie-tabla">
        {t(
          "Radiografías con etiqueta para alguna capa del pipeline (corpus v3).",
          "Radiographs labeled for some pipeline layer (corpus v3).",
        )}
      </p>
      <h2>{t("Capa 3: normal / hallazgo", "Layer 3: normal / finding")}</h2>
      <Tabla
        titulo={t("Capa 3 por partición", "Layer 3 by partition")}
        cabecera={[t("Región", "Region"), ...NP]}
        filas={c3}
      />
      <ul className="lista">
        <li>
          {t(
            "Rodilla: baja masa ósea (osteopenia u osteoporosis) frente a normal.",
            "Knee: low bone mass (osteopenia or osteoporosis) vs normal.",
          )}
        </li>
        <li>
          {t("Cadera: fractura frente a normal.", "Hip: fracture vs normal.")}
        </li>
        <li>
          {t(
            "Mandíbula: lesión ósea (periodontitis apical o reabsorción) frente a normal.",
            "Mandible: bone lesion (apical periodontitis or resorption) vs normal.",
          )}
        </li>
      </ul>
      <h2>{t("Cómo se dividieron", "How they were split")}</h2>
      <p>
        {t(
          "Las particiones se hicieron por grupo (paciente o placa de origen), para que ninguna persona aparezca en entrenamiento y en prueba a la vez. La prueba externa viene de otras instituciones: rodilla de Mendeley y panorámicas de otras clínicas de Cluj-Napoca.",
          "Partitions were made by group (patient or source image), so that no person appears in both training and test. The external test comes from other institutions: knee from Mendeley and panoramic radiographs from other clinics in Cluj-Napoca.",
        )}
      </p>
      <h2>{t("Preprocesamiento", "Preprocessing")}</h2>
      <ol className="lista">
        <li>
          {t(
            "Lectura en escala de grises (DICOM con pendiente e intersección; MONOCHROME1 invertido) y reducción a 1024 píxeles.",
            "Grayscale reading (DICOM with slope and intercept; MONOCHROME1 inverted) and reduction to 1024 pixels.",
          )}
        </li>
        <li>
          {t(
            "Capas 1 y 2, rodilla y cadera: normalización mín-máx.",
            "Layers 1 and 2, knee and hip: min-max normalization.",
          )}
        </li>
        <li>
          {t(
            "Mandíbula: recorte de la región de interés y normalización z con la media y la desviación de Cluj-Napoca.",
            "Mandible: region-of-interest crop and z normalization with the Cluj-Napoca mean and deviation.",
          )}
        </li>
        <li>
          {t(
            "Relleno a cuadrado y reducción a 512 píxeles; cada arquitectura recibe su tamaño de entrada.",
            "Padding to a square and reduction to 512 pixels; each architecture receives its input size.",
          )}
        </li>
      </ol>
      <p>
        {t(
          "El mismo código prepara las imágenes en el entrenamiento, en la evaluación y en esta interfaz; se verificó píxel a píxel en 381 radiografías.",
          "The same code prepares images for training, evaluation and this interface; it was verified pixel by pixel on 381 radiographs.",
        )}
      </p>
      <h2>{t("Limitaciones", "Limitations")}</h2>
      <ul className="lista">
        <li>
          {t(
            "Cada región depende de pocas fuentes, y la fuente puede estar asociada con la clase (por ejemplo, PelviXNet tiene más fracturas que FracAtlas). Es la explicación más probable del atajo observado.",
            "Each region depends on few sources, and the source can be associated with the class (for example, PelviXNet has more fractures than FracAtlas). This is the most likely explanation for the observed shortcut.",
          )}
        </li>
        <li>
          {t(
            "Mandíbula tiene muy pocas radiografías normales (10 en la prueba interna y 5 en la externa).",
            "The mandible has very few normal radiographs (10 in the internal test and 5 in the external one).",
          )}
        </li>
        <li>
          {t(
            "Las etiquetas de rodilla vienen del conjunto de datos, no de una densitometría propia.",
            "Knee labels come from the dataset, not from our own densitometry.",
          )}
        </li>
        <li>
          {t(
            "No se midió el efecto del tipo de placa de rodilla (una o dos rodillas): no hay etiqueta y la regla automática no funcionó.",
            "The effect of the knee radiograph type (one or both knees) was not measured: there is no label and the automatic rule did not work.",
          )}
        </li>
        <li>
          {t(
            "La comparación con especialistas usa valores publicados; la lectura con especialistas propios, en rodilla y cadera, aún no se ha hecho.",
            "The comparison with specialists uses published values; reading by our own specialists, for knee and hip, has not been done yet.",
          )}
        </li>
      </ul>
      <Nota titulo={t("Regla de la prueba", "Test rule")}>
        <p>
          {t(
            "El plan de análisis se versionó en git antes de calcular cualquier métrica de prueba. Ningún resultado de la prueba se usó para cambiar modelos, umbrales o semillas.",
            "The analysis plan was versioned in git before computing any test metric. No test result was used to change models, thresholds or seeds.",
          )}
        </p>
      </Nota>
    </div>
  );
}
