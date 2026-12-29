import { useState } from "react";
import R from "../contenido/resultados.json";
import Explicabilidad from "./Explicabilidad.jsx";
import { num, pct, useT } from "../idioma.jsx";
import {
  conIC,
  Intervalos,
  Nota,
  PanelPestana,
  Pestanas,
  Tabla,
  Tarjeta,
  useRegiones,
} from "../componentes/Graficos.jsx";

const REG3 = ["rodilla", "cadera", "mandibula"];
const O = R.oe3;

function useVeredicto() {
  const t = useT();
  return (v) =>
    ({
      "no inferior": t("No inferior", "Non-inferior"),
      inferior: t("Inferior", "Inferior"),
      "no concluyente": t("No concluyente", "Inconclusive"),
    })[v] || v;
}

function Resumen() {
  const t = useT();
  const N = useRegiones();
  return (
    <>
      <div className="tarjetas">
        <Tarjeta
          titulo={t(
            "Capa 0: radiografías aceptadas",
            "Layer 0: radiographs accepted",
          )}
          valor={num(1 - O.capa0.interna[0] / O.capa0.interna[1])}
          medida={{ v: 1 - O.capa0.interna[0] / O.capa0.interna[1] }}
          detalle={t(
            `${O.capa0.interna[1] - O.capa0.interna[0]} de ${O.capa0.interna[1]}; rechaza ${O.capa0.no_radiografias[0]}/${O.capa0.no_radiografias[1]} no radiografías`,
            `${O.capa0.interna[1] - O.capa0.interna[0]} of ${O.capa0.interna[1]}; rejects ${O.capa0.no_radiografias[0]}/${O.capa0.no_radiografias[1]} non-radiographs`,
          )}
        />
        <Tarjeta
          titulo={t(
            "Capa 1: anomalías detectadas",
            "Layer 1: anomalies detected",
          )}
          valor={num(O.capa1.sens.v)}
          medida={O.capa1.sens}
          detalle={t(
            `sensibilidad, ${O.capa1.anomalias} anomalías`,
            `sensitivity, ${O.capa1.anomalias} anomalies`,
          )}
        />
        <Tarjeta
          titulo={t("Capa 2: región correcta", "Layer 2: correct region")}
          valor={num(O.capa2.exactitud.v)}
          medida={O.capa2.exactitud}
          detalle={t(
            "exactitud, 627 radiografías válidas",
            "accuracy, 627 valid radiographs",
          )}
        />
        {REG3.map((r) => (
          <Tarjeta
            key={r}
            titulo={t(
              `Capa 3: ${N[r].toLowerCase()}`,
              `Layer 3: ${N[r].toLowerCase()}`,
            )}
            valor={num(O.capa3[r].youden.auc_roc.v)}
            medida={O.capa3[r].youden.auc_roc}
            detalle={t(
              `AUC-ROC; sens. ${num(O.capa3[r].youden.sensibilidad.v)}, esp. ${num(O.capa3[r].youden.especificidad.v)}`,
              `ROC AUC; sens. ${num(O.capa3[r].youden.sensibilidad.v)}, spec. ${num(O.capa3[r].youden.especificidad.v)}`,
            )}
          />
        ))}
        <Tarjeta
          titulo={t("Tiempo por radiografía", "Time per radiograph")}
          valor={`${O.tiempos.gpu} ms`}
          detalle={t(
            `GPU RTX 3050; ${O.tiempos.cpu} ms en CPU`,
            `RTX 3050 GPU; ${O.tiempos.cpu} ms on CPU`,
          )}
        />
      </div>
      <h3>{t("Lo principal", "Key points")}</h3>
      <ul className="lista">
        <li>
          {t(
            "Las capas 1 y 2 funcionan bien dentro y fuera de la institución: detienen el 94 % de las anomalías y aciertan la región en el 98 % de las radiografías válidas.",
            "Layers 1 and 2 work well inside and outside the institution: they stop 94% of anomalies and get the region right in 98% of valid radiographs.",
          )}
        </li>
        <li>
          {t(
            "Rodilla y cadera discriminan bien en la prueba interna (AUC-ROC 0,907 y 0,968), pero hay señales de que parte de ese desempeño viene de rasgos propios de cada fuente de datos.",
            "Knee and hip discriminate well on the internal test (ROC AUC 0.907 and 0.968), but there are signs that part of that performance comes from features specific to each data source.",
          )}
        </li>
        <li>
          {t(
            "En rodilla, el desempeño cae en otra institución (AUC-ROC 0,653). En cadera, seis variables que no miran el hueso alcanzan un AUC-ROC de 0,901, y un ruido leve hace caer la especificidad a 0,088.",
            "For the knee, performance drops at another institution (ROC AUC 0.653). For the hip, six variables that do not look at the bone reach a ROC AUC of 0.901, and slight noise drops specificity to 0.088.",
          )}
        </li>
        <li>
          {t(
            "Mandíbula no alcanza a los especialistas de la literatura y tiene muy pocas radiografías normales para medirla; por eso la interfaz muestra su resultado con un aviso de sesgo.",
            "The mandible does not reach the specialists in the literature and has very few normal radiographs to measure it; that is why the interface shows its result with a bias warning.",
          )}
        </li>
      </ul>
    </>
  );
}

