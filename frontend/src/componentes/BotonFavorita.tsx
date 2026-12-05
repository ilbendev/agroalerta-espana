import { useState } from 'react'
import { textoDeError } from '../api/cliente'

interface Props {
  favorita: boolean
  onCambiar: (favorita: boolean) => Promise<void>
}

export function BotonFavorita({ favorita, onCambiar }: Props) {
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState<string>()

  async function alternar() {
    setEnviando(true)
    setError(undefined)
    try {
      await onCambiar(!favorita)
    } catch (e) {
      setError(textoDeError(e))
    }
    setEnviando(false)
  }

  return (
    <>
      <button
        type="button"
        className="boton"
        aria-pressed={favorita}
        disabled={enviando}
        onClick={alternar}
      >
        {favorita ? '★ En favoritas' : '☆ Añadir a favoritas'}
      </button>
      {error && (
        <p className="aviso error" role="alert">
          {error}
        </p>
      )}
    </>
  )
}
