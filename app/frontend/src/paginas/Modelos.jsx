import { num, useT } from "../idioma.jsx";
import { Nota, Tabla } from "../componentes/Graficos.jsx";

export default function Modelos() {
  const t = useT();
  const CAPAS = [
    {
      id: "0",
      nombre: t(
        "Capa 0 · ¿Es una radiografía?",
        "Layer 0 · Is it a radiograph?",
      ),
      que: t(
        "Rechaza fotos, imágenes a color, imágenes casi uniformes y radiografías muy distintas a las vistas en entrenamiento.",
        "Rejects photos, color images, almost uniform images and radiographs very different from those seen in training.",
      ),
      como: t(
        "Tres revisiones: más de 5 % de píxeles con color; desviación de gris menor que 8; distancia coseno a las radiografías de entrenamiento (características de la capa 2) mayor que 0,050, el percentil 99,5 de la validación.",
        "Three checks: more than 5% of pixels with color; gray standard deviation below 8; cosine distance to the training radiographs (layer 2 features) above 0.050, the 99.5th percentile of validation.",
      ),
      sale: t("No radiografía", "Not a radiograph"),
    },
    {
      id: "1",
      nombre: t(
        "Capa 1 · ¿Presenta anomalías?",
        "Layer 1 · Does it show anomalies?",
      ),
      que: t(
        "Detecta radiografías fuera de los criterios: personas no adultas, prótesis, osteosíntesis u otro metal.",
        "Detects radiographs outside the criteria: non-adults, prostheses, osteosynthesis or other metal.",
      ),
      como: t(
        "EfficientNet-B3, semilla 44, umbral 0,5.",
        "EfficientNet-B3, seed 44, threshold 0.5.",
      ),
      sale: t("Anomalía", "Anomaly"),
    },
    {
      id: "2",
      nombre: t("Capa 2 · ¿Qué región es?", "Layer 2 · Which region is it?"),
      que: t(
        "Clasifica en rodilla, cadera, mandíbula u otra región.",
        "Classifies into knee, hip, mandible or other region.",
      ),
      como: t(
        "ResNet34 preentrenada en radiografías de rodilla (OAI), semilla 44, clase más probable.",
        "ResNet34 pretrained on knee radiographs (OAI), seed 44, most likely class.",
      ),
      sale: t("Región no disponible", "Region not available"),
    },
    {
      id: "3",
      nombre: t("Capa 3 · ¿Hay un hallazgo?", "Layer 3 · Is there a finding?"),
      que: t(
        "Un modelo por región decide hallazgo frente a normal.",
        "One model per region decides finding vs normal.",
      ),
      como: t(
        "Rodilla: Swin-T (baja masa ósea). Cadera: EfficientNet-B3 (fractura). Mandíbula: EfficientNet-B3 (lesión ósea). Umbral de Youden de cada región.",
        "Knee: Swin-T (low bone mass). Hip: EfficientNet-B3 (fracture). Mandible: EfficientNet-B3 (bone lesion). Youden threshold for each region.",
      ),
      sale: t("Resultado", "Result"),
    },
  ];
  return (
    <div className="pagina">
      <h1>{t("Modelos y pipeline", "Models and pipeline")}</h1>
      <p className="entrada">
        {t(
          "El análisis es una cadena de cuatro capas. Cada una puede detener la radiografía antes de llegar al resultado, para no dar una respuesta sobre algo que el modelo no sabe analizar.",
          "The analysis is a chain of four layers. Each one can stop the radiograph before it reaches a result, so as not to answer about something the model cannot analyze.",
        )}
      </p>
      <ol className="cadena">
        {CAPAS.map((c) => (
          <li key={c.id} className="eslabon">
            <span className="eslabon-numero" aria-hidden="true">
              {c.id}
            </span>
            <div>
              <h2 className="eslabon-titulo">{c.nombre}</h2>
              <p>{c.que}</p>
              <p className="eslabon-como">{c.como}</p>
              <p className="eslabon-salida">
                {t("Si no pasa", "If it does not pass")}:{" "}
                <strong>{c.sale}</strong>
              </p>
            </div>
          </li>
        ))}
      </ol>
      <h2>{t("Configuración fijada", "Fixed configuration")}</h2>
      <Tabla
        titulo={t("Configuración", "Configuration")}
        cabecera={[
          t("Posición", "Position"),
          t("Tarea", "Task"),
          t("Modelo", "Model"),
          t("Semilla", "Seed"),
          t("Decisión", "Decision"),
        ]}
        filas={[
          [
            t("Capa 1", "Layer 1"),
            t("Válida o anomalía", "Valid or anomaly"),
            "EfficientNet-B3",
            "44",
            t("Umbral 0,5", "Threshold 0.5"),
          ],
          [
            t("Capa 2", "Layer 2"),
            t("Región", "Region"),
            "ResNet34-OAI",
            "44",
            t("Clase más probable", "Most likely class"),
          ],
          [
            t("Capa 3, rodilla", "Layer 3, knee"),
            t("Baja masa ósea frente a normal", "Low bone mass vs normal"),
            "Swin-T",
            "44",
            `Youden ${num(0.616, 4)}`,
          ],
          [
            t("Capa 3, cadera", "Layer 3, hip"),
            t("Fractura frente a normal", "Fracture vs normal"),
            "EfficientNet-B3",
            "43",
            `Youden ${num(0.1019, 4)}`,
          ],
          [
            t("Capa 3, mandíbula", "Layer 3, mandible"),
            t("Lesión ósea frente a normal", "Bone lesion vs normal"),
            "EfficientNet-B3",
            "43",
            `Youden ${num(0.9968, 4)}`,
          ],
        ]}
      />
      <h2>{t("Cómo se eligieron", "How they were chosen")}</h2>
      <ul className="lista">
        <li>
          {t(
            "Se compararon seis arquitecturas (ResNet50, DenseNet121, VGG19-BN, EfficientNet-B3, Swin-T y ResNet34-OAI) con validación cruzada agrupada de cinco pliegues, en el OE2.",
            "Six architectures (ResNet50, DenseNet121, VGG19-BN, EfficientNet-B3, Swin-T and ResNet34-OAI) were compared with five-fold grouped cross-validation in OE2.",
          )}
        </li>
        <li>
          {t(
            "Cada modelo final se entrenó solo con la partición de entrenamiento; la semilla se eligió con la exactitud balanceada de la validación.",
            "Each final model was trained only on the training partition; the seed was chosen with balanced accuracy on validation.",
          )}
        </li>
        <li>
          {t(
            "El umbral de Youden de cada pliegue se eligió en los otros cuatro (validación cruzada) y el pipeline usa la mediana de los cinco.",
            "The Youden threshold of each fold was chosen on the other four (cross-fitting) and the pipeline uses the median of the five.",
          )}
        </li>
        <li>
          {t(
            "Todo quedó fijo antes de abrir la prueba: nada de lo que se observe en ella cambia los modelos ni los umbrales.",
            "Everything was fixed before opening the test set: nothing observed there changes the models or thresholds.",
          )}
        </li>
      </ul>
      <Nota
        titulo={t("Cómo se muestra el resultado", "How the result is shown")}
      >
        <p>
          {t(
            "La interfaz no muestra porcentajes, porque las probabilidades no están calibradas. Muestra de qué lado del umbral quedó la radiografía y avisa cuando queda cerca del límite (puntaje entre 0,30 y 0,70), donde el modelo acierta menos.",
            "The interface does not show percentages because the probabilities are not calibrated. It shows which side of the threshold the radiograph fell on and warns when it is close to the limit (score between 0.30 and 0.70), where the model is less accurate.",
          )}
        </p>
      </Nota>
      <Nota tipo="aviso" titulo={t("Mapas de explicación", "Explanation maps")}>
        <p>
          {t(
            "La interfaz muestra Grad-CAM, Grad-CAM++ y LIME para el resultado que dio el modelo, sea «hallazgo» o «sin hallazgo». Las tres pasaron las pruebas de cordura; el detalle está en Resultados, pestaña «Explicabilidad».",
            'The interface shows Grad-CAM, Grad-CAM++ and LIME for the result the model gave, either "finding" or "no finding". All three passed the sanity checks; details are in Results, "Explainability" tab.',
          )}
        </p>
      </Nota>
    </div>
  );
}
