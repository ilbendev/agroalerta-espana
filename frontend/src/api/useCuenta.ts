import { useCallback, useEffect, useState } from 'react'
import { textoDeError } from './cliente'
import type { Sesion } from './sesion'
import type { Estacion, MisRiesgos, Umbrales, Usuario } from './tipos'

export interface DatosCuenta {
  usuario: Usuario
  favoritas: Estacion[]
  riesgos: MisRiesgos
}

/** Perfil, favoritas y riesgos de quien ha iniciado sesión. */
export function useCuenta({ token, pedirConSesion }: Sesion) {
  const [carga, setCarga] = useState<{ token: string; datos?: DatosCuenta; error?: string }>()
  const [version, setVersion] = useState(0)

  useEffect(() => {
    if (!token) return
    const control = new AbortController()
    const { signal } = control
    Promise.all([
      pedirConSesion<Usuario>('/usuarios/me', { signal }),
      pedirConSesion<Estacion[]>('/usuarios/me/favoritas', { signal }),
      pedirConSesion<MisRiesgos>('/usuarios/me/riesgos', { signal }),
    ])
      .then(([usuario, favoritas, riesgos]) =>
        setCarga({ token, datos: { usuario, favoritas, riesgos } }),
      )
      .catch((e: unknown) => {
        if (!signal.aborted) setCarga({ token, error: textoDeError(e) })
      })
    return () => control.abort()
  }, [token, version, pedirConSesion])

  const marcarFavorita = useCallback(
    async (codigo: string, favorita: boolean) => {
      await pedirConSesion(`/usuarios/me/favoritas/${codigo}`, {
        method: favorita ? 'PUT' : 'DELETE',
      })
      setVersion((v) => v + 1)
    },
    [pedirConSesion],
  )

  const guardarUmbrales = useCallback(
    async (umbrales: Umbrales) => {
      await pedirConSesion('/usuarios/me/umbrales', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(umbrales),
      })
      setVersion((v) => v + 1)
    },
    [pedirConSesion],
  )

  const refrescar = useCallback(() => setVersion((v) => v + 1), [])

  const crearEnlaceTelegram = useCallback(async () => {
    const { enlace } = await pedirConSesion<{ enlace: string }>('/usuarios/me/telegram', {
      method: 'POST',
    })
    return enlace
  }, [pedirConSesion])

  const desvincularTelegram = useCallback(async () => {
    await pedirConSesion('/usuarios/me/telegram', { method: 'DELETE' })
    refrescar()
  }, [pedirConSesion, refrescar])

  // Nunca se enseñan datos de una sesión distinta de la actual.
  const actual = token && carga?.token === token ? carga : undefined
  return {
    datos: actual?.datos,
    error: actual?.error,
    marcarFavorita,
    guardarUmbrales,
    telegram: {
      crearEnlace: crearEnlaceTelegram,
      desvincular: desvincularTelegram,
      refrescar,
    },
  }
}

export type Cuenta = ReturnType<typeof useCuenta>
