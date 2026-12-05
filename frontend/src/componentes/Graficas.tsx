import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { diaCorto, diaLargo, medida } from '../lib/formato'
import type { PuntoDia } from '../lib/series'

const EJE = { fontSize: 12, fill: 'var(--texto-suave)' }
const GLOBO = {
  contentStyle: { background: 'var(--superficie)', border: '1px solid var(--borde)' },
  labelStyle: { color: 'var(--texto)' },
  itemStyle: { color: 'var(--texto)' },
  labelFormatter: (dia: unknown) => diaLargo(String(dia)),
}

/** Temperaturas y lluvia en dos gráficas: son magnitudes distintas, cada una con su eje. */
export function Graficas({ dias }: { dias: PuntoDia[] }) {
  // Con pocos días se marcan los puntos; así un día aislado entre huecos se ve.
  const puntos = dias.length <= 45 ? { r: 2 } : false

  return (
    <>
      <h3>Temperatura (°C)</h3>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={dias} margin={{ top: 5, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid vertical={false} stroke="var(--borde)" />
          <XAxis dataKey="fecha" tickFormatter={diaCorto} tick={EJE} minTickGap={24} />
          <YAxis tick={EJE} domain={['auto', 'auto']} />
          <Tooltip {...GLOBO} formatter={(v) => medida(Number(v), '°C')} />
          <Legend formatter={(nombre) => <span className="nota">{nombre}</span>} />
          <Line
            name="Máxima"
            dataKey="temp_max"
            stroke="var(--maxima)"
            strokeWidth={2}
            dot={puntos}
            isAnimationActive={false}
          />
          <Line
            name="Mínima"
            dataKey="temp_min"
            stroke="var(--minima)"
            strokeWidth={2}
            dot={puntos}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>

      <h3>Precipitación (mm)</h3>
      <ResponsiveContainer width="100%" height={130}>
        <BarChart data={dias} margin={{ top: 5, right: 8, bottom: 0, left: -20 }}>
          <CartesianGrid vertical={false} stroke="var(--borde)" />
          <XAxis dataKey="fecha" tickFormatter={diaCorto} tick={EJE} minTickGap={24} />
          <YAxis tick={EJE} domain={[0, (max: number) => Math.max(5, Math.ceil(max))]} />
          <Tooltip
            {...GLOBO}
            cursor={{ fill: 'var(--borde)', opacity: 0.4 }}
            formatter={(v) => medida(Number(v), 'mm')}
          />
          <Bar
            name="Lluvia"
            dataKey="precipitacion"
            fill="var(--minima)"
            maxBarSize={24}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>

      <details>
        <summary>Ver los datos en una tabla</summary>
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th>Día</th>
                <th>Máxima</th>
                <th>Mínima</th>
                <th>Lluvia</th>
              </tr>
            </thead>
            <tbody>
              {dias.map((d) => (
                <tr key={d.fecha}>
                  <td>{diaLargo(d.fecha)}</td>
                  <td>{medida(d.temp_max, '°C')}</td>
                  <td>{medida(d.temp_min, '°C')}</td>
                  <td>{medida(d.precipitacion, 'mm')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  )
}
