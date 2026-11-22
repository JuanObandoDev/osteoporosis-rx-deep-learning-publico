import { useT } from '../idioma.jsx'
import { useRegiones } from './Graficos.jsx'

const vistas = (t) => [
  { id: null, nombre: t('Solo la radiografía', 'Radiograph only') },
  { id: 'gradcam', nombre: t('Mapa de calor', 'Heat map'), metodo: t('Grad-CAM, preliminar', 'Grad-CAM, preliminary') },
]

function Leyenda({ hallazgo }) {
  const t = useT()
  return (
    <div className="leyenda">
      <p>{hallazgo
        ? t('Muestra las zonas que más empujaron al modelo hacia «hallazgo».', 'Shows the areas that pushed the model most towards "finding".')
        : t('Muestra las zonas que más empujaron al modelo hacia «sin hallazgo».', 'Shows the areas that pushed the model most towards "no finding".')}</p>
      <div className="escala-calor" aria-hidden="true" />
      <div className="escala-textos"><span>{t('Menos influencia', 'Less influence')}</span><span>{t('Más influencia', 'More influence')}</span></div>
      <p className="nota-umbral">{t('Vista preliminar y sin validar: indica dónde miró el modelo, no dónde está una lesión. Que estas zonas tengan sentido clínico se evalúa en el objetivo específico 4. Si el calor cae fuera del hueso, el modelo pudo apoyarse en algo que no es anatomía.',
        'Preliminary, unvalidated view: it shows where the model looked, not where a lesion is. Whether these areas make clinical sense is evaluated in specific objective 4. If the heat falls outside the bone, the model may have relied on something that is not anatomy.')}</p>
    </div>
  )
}

// Mandíbula: el modelo detecta la región y busca lesiones, pero se entrenó con muchas más panorámicas con lesión que
// normales (corpus v3: 502 frente a 43), y en las pruebas reconoce pocas normales. Cifras de corpus/v3 y resultados/oe3.
function SesgoMandibula() {
  const t = useT()
  const con = 502, sin = 43
  return (
    <div className="sesgo" role="note">
      <h3>{t('Tómalo con mucha cautela: resultado variable y sesgado', 'Take it with great caution: variable and biased result')}</h3>
      <p>{t('El modelo sí reconoce la mandíbula y busca lesiones, pero aprendió con muchas más panorámicas con lesión que normales, así que tiende a ver lesiones donde no las hay.',
        'The model does recognize the mandible and looks for lesions, but it learned from many more panoramics with lesions than normal ones, so it tends to see lesions where there are none.')}</p>
      <div className="balance" role="img" aria-label={t(`Entrenamiento: ${con} con lesión y ${sin} normales`, `Training: ${con} with lesion and ${sin} normal`)}>
        <span className="con" style={{ width: `${(100 * con) / (con + sin)}%` }} />
        <span className="sin" style={{ width: `${(100 * sin) / (con + sin)}%` }} />
      </div>
      <div className="balance-textos"><span>{t(`${con} con lesión`, `${con} with lesion`)}</span><span>{t(`${sin} normales`, `${sin} normal`)}</span></div>
      <p style={{ marginTop: '.55rem' }}>{t('En la prueba reconoció como normales 5 de 10 panorámicas sanas, y en la prueba externa 1 de 5. Con tan pocas normales, sus cifras cambian mucho de una muestra a otra.',
        'In the test it recognized 5 of 10 healthy panoramics as normal, and 1 of 5 in the external test. With so few normal cases, its figures change a lot from one sample to another.')}</p>
    </div>
  )
}

function Aviso({ titulo, children, onReiniciar }) {
  const t = useT()
  return (
    <section aria-live="polite">
      <h2>{titulo}</h2>
      <p>{children}</p>
      <button className="boton" type="button" onClick={onReiniciar}>{t('Subir otra radiografía', 'Upload another radiograph')}</button>
    </section>
  )
}

