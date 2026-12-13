import { useEffect, type MouseEvent } from 'react'
import { FormularioAcceso, type ModoAcceso } from './FormularioAcceso'
import { Logo } from './Logo'

interface Props {
  modo: ModoAcceso
  caducada: boolean
  onEnviar: (email: string, contrasena: string) => Promise<void>
  onNavegar: (destino: string) => void
}

const VENTAJAS = [
  'Guarda tus estaciones favoritas',
  'Elige a qué temperatura quieres el aviso',
  'Recibe las alertas en Telegram',
  'Pregunta al asistente con tu propia clave',
]

export function PaginaAcceso({ modo, caducada, onEnviar, onNavegar }: Props) {
  const registro = modo === 'registro'

  useEffect(() => {
    const anterior = document.title
    document.title = `${registro ? 'Crear cuenta' : 'Iniciar sesión'} · AgroAlerta España`
    return () => {
      document.title = anterior
    }
  }, [registro])

  /** Enlaces de verdad (se pueden abrir en otra pestaña) que no recargan la página. */
  const ir = (destino: string) => (evento: MouseEvent) => {
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey) return
    evento.preventDefault()
    onNavegar(destino)
  }

  return (
    <div className="pagina-acceso">
      <aside className="acceso-marca">
        <a className="marca" href="/" onClick={ir('/')}>
          <Logo tamano={42} />
          <span>
            AgroAlerta <b>España</b>
          </span>
        </a>
        <div>
          <p className="acceso-lema">Anticípate a las heladas y al calor</p>
          <ul className="ventajas">
            {VENTAJAS.map((ventaja) => (
              <li key={ventaja}>{ventaja}</li>
            ))}
          </ul>
        </div>
      </aside>

      <main className="acceso-formulario">
        <div className="acceso-caja">
          <a className="volver" href="/" onClick={ir('/')}>
            ← Volver al mapa
          </a>
          <h1>{registro ? 'Crear cuenta' : 'Iniciar sesión'}</h1>
          <p className="nota">
            {registro ? 'Es gratis y solo pide un correo.' : 'Qué bien verte de nuevo.'}
          </p>
          {caducada && !registro && (
            <p className="aviso error" role="alert">
              Tu sesión ha caducado. Vuelve a iniciar sesión.
            </p>
          )}
          {/* La clave vacía el formulario al cambiar entre entrar y crear cuenta. */}
          <FormularioAcceso key={modo} modo={modo} onEnviar={onEnviar} />
          <p className="cambio">
            {registro ? '¿Ya tienes cuenta? ' : '¿No tienes cuenta? '}
            <a
              href={registro ? '/iniciar-sesion' : '/registro'}
              onClick={ir(registro ? '/iniciar-sesion' : '/registro')}
            >
              {registro ? 'Iniciar sesión' : 'Crear cuenta'}
            </a>
          </p>
        </div>
      </main>
    </div>
  )
}
