import { useState } from 'react'
import { useSesion } from './api/sesion'
import type { Estacion, Riesgos } from './api/tipos'
import { useCuenta } from './api/useCuenta'
import { useDatos } from './api/useDatos'
import { Asistente } from './componentes/Asistente'
import { BotonFavorita } from './componentes/BotonFavorita'
import { Estado } from './componentes/Estado'
import { FormularioAcceso, type ModoAcceso } from './componentes/FormularioAcceso'
import { MapaEstaciones } from './componentes/MapaEstaciones'
import { MiCuenta } from './componentes/MiCuenta'
import { PanelLecturas } from './componentes/PanelLecturas'
import { PanelPrevision } from './componentes/PanelPrevision'
import { ResumenRiesgos } from './componentes/ResumenRiesgos'
import { estadosPorEstacion } from './lib/riesgo'

export default function App() {
  const estaciones = useDatos<Estacion[]>('/estaciones')
  const helada = useDatos<Riesgos>('/riesgos?tipo=helada')
  const calor = useDatos<Riesgos>('/riesgos?tipo=calor')
  const [elegida, setElegida] = useState<string | null>(null)
  const sesion = useSesion()
  const cuenta = useCuenta(sesion)
  const [acceso, setAcceso] = useState<ModoAcceso | null>(null)

  // Hasta que se elija una, se muestra la primera estación en riesgo.
  const codigo =
    elegida ??
    helada.datos?.estaciones[0]?.codigo ??
    calor.datos?.estaciones[0]?.codigo ??
    estaciones.datos?.[0]?.codigo ??
    null
  const estacion = estaciones.datos?.find((e) => e.codigo === codigo)

  async function enviarAcceso(email: string, contrasena: string) {
    await (acceso === 'registro' ? sesion.crearCuenta : sesion.entrar)(email, contrasena)
    setAcceso(null)
  }

  function verEstacion(nueva: string) {
    setElegida(nueva)
    document.getElementById('detalle')?.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <>
      <header className="cabecera">
        <h1>AgroAlerta Murcia</h1>
        <p>Datos agroclimáticos y avisos de heladas y calor en la Región de Murcia</p>
        <nav className="botones">
          {sesion.token ? (
            <>
              <span>{cuenta.datos?.usuario.email}</span>
              <button type="button" className="boton" onClick={sesion.salir}>
                Cerrar sesión
              </button>
            </>
          ) : (
            <>
              <button type="button" className="boton" onClick={() => setAcceso('entrar')}>
                Entrar
              </button>
              <button type="button" className="boton" onClick={() => setAcceso('registro')}>
                Crear cuenta
              </button>
            </>
          )}
        </nav>
      </header>

      <main>
        {sesion.caducada && !acceso && (
          <p className="aviso error" role="alert">
            Tu sesión ha caducado. Vuelve a entrar.
          </p>
        )}
        {acceso && !sesion.token && (
          // La clave vacía el formulario al cambiar entre entrar y crear cuenta.
          <FormularioAcceso
            key={acceso}
            modo={acceso}
            onEnviar={enviarAcceso}
            onCancelar={() => setAcceso(null)}
          />
        )}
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

            {sesion.token && (
              <>
                <p className="nota">El mapa y los avisos generales usan los umbrales por defecto.</p>
                <Estado cargando={!cuenta.datos && !cuenta.error} error={cuenta.error} />
                {cuenta.datos && (
                  <MiCuenta
                    // Cada cuenta tiene su propio formulario de umbrales.
                    key={cuenta.datos.usuario.id}
                    datos={cuenta.datos}
                    onGuardarUmbrales={cuenta.guardarUmbrales}
                    onSeleccionar={verEstacion}
                    telegram={cuenta.telegram}
                  />
                )}
              </>
            )}

            {/* La clave de la sesión borra lo escrito al entrar o salir. */}
            <Asistente
              key={sesion.token ?? 'sin-sesion'}
              pedirConSesion={sesion.token ? sesion.pedirConSesion : undefined}
            />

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
                  {cuenta.datos && (
                    <BotonFavorita
                      key={`favorita-${estacion.codigo}`}
                      favorita={cuenta.datos.favoritas.some((f) => f.codigo === estacion.codigo)}
                      onCambiar={(favorita) => cuenta.marcarFavorita(estacion.codigo, favorita)}
                    />
                  )}
                  {/* La clave reinicia los paneles al cambiar de estación. */}
                  <div className="rejilla" key={estacion.codigo}>
                    <PanelPrevision codigo={estacion.codigo} umbrales={cuenta.datos?.usuario} />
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
