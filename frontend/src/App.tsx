import { useState } from 'react'
import type { Estacion, Riesgos } from './api/tipos'
import { useDatos } from './api/useDatos'
import { Estado } from './componentes/Estado'
import { MapaEstaciones } from './componentes/MapaEstaciones'
import { PanelLecturas } from './componentes/PanelLecturas'
import { PanelPrevision } from './componentes/PanelPrevision'
import { ResumenRiesgos } from './componentes/ResumenRiesgos'
import { estadosPorEstacion } from './lib/riesgo'

export default function App() {
  const estaciones = useDatos<Estacion[]>('/estaciones')
  const helada = useDatos<Riesgos>('/riesgos?tipo=helada')
  const calor = useDatos<Riesgos>('/riesgos?tipo=calor')
  const [elegida, setElegida] = useState<string | null>(null)

  // Hasta que se elija una, se muestra la primera estación en riesgo.
  const codigo =
    elegida ??
    helada.datos?.estaciones[0]?.codigo ??
    calor.datos?.estaciones[0]?.codigo ??
    estaciones.datos?.[0]?.codigo ??
    null
  const estacion = estaciones.datos?.find((e) => e.codigo === codigo)

  function verEstacion(nueva: string) {
    setElegida(nueva)
    document.getElementById('detalle')?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <>
      <header className="cabecera">
        <h1>AgroAlerta Murcia</h1>
        <p>Datos agroclimáticos y avisos de heladas y calor en la Región de Murcia</p>
      </header>

      <main>
        <Estado cargando={estaciones.cargando} error={estaciones.error} />
        {estaciones.datos && estaciones.datos.length === 0 && (
          <p className="aviso">Todavía no hay estaciones cargadas.</p>
        )}

        {estaciones.datos && estaciones.datos.length > 0 && (
          <>
            <section className="tarjeta">
              <h2>Estaciones</h2>
              <MapaEstaciones
                estaciones={estaciones.datos}
                estados={estadosPorEstacion(helada.datos, calor.datos)}
                seleccionada={codigo}
                onSeleccionar={setElegida}
              />
            </section>

            <div className="rejilla">
              {[helada, calor].map((r, i) =>
                r.datos ? (
                  <ResumenRiesgos key={i} riesgos={r.datos} onSeleccionar={verEstacion} />
                ) : (
                  <Estado key={i} cargando={r.cargando} error={r.error} />
                ),
              )}
            </div>

            <section id="detalle">
              <label className="campo">
                Estación
                <select value={codigo ?? ''} onChange={(e) => setElegida(e.target.value)}>
                  {estaciones.datos.map((e) => (
                    <option key={e.codigo} value={e.codigo}>
                      {e.municipio} · {e.paraje} ({e.codigo})
                    </option>
                  ))}
                </select>
              </label>
              {estacion && (
                <>
                  <p className="nota">
                    {estacion.paraje}, {estacion.municipio}. Altitud: {estacion.altitud} m.
                  </p>
                  {/* La clave reinicia los paneles al cambiar de estación. */}
                  <div className="rejilla" key={estacion.codigo}>
                    <PanelPrevision codigo={estacion.codigo} />
                    <PanelLecturas codigo={estacion.codigo} />
                  </div>
                </>
              )}
            </section>
          </>
        )}
      </main>

      <footer>
        <p>
          Estaciones e histórico: IMIDA, datos abiertos de la Región de Murcia. Observaciones
          recientes: SiAR, Ministerio de Agricultura, Pesca y Alimentación. Previsión:{' '}
          <a href="https://open-meteo.com/">Open-Meteo.com</a> (CC BY 4.0).
        </p>
        <p>
          Los avisos se basan en previsiones y umbrales orientativos. No son consejo agronómico.
        </p>
      </footer>
    </>
  )
}
