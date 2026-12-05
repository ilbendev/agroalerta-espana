import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Asistente } from './Asistente'

afterEach(cleanup)

test('sin sesión anuncia el asistente pero no pide ninguna clave', () => {
  render(<Asistente />)

  expect(screen.getByRole('heading', { name: 'Asistente con IA' })).toBeTruthy()
  expect(screen.queryByLabelText('Tu clave de Anthropic')).toBeNull()
})

test('envía la clave en una cabecera, no en el cuerpo, y no la guarda', async () => {
  const pedir = vi.fn().mockResolvedValue({
    respuesta: 'Hay riesgo en Cieza.',
    tokens_entrada: 10,
    tokens_salida: 5,
  })
  render(<Asistente pedirConSesion={pedir} />)

  fireEvent.change(screen.getByLabelText('Tu clave de Anthropic'), {
    target: { value: 'sk-ant-de-prueba-123' },
  })
  fireEvent.change(screen.getByLabelText('Pregunta'), { target: { value: '¿Hay heladas?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

  expect(await screen.findByText('Hay riesgo en Cieza.')).toBeTruthy()
  const [ruta, opciones] = pedir.mock.calls[0]
  expect(ruta).toBe('/asistente')
  expect(opciones.headers['X-Clave-Anthropic']).toBe('sk-ant-de-prueba-123')
  expect(opciones.body).not.toContain('sk-ant')
  expect(JSON.stringify([localStorage, sessionStorage])).not.toContain('sk-ant')
})
