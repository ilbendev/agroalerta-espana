import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import type { Riesgos } from '../api/tipos'
import { ResumenRiesgos } from './ResumenRiesgos'

afterEach(cleanup)

const base: Riesgos = {
  tipo: 'helada',
  umbral: 2,
  desde: '2026-12-05',
  hasta: '2026-12-11',
  fuente: 'Previsión: Open-Meteo.com (CC BY 4.0)',
  actualizada_en: '2026-12-05T13:00:00Z',
  estaciones: [
    {
      codigo: 'CI52',
      paraje: 'Rotas',
      municipio: 'Calasparra', provincia: 'Murcia',
      dias: [{ fecha: '2026-12-10', temperatura: 0.6 }],
    },
  ],
}

test('lista las estaciones en riesgo y permite elegir una', () => {
  const elegir = vi.fn()
  render(<ResumenRiesgos riesgos={base} onSeleccionar={elegir} />)

  fireEvent.click(screen.getByRole('button', { name: /Rotas/ }))

  expect(elegir).toHaveBeenCalledWith('CI52')
  expect(screen.getByText(/0,6 °C/)).toBeTruthy()
  expect(screen.getByText(/Open-Meteo/)).toBeTruthy()
})

test('distingue entre no haber riesgo y no haber previsión', () => {
  const { rerender } = render(
    <ResumenRiesgos riesgos={{ ...base, estaciones: [] }} onSeleccionar={() => {}} />,
  )
  expect(screen.getByText(/Ninguna estación/)).toBeTruthy()

  rerender(
    <ResumenRiesgos
      riesgos={{ ...base, estaciones: [], actualizada_en: null }}
      onSeleccionar={() => {}}
    />,
  )
  expect(screen.getByText(/No hay previsión guardada/)).toBeTruthy()
})
