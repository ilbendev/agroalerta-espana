import { useEffect, useState } from 'react'
import { useSesion } from './api/sesion'
import type { Estacion, Riesgos } from './api/tipos'
import { useCuenta } from './api/useCuenta'
import { useDatos } from './api/useDatos'
import { Apartado } from './componentes/Apartado'
import { Asistente } from './componentes/Asistente'
import { BotonArriba } from './componentes/BotonArriba'
import { BotonFavorita } from './componentes/BotonFavorita'
import { Cabecera } from './componentes/Cabecera'
import { Estado } from './componentes/Estado'
import { Logo } from './componentes/Logo'
import { MapaEstaciones } from './componentes/MapaEstaciones'
import { MiCuenta } from './componentes/MiCuenta'
import { PaginaAcceso } from './componentes/PaginaAcceso'
import { PanelLecturas } from './componentes/PanelLecturas'
import { PanelPrevision } from './componentes/PanelPrevision'
import { ResumenRiesgos } from './componentes/ResumenRiesgos'
import { SelectorProvincia } from './componentes/SelectorProvincia'
import { AUTOR } from './lib/autor'
import { destacadas } from './lib/destacadas'
import { porProvincia } from './lib/provincias'
import { estadosPorEstacion } from './lib/riesgo'
import { useRuta } from './lib/useRuta'

