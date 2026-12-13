import { useCallback, useEffect, useState } from 'react'

/** Navegación mínima con la History API: tres páginas no justifican una librería de rutas. */
export function useRuta() {
  const [ruta, setRuta] = useState(() => window.location.pathname)

  useEffect(() => {
    const alVolver = () => setRuta(window.location.pathname)
    window.addEventListener('popstate', alVolver)
    return () => window.removeEventListener('popstate', alVolver)
  }, [])

  /** Con `sustituir`, la página actual no queda en el historial. */
  const navegar = useCallback((destino: string, sustituir = false) => {
    window.history[sustituir ? 'replaceState' : 'pushState'](null, '', destino)
    setRuta(destino)
    window.scrollTo(0, 0)
  }, [])

  return { ruta, navegar }
}
