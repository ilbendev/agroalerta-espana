import { useEffect } from 'react'
import { CircleMarker, MapContainer, TileLayer, Tooltip, useMap } from 'react-leaflet'
import type { Estacion } from '../api/tipos'
import { NOMBRE_ESTADO, type EstadoEstacion } from '../lib/riesgo'

// El riesgo doble combina relleno y borde en vez de añadir un tercer color.
const COLORES: Record<EstadoEstacion, { relleno: string; borde: string }> = {
  'sin-riesgo': { relleno: '#8c8c8c', borde: '#ffffff' },
  helada: { relleno: '#257de0', borde: '#ffffff' },
  calor: { relleno: '#ec4647', borde: '#ffffff' },
  ambos: { relleno: '#ec4647', borde: '#257de0' },
}

/** Mueve el mapa para que se vean todas las estaciones de la provincia elegida. */
function Encuadre({ estaciones, clave }: { estaciones: Estacion[]; clave: string }) {
  const mapa = useMap()
  useEffect(() => {
    if (estaciones.length === 0) return
    // En la vista general se encuadran península y Baleares: con Canarias dentro, el
    // mapa se aleja tanto que no se distingue nada. Se ven al elegir su provincia.
    const cercanas = estaciones.filter((e) => e.latitud > 35)
    const encuadradas = clave || cercanas.length === 0 ? estaciones : cercanas
    mapa.fitBounds(
      encuadradas.map((e) => [e.latitud, e.longitud] as [number, number]),
      { padding: [20, 20], maxZoom: 10 },
    )
    // Solo al cambiar de provincia: si no, se perdería el zoom de la persona.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mapa, clave])
  return null
}

interface Props {
  /** Provincia elegida; vacía es toda España. */
  encuadre: string
  estaciones: Estacion[]
  estados: Map<string, EstadoEstacion>
  seleccionada: string | null
  onSeleccionar: (codigo: string) => void
}

export function MapaEstaciones({
  encuadre,
  estaciones,
  estados,
  seleccionada,
  onSeleccionar,
}: Props) {
  // Con toda España hay cientos de puntos: más pequeños para que no se tapen.
  const escala = encuadre ? 1 : 0.65
  return (
    <>
      <MapContainer
        className="mapa"
        center={[40, -3.7]}
        zoom={6}
        scrollWheelZoom={false}
        preferCanvas
      >
        <Encuadre estaciones={estaciones} clave={encuadre} />
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        {estaciones.map((e) => {
          const estado = estados.get(e.codigo) ?? 'sin-riesgo'
          const elegida = e.codigo === seleccionada
          return (
            <CircleMarker
              // Leaflet no repinta el borde al cambiar las props: se recrea el círculo.
              key={`${e.codigo}-${estado}-${elegida}`}
              center={[e.latitud, e.longitud]}
              radius={elegida ? 11 : (estado === 'sin-riesgo' ? 6 : 8) * escala}
              pathOptions={{
                color: elegida ? '#111111' : COLORES[estado].borde,
                weight: elegida || estado === 'ambos' ? 3 : 1.5,
                fillColor: COLORES[estado].relleno,
                fillOpacity: 0.95,
              }}
              eventHandlers={{ click: () => onSeleccionar(e.codigo) }}
            >
              <Tooltip>
                {e.paraje} ({e.municipio}): {NOMBRE_ESTADO[estado].toLowerCase()}
              </Tooltip>
            </CircleMarker>
          )
        })}
      </MapContainer>
      <ul className="leyenda">
        <li>
          <span className="punto helada" /> Helada
        </li>
        <li>
          <span className="punto calor" /> Calor
        </li>
        <li>
          <span className="punto ambos" /> Ambos
        </li>
        <li>
          <span className="punto" /> Sin riesgo
        </li>
      </ul>
    </>
  )
}
