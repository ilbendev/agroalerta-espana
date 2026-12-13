import type { Cuenta, DatosCuenta } from '../api/useCuenta'
import { AvisosTelegram, type AccionesTelegram } from './AvisosTelegram'
import { FormularioUmbrales } from './FormularioUmbrales'
import { ResumenRiesgos } from './ResumenRiesgos'

interface Props {
  datos: DatosCuenta
  onGuardarUmbrales: Cuenta['guardarUmbrales']
  onSeleccionar: (codigo: string) => void
  telegram: AccionesTelegram
}

export function MiCuenta({ datos, onGuardarUmbrales, onSeleccionar, telegram }: Props) {
  const { usuario, favoritas, riesgos } = datos

  return (
    <section aria-labelledby="titulo-cuenta">
      <div className="tarjeta">
        <h2 id="titulo-cuenta">Mis estaciones</h2>
        {favoritas.length === 0 ? (
          <p className="aviso">
            Todavía no tienes favoritas. Elige una estación y pulsa «☆ Añadir a favoritas».
          </p>
        ) : (
          <ul className="avisos">
            {favoritas.map((e) => (
              <li key={e.codigo}>
                <button type="button" className="enlace" onClick={() => onSeleccionar(e.codigo)}>
                  {e.paraje} ({e.municipio})
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="ajustes-cuenta">
          <FormularioUmbrales inicial={usuario} onGuardar={onGuardarUmbrales} />
          <AvisosTelegram vinculado={usuario.telegram_vinculado} {...telegram} />
        </div>
      </div>

      {/* Sin favoritas la API devuelve listas vacías: no se confunde con «sin previsión». */}
      {favoritas.length > 0 && (
        <>
          <h2>Avisos de mis estaciones</h2>
          <div className="rejilla">
            <ResumenRiesgos riesgos={riesgos.helada} onSeleccionar={onSeleccionar} />
            <ResumenRiesgos riesgos={riesgos.calor} onSeleccionar={onSeleccionar} />
          </div>
        </>
      )}
    </section>
  )
}
