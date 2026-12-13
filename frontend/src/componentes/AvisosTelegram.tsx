import { useState } from 'react'
import { textoDeError } from '../api/cliente'

export interface AccionesTelegram {
  crearEnlace: () => Promise<string>
  desvincular: () => Promise<void>
  refrescar: () => void
}

interface Props extends AccionesTelegram {
  vinculado: boolean
}

export function AvisosTelegram({ vinculado, crearEnlace, desvincular, refrescar }: Props) {
  const [enlace, setEnlace] = useState<string>()
  const [error, setError] = useState<string>()
  const [enviando, setEnviando] = useState(false)
  const [comprobado, setComprobado] = useState(false)

  async function intentar(accion: () => Promise<void>) {
    setEnviando(true)
    setError(undefined)
    try {
      await accion()
    } catch (e) {
      setError(textoDeError(e))
    }
    setEnviando(false)
  }

  return (
    <div>
      <h3>Avisos por Telegram</h3>
      {/* Las claves evitan que un botón herede el foco de otro al cambiar de estado. */}
      {vinculado ? (
        <div key="conectado">
          <p>Conectado. Recibirás los riesgos nuevos de tus estaciones favoritas.</p>
          <button
            type="button"
            className="boton"
            disabled={enviando}
            onClick={() =>
              intentar(async () => {
                setEnlace(undefined)
                await desvincular()
              })
            }
          >
            Desconectar Telegram
          </button>
        </div>
      ) : enlace ? (
        <div key="enlace">
          <p>
            <a href={enlace} target="_blank" rel="noopener noreferrer">
              Abrir Telegram
            </a>{' '}
            y pulsar «Iniciar». El enlace vale 15 minutos y una sola vez.
          </p>
          <button
            type="button"
            className="boton"
            onClick={() => {
              setComprobado(true)
              refrescar()
            }}
          >
            Ya lo he hecho
          </button>
          {comprobado && (
            <p className="nota" role="status">
              Todavía no consta la conexión. Comprueba que has pulsado «Iniciar» en Telegram, espera
              unos segundos y vuelve a probar.
            </p>
          )}
        </div>
      ) : (
        <button
          key="conectar"
          type="button"
          className="boton"
          disabled={enviando}
          onClick={() =>
            intentar(async () => {
              setComprobado(false)
              setEnlace(await crearEnlace())
            })
          }
        >
          Conectar Telegram
        </button>
      )}
      {error && (
        <p className="aviso error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
