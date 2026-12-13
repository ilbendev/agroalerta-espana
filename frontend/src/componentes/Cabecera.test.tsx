import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { Cabecera } from './Cabecera'

afterEach(cleanup)

const acciones = { onEntrar: vi.fn(), onRegistro: vi.fn(), onSalir: vi.fn() }

test('firma la web y enseña las cifras', () => {
  render(<Cabecera sesionIniciada={false} cifras={{ estaciones: 50, helada: 15, calor: 0 }} {...acciones} />)

  expect(screen.getByRole('link', { name: /Hecha por Ilyas/ })).toBeTruthy()
  expect(screen.getByText('50')).toBeTruthy()
  expect(screen.getByText('con riesgo de helada')).toBeTruthy()
})

test('sin datos no enseña cifras', () => {
  render(<Cabecera sesionIniciada={false} cifras={{}} {...acciones} />)

  expect(screen.queryByText('estaciones')).toBeNull()
})

test('con sesión iniciada ofrece cerrarla', () => {
  render(<Cabecera sesionIniciada email="ana@agroalerta.es" cifras={{}} {...acciones} />)

  fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))

  expect(acciones.onSalir).toHaveBeenCalled()
  expect(screen.getByText('ana@agroalerta.es')).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Iniciar sesión' })).toBeNull()
})
