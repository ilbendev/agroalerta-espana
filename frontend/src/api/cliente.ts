export class ErrorApi extends Error {
  estado: number

  constructor(estado: number, mensaje: string) {
    super(mensaje)
    this.estado = estado
  }
}

async function mensajeDe(respuesta: Response): Promise<string> {
  try {
    const { detail } = (await respuesta.json()) as { detail?: unknown }
    // Los errores propios de la API son texto en español; los de validación, una lista.
    if (typeof detail === 'string') return detail
  } catch {
    // La respuesta no era JSON.
  }
  if (respuesta.status === 422) return 'Revisa los datos del formulario'
  return `La API respondió con un error ${respuesta.status}`
}

/** Llama a la API y lanza ErrorApi si la respuesta no es correcta. */
export async function pedir<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  let respuesta: Response
  try {
    respuesta = await fetch(`/api${ruta}`, opciones)
  } catch (e) {
    if (opciones.signal?.aborted) throw e
    throw new ErrorApi(0, 'No se pudo conectar con la API')
  }
  if (!respuesta.ok) throw new ErrorApi(respuesta.status, await mensajeDe(respuesta))
  return (respuesta.status === 204 ? undefined : await respuesta.json()) as T
}

export const textoDeError = (e: unknown) =>
  e instanceof Error ? e.message : 'Ha ocurrido un error'

export function registrar(email: string, contrasena: string) {
  return pedir<unknown>('/auth/registro', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, contrasena }),
  })
}

/** El inicio de sesión va como formulario; `username` es el correo. */
export async function iniciarSesion(email: string, contrasena: string): Promise<string> {
  const { access_token } = await pedir<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password: contrasena }),
  })
  return access_token
}
