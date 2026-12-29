import { useState } from "react";
import { useT } from "../idioma.jsx";

export default function Glosario() {
  const t = useT();
  const [filtro, setFiltro] = useState("");
  const T = [
    [
      t("AUC-PR", "PR AUC"),
      t(
        "Área bajo la curva de precisión-sensibilidad. Útil cuando una clase es mucho más frecuente; su valor de referencia es la prevalencia.",
        "Area under the precision-recall curve. Useful when one class is much more frequent; its baseline is the prevalence.",
      ),
    ],
    [
      t("AUC-ROC", "ROC AUC"),
      t(
        "Probabilidad de que el modelo dé un puntaje mayor a una radiografía con hallazgo que a una normal. 0,5 es azar y 1 es perfecto.",
        "Probability that the model gives a higher score to a radiograph with a finding than to a normal one. 0.5 is chance and 1 is perfect.",
      ),
    ],
    [
      t("Atajo", "Shortcut"),
      t(
        "Cuando el modelo acierta por rasgos ajenos al hueso (la fuente, el tamaño o la exposición de la placa) en vez de por el hallazgo.",
        "When the model is right because of features unrelated to the bone (the source, size or exposure of the image) instead of the finding.",
      ),
    ],
    [
      t("Calibración", "Calibration"),
      t(
        "Grado en que una probabilidad predicha coincide con la frecuencia real. Se mide con la puntuación de Brier y el error de calibración esperado (ECE).",
        "How well a predicted probability matches the real frequency. Measured with the Brier score and the expected calibration error (ECE).",
      ),
    ],
    [
      t("DeLong", "DeLong"),
      t(
        "Prueba para comparar dos AUC-ROC calculadas sobre las mismas radiografías.",
        "Test to compare two ROC AUCs computed on the same radiographs.",
      ),
    ],
    [
      t("Especificidad", "Specificity"),
      t(
        "De las radiografías normales, la fracción que el modelo reconoce como normales.",
        "Of the normal radiographs, the fraction the model recognizes as normal.",
      ),
    ],
    [
      t("Exactitud balanceada", "Balanced accuracy"),
      t(
        "Promedio de la sensibilidad y la especificidad; no se infla cuando una clase domina.",
        "Average of sensitivity and specificity; it does not inflate when one class dominates.",
      ),
    ],
    [
      "F1 macro",
      t(
        "Promedio del F1 de cada clase; el F1 combina precisión y sensibilidad.",
        "Average of the F1 of each class; F1 combines precision and sensitivity.",
      ),
    ],
    [
      t("Grad-CAM, Grad-CAM++ y LIME", "Grad-CAM, Grad-CAM++ and LIME"),
      t(
        "Métodos de explicación que marcan las zonas de la imagen que influyeron en la decisión. No miden la densidad ósea ni marcan lesiones.",
        "Explanation methods that mark the image areas that influenced the decision. They do not measure bone density or mark lesions.",
      ),
    ],
    [
      t("IC95", "95% CI"),
      t(
        "Intervalo de confianza del 95 %: rango de valores compatibles con los datos. Aquí se calcula por remuestreo agrupado o con el método de Wilson.",
        "95% confidence interval: range of values compatible with the data. Here it is computed by grouped bootstrap or with the Wilson method.",
      ),
    ],
    [
      "MCC",
      t(
        "Coeficiente de correlación de Matthews: resume la matriz de confusión entre −1 y 1; 0 es azar.",
        "Matthews correlation coefficient: summarizes the confusion matrix between −1 and 1; 0 is chance.",
      ),
    ],
    [
      t("No inferioridad", "Non-inferiority"),
      t(
        "Hipótesis de que el modelo no es peor que una referencia por más de un margen (aquí 0,05).",
        "Hypothesis that the model is not worse than a reference by more than a margin (here 0.05).",
      ),
    ],
    [
      t("Pipeline", "Pipeline"),
      t(
        "Cadena de capas que procesa cada radiografía en orden: capa 0 a capa 3.",
        "Chain of layers that processes each radiograph in order: layer 0 to layer 3.",
      ),
    ],
    [
      t("Prueba externa", "External test"),
      t(
        "Radiografías de otras instituciones, para medir si el modelo generaliza.",
        "Radiographs from other institutions, to measure whether the model generalizes.",
      ),
    ],
    [
      t("Remuestreo agrupado", "Grouped bootstrap"),
      t(
        "Repetir el cálculo muchas veces sorteando grupos de radiografías con reemplazo, para estimar la incertidumbre sin tratar como independientes las placas del mismo paciente.",
        "Repeating the calculation many times by drawing groups of radiographs with replacement, to estimate uncertainty without treating images from the same patient as independent.",
      ),
    ],
    [
      t("Sensibilidad", "Sensitivity"),
      t(
        "De las radiografías con hallazgo, la fracción que el modelo detecta.",
        "Of the radiographs with a finding, the fraction the model detects.",
      ),
    ],
    [
      t("Umbral de Youden", "Youden threshold"),
      t(
        "Umbral que maximiza sensibilidad + especificidad − 1. Se eligió con validación cruzada, sin usar la prueba.",
        "Threshold that maximizes sensitivity + specificity − 1. It was chosen with cross-validation, without using the test set.",
      ),
    ],
    [
      t("Validación cruzada", "Cross-validation"),
      t(
        "Entrenar y evaluar varias veces cambiando qué parte de los datos se reserva; aquí cinco pliegues agrupados.",
        "Training and evaluating several times, changing which part of the data is held out; here five grouped folds.",
      ),
    ],
  ].sort((a, b) => a[0].localeCompare(b[0]));
  const f = filtro.trim().toLowerCase();
  const vis = T.filter(
    ([a, b]) =>
      !f || a.toLowerCase().includes(f) || b.toLowerCase().includes(f),
  );
  return (
    <div className="pagina pagina-texto">
      <h1>{t("Glosario", "Glossary")}</h1>
      <label className="campo buscador">
        {t("Buscar un término", "Search for a term")}
        <input
          type="search"
          value={filtro}
          onChange={(e) => setFiltro(e.target.value)}
        />
      </label>
      {vis.length === 0 && (
        <p>
          {t(
            "Ningún término coincide con la búsqueda.",
            "No term matches the search.",
          )}
        </p>
      )}
      <dl className="definiciones">
        {vis.map(([a, b]) => (
          <div key={a}>
            <dt>{a}</dt>
            <dd>{b}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
