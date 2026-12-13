import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Asistente } from './Asistente'

afterEach(cleanup)

test('sin sesión anuncia el asistente pero no pide ninguna clave', () => {
  render(<Asistente onRegistro={() => {}} />)

  expect(screen.getByRole('heading', { name: 'Asistente con IA' })).toBeTruthy()
  expect(screen.queryByLabelText('Tu clave de API')).toBeNull()
})

test('envía la clave en una cabecera, no en el cuerpo, y no la guarda', async () => {
  const pedir = vi.fn().mockResolvedValue({
    respuesta: 'Hay riesgo en Cieza.',
    tokens_entrada: 10,
    tokens_salida: 5,
  })
  render(<Asistente onRegistro={() => {}} pedirConSesion={pedir} />)

  fireEvent.change(screen.getByLabelText('Tu clave de API'), {
    target: { value: 'sk-ant-de-prueba-123' },
  })
  fireEvent.change(screen.getByLabelText('Pregunta'), { target: { value: '¿Hay heladas?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

  expect(await screen.findByText('Hay riesgo en Cieza.')).toBeTruthy()
  const [ruta, opciones] = pedir.mock.calls[0]
  expect(ruta).toBe('/asistente')
  expect(opciones.headers['X-Clave-IA']).toBe('sk-ant-de-prueba-123')
  expect(opciones.body).not.toContain('sk-ant')
  expect(JSON.stringify([localStorage, sessionStorage])).not.toContain('sk-ant')
})

test('con otro proveedor borra la clave anterior y usa su modelo', async () => {
  const pedir = vi.fn(async (ruta: string) =>
    ruta === '/asistente/modelos'
      ? { modelos: ['modelo-a', 'modelo-b'] }
      : { respuesta: 'Sin heladas.', tokens_entrada: 1, tokens_salida: 1 },
  )
  render(<Asistente onRegistro={() => {}} pedirConSesion={pedir as never} />)
  const clave = () => screen.getByLabelText('Tu clave de API') as HTMLInputElement

  fireEvent.change(clave(), { target: { value: 'sk-ant-de-prueba-123' } })
  fireEvent.change(screen.getByLabelText('Proveedor de IA'), { target: { value: 'openai' } })
  expect(clave().value).toBe('')

  fireEvent.change(clave(), { target: { value: 'sk-openai-de-prueba' } })
  fireEvent.click(screen.getByRole('button', { name: 'Ver modelos' }))
  await screen.findByRole('option', { name: 'modelo-b' })
  fireEvent.change(screen.getByLabelText('Modelo'), { target: { value: 'modelo-b' } })
  fireEvent.change(screen.getByLabelText('Pregunta'), { target: { value: '¿Hay heladas?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

  expect(await screen.findByText('Sin heladas.')).toBeTruthy()
  const [, opciones] = pedir.mock.calls[1] as unknown as [string, RequestInit]
  expect(JSON.parse(opciones.body as string)).toEqual({
    pregunta: '¿Hay heladas?',
    proveedor: 'openai',
    modelo: 'modelo-b',
  })
})