function PorCapa() {
  const t = useT();
  const N = useRegiones();
  const [umbral, setUmbral] = useState("youden");
  const TIPO = {
    artroplastia: t("Prótesis", "Prosthesis"),
    osteosintesis: t("Osteosíntesis", "Osteosynthesis"),
    metal: t("Otro metal", "Other metal"),
    pediatrico: t("No adulto", "Non-adult"),
    dudoso: t("Dudosa", "Doubtful"),
  };
  const C0 = O.capa0;
  return (
    <>
      <h3>
        {t("Capa 0: ¿es una radiografía?", "Layer 0: is it a radiograph?")}
      </h3>
      <p>
        {t(
          "Filtra fotos, imágenes a color, imágenes casi uniformes y radiografías muy distintas a las de entrenamiento. Lo ideal es que no rechace ninguna radiografía real y rechace todo lo demás.",
          "It filters photos, color images, almost uniform images and radiographs very different from the training ones. Ideally it rejects no real radiograph and rejects everything else.",
        )}
      </p>
      <Tabla
        titulo={t("Capa 0", "Layer 0")}
        cabecera={[
          t("Conjunto", "Set"),
          t("Rechazadas", "Rejected"),
          t("Qué se esperaba", "Expected"),
        ]}
        filas={[
          [
            t(
              "Prueba interna (radiografías reales)",
              "Internal test (real radiographs)",
            ),
            `${C0.interna[0]}/${C0.interna[1]} (${pct(C0.interna[0] / C0.interna[1], 1)})`,
            t("Ninguna", "None"),
          ],
          [
            t(
              "Prueba externa (radiografías reales)",
              "External test (real radiographs)",
            ),
            `${C0.externa[0]}/${C0.externa[1]} (${pct(C0.externa[0] / C0.externa[1], 1)})`,
            t("Ninguna", "None"),
          ],
          [
            t(
              "Validación (radiografías reales)",
              "Validation (real radiographs)",
            ),
            `${C0.validacion[0]}/${C0.validacion[1]} (${pct(C0.validacion[0] / C0.validacion[1], 1)})`,
            t("Ninguna", "None"),
          ],
          [
            t(
              "Imágenes que no son radiografías",
              "Images that are not radiographs",
            ),
            `${C0.no_radiografias[0]}/${C0.no_radiografias[1]}`,
            t("Todas", "All"),
          ],
          [
            t(
              "Las mismas, convertidas a gris",
              "The same, converted to grayscale",
            ),
            `${C0.no_radiografias[2]}/${C0.no_radiografias[1]}`,
            t("Todas", "All"),
          ],
        ]}
      />
      <p>
        {t(
          `En la prueba interna rechaza ${C0.interna[0]} radiografías reales: ${C0.interna_detalle.anomalia} anomalías (que igual debían detenerse) y ${C0.interna_detalle.rodilla} de rodilla, todas por la distancia a lo visto en entrenamiento (límite ${num(C0.limite_distancia)}). Sin el color, una foto en gris todavía puede pasar: 12 de 41 lo logran.`,
          `On the internal test it rejects ${C0.interna[0]} real radiographs: ${C0.interna_detalle.anomalia} anomalies (which had to be stopped anyway) and ${C0.interna_detalle.rodilla} knee radiographs, all because of the distance to what was seen in training (limit ${num(C0.limite_distancia)}). Without color, a grayscale photo can still pass: 12 of 41 do.`,
        )}
      </p>
      <Nota tipo="aviso" titulo={t("Sensible al ruido", "Sensitive to noise")}>
        <p>
          {t(
            `Con ruido gaussiano de σ 5 rechaza ${O.robustez.ruido_5.capa0_rechazadas_reales} de 674 radiografías reales, y con σ 10, ${O.robustez.ruido_10.capa0_rechazadas_reales}. Una radiografía con mucho ruido puede quedar fuera aunque sea válida.`,
            `With Gaussian noise of σ 5 it rejects ${O.robustez.ruido_5.capa0_rechazadas_reales} of 674 real radiographs, and with σ 10, ${O.robustez.ruido_10.capa0_rechazadas_reales}. A very noisy radiograph can be left out even if it is valid.`,
          )}
        </p>
      </Nota>
      <h3>
        {t("Capa 1: anomalía frente a válida", "Layer 1: anomaly vs valid")}
      </h3>
      <p>
        {t(
          `Sensibilidad ${conIC(O.capa1.sens)} y especificidad ${conIC(O.capa1.esp)} con el umbral 0,5. Las tres anomalías que no detecta son de cadera, de FracAtlas.`,
          `Sensitivity ${conIC(O.capa1.sens)} and specificity ${conIC(O.capa1.esp)} at the 0.5 threshold. The three anomalies it misses are hip radiographs from FracAtlas.`,
        )}
      </p>
      <Tabla
        titulo={t("Anomalías por tipo", "Anomalies by type")}
        cabecera={[
          t("Tipo de anomalía", "Anomaly type"),
          t("Detectadas", "Detected"),
        ]}
        filas={Object.entries(O.capa1.por_tipo).map(([k, [a, b]]) => [
          TIPO[k] || k,
          `${a}/${b}`,
        ])}
      />
      <h3>{t("Capa 2: región", "Layer 2: region")}</h3>
      <p>
        {t(
          `Exactitud ${conIC(O.capa2.exactitud)}. Casi todos los errores son radiografías de rodilla que se envían a otra región (11 de 225); se quedan sin resultado.`,
          `Accuracy ${conIC(O.capa2.exactitud)}. Almost all errors are knee radiographs sent to another region (11 of 225); they get no result.`,
        )}
      </p>
      <Tabla
        titulo={t("Aciertos por región", "Correct by region")}
        cabecera={[t("Región real", "True region"), t("Aciertos", "Correct")]}
        filas={Object.entries(O.capa2.por_region).map(([k, [a, b]]) => [
          N[k],
          `${a}/${b} (${pct(a / b, 1)})`,
        ])}
      />
      <h3>
        {t("Capa 3: hallazgo frente a normal", "Layer 3: finding vs normal")}
      </h3>
      <div
        className="conmutador"
        role="group"
        aria-label={t("Umbral", "Threshold")}
      >
        <button
          type="button"
          aria-pressed={umbral === "youden"}
          onClick={() => setUmbral("youden")}
        >
          {t("Umbral de Youden", "Youden threshold")}
        </button>
        <button
          type="button"
          aria-pressed={umbral === "0_5"}
          onClick={() => setUmbral("0_5")}
        >
          {t("Umbral 0,5", "0.5 threshold")}
        </button>
      </div>
      <Tabla
        titulo={t(
          "Capa 3 en la prueba interna",
          "Layer 3 on the internal test",
        )}
        cabecera={[
          t("Región", "Region"),
          t("Umbral", "Threshold"),
          t("Sensibilidad", "Sensitivity"),
          t("Especificidad", "Specificity"),
          t("Exactitud bal.", "Bal. accuracy"),
          "F1 macro",
          "MCC",
          "AUC-ROC",
          "AUC-PR",
          "VP / FN / VN / FP",
        ]}
        filas={REG3.map((r) => {
          const x = O.capa3[r][umbral];
          return [
            N[r],
            num(x.umbral, 4),
            conIC(x.sensibilidad),
            conIC(x.especificidad),
            conIC(x.exactitud_balanceada),
            num(x.f1_macro),
            num(x.mcc),
            conIC(x.auc_roc),
            num(x.auc_pr),
            `${x.conteos.tp} / ${x.conteos.fn} / ${x.conteos.tn} / ${x.conteos.fp}`,
          ];
        })}
      />
      <Nota titulo={t("Por qué Youden", "Why Youden")}>
        <p>
          {t(
            "El umbral de Youden se fijó en el OE2 con validación cruzada, antes de abrir la prueba. En mandíbula es el único que hace útil al modelo: con 0,5 marca hallazgo en todas las normales.",
            "The Youden threshold was set in OE2 with cross-validation, before opening the test set. For the mandible it is the only one that makes the model useful: at 0.5 it flags a finding in every normal radiograph.",
          )}
        </p>
      </Nota>
    </>
  );
}

