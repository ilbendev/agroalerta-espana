import type { Umbrales } from '../api/tipos'

/** Con sesión, la previsión marca los riesgos con los umbrales propios. */
export function rutaPrevision(codigo: string, umbrales?: Umbrales): string {
  const parametros = new URLSearchParams()
  for (const clave of ['umbral_helada', 'umbral_calor'] as const) {
    const valor = umbrales?.[clave]
    if (valor !== null && valor !== undefined) parametros.set(clave, String(valor))
  }
  const consulta = parametros.toString()
  return `/estaciones/${codigo}/prevision${consulta && `?${consulta}`}`
}
