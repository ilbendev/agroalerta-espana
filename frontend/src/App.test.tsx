import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'

// El mapa y las gráficas necesitan un navegador de verdad y no intervienen aquí.
vi.mock('./componentes/MapaEstaciones', () => ({ MapaEstaciones: () => null }))
vi.mock('./componentes/GraficasDiferidas', () => ({ GraficasDiferidas: () => null }))

const riesgos = {
  tipo: 'helada',
  umbral: 2,
  desde: '2026-12-05',
  hasta: '2026-12-11',
  fuente: 'prueba',
  actualizada_en: null,
  estaciones: [],
}
const estacion = {
  codigo: 'CA12',
  red: 'SIAM',
  paraje: 'Barranda',
  municipio: 'Caravaca',
  latitud: 38,
  longitud: -2,
  altitud: 800,
}

const respuestas: Record<string, unknown> = {
  '/api/estaciones': [estacion],
  '/api/riesgos?tipo=helada': riesgos,
  '/api/riesgos?tipo=calor': { ...riesgos, tipo: 'calor' },
  '/api/estaciones/CA12/prevision': { estacion: 'CA12', fuente: '', actualizada_en: null, dias: [] },
  '/api/usuarios/me': {
    id: 1,
    email: 'ana@agroalerta.es',
    umbral_helada: null,
    umbral_calor: null,
  },
  '/api/usuarios/me/favoritas': [],
  '/api/usuarios/me/riesgos': { helada: riesgos, calor: { ...riesgos, tipo: 'calor' } },
}

beforeEach(() => {
  sessionStorage.setItem('agroalerta.token', 'abc')
  vi.stubGlobal('fetch', async (ruta: string) => Response.json(respuestas[ruta] ?? []))
})

afterEach(() => {
  cleanup()
  sessionStorage.clear()
  vi.unstubAllGlobals()
})

test('al cerrar sesión desaparece todo lo de la cuenta', async () => {
  render(<App />)
  await waitFor(() => expect(screen.getByText('ana@agroalerta.es')).toBeTruthy())
  expect(screen.getByRole('button', { name: /Añadir a favoritas/ })).toBeTruthy()

  fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }))

  expect(screen.queryByRole('button', { name: /favoritas/ })).toBeNull()
  expect(screen.queryByText('Mis estaciones')).toBeNull()
  expect(screen.queryByText('ana@agroalerta.es')).toBeNull()
})
