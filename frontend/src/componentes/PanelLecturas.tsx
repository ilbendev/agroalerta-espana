import { useState } from 'react'
import type { Lectura } from '../api/tipos'
import { useDatos } from '../api/useDatos'
import { hoyEnMadrid, restarDias } from '../lib/formato'
import { rellenarDias } from '../lib/series'
import { Estado } from './Estado'
import { GraficasDiferidas } from './GraficasDiferidas'

// Años del histórico abierto de la CARM.
const HISTORICO = ['2020', '2019', '2018']

export function PanelLecturas({ codigo }: { codigo: string }) {
  const [periodo, setPeriodo] = useState('recientes')

  const rango =
    periodo === 'recientes'
      ? `desde=${restarDias(hoyEnMadrid(), 30)}`
      : `desde=${periodo}-01-01&hasta=${periodo}-12-31`
  const { datos, cargando, error } = useDatos<Lectura[]>(
    `/estaciones/${codigo}/lecturas?${rango}&limite=366`,
  )
  const creditos = [...new Set(datos?.map((l) => l.credito))]

  return (
    <section className="tarjeta">
      <h2>Datos observados</h2>
      <label className="campo">
        Periodo
        <select value={periodo} onChange={(e) => setPeriodo(e.target.value)}>
          <option value="recientes">Últimos 30 días</option>
          {HISTORICO.map((anio) => (
            <option key={anio} value={anio}>
              Año {anio}
            </option>
          ))}
        </select>
      </label>
      <Estado cargando={cargando} error={error} />
      {datos && datos.length === 0 && (
        <p className="aviso">
          {periodo === 'recientes'
            ? 'No hay datos observados recientes de esta estación. Puedes consultar el histórico en «Periodo».'
            : 'No hay datos de esta estación en ese año.'}
        </p>
      )}
      {datos && datos.length > 0 && (
        <>
          <GraficasDiferidas dias={rellenarDias(datos)} />
          <p className="credito">Fuente: {creditos.join(' · ')}</p>
        </>
      )}
    </section>
  )
}