function PuntaAPunta() {
  const t = useT();
  const N = useRegiones();
  const filas = REG3.flatMap((r) => [
    {
      etiqueta: `${N[r]} · ${t("sola", "alone")}`,
      ...O.capa3[r].youden.sensibilidad,
      clase: "serie-a",
    },
    {
      etiqueta: `${N[r]} · ${t("completo", "full")}`,
      ...O.punta_a_punta[r].sens,
      clase: "serie-b",
    },
  ]);
  const filasE = REG3.flatMap((r) => [
    {
      etiqueta: `${N[r]} · ${t("sola", "alone")}`,
      ...O.capa3[r].youden.especificidad,
      clase: "serie-a",
    },
    {
      etiqueta: `${N[r]} · ${t("completo", "full")}`,
      ...O.punta_a_punta[r].esp,
      clase: "serie-b",
    },
  ]);
  return (
    <>
      <p>
        {t(
          "Cada radiografía pasa por las capas 0 a 3 en orden. Una radiografía válida que se rechaza o se envía a otra región cuenta como error (criterio conservador).",
          "Each radiograph goes through layers 0 to 3 in order. A valid radiograph that is rejected or sent to another region counts as an error (conservative rule).",
        )}
      </p>
      <div className="tarjetas">
        <Tarjeta
          titulo={t("Anomalías detenidas", "Anomalies stopped")}
          valor={num(O.anomalias_detenidas.v)}
          medida={O.anomalias_detenidas}
          detalle={t("capas 0 y 1", "layers 0 and 1")}
        />
        <Tarjeta
          titulo={t("Otra región rechazada", "Other region rejected")}
          valor={num(O.otra_rechazada.v)}
          medida={O.otra_rechazada}
          detalle={t("región no disponible", "region not available")}
        />
        {REG3.map((r) => (
          <Tarjeta
            key={r}
            titulo={t(`${N[r]} sin resultado`, `${N[r]} without result`)}
            valor={`${O.punta_a_punta[r].sin_resultado[0]}/${O.punta_a_punta[r].sin_resultado[1]}`}
          />
        ))}
      </div>
      <div className="dos-columnas">
        <Intervalos
          titulo={t("Sensibilidad", "Sensitivity")}
          filas={filas}
          leyenda={t(
            "Sensibilidad (IC95): capa 3 sola y pipeline completo.",
            "Sensitivity (95% CI): layer 3 alone and full pipeline.",
          )}
        />
        <Intervalos
          titulo={t("Especificidad", "Specificity")}
          filas={filasE}
          leyenda={t(
            "Especificidad (IC95): capa 3 sola y pipeline completo.",
            "Specificity (95% CI): layer 3 alone and full pipeline.",
          )}
        />
      </div>
      <p>
        {t(
          "Cadera y mandíbula no pierden nada; rodilla pierde 0,038 de sensibilidad y 0,080 de especificidad por las 12 placas que se quedan sin resultado.",
          "Hip and mandible lose nothing; the knee loses 0.038 sensitivity and 0.080 specificity because of the 12 radiographs left without a result.",
        )}
      </p>
    </>
  );
}

