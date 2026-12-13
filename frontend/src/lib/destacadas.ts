import type { Riesgos } from '../api/tipos'

export interface Destacada {
  codigo: string
  paraje: string
  provincia: string
  fecha: string
  temperatura: number
}

/** Las estaciones con la temperatura prevista más extrema: la más baja o la más alta. */
export function destacadas(riesgos: Riesgos | undefined, cuantas = 4): Destacada[] {
  if (!riesgos) return []
  const signo = riesgos.tipo === 'helada' ? 1 : -1
  return riesgos.estaciones
    .map(({ codigo, paraje, provincia, dias }) => {
      const peor = dias.reduce((a, b) => (signo * b.temperatura < signo * a.temperatura ? b : a))
      return { codigo, paraje, provincia, fecha: peor.fecha, temperatura: peor.temperatura }
    })
    .sort((a, b) => signo * (a.temperatura - b.temperatura))
    .slice(0, cuantas)
}
