import { restarDias } from './formato'

export interface PuntoDia {
  fecha: string
  temp_max: number | null
  temp_min: number | null
  precipitacion: number | null
}

/**
 * Añade un punto vacío por cada día sin lectura entre la primera y la última,
 * para que la gráfica corte la línea en vez de inventar la continuidad.
 */
export function rellenarDias(lecturas: PuntoDia[]): PuntoDia[] {
  if (lecturas.length === 0) return []
  const porFecha = new Map(lecturas.map((l) => [l.fecha, l]))
  const ultima = lecturas[lecturas.length - 1].fecha
  const dias: PuntoDia[] = []
  for (let dia = lecturas[0].fecha; dia <= ultima; dia = restarDias(dia, -1)) {
    dias.push(
      porFecha.get(dia) ?? { fecha: dia, temp_max: null, temp_min: null, precipitacion: null },
    )
  }
  return dias
}