function Externa() {
  const t = useT();
  const N = useRegiones();
  const cf = O.cadera_por_fuente;
  return (
    <>
      <p>
        {t(
          "Radiografías de otras instituciones, nunca usadas para entrenar ni fijar umbrales: rodilla de Mendeley y panorámicas de otras clínicas de Cluj-Napoca.",
          "Radiographs from other institutions, never used for training or setting thresholds: knee from Mendeley and panoramic radiographs from other clinics in Cluj-Napoca.",
        )}
      </p>
      <Tabla
        titulo={t("Interna frente a externa", "Internal vs external")}
        cabecera={[
          t("Región", "Region"),
          t("Prueba", "Test"),
          t("Normal / hallazgo", "Normal / finding"),
          t("Sensibilidad", "Sensitivity"),
          t("Especificidad", "Specificity"),
          "AUC-ROC",
        ]}
        filas={["rodilla", "mandibula"].flatMap((r) => [
          [
            N[r],
            t("Interna", "Internal"),
            `${O.capa3[r].youden.conteos.tn + O.capa3[r].youden.conteos.fp} / ${O.capa3[r].youden.conteos.tp + O.capa3[r].youden.conteos.fn}`,
            conIC(O.capa3[r].youden.sensibilidad),
            conIC(O.capa3[r].youden.especificidad),
            conIC(O.capa3[r].youden.auc_roc),
          ],
          [
            "",
            t("Externa", "External"),
            `${O.externa[r].n[0]} / ${O.externa[r].n[1]}`,
            conIC(O.externa[r].sens),
            conIC(O.externa[r].esp),
            conIC(O.externa[r].auc),
          ],
        ])}
      />
      <Nota
        tipo="aviso"
        titulo={t(
          "Rodilla no generaliza",
          "The knee model does not generalize",
        )}
      >
        <p>
          {t(
            "La especificidad baja de 0,787 a 0,333 y el AUC-ROC de 0,907 a 0,653. El modelo aprendió rasgos de las placas de Zenodo que no se trasladan a Mendeley.",
            "Specificity falls from 0.787 to 0.333 and ROC AUC from 0.907 to 0.653. The model learned features of the Zenodo radiographs that do not carry over to Mendeley.",
          )}
        </p>
      </Nota>
      <h3>{t("Cadera por fuente", "Hip by source")}</h3>
      <Tabla
        titulo={t("Cadera por fuente", "Hip by source")}
        cabecera={[
          t("Fuente", "Source"),
          t("Fracturas detectadas", "Fractures detected"),
          t("Normales aceptadas", "Normals accepted"),
        ]}
        filas={Object.entries(cf).map(([k, c]) => [
          k === "fracatlas" ? "FracAtlas" : "PelviXNet",
          `${c.tp}/${c.tp + c.fn}`,
          `${c.tn}/${c.tn + c.fp}`,
        ])}
      />
      <p>
        {t(
          "Seis de los siete falsos positivos de cadera son de PelviXNet, la fuente con más fracturas: el modelo parece asociar la fuente con la clase.",
          "Six of the seven hip false positives come from PelviXNet, the source with more fractures: the model seems to associate the source with the class.",
        )}
      </p>
    </>
  );
}

