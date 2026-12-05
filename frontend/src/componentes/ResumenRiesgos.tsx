import type { Riesgos } from '../api/tipos'
import { diaCorto, fechaYHora, medida } from '../lib/formato'

const TITULOS = { helada: '❄️ Heladas', calor: '🔥 Calor' }

interface Props {
  riesgos: Riesgos
  onSeleccionar: (codigo: string) => void
}

export function ResumenRiesgos({ riesgos, onSeleccionar }: Props) {
  const { tipo, umbral, estaciones, desde, hasta } = riesgos
  const condicion = tipo === 'helada' ? 'mínimas de' : 'máximas de'
  const limite = `${medida(umbral, '°C')} o ${tipo === 'helada' ? 'menos' : 'más'}`

  return (
    <section className="tarjeta">
      <h2>{TITULOS[tipo]}</h2>
      <p className="nota">
        Del {diaCorto(desde)} al {diaCorto(hasta)}, {condicion} {limite}.
      </p>
      {riesgos.actualizada_en === null ? (
        <p className="aviso">No hay previsión guardada para estos días.</p>
      ) : estaciones.length === 0 ? (
        <p>Ninguna estación tiene este riesgo en la previsión.</p>
      ) : (
        <>
          <p>
            <strong>{estaciones.length}</strong>{' '}
            {estaciones.length === 1 ? 'estación en riesgo' : 'estaciones en riesgo'}
          </p>
          <ul className="lista-riesgos">
            {estaciones.map((e) => (
              <li key={e.codigo}>
                <button type="button" onClick={() => onSeleccionar(e.codigo)}>
                  <span>
                    {e.paraje} <span className="nota">({e.municipio})</span>
                  </span>
                  <span className="nota">
                    {e.dias
                      .map((d) => `${diaCorto(d.fecha)}: ${medida(d.temperatura, '°C')}`)
                      .join(' · ')}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
      <p className="credito">
        {riesgos.fuente}
        {riesgos.actualizada_en && `. Actualizada el ${fechaYHora(riesgos.actualizada_en)}`}
      </p>
    </section>
  )
}
