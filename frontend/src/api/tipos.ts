// Forma de las respuestas de la API (ver backend/app/esquemas.py).

export interface Estacion {
  codigo: string
  red: string
  paraje: string
  municipio: string
  provincia: string
  latitud: number
  longitud: number
  altitud: number
}

export interface Lectura {
  fecha: string
  fuente: string
  credito: string
  temp_media: number | null
  temp_max: number | null
  temp_min: number | null
  humedad_media: number | null
  precipitacion: number | null
  evapotranspiracion: number | null
}

export interface DiaPrevisto {
  fecha: string
  temp_min: number | null
  temp_max: number | null
  precipitacion: number | null
  evapotranspiracion: number | null
  riesgo_helada: boolean
  riesgo_calor: boolean
}

export interface Prevision {
  estacion: string
  fuente: string
  actualizada_en: string | null
  dias: DiaPrevisto[]
}

export type TipoRiesgo = 'helada' | 'calor'

export interface EstacionEnRiesgo {
  codigo: string
  paraje: string
  municipio: string
  provincia: string
  dias: { fecha: string; temperatura: number }[]
}

export interface Riesgos {
  tipo: TipoRiesgo
  umbral: number
  desde: string
  hasta: string
  fuente: string
  actualizada_en: string | null
  estaciones: EstacionEnRiesgo[]
}

export interface Umbrales {
  /** `null` significa usar el valor por defecto. */
  umbral_helada: number | null
  umbral_calor: number | null
}

export interface Usuario extends Umbrales {
  id: number
  email: string
  creado_en: string
  telegram_vinculado: boolean
}

export interface MisRiesgos {
  helada: Riesgos
  calor: Riesgos
}
