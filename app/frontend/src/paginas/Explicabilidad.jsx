import X from "../contenido/explicabilidad.json";
import { num, pct, useT } from "../idioma.jsx";
import { Nota, Tabla, useRegiones } from "../componentes/Graficos.jsx";

const REG3 = ["rodilla", "cadera", "mandibula"];
const TEC = [
  ["gradcam", "Grad-CAM"],
  ["gradcam_pp", "Grad-CAM++"],
  ["lime", "LIME"],
];
const conIC2 = (f) => `${num(f.v, 2)} (${num(f.lo, 2)}–${num(f.hi, 2)})`;

// Pestaña de Resultados con lo hecho en el OE4; cifras de scripts/30_interfaz_datos/exportar_explicabilidad.py
export default function Explicabilidad() {
  const t = useT();
  const N = useRegiones();
  return (
    <>
      <p>
        {t(
          "Los mapas muestran en qué zonas se apoyó el modelo para decir «hallazgo» o «sin hallazgo». Antes de mostrarlos comprobamos si son confiables y qué miran.",
          'The maps show which areas the model relied on to say "finding" or "no finding". Before showing them we checked whether they are reliable and what they look at.',
        )}
      </p>

      <h2>{t("Qué hicimos, paso a paso", "What we did, step by step")}</h2>
      <ol className="lista">
        <li>
          <strong>{t("Marcar las zonas.", "Marking the areas.")}</strong>{" "}
          {t(
            "Marcamos el hueso y la articulación en 386 radiografías de rodilla y cadera, con asistencia de inteligencia artificial. En mandíbula usamos las cajas de lesión del dataset. Un especialista no ha revisado las marcas.",
            "We marked the bone and the joint in 386 knee and hip radiographs, with artificial intelligence assistance. For the mandible we used the lesion boxes of the dataset. A specialist has not reviewed the marks.",
          )}
        </li>
        <li>
          <strong>
            {t("Calcular los mapas.", "Computing the maps.")}
          </strong>{" "}
          {t(
            "Aplicamos tres técnicas a las 621 radiografías de prueba. Grad-CAM y Grad-CAM++ usan lo que ocurre dentro del modelo; LIME tapa partes de la imagen y observa cómo cambia la respuesta.",
            "We applied three techniques to the 621 test radiographs. Grad-CAM and Grad-CAM++ use what happens inside the model; LIME covers parts of the image and observes how the answer changes.",
          )}
        </li>
        <li>
          <strong>{t("Prueba de cordura.", "Sanity check.")}</strong>{" "}
          {t(
            "Cambiamos lo aprendido por el modelo por valores al azar. Si el mapa no cambia, no sirve.",
            "We replaced what the model learned with random values. If the map does not change, it is useless.",
          )}
        </li>
        <li>
          <strong>{t("Estabilidad.", "Stability.")}</strong>{" "}
          {t(
            "Repetimos LIME cinco veces para ver si señala lo mismo, y comparamos las técnicas entre sí.",
            "We repeated LIME five times to see whether it points to the same areas, and compared the techniques with each other.",
          )}
        </li>
        <li>
          <strong>{t("Localización.", "Localization.")}</strong>{" "}
          {t(
            "Medimos si el calor cae en la articulación o en la lesión más que por azar.",
            "We measured whether the heat falls on the joint or the lesion more than by chance.",
          )}
        </li>
        <li>
          <strong>{t("Fidelidad.", "Faithfulness.")}</strong>{" "}
          {t(
            "Tapamos lo que señala el mapa y medimos cuánto cambia la respuesta del modelo.",
            "We covered what the map points to and measured how much the model's answer changes.",
          )}
        </li>
        <li>
          <strong>{t("Atajos.", "Shortcuts.")}</strong>{" "}
          {t(
            "Tapamos todo el hueso para ver si el modelo aún separa las clases sin verlo.",
            "We covered the whole bone to see whether the model still separates the classes without seeing it.",
          )}
        </li>
      </ol>

      <h2>{t("Qué encontramos", "What we found")}</h2>

      <h3>{t("Los mapas dependen del modelo", "The maps depend on the model")}</h3>
      <Tabla
        titulo={t("Prueba de cordura", "Sanity check")}
        cabecera={[
          t("Técnica y mapa", "Technique and map"),
          ...REG3.map((r) => N[r]),
        ]}
        filas={TEC.flatMap(([k, nombre]) =>
          [
            ["hallazgo", t("hallazgo", "finding")],
            ["normal", t("sin hallazgo", "no finding")],
          ].map(([c, texto]) => [
            `${nombre}, ${texto}`,
            ...REG3.map((r) => conIC2(X[r].cordura[c][k])),
          ]),
        )}
      />
      <p className="pie-tabla">
        {t(
          "Parecido entre el mapa original y el de un modelo con pesos al azar (Spearman absoluto, mediana e IC95). Pasa si el límite superior es menor de 0,5.",
          "Similarity between the original map and that of a model with random weights (absolute Spearman, median and 95% CI). It passes if the upper bound is below 0.5.",
        )}
      </p>

      <h3>
        {t(
          "LIME se repite y coincide en parte con Grad-CAM",
          "LIME is repeatable and partly agrees with Grad-CAM",
        )}
      </h3>
      <Tabla
        titulo={t("Estabilidad y acuerdo", "Stability and agreement")}
        cabecera={[
          t("Región", "Region"),
          t("Coincidencia de LIME al repetirlo", "LIME overlap when repeated"),
          t("Por azar", "By chance"),
          t("Acuerdo Grad-CAM y LIME", "Grad-CAM and LIME agreement"),
        ]}
        filas={REG3.map((r) => [
          N[r],
          conIC2(X[r].estabilidad),
          num(X[r].estabilidad.azar, 2),
          num(X[r].acuerdo, 2),
        ])}
      />
      <p className="pie-tabla">
        {t(
          "Coincidencia: Jaccard de las cinco zonas principales. Acuerdo: Spearman, mediana.",
          "Overlap: Jaccard of the five main areas. Agreement: Spearman, median.",
        )}
      </p>

      <h3>
        {t(
          "Rodilla y mandíbula miran la zona esperada más que por azar",
          "Knee and mandible look at the expected area more than by chance",
        )}
      </h3>
      <Tabla
        titulo={t("Localización de Grad-CAM", "Grad-CAM localization")}
        cabecera={[
          t("Región y zona", "Region and area"),
          "n",
          t("Calor dentro de la zona", "Heat inside the area"),
          t("Tamaño de la zona", "Size of the area"),
          t("Concentración (1 = azar)", "Concentration (1 = chance)"),
          t("Resultado", "Result"),
        ]}
        filas={REG3.map((r) => {
          const l = X[r].localizacion;
          return [
            `${N[r]}, ${r === "mandibula" ? t("lesión", "lesion") : t("articulación", "joint")}`,
            l.n,
            pct(l.calor, 1),
            pct(l.area, 1),
            conIC2(l.enriquecimiento),
            r === "cadera"
              ? t("No concluyente", "Inconclusive")
              : t("Más que el azar", "More than chance"),
          ];
        })}
      />
      <p className="pie-tabla">
        {t(
          "Radiografías con hallazgo de la prueba interna; intervalos del 98,3 %. En cadera, el mapa de otra radiografía cae en la articulación en una proporción similar, por eso no es concluyente.",
          "Radiographs with a finding in the internal test; 98.3% intervals. For the hip, the map of another radiograph falls on the joint in a similar proportion, so it is inconclusive.",
        )}
      </p>

      <h3>
        {t(
          "Lo que señalan los mapas influye en la respuesta",
          "What the maps point to affects the answer",
        )}
      </h3>
      <Tabla
        titulo={t("Fidelidad", "Faithfulness")}
        cabecera={[
          t("Técnica y mapa", "Technique and map"),
          ...REG3.map((r) => N[r]),
        ]}
        filas={TEC.flatMap(([k, nombre]) =>
          [
            ["fidelidad", t("hallazgo", "finding")],
            ["fidelidad_normal", t("sin hallazgo", "no finding")],
          ].map(([c, texto]) => [
            `${nombre}, ${texto}`,
            ...REG3.map(
              (r) => `${num(X[r][c][k].activa, 2)} / ${num(X[r][c][k].azar, 2)}`,
            ),
          ]),
        )}
      />
      <p className="pie-tabla">
        {t(
          "Cuánto baja la evidencia al tapar el 10 % más activo / al tapar zonas al azar del mismo tamaño (mediana de la diferencia de logits).",
          "How much the evidence drops when covering the most active 10% / when covering random areas of the same size (median logit difference).",
        )}
      </p>

      <h3>
        {t(
          "En cadera el modelo se apoya en parte en un atajo",
          "For the hip the model partly relies on a shortcut",
        )}
      </h3>
      <Tabla
        titulo={t("AUC al tapar el hueso", "AUC when covering the bone")}
        cabecera={[
          t("Prueba", "Test"),
          t("Imagen completa", "Full image"),
          t("Solo el hueso", "Bone only"),
          t("Hueso tapado", "Bone covered"),
        ]}
        filas={[
          ["cadera", N.cadera],
          ["rodilla", t("Rodilla, interna", "Knee, internal")],
          ["rodilla_externa", t("Rodilla, externa", "Knee, external")],
        ].map(([k, nombre]) => {
          const h = X.hueso_tapado[k];
          return [nombre, num(h.completa), num(h.solo_hueso), num(h.sin_hueso)];
        })}
      />
      <p>
        {t(
          "El modelo de cadera separa las clases casi igual sin ver el hueso, así que su buen desempeño no se debe solo a reconocer la fractura. En rodilla hay indicios de un atajo parcial en la fuente interna. Es un análisis exploratorio.",
          "The hip model separates the classes almost as well without seeing the bone, so its good performance is not only due to recognizing the fracture. For the knee there are signs of a partial shortcut in the internal source. This is an exploratory analysis.",
        )}
      </p>

      <h2>{t("Qué técnica mirar", "Which technique to look at")}</h2>
      <ul className="lista">
        <li>
          <strong>Grad-CAM:</strong>{" "}
          {t("la técnica principal.", "the main technique.")}
        </li>
        <li>
          <strong>LIME:</strong>{" "}
          {t(
            "una segunda opinión, porque calcula el mapa de una forma muy distinta. Trabaja con zonas grandes y no delimita detalles pequeños.",
            "a second opinion, because it computes the map in a very different way. It works with large areas and does not outline small details.",
          )}
        </li>
        <li>
          <strong>Grad-CAM++:</strong>{" "}
          {t(
            "un complemento. En rodilla casi repite a Grad-CAM; en cadera y mandíbula muestra sobre todo qué estructuras activan al modelo.",
            "a complement. For the knee it almost repeats Grad-CAM; for the hip and mandible it mainly shows which structures activate the model.",
          )}
        </li>
      </ul>

      <Nota tipo="aviso" titulo={t("Limitaciones", "Limitations")}>
        <ul className="lista">
          <li>
            {t(
              "Un mapa dice dónde se apoyó el modelo, no por qué, ni si tiene razón.",
              "A map says where the model looked, not why, nor whether it is right.",
            )}
          </li>
          <li>
            {t(
              "Los mapas no miden la densidad ósea ni delimitan lesiones: en mandíbula, casi el 97 % del calor cae fuera de la lesión marcada.",
              "The maps do not measure bone density or outline lesions: for the mandible, almost 97% of the heat falls outside the marked lesion.",
            )}
          </li>
          <li>
            {t(
              "En cadera solo hay 20 radiografías con fractura en la prueba.",
              "For the hip there are only 20 radiographs with a fracture in the test.",
            )}
          </li>
          <li>
            {t(
              "Falta que especialistas digan si las zonas tienen sentido clínico.",
              "Specialists still need to say whether the areas make clinical sense.",
            )}
          </li>
        </ul>
      </Nota>
    </>
  );
}
