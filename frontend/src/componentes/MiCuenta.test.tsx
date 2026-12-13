import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import type { Riesgos, TipoRiesgo } from '../api/tipos'
import { rutaPrevision } from '../lib/rutas'
import { MiCuenta } from './MiCuenta'

afterEach(cleanup)

const telegram = { crearEnlace: vi.fn(), desvincular: vi.fn(), refrescar: vi.fn() }

const vacio = (tipo: TipoRiesgo): Riesgos => ({
  tipo,
  umbral: 2,
  desde: '2026-12-05',
  hasta: '2026-12-11',
  fuente: 'prueba',
  actualizada_en: null,
  estaciones: [],
})

const datos = {
  usuario: {
    id: 1,
    email: 'ana@example.com',
    creado_en: '2026-12-05T10:00:00Z',
    umbral_helada: 4,
    umbral_calor: null,
    telegram_vinculado: false,
  },
  favoritas: [],
  riesgos: { helada: vacio('helada'), calor: vacio('calor') },
}

test('sin favoritas lo explica en vez de decir que falta la previsión', () => {
  render(<MiCuenta
      datos={datos}
      onGuardarUmbrales={vi.fn()}
      onSeleccionar={vi.fn()}
      telegram={telegram}
    />)

  expect(screen.getByText(/Todavía no tienes favoritas/)).toBeTruthy()
  expect(screen.queryByText(/No hay previsión guardada/)).toBeNull()
})

test('guarda los dos umbrales, con null para el que se deja vacío', async () => {
  const guardar = vi.fn(async () => {})
  render(<MiCuenta
      datos={datos}
      onGuardarUmbrales={guardar}
      onSeleccionar={vi.fn()}
      telegram={telegram}
    />)

  fireEvent.change(screen.getByLabelText(/Helada/), { target: { value: '3.5' } })
  fireEvent.click(screen.getByRole('button', { name: 'Guardar umbrales' }))

  await waitFor(() => expect(screen.getByText('Umbrales guardados.')).toBeTruthy())
  expect(guardar).toHaveBeenCalledWith({ umbral_helada: 3.5, umbral_calor: null })
})

test('la previsión usa solo los umbrales que se hayan cambiado', () => {
  expect(rutaPrevision('CA12')).toBe('/estaciones/CA12/prevision')
  expect(rutaPrevision('CA12', datos.usuario)).toBe('/estaciones/CA12/prevision?umbral_helada=4')
})

test('al conectar Telegram enseña el enlace que da la API', async () => {
  telegram.crearEnlace.mockResolvedValue('https://t.me/bot_de_prueba?start=abc')
  render(
    <MiCuenta
      datos={datos}
      onGuardarUmbrales={vi.fn()}
      onSeleccionar={vi.fn()}
      telegram={telegram}
    />,
  )

  fireEvent.click(screen.getByRole('button', { name: 'Conectar Telegram' }))

  const enlace = await screen.findByRole('link', { name: 'Abrir Telegram' })
  expect(enlace.getAttribute('href')).toBe('https://t.me/bot_de_prueba?start=abc')
  fireEvent.click(screen.getByRole('button', { name: 'Ya lo he hecho' }))
  expect(telegram.refrescar).toHaveBeenCalled()
  // Si la cuenta sigue sin vincular, se dice en vez de no hacer nada.
  expect(screen.getByText(/Todavía no consta la conexión/)).toBeTruthy()
})
