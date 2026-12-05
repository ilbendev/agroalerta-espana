import type { Prevision, Umbrales } from '../api/tipos'
import { useDatos } from '../api/useDatos'
import { diaCorto, fechaYHora } from '../lib/formato'
import { rutaPrevision } from '../lib/rutas'
import { Estado } from './Estado'
import { GraficasDiferidas } from './GraficasDiferidas'

export function PanelPrevision({ codigo, umbrales }: { codigo: string; umbrales?: Umbrales }) {
  const { datos, cargando, error } = useDatos<Prevision>(rutaPrevision(codigo, umbrales))
  const avisos =
    datos?.dias.flatMap((d) => [
      ...(d.riesgo_helada ? [`❄️ Helada el ${diaCorto(d.fecha)}`] : []),
      ...(d.riesgo_calor ? [`🔥 Calor el ${diaCorto(d.fecha)}`] : []),
    ]) ?? []

  return (
    <section className="tarjeta">
      <h2>Previsión</h2>
      <Estado cargando={cargando} error={error} />
      {datos && datos.dias.length === 0 && (
        <p className="aviso">No hay previsión guardada para esta estación.</p>
      )}
      {datos && datos.dias.length > 0 && (
        <>
          {avisos.length > 0 && (
            <ul className="avisos">
              {avisos.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          )}
          <GraficasDiferidas dias={datos.dias} />
          <p className="credito">
            {datos.fuente}
            {datos.actualizada_en && `. Actualizada el ${fechaYHora(datos.actualizada_en)}`}
          </p>
        </>
      )}
    </section>
  )
}