export default function Resultado({ respuesta, hayImagen, mapa, opacidad, onMapa, onOpacidad, onReiniciar }) {
  const t = useT()
  const REGIONES = useRegiones()
  const VISTAS = vistas(t)
  if (respuesta.estado === 'no_radiografia') {
    return (
      <Aviso titulo={t('Esta imagen no parece una radiografía', 'This image does not look like a radiograph')} onReiniciar={onReiniciar}>
        {t('Sube una radiografía de rodilla, cadera o mandíbula en escala de grises (JPG, PNG o DICOM). Las fotos y otras imágenes no se pueden analizar.', 'Upload a grayscale knee, hip or mandible radiograph (JPG, PNG or DICOM). Photos and other images cannot be analyzed.')}
      </Aviso>
    )
  }
  if (respuesta.estado === 'anomalia') {
    return (
      <Aviso titulo={t('Esta radiografía no se puede analizar', 'This radiograph cannot be analyzed')} onReiniciar={onReiniciar}>
        {t('Parece ser de una persona menor de edad o mostrar una prótesis o material de osteosíntesis. El estudio solo analiza radiografías de adultos sin esos elementos.', 'It seems to belong to a minor or to show a prosthesis or osteosynthesis material. The study only analyzes radiographs of adults without those elements.')}
      </Aviso>
    )
  }
  if (respuesta.estado === 'region_no_disponible') {
    return (
      <Aviso titulo={t('Esta región todavía no está disponible', 'This region is not available yet')} onReiniciar={onReiniciar}>
        {t('Por ahora solo se analizan radiografías de rodilla, cadera y mandíbula.', 'For now only knee, hip and mandible radiographs are analyzed.')}
      </Aviso>
    )
  }

  const { region, hallazgo, puntaje, nivel } = respuesta
  const cerca = nivel === 'cerca_del_limite'
  return (
    <section aria-live="polite">
      <p className="region">{REGIONES[region]}</p>
      <h2 className={hallazgo ? 'tono-hallazgo' : 'tono-normal'}>
        {hallazgo ? t('Se detectó un hallazgo asociado a osteoporosis', 'A finding associated with osteoporosis was detected') : t('No se detectó un hallazgo asociado a osteoporosis', 'No finding associated with osteoporosis was detected')}
      </h2>
      <p className={`nivel${cerca ? ' nivel-cerca' : ''}`}>
        {cerca ? t('Cerca del límite: el modelo no está seguro de este resultado.', 'Close to the limit: the model is not sure about this result.') : t('Resultado claro.', 'Clear result.')}
      </p>

      {region === 'mandibula' && <SesgoMandibula />}

      <div className="puntaje">
        <div className="escala-neutra" role="img" aria-label={puntaje >= 0.5 ? t(`El resultado quedó del lado de hallazgo${cerca ? ', cerca del límite' : ''}.`, `The result fell on the finding side${cerca ? ', close to the limit' : ''}.`) : t(`El resultado quedó del lado sin hallazgo${cerca ? ', cerca del límite' : ''}.`, `The result fell on the no-finding side${cerca ? ', close to the limit' : ''}.`)}>
          <span className="linea-limite" />
          <span className="marcador" style={{ left: `${Math.min(Math.max(puntaje, 0), 1) * 100}%` }} />
        </div>
        <div className="escala-textos"><span>{t('Sin hallazgo', 'No finding')}</span><span>{t('Límite', 'Limit')}</span><span>{t('Hallazgo', 'Finding')}</span></div>
        <p className="nota-umbral">{t('La marca muestra de qué lado del límite del modelo quedó la radiografía y qué tan cerca está de él. No es una probabilidad.', 'The mark shows which side of the model limit the radiograph fell on and how close it is. It is not a probability.')}</p>
      </div>

      {!hayImagen && region === 'mandibula' && (
        <p className="nota-umbral">{t('Esta región todavía no tiene mapa de calor.', 'This region does not have a heat map yet.')}</p>
      )}

      {hayImagen && (
        <div className="mapas">
          <div className="vistas" role="group" aria-label={t('Qué ver sobre la radiografía', 'What to see on the radiograph')}>
            {VISTAS.map((v) => (
              <button key={v.nombre} type="button" aria-pressed={mapa === v.id} onClick={() => onMapa(v.id)}>
                {v.nombre}
                {v.metodo && <small>{v.metodo}</small>}
              </button>
            ))}
          </div>
          {mapa && (
            <>
              <Leyenda hallazgo={hallazgo} />
              <label className="control">
                {t('Intensidad del mapa', 'Map intensity')}
                <input type="range" min="0.1" max="1" step="0.05" value={opacidad} onChange={(e) => onOpacidad(Number(e.target.value))} />
              </label>
            </>
          )}
        </div>
      )}

      <p>{t('Comparte este resultado con un profesional de la salud. Solo esa persona puede darte un diagnóstico.', 'Share this result with a health professional. Only they can give you a diagnosis.')}</p>
      <button className="boton" type="button" onClick={onReiniciar}>{t('Subir otra radiografía', 'Upload another radiograph')}</button>
    </section>
  )
}
