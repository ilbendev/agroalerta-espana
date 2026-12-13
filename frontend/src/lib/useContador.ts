import { useEffect, useState } from 'react'

function sinAnimacion(): boolean {
  // Sin matchMedia (tests) o con movimiento reducido no se anima.
  return (
    typeof window.matchMedia !== 'function' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

/** Sube de 0 hasta `objetivo` con una curva suave. */
export function useContador(objetivo: number, milisegundos = 1000): number {
  const [valor, setValor] = useState(0)
  const reducido = sinAnimacion()

  useEffect(() => {
    if (reducido) return
    const inicio = performance.now()
    let marco = 0
    const paso = (ahora: number) => {
      const avance = Math.min(1, (ahora - inicio) / milisegundos)
      setValor(Math.round(objetivo * (1 - (1 - avance) ** 3)))
      if (avance < 1) marco = requestAnimationFrame(paso)
    }
    marco = requestAnimationFrame(paso)
    return () => cancelAnimationFrame(marco)
  }, [objetivo, milisegundos, reducido])

  return reducido ? objetivo : valor
}