export default function App() {
  const estaciones = useDatos<Estacion[]>('/estaciones')
  // Se recuerda entre visitas: cada persona suele mirar siempre la suya.
  const [provincia, setProvincia] = useState(
    () => localStorage.getItem('agroalerta.provincia') ?? '',
  )
  const filtro = provincia ? `&provincia=${encodeURIComponent(provincia)}` : ''
  const helada = useDatos<Riesgos>(`/riesgos?tipo=helada${filtro}`)
  const calor = useDatos<Riesgos>(`/riesgos?tipo=calor${filtro}`)
  const [elegida, setElegida] = useState<string | null>(null)
  const sesion = useSesion()
  const cuenta = useCuenta(sesion)
  const { ruta, navegar } = useRuta()
  const acceso = ruta === '/iniciar-sesion' ? 'entrar' : ruta === '/registro' ? 'registro' : null

  // Con la sesión iniciada no tiene sentido quedarse en las páginas de acceso.
  useEffect(() => {
    if (acceso && sesion.token) navegar('/', true)
  }, [acceso, sesion.token, navegar])

  const grupos = porProvincia(estaciones.datos ?? [])
  const visibles = (estaciones.datos ?? []).filter((e) => !provincia || e.provincia === provincia)

  // Hasta que se elija una, se muestra la primera estación en riesgo.
  const codigo =
    elegida ??
    helada.datos?.estaciones[0]?.codigo ??
    calor.datos?.estaciones[0]?.codigo ??
    visibles[0]?.codigo ??
    null
  const estacion = estaciones.datos?.find((e) => e.codigo === codigo)

  // En invierno el panel enseña las heladas; si no hay ninguna, el calor.
  const extremos = helada.datos?.estaciones.length ? helada.datos : calor.datos

  function elegirProvincia(nueva: string) {
    localStorage.setItem('agroalerta.provincia', nueva)
    setProvincia(nueva)
    setElegida(null)
  }

  async function enviarAcceso(email: string, contrasena: string) {
    await (acceso === 'registro' ? sesion.crearCuenta : sesion.entrar)(email, contrasena)
    navegar('/', true)
  }

  function verEstacion(nueva: string) {
    setElegida(nueva)
    document.getElementById('detalle')?.scrollIntoView({ behavior: 'smooth' })
  }

  if (acceso && !sesion.token) {
    return (
      <PaginaAcceso
        modo={acceso}
        caducada={sesion.caducada}
        onEnviar={enviarAcceso}
        onNavegar={navegar}
      />
    )
  }

  return (
    <>
      <Cabecera
        email={cuenta.datos?.usuario.email}
        sesionIniciada={Boolean(sesion.token)}
        cifras={{
          estaciones: estaciones.datos && visibles.length,
          helada: helada.datos?.estaciones.length,
          calor: calor.datos?.estaciones.length,
        }}
        onEntrar={() => navegar('/iniciar-sesion')}
        onRegistro={() => navegar('/registro')}
        onSalir={sesion.salir}
        panel={{
          tipo: extremos?.tipo ?? 'helada',
          zona: provincia || 'toda España',
          lista: destacadas(extremos),
        }}
        onVer={verEstacion}
      />

      <nav className="secciones" aria-label="Secciones">
        <a href="#mapa">Mapa</a>
        <a href="#avisos">Avisos</a>
        {sesion.token && <a href="#cuenta">Mi cuenta</a>}
        <a href="#ia">Asistente</a>
        <a href="#detalle">Estación</a>
      </nav>

      <main>
        {sesion.caducada && (
          <p className="aviso error" role="alert">
            Tu sesión ha caducado.{' '}
            <button type="button" className="enlace" onClick={() => navegar('/iniciar-sesion')}>
              <u>Vuelve a iniciar sesión</u>
            </button>
          </p>
        )}
        <Estado cargando={estaciones.cargando} error={estaciones.error} />
        {estaciones.datos && estaciones.datos.length === 0 && (
          <p className="aviso">Todavía no hay estaciones cargadas.</p>
        )}

        {estaciones.datos && estaciones.datos.length > 0 && (
          <>
            <Apartado
              id="mapa"
              icono="mapa"
              titulo="Mapa"
              descripcion="Elige tu provincia y mira qué estaciones tienen riesgo."
            >
            <SelectorProvincia
              provincias={grupos.map(([nombre]) => nombre)}
              elegida={provincia}
              onElegir={elegirProvincia}
            />

            <section className="tarjeta">
              <h2>Estaciones</h2>
              <MapaEstaciones
                estaciones={visibles}
                encuadre={provincia}
                estados={estadosPorEstacion(helada.datos, calor.datos)}
                seleccionada={codigo}
                onSeleccionar={setElegida}
              />
            </section>
            </Apartado>

            <Apartado
              id="avisos"
              icono="avisos"
              titulo="Avisos de la semana"
              descripcion="Heladas y calor previstos para los próximos siete días."
            >
            <div className="rejilla">
              {[helada, calor].map((r, i) =>
                r.datos ? (
                  <ResumenRiesgos key={i} riesgos={r.datos} onSeleccionar={verEstacion} />
                ) : (
                  <Estado key={i} cargando={r.cargando} error={r.error} />
                ),
              )}
            </div>
            </Apartado>

            {sesion.token && (
              <Apartado
                id="cuenta"
                icono="cuenta"
                titulo="Tu cuenta"
                descripcion="Tus estaciones favoritas, tus umbrales y los avisos por Telegram."
              >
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
              </Apartado>
            )}

            <Apartado
              id="ia"
              icono="ia"
              titulo="Pregunta a la IA"
              descripcion="Consulta los datos en lenguaje normal, con el proveedor que quieras."
            >
            {/* La clave de la sesión borra lo escrito al entrar o salir. */}
            <Asistente
              key={sesion.token ?? 'sin-sesion'}
              pedirConSesion={sesion.token ? sesion.pedirConSesion : undefined}
              onRegistro={() => navegar('/registro')}
            />
            </Apartado>

            <Apartado
              id="detalle"
              icono="estacion"
              titulo="Consulta una estación"
              descripcion="Previsión y datos observados, en gráficas y en tabla."
            >
              <label className="campo">
                Estación
                <select value={codigo ?? ''} onChange={(e) => setElegida(e.target.value)}>
                  {porProvincia(visibles).map(([nombre, grupo]) => (
                    <optgroup key={nombre} label={nombre}>
                      {grupo.map((e) => (
                        <option key={e.codigo} value={e.codigo}>
                          {e.municipio} · {e.paraje}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>
              </label>
              {estacion && (
                <>
                  <p className="nota">
                    {estacion.paraje}, {estacion.municipio} ({estacion.provincia}). Altitud:{' '}
                    {estacion.altitud} m.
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
                    <PanelLecturas codigo={estacion.codigo} red={estacion.red} />
                  </div>
                </>
              )}
            </Apartado>
          </>
        )}
      </main>

      <BotonArriba />

      <footer className="pie">
        <div className="contenedor">
          <div className="firma">
            <Logo tamano={44} />
            <div>
              <p className="firma-nombre">
                Hecha por{' '}
                <a href={AUTOR.url} target="_blank" rel="noopener noreferrer">
                  {AUTOR.completo}
                </a>
              </p>
              <p>
                Proyecto personal, desarrollado con ayuda de IA ·{' '}
                <a
                  href="https://github.com/Ilyas212121/agroalerta-espana"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Código en GitHub
                </a>
              </p>
            </div>
          </div>
          <p>
            Estaciones y observaciones: SiAR, Ministerio de Agricultura, Pesca y Alimentación; en
            Murcia, también IMIDA (datos abiertos de la Región de Murcia). Previsión:{' '}
            <a href="https://open-meteo.com/">Open-Meteo.com</a> (CC BY 4.0).
          </p>
          <p>
            Los avisos se basan en previsiones y umbrales orientativos. No son consejo agronómico.
          </p>
        </div>
      </footer>
    </>
  )
}
