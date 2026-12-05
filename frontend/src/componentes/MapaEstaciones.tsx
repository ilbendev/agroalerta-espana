import { CircleMarker, MapContainer, TileLayer, Tooltip } from 'react-leaflet'
import type { Estacion } from '../api/tipos'
import { NOMBRE_ESTADO, type EstadoEstacion } from '../lib/riesgo'

// El riesgo doble combina relleno y borde en vez de añadir un tercer color.
const COLORES: Record<EstadoEstacion, { relleno: string; borde: string }> = {
  'sin-riesgo': { relleno: '#8c8c8c', borde: '#ffffff' },
  helada: { relleno: '#257de0', borde: '#ffffff' },
  calor: { relleno: '#ec4647', borde: '#ffffff' },
  ambos: { relleno: '#ec4647', borde: '#257de0' },
}

interface Props {
  estaciones: Estacion[]
  estados: Map<string, EstadoEstacion>
  seleccionada: string | null
  onSeleccionar: (codigo: string) => void
}

export function MapaEstaciones({ estaciones, estados, seleccionada, onSeleccionar }: Props) {
  return (
    <>
      <MapContainer className="mapa" center={[38.0, -1.45]} zoom={8} scrollWheelZoom={false}>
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
              radius={elegida ? 11 : estado === 'sin-riesgo' ? 6 : 8}
              pathOptions={{
                color: elegida ? '#111111' : COLORES[estado].borde,
                weight: elegida || estado === 'ambos' ? 3 : 2,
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
