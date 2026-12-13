import { expect, test } from 'vitest'
import type { Riesgos, TipoRiesgo } from '../api/tipos'
import { estadosPorEstacion } from './riesgo'

const riesgos = (tipo: TipoRiesgo, ...codigos: string[]): Riesgos => ({
  tipo,
  umbral: 0,
  desde: '2026-12-05',
  hasta: '2026-12-11',
  fuente: 'prueba',
  actualizada_en: null,
  estaciones: codigos.map((codigo) => ({ codigo, paraje: '', municipio: '', provincia: 'Murcia', dias: [] })),
})

test('combina los riesgos de helada y de calor', () => {
  const estados = estadosPorEstacion(riesgos('helada', 'A', 'B'), riesgos('calor', 'B', 'C'))

  expect(Object.fromEntries(estados)).toEqual({ A: 'helada', B: 'ambos', C: 'calor' })
})

test('mientras no llegan los datos no hay estaciones en riesgo', () => {
  expect(estadosPorEstacion(undefined, undefined).size).toBe(0)
})
