import { expect, test } from 'vitest'
import { hoyEnMadrid, restarDias } from './formato'
import { rellenarDias, type PuntoDia } from './series'

const punto = (fecha: string): PuntoDia => ({ fecha, temp_max: 20, temp_min: 10, precipitacion: 0 })

test('deja huecos vacíos entre días sin lectura', () => {
  const dias = rellenarDias([punto('2026-11-29'), punto('2026-12-02')])

  expect(dias.map((d) => d.fecha)).toEqual(['2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02'])
  expect(dias[1].temp_max).toBeNull()
  expect(dias[3].temp_max).toBe(20)
})

test('sin lecturas no inventa días', () => {
  expect(rellenarDias([])).toEqual([])
})

test('resta días cambiando de mes y de año', () => {
  expect(restarDias('2026-01-01', 1)).toBe('2025-12-31')
})

test('el día de hoy es el de Madrid, no el de UTC', () => {
  expect(hoyEnMadrid(new Date('2026-12-04T23:30:00Z'))).toBe('2026-12-05')
})
