import { AUTOR } from '../lib/autor'
import type { Destacada } from '../lib/destacadas'
import { diaCorto, medida } from '../lib/formato'
import { useContador } from '../lib/useContador'
import { Logo } from './Logo'


const ICONOS: Record<string, string> = {
  neutra: 'M12 21s-7-6.1-7-11a7 7 0 1 1 14 0c0 4.9-7 11-7 11Zm0-8.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z',
  frio: 'M12 2v20M4 7l16 10M20 7 4 17M9 3.5 12 6l3-2.5M9 20.5 12 18l3 2.5',
  calido: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6 19 19M5 19l1.4-1.4M17.6 6.4 19 5',
}

function Cifra({ valor, etiqueta, tono }: { valor: number; etiqueta: string; tono: string }) {
  const mostrado = useContador(valor)
  return (
    <li className={`cifra ${tono}`}>
      <svg className="cifra-icono" viewBox="0 0 24 24" aria-hidden="true">
        <path d={ICONOS[tono]} />
      </svg>
      <strong>{mostrado}</strong>
      <span>{etiqueta}</span>
    </li>
  )
}

export interface Cifras {
  estaciones?: number
  helada?: number
  calor?: number
}

interface Props {
  email?: string
  sesionIniciada: boolean
  cifras: Cifras
  onEntrar: () => void
  onRegistro: () => void
  onSalir: () => void
  /** Estaciones con la temperatura más extrema, para el panel de la derecha. */
  panel?: { tipo: 'helada' | 'calor'; zona: string; lista: Destacada[] }
  onVer?: (codigo: string) => void
}

export function Cabecera({
  email,
  sesionIniciada,
  cifras,
  onEntrar,
  onRegistro,
  onSalir,
  panel,
  onVer,
}: Props) {
  return (
    <header className="cabecera">
      <div className="orbe orbe-1" aria-hidden="true" />
      <div className="orbe orbe-2" aria-hidden="true" />
      <div className="orbe orbe-3" aria-hidden="true" />
      <div className="contenedor">
        <div className="barra">
          <a className="marca" href="#" aria-label="AgroAlerta España, inicio">
            <Logo tamano={42} />
            <span>
              AgroAlerta <b>España</b>
            </span>
          </a>
          <nav className="botones">
            {sesionIniciada ? (
              <>
                <span className="usuario">{email}</span>
                <button type="button" className="boton" onClick={onSalir}>
                  Cerrar sesión
                </button>
              </>
            ) : (
              <>
                <button type="button" className="boton" onClick={onEntrar}>
                  Iniciar sesión
                </button>
                <button type="button" className="boton destacado" onClick={onRegistro}>
                  Crear cuenta
                </button>
              </>
            )}
          </nav>
        </div>

        <div className={`heroe ${panel?.lista.length ? 'con-panel' : ''}`}>
        <div className="portada">
          <a
            className="autor"
            href={AUTOR.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={`Hecha por ${AUTOR.completo}, ver su GitHub`}
          >
            <span className="autor-avatar" aria-hidden="true">
              IB
            </span>
            <span className="autor-texto">
              <span className="autor-rol">Hecha por </span>
              <span className="autor-nombre">{AUTOR.completo}</span>
            </span>
            <svg className="autor-github" viewBox="0 0 16 16" aria-hidden="true">
              <path d="M8 0a8 8 0 0 0-2.53 15.590c.4.070.550-.170.550-.380l-.010-1.490c-2.230.480-2.700-1.070-2.700-1.070-.360-.920-.890-1.170-.890-1.170-.730-.5.060-.490.060-.490.800.060 1.230.830 1.230.830.720 1.220 1.870.870 2.330.660.070-.520.280-.870.5-1.070-1.780-.200-3.640-.890-3.640-3.950 0-.870.310-1.590.820-2.150-.080-.200-.360-1.020.080-2.120 0 0 .670-.210 2.200.820a7.600 7.600 0 0 1 4 0c1.530-1.040 2.200-.820 2.200-.820.440 1.100.160 1.920.080 2.120.510.560.820 1.270.820 2.150 0 3.070-1.870 3.750-3.650 3.950.290.250.540.730.540 1.480l-.010 2.200c0 .210.150.460.550.380A8 8 0 0 0 8 0Z" />
            </svg>
          </a>
          <h1>
            Anticípate a las <span className="frio">heladas</span> y al <span className="calido">calor</span>
          </h1>
          <p className="subtitulo">
            Datos agroclimáticos y avisos de heladas y calor en toda España
          </p>
          <div className="llamadas">
            <a className="boton principal grande" href="#mapa">
              Ver el mapa <span className="flecha" aria-hidden="true">→</span>
            </a>
            <a className="boton grande" href="#detalle">
              Consultar una estación
            </a>
          </div>
          {cifras.estaciones !== undefined && (
            <ul className="cifras">
              <Cifra valor={cifras.estaciones} etiqueta="estaciones" tono="neutra" />
              {cifras.helada !== undefined && (
                <Cifra valor={cifras.helada} etiqueta="con riesgo de helada" tono="frio" />
              )}
              {cifras.calor !== undefined && (
                <Cifra valor={cifras.calor} etiqueta="con riesgo de calor" tono="calido" />
              )}
            </ul>
          )}
        </div>

        {panel && panel.lista.length > 0 && (
          <section className={`panel-extremos ${panel.tipo}`} aria-label="Previsión destacada">
            <p className="panel-rotulo">
              <span className="chispa" aria-hidden="true" />
              Esta semana · {panel.zona}
            </p>
            <h2>{panel.tipo === 'helada' ? 'Las noches más frías' : 'Los días más calurosos'}</h2>
            <ol>
              {panel.lista.map((d) => (
                <li key={d.codigo}>
                  <button type="button" onClick={() => onVer?.(d.codigo)}>
                    <span className="panel-lugar">
                      <b>{d.paraje}</b>
                      <small>
                        {d.provincia} · {diaCorto(d.fecha)}
                      </small>
                    </span>
                    <span className="panel-grados">{medida(d.temperatura, '°C')}</span>
                  </button>
                </li>
              ))}
            </ol>
          </section>
        )}
        </div>
      </div>
      <svg className="ola" viewBox="0 0 1440 70" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 38C200 78 420 6 720 32s520 44 720-10V70H0z" />
      </svg>
    </header>
  )
}
