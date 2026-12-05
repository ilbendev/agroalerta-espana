import type { Riesgos } from '../api/tipos'

export type EstadoEstacion = 'sin-riesgo' | 'helada' | 'calor' | 'ambos'

/** Estado de cada estación con algún riesgo; las que no aparecen no tienen ninguno. */
export function estadosPorEstacion(
  helada: Riesgos | undefined,
  calor: Riesgos | undefined,
): Map<string, EstadoEstacion> {
  const estados = new Map<string, EstadoEstacion>()
  for (const e of helada?.estaciones ?? []) estados.set(e.codigo, 'helada')
  for (const e of calor?.estaciones ?? []) {
    estados.set(e.codigo, estados.has(e.codigo) ? 'ambos' : 'calor')
  }
  return estados
}

export const NOMBRE_ESTADO: Record<EstadoEstacion, string> = {
  'sin-riesgo': 'Sin riesgo',
  helada: 'Riesgo de helada',
  calor: 'Riesgo de calor',
  ambos: 'Riesgo de helada y de calor',
}
