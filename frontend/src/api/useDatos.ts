import { useEffect, useState } from 'react'
import { pedir, textoDeError } from './cliente'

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
    pedir<T>(ruta, { signal: control.signal })
      .then((datos) => setRespuesta({ ruta, datos }))
      .catch((e: unknown) => {
        if (!control.signal.aborted) setRespuesta({ ruta, error: textoDeError(e) })
      })
    return () => control.abort()
  }, [ruta])

  // Mientras llega la respuesta nueva no se enseñan los datos de la anterior.
  const actual = respuesta?.ruta === ruta ? respuesta : undefined
  return { datos: actual?.datos, error: actual?.error, cargando: actual === undefined }
}
