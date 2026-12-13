// Las fechas de la API son días de calendario (AAAA-MM-DD). Se tratan en UTC
// para que la zona horaria del navegador no las mueva de día.

const aFecha = (dia: string) => new Date(`${dia}T00:00:00Z`)

const corto = new Intl.DateTimeFormat('es-ES', { day: 'numeric', month: 'short', timeZone: 'UTC' })
const largo = new Intl.DateTimeFormat('es-ES', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})
const momento = new Intl.DateTimeFormat('es-ES', {
  dateStyle: 'medium',
  timeStyle: 'short',
  timeZone: 'Europe/Madrid',
})
const numero = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 1 })

export const diaCorto = (dia: string) => corto.format(aFecha(dia))
export const diaLargo = (dia: string) => largo.format(aFecha(dia))
export const fechaYHora = (instante: string) => momento.format(new Date(instante))

export const medida = (valor: number | null | undefined, unidad: string) =>
  // Espacio de no separación: el número y su unidad no se parten en dos líneas.
  valor === null || valor === undefined ? 'sin dato' : `${numero.format(valor)}\u00a0${unidad}`

/** Hoy en la península, como AAAA-MM-DD. */
export const hoyEnMadrid = (ahora = new Date()) =>
  new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Madrid' }).format(ahora)

export function restarDias(dia: string, dias: number): string {
  const fecha = aFecha(dia)
  fecha.setUTCDate(fecha.getUTCDate() - dias)
  return fecha.toISOString().slice(0, 10)
}
