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
  provincia: 'Murcia',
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

test('crear cuenta abre su propia página y se puede volver', async () => {
  sessionStorage.clear()
  render(<App />)

  fireEvent.click(screen.getByRole('button', { name: 'Crear cuenta' }))
  expect(window.location.pathname).toBe('/registro')
  expect(screen.getByLabelText('Repite la contraseña')).toBeTruthy()

  fireEvent.click(screen.getByRole('link', { name: '← Volver al mapa' }))
  expect(window.location.pathname).toBe('/')
  expect(screen.queryByLabelText('Repite la contraseña')).toBeNull()
})

test('al elegir provincia se piden sus avisos y solo se ven sus estaciones', async () => {
  sessionStorage.clear()
  const pedidas: string[] = []
  const teruel = { ...estacion, codigo: 'S-TE1', paraje: 'Calamocha', provincia: 'Teruel' }
  vi.stubGlobal('fetch', async (ruta: string) => {
    pedidas.push(ruta)
    if (ruta === '/api/estaciones') return Response.json([estacion, teruel])
    if (ruta.endsWith('/prevision')) return Response.json(respuestas['/api/estaciones/CA12/prevision'])
    return Response.json(ruta.startsWith('/api/riesgos') ? riesgos : [])
  })
  render(<App />)

  fireEvent.change(await screen.findByLabelText('Provincia'), { target: { value: 'Teruel' } })

  await waitFor(() => expect(pedidas).toContain('/api/riesgos?tipo=helada&provincia=Teruel'))
  expect(screen.getByRole('option', { name: /Calamocha/ })).toBeTruthy()
  expect(screen.queryByRole('option', { name: /Barranda/ })).toBeNull()
  localStorage.clear()
})
