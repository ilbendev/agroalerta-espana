/** Mensaje mientras se cargan datos o cuando algo falla. */
export function Estado({ cargando, error }: { cargando?: boolean; error?: string }) {
  if (error) {
    return (
      <p className="aviso error" role="alert">
        No se han podido cargar los datos. {error}.
      </p>
    )
  }
  return cargando ? <p className="aviso cargando">Cargando…</p> : null
}
