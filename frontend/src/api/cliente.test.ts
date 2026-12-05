import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { iniciarSesion, pedir } from './cliente'
import { useSesion } from './sesion'

afterEach(() => {
  cleanup()
  sessionStorage.clear()
  vi.unstubAllGlobals()
})

const responde = (cuerpo: unknown, estado = 200) => {
  const falso = vi.fn(async (_ruta: string, _opciones?: RequestInit) =>
    Response.json(cuerpo, { status: estado }),
  )
  vi.stubGlobal('fetch', falso)
  return falso
}

test('el inicio de sesión se envía como formulario', async () => {
  const falso = responde({ access_token: 'abc' })

  await expect(iniciarSesion('ana@example.com', 'x y&z')).resolves.toBe('abc')

  const [ruta, opciones] = falso.mock.calls[0]
  const cuerpo = opciones?.body as URLSearchParams
  expect(ruta).toBe('/api/auth/login')
  expect(cuerpo.get('username')).toBe('ana@example.com')
  expect(cuerpo.get('password')).toBe('x y&z')
})

test('usa el mensaje de la API y traduce los errores de validación', async () => {
  responde({ detail: 'Ya existe una cuenta con ese correo' }, 409)
  await expect(pedir('/x')).rejects.toThrow('Ya existe una cuenta con ese correo')

  responde({ detail: [{ msg: 'value is not a valid email' }] }, 422)
  await expect(pedir('/x')).rejects.toThrow('Revisa los datos del formulario')
})

test('las peticiones llevan el token y un 401 cierra la sesión', async () => {
  sessionStorage.setItem('agroalerta.token', 'abc')
  const falso = responde({ detail: 'Sesión no válida o caducada' }, 401)
  const { result } = renderHook(() => useSesion())

  await act(async () => {
    await expect(result.current.pedirConSesion('/usuarios/me')).rejects.toThrow()
  })

  expect(new Headers(falso.mock.calls[0][1]?.headers).get('Authorization')).toBe('Bearer abc')
  expect(result.current.token).toBeNull()
  expect(result.current.caducada).toBe(true)
  expect(sessionStorage.getItem('agroalerta.token')).toBeNull()
})
