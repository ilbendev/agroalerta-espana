import { expect, test } from 'vitest'
import type { Riesgos, TipoRiesgo } from '../api/tipos'
import { destacadas } from './destacadas'

const estacion = (codigo: string, ...temperaturas: number[]) => ({
  codigo,
  paraje: codigo,
  municipio: 'm',
  provincia: 'p',
  dias: temperaturas.map((temperatura, i) => ({ fecha: `2030-01-0${i + 1}`, temperatura })),
})

const riesgos = (tipo: TipoRiesgo, ...estaciones: ReturnType<typeof estacion>[]): Riesgos => ({
  tipo,
  umbral: 2,
  desde: '2030-01-01',
  hasta: '2030-01-07',
  fuente: 'prueba',
  actualizada_en: null,
  estaciones,
})

test('en heladas ordena por la mínima más baja de cada estación', () => {
  const lista = destacadas(riesgos('helada', estacion('A', 1, -2), estacion('B', -5, 0)), 2)

  expect(lista.map((d) => [d.codigo, d.temperatura, d.fecha])).toEqual([
    ['B', -5, '2030-01-01'],
    ['A', -2, '2030-01-02'],
  ])
})

test('en calor ordena por la máxima más alta y respeta el límite', () => {
  const lista = destacadas(riesgos('calor', estacion('A', 39), estacion('B', 44, 40)), 1)

  expect(lista.map((d) => [d.codigo, d.temperatura])).toEqual([['B', 44]])
})