function Robustez() {
  const t = useT();
  const P = O.robustez;
  const COL = [
    ["base_0", t("Original", "Original")],
    ["contraste_-0.2", t("Contraste −20 %", "Contrast −20%")],
    ["contraste_0.2", t("Contraste +20 %", "Contrast +20%")],
    ["brillo_-0.2", t("Brillo −20 %", "Brightness −20%")],
    ["brillo_0.2", t("Brillo +20 %", "Brightness +20%")],
    ["ruido_5", t("Ruido σ 5", "Noise σ 5")],
    ["ruido_10", t("Ruido σ 10", "Noise σ 10")],
    ["rotacion_-5", t("Rotación −5°", "Rotation −5°")],
    ["rotacion_5", t("Rotación +5°", "Rotation +5°")],
  ];
  const F = [
    [
      "capa0_rechazadas_reales",
      t("Capa 0: reales rechazadas", "Layer 0: real ones rejected"),
      0,
    ],
    ["capa1_sens", t("Capa 1: sensibilidad", "Layer 1: sensitivity")],
    ["capa2_exactitud", t("Capa 2: exactitud", "Layer 2: accuracy")],
    ["rodilla_pap_sens", t("Rodilla: sens.", "Knee: sens.")],
    ["rodilla_pap_esp", t("Rodilla: esp.", "Knee: spec.")],
    ["cadera_pap_sens", t("Cadera: sens.", "Hip: sens.")],
    ["cadera_pap_esp", t("Cadera: esp.", "Hip: spec.")],
    ["mandibula_pap_sens", t("Mandíbula: sens.", "Mandible: sens.")],
    ["mandibula_pap_esp", t("Mandíbula: esp.", "Mandible: spec.")],
  ];
  return (
    <>
      <p>
        {t(
          "Aplicamos a la prueba interna cambios que pueden ocurrir al adquirir una radiografía, y medimos el pipeline completo con cada uno.",
          "We applied to the internal test changes that can happen when a radiograph is acquired, and measured the full pipeline with each one.",
        )}
      </p>
      <Tabla
        titulo={t("Robustez", "Robustness")}
        cabecera={[t("Medida", "Measure"), ...COL.map((c) => c[1])]}
        filas={F.map(([k, et, d]) => [
          et,
          ...COL.map(([c]) => (d === 0 ? String(P[c][k]) : num(P[c][k]))),
        ])}
      />
      <Nota
        tipo="aviso"
        titulo={t("El ruido es el punto débil", "Noise is the weak point")}
      >
        <p>
          {t(
            "Con un ruido casi invisible (σ 5), la especificidad de cadera cae de 0,794 a 0,088 y la sensibilidad de mandíbula de 0,796 a 0,345. Los modelos de cadera y mandíbula dependen de la textura fina de la imagen.",
            "With almost invisible noise (σ 5), hip specificity falls from 0.794 to 0.088 and mandible sensitivity from 0.796 to 0.345. The hip and mandible models depend on fine image texture.",
          )}
        </p>
      </Nota>
      <h3>{t("Calibración", "Calibration")}</h3>
      <Tabla
        titulo={t("Calibración", "Calibration")}
        cabecera={[
          t("Posición", "Position"),
          "Brier",
          "ECE",
          t("Brier con Platt", "Brier with Platt"),
          t("ECE con Platt", "ECE with Platt"),
        ]}
        filas={Object.entries(O.calibracion).map(([k, v]) => [
          k === "capa1" ? t("Capa 1", "Layer 1") : nombreRegion(k, t),
          num(v.brier),
          num(v.ece),
          num(v.brier_platt),
          num(v.ece_platt),
        ])}
      />
      <p>
        {t(
          "Las probabilidades de rodilla y mandíbula exageran la confianza; por eso la interfaz no muestra porcentajes.",
          "Knee and mandible probabilities overstate confidence; that is why the interface does not show percentages.",
        )}
      </p>
    </>
  );
}

