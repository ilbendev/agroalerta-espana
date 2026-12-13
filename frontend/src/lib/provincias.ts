import type { Estacion } from '../api/tipos'

/** Estaciones agrupadas por provincia, en orden alfabético. */
export function porProvincia(estaciones: Estacion[]): [string, Estacion[]][] {
  const grupos = new Map<string, Estacion[]>()
  for (const estacion of estaciones) {
    const grupo = grupos.get(estacion.provincia)
    if (grupo) grupo.push(estacion)
    else grupos.set(estacion.provincia, [estacion])
  }
  return [...grupos].sort(([a], [b]) => a.localeCompare(b, 'es'))
}
