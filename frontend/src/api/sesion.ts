import { useCallback, useState } from 'react'
import { ErrorApi, iniciarSesion, pedir, registrar } from './cliente'

// sessionStorage: la sesión aguanta una recarga y se borra al cerrar la pestaña.
const CLAVE = 'agroalerta.token'

export function useSesion() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(CLAVE))
  const [caducada, setCaducada] = useState(false)

  const guardar = useCallback((nuevo: string | null) => {
    if (nuevo) sessionStorage.setItem(CLAVE, nuevo)
    else sessionStorage.removeItem(CLAVE)
    setToken(nuevo)
  }, [])

  const entrar = useCallback(
    async (email: string, contrasena: string) => {
      guardar(await iniciarSesion(email, contrasena))
      setCaducada(false)
    },
    [guardar],
  )

  const crearCuenta = useCallback(
    async (email: string, contrasena: string) => {
      await registrar(email, contrasena)
      await entrar(email, contrasena)
    },
    [entrar],
  )

  const salir = useCallback(() => {
    guardar(null)
    setCaducada(false)
  }, [guardar])

  /** Petición con el token. Un 401 aquí significa que la sesión ya no vale. */
  const pedirConSesion = useCallback(
    async <T>(ruta: string, opciones: RequestInit = {}): Promise<T> => {
      const cabeceras = new Headers(opciones.headers)
      cabeceras.set('Authorization', `Bearer ${token}`)
      try {
        return await pedir<T>(ruta, { ...opciones, headers: cabeceras })
      } catch (e) {
        // Se comprueba el token para que una respuesta atrasada no cierre una sesión nueva.
        if (e instanceof ErrorApi && e.estado === 401 && sessionStorage.getItem(CLAVE) === token) {
          guardar(null)
          setCaducada(true)
        }
        throw e
      }
    },
    [token, guardar],
  )

  return { token, caducada, entrar, crearCuenta, salir, pedirConSesion }
}

export type Sesion = ReturnType<typeof useSesion>