const nombreRegion = (k, t) =>
  ({
    rodilla: t("Rodilla", "Knee"),
    cadera: t("Cadera", "Hip"),
    mandibula: t("Mandíbula", "Mandible"),
  })[k];

function LineasBase() {
  const t = useT();
  const N = useRegiones();
  const M = [
    [
      "atajo|logistica",
      t("Atajo · regresión logística", "Shortcut · logistic regression"),
    ],
    [
      "atajo|random_forest",
      t("Atajo · random forest", "Shortcut · random forest"),
    ],
    [
      "textura|logistica",
      t("Textura · regresión logística", "Texture · logistic regression"),
    ],
    [
      "textura|random_forest",
      t("Textura · random forest", "Texture · random forest"),
    ],
  ];
  return (
    <>
      <p>
        {t(
          "Comparamos la capa 3 con métodos simples: un control del atajo (tamaño, brillo y contraste, sin mirar el hueso) y descriptores de textura (GLCM y LBP).",
          "We compared layer 3 with simple methods: a shortcut control (size, brightness and contrast, without looking at the bone) and texture descriptors (GLCM and LBP).",
        )}
      </p>
      <Tabla
        titulo={t("AUC-ROC de las líneas base", "Baseline ROC AUC")}
        cabecera={[t("Modelo", "Model"), ...REG3.map((r) => N[r])]}
        filas={[
          [
            t("Capa 3 (pipeline)", "Layer 3 (pipeline)"),
            ...REG3.map((r) => conIC(O.capa3[r].youden.auc_roc)),
          ],
          ...M.map(([k, et]) => [
            et,
            ...REG3.map(
              (r) =>
                `${conIC(O.lineas_base[`${r}|${k}`].auc)}; p ${num(O.lineas_base[`${r}|${k}`].p_delong)}`,
            ),
          ]),
        ]}
      />
      <p className="pie-tabla">
        {t(
          "p: prueba de DeLong pareada frente a la capa 3.",
          "p: paired DeLong test against layer 3.",
        )}
      </p>
      <Nota tipo="aviso" titulo={t("Atajo en cadera", "Hip shortcut")}>
        <p>
          {t(
            "Seis variables que no ven el hueso logran un AUC-ROC de 0,901 en cadera, sin diferencia significativa con el modelo profundo (p 0,053).",
            "Six variables that do not see the bone reach a ROC AUC of 0.901 for the hip, with no significant difference from the deep model (p 0.053).",
          )}
        </p>
      </Nota>
    </>
  );
}

