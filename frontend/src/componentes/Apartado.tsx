import type { ReactNode } from 'react'

const ICONOS = {
  mapa: 'M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Zm0 0v14m6-12v14',
  avisos: 'M12 4 2.5 20h19L12 4Zm0 6v4m0 3v.01',
  cuenta: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 8c.8-3.6 3.5-5 7-5s6.2 1.4 7 5',
  ia: 'M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Zm7 12 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z',
  estacion: 'M4 20V4m0 16h16M8 16v-4m4 4V8m4 8v-6',
}

interface Props {
  id: string
  icono: keyof typeof ICONOS
  titulo: string
  descripcion: string
  children: ReactNode
}

/** Un bloque de la página, con encabezado propio para que se vea dónde empieza. */
export function Apartado({ id, icono, titulo, descripcion, children }: Props) {
  return (
    <section className="apartado" id={id} aria-labelledby={`${id}-titulo`}>
      <header className="apartado-cabecera">
        <span className="apartado-icono" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path d={ICONOS[icono]} />
          </svg>
        </span>
        <div>
          <h2 id={`${id}-titulo`}>{titulo}</h2>
          <p>{descripcion}</p>
        </div>
      </header>
      {children}
    </section>
  )
}
