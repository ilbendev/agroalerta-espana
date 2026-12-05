import { useEffect, useState } from 'react'

interface Respuesta<T> {
  ruta: string
  datos?: T
  error?: string
}

/** Pide `ruta` a la API y vuelve a hacerlo cuando cambia. */
export function useDatos<T>(ruta: string) {
  const [respuesta, setRespuesta] = useState<Respuesta<T>>()

  useEffect(() => {
    const control = new AbortController()
    fetch(`/api${ruta}`, { signal: control.signal })
      .then(async (r) => {
        if (!r.ok) throw new Error(`La API respondió con un error ${r.status}`)
        setRespuesta({ ruta, datos: (await r.json()) as T })
      })
      .catch((e: unknown) => {
        if (control.signal.aborted) return
        const error = e instanceof Error ? e.message : 'No se pudo conectar con la API'
        setRespuesta({ ruta, error })
      })
    return () => control.abort()
  }, [ruta])

  // Mientras llega la respuesta nueva no se enseñan los datos de la anterior.
  const actual = respuesta?.ruta === ruta ? respuesta : undefined
  return { datos: actual?.datos, error: actual?.error, cargando: actual === undefined }
}