function Especialistas() {
  const t = useT();
  const N = useRegiones();
  const V = useVeredicto();
  const L = O.literatura;
  const REF = {
    rodilla: t(
      "C28, seis radiólogos en radiografía de rodilla",
      "C28, six radiologists on knee radiographs",
    ),
    cadera: t(
      "C18, radiólogos y ortopedistas",
      "C18, radiologists and orthopedists",
    ),
    mandibula: t("C21, odontólogos", "C21, dentists"),
  };
  const fila = (r, m, f) => ({
    etiqueta: N[r],
    ...f,
    ref: L[r][m].ref,
    limite: L[r][m].limite,
    clase: "serie-a",
  });
  return (
    <>
      <p>
        {t(
          "Hipótesis del plan: la sensibilidad y la especificidad del modelo no son inferiores, con un margen de 0,05, a las de especialistas publicados. No inferior si el límite inferior del IC95 supera la referencia menos 0,05.",
          "Plan hypothesis: model sensitivity and specificity are not inferior, with a 0.05 margin, to those of published specialists. Non-inferior if the lower bound of the 95% CI exceeds the reference minus 0.05.",
        )}
      </p>
      <div className="dos-columnas">
        <Intervalos
          titulo={t("Sensibilidad", "Sensitivity")}
          filas={REG3.map((r) =>
            fila(r, "sensibilidad", O.capa3[r].youden.sensibilidad),
          )}
          leyenda={t(
            "Sensibilidad: línea continua = especialistas; discontinua = límite de no inferioridad.",
            "Sensitivity: solid line = specialists; dashed = non-inferiority limit.",
          )}
        />
        <Intervalos
          titulo={t("Especificidad", "Specificity")}
          filas={REG3.map((r) =>
            fila(r, "especificidad", O.capa3[r].youden.especificidad),
          )}
          leyenda={t(
            "Especificidad: línea continua = especialistas; discontinua = límite de no inferioridad.",
            "Specificity: solid line = specialists; dashed = non-inferiority limit.",
          )}
        />
      </div>
      <Tabla
        titulo={t("Veredictos", "Verdicts")}
        cabecera={[
          t("Región", "Region"),
          t("Referencia", "Reference"),
          t("Sensibilidad", "Sensitivity"),
          t("Especificidad", "Specificity"),
          t("Región", "Region"),
        ]}
        filas={REG3.map((r) => [
          N[r],
          REF[r],
          `${num(L[r].sensibilidad.ref)}: ${V(r === "cadera" ? L[r].sensibilidad.veredicto_wilson : L[r].sensibilidad.veredicto)}`,
          `${num(L[r].especificidad.ref)}: ${V(L[r].especificidad.veredicto)}`,
          V(L[r].region),
        ])}
      />
      <Nota titulo={t("Cómo leerlo", "How to read it")}>
        <p>
          {t(
            "Son valores publicados, no lectores que vieran nuestras radiografías: cambian la población, el estándar de referencia y la prevalencia. En cadera la sensibilidad (20/20) se reporta como no concluyente con el intervalo de Wilson. En mandíbula el veredicto de inferioridad es frágil. En rodilla la referencia (Xie et al., 2024) se agregó después de la prueba, en la enmienda 1 del plan: su versión de hallazgo frente a normal la calculamos de sus matrices de tres clases, y con la referencia anterior (columna) el veredicto también era no inferior. La lectura de especialistas propios está en pausa.",
            "These are published values, not readers who saw our radiographs: population, reference standard and prevalence differ. For the hip, sensitivity (20/20) is reported as inconclusive with the Wilson interval. For the mandible, the inferiority verdict is fragile. For the knee, the reference (Xie et al., 2024) was added after the test, in amendment 1 of the plan: we computed its finding-vs-normal version from its three-class matrices, and with the previous reference (spine) the verdict was also non-inferior. Reading by our own specialists is on hold.",
          )}
        </p>
      </Nota>
    </>
  );
}

