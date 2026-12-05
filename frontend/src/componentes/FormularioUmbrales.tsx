import { useState, type FormEvent } from 'react'
import { textoDeError } from '../api/cliente'
import type { Umbrales } from '../api/tipos'

interface Props {
  inicial: Umbrales
  onGuardar: (umbrales: Umbrales) => Promise<void>
}

const aTexto = (valor: number | null) => (valor === null ? '' : String(valor))
const aNumero = (texto: string) => (texto === '' ? null : Number(texto))

export function FormularioUmbrales({ inicial, onGuardar }: Props) {
  const [helada, setHelada] = useState(aTexto(inicial.umbral_helada))
  const [calor, setCalor] = useState(aTexto(inicial.umbral_calor))
  const [mensaje, setMensaje] = useState<string>()
  const [guardando, setGuardando] = useState(false)

  async function guardar(evento: FormEvent) {
    evento.preventDefault()
    setMensaje(undefined)
    setGuardando(true)
    try {
      // La API sustituye los dos a la vez: siempre se envían ambos.
      await onGuardar({ umbral_helada: aNumero(helada), umbral_calor: aNumero(calor) })
      setMensaje('Umbrales guardados.')
    } catch (e) {
      setMensaje(textoDeError(e))
    }
    setGuardando(false)
  }

  // Los límites son los mismos que valida la API.
  return (
    <form className="formulario" onSubmit={guardar}>
      <h3>Mis umbrales</h3>
      <label className="campo">
        Helada: mínima igual o menor que (°C)
        <input
          type="number"
          min={-20}
          max={15}
          step={0.1}
          placeholder="Por defecto: 2"
          value={helada}
          onChange={(e) => setHelada(e.target.value)}
        />
      </label>
      <label className="campo">
        Calor: máxima igual o mayor que (°C)
        <input
          type="number"
          min={20}
          max={55}
          step={0.1}
          placeholder="Por defecto: 38"
          value={calor}
          onChange={(e) => setCalor(e.target.value)}
        />
      </label>
      <p className="nota">Deja un campo vacío para usar el valor por defecto.</p>
      <button type="submit" className="boton principal" disabled={guardando}>
        Guardar umbrales
      </button>
      {mensaje && (
        <p className="nota" role="status">
          {mensaje}
        </p>
      )}
    </form>
  )
}
