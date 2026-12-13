import { useEffect, useState } from 'react'

/** A partir de estos píxeles la cabecera ya no se ve y conviene un atajo. */
const UMBRAL = 500

export function BotonArriba() {
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    const revisar = () => setVisible(window.scrollY > UMBRAL)
    revisar()
    // passive: avisa de que no se va a frenar el scroll.
    window.addEventListener('scroll', revisar, { passive: true })
    return () => window.removeEventListener('scroll', revisar)
  }, [])

  if (!visible) return null

  return (
    <button
      type="button"
      className="boton-arriba"
      aria-label="Subir arriba"
      title="Subir arriba"
      // La suavidad la decide el CSS, que la quita si se pide menos movimiento.
      onClick={() => window.scrollTo({ top: 0 })}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 19V5m-7 7 7-7 7 7" />
      </svg>
    </button>
  )
}