function ValidacionCruzada() {
  const t = useT();
  const N = useRegiones();
  const E = R.oe2;
  return (
    <>
      <p>
        {t(
          "Resultados del OE2: validación cruzada agrupada de cinco pliegues, con las predicciones fuera de pliegue de cada modelo elegido. Con estos datos se eligieron los modelos y los umbrales.",
          "OE2 results: five-fold grouped cross-validation, with the out-of-fold predictions of each chosen model. These data were used to choose models and thresholds.",
        )}
      </p>
      <Tabla
        titulo={t("Validación cruzada", "Cross-validation")}
        cabecera={[
          t("Posición", "Position"),
          "n",
          t("Sensibilidad", "Sensitivity"),
          t("Especificidad", "Specificity"),
          t("Exactitud bal.", "Bal. accuracy"),
          "MCC",
          "AUC-ROC",
        ]}
        filas={[
          [
            t("Capa 1 (anomalía)", "Layer 1 (anomaly)"),
            E.capa1.n,
            num(E.capa1.sensibilidad),
            num(E.capa1.especificidad),
            num(E.capa1.exactitud_balanceada),
            num(E.capa1.mcc),
            num(E.capa1.auc_roc),
          ],
          [
            t("Capa 2 (región)", "Layer 2 (region)"),
            E.capa2.n,
            "—",
            "—",
            num(E.capa2.exactitud_balanceada),
            "—",
            "—",
          ],
          ...REG3.map((r) => [
            t(
              `Capa 3, ${N[r].toLowerCase()}`,
              `Layer 3, ${N[r].toLowerCase()}`,
            ),
            E[r].n,
            num(E[r].sensibilidad),
            num(E[r].especificidad),
            num(E[r].exactitud_balanceada),
            num(E[r].mcc),
            num(E[r].auc_roc),
          ]),
        ]}
      />
      <p>
        {t(
          "La prueba interna confirma las capas 1 y 2 y la discriminación de rodilla y cadera; la especificidad de cadera y de mandíbula queda por debajo de la validación cruzada.",
          "The internal test confirms layers 1 and 2 and the discrimination of knee and hip; hip and mandible specificity fall below cross-validation.",
        )}
      </p>
    </>
  );
}

export default function Resultados() {
  const t = useT();
  const [pestana, setPestana] = useState("resumen");
  const OPC = [
    ["resumen", t("Resumen", "Summary")],
    ["capas", t("Por capa", "By layer")],
    ["pap", t("Punta a punta", "End to end")],
    ["externa", t("Prueba externa", "External test")],
    ["robustez", t("Robustez y calibración", "Robustness and calibration")],
    ["base", t("Líneas base", "Baselines")],
    ["especialistas", t("Frente a especialistas", "Against specialists")],
    ["explicabilidad", t("Explicabilidad", "Explainability")],
    ["cv", t("Validación cruzada (OE2)", "Cross-validation (OE2)")],
  ];
  const PANELES = {
    resumen: Resumen,
    capas: PorCapa,
    pap: PuntaAPunta,
    externa: Externa,
    robustez: Robustez,
    base: LineasBase,
    especialistas: Especialistas,
    explicabilidad: Explicabilidad,
    cv: ValidacionCruzada,
  };
  return (
    <div className="pagina">
      <h1>{t("Resultados", "Results")}</h1>
      <Nota
        tipo="aviso"
        titulo={t("Resultados preliminares", "Preliminary results")}
      >
        <p>
          {t(
            "Son los resultados de prueba del objetivo específico 3 (actividades 2 a 8). La pestaña «Explicabilidad» es del objetivo 4. Falta la lectura de especialistas propios y el registro comparativo final, así que pueden cambiar en su presentación.",
            "These are the test results of specific objective 3 (activities 2 to 8). The Explainability tab belongs to objective 4. Reading by our own specialists and the final comparative record are still pending, so their presentation may change.",
          )}
        </p>
      </Nota>
      <p className="entrada">
        {t(
          "Prueba interna: 674 radiografías (627 válidas y 47 anomalías). Prueba externa: 264. IC95 por remuestreo agrupado (2 000 réplicas).",
          "Internal test: 674 radiographs (627 valid and 47 anomalies). External test: 264. 95% CI by grouped bootstrap (2,000 replicates).",
        )}
      </p>
      <Pestanas
        opciones={OPC}
        actual={pestana}
        onCambio={setPestana}
        etiqueta={t("Secciones de resultados", "Result sections")}
      />
      {OPC.map(([id]) => {
        const Panel = PANELES[id];
        return (
          <PanelPestana
            key={id}
            id={id}
            activo={pestana === id}
            onEncontrado={setPestana}
          >
            <Panel />
          </PanelPestana>
        );
      })}
    </div>
  );
}
