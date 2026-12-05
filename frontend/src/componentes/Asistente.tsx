import { useState, type FormEvent } from 'react'
import { textoDeError } from '../api/cliente'

// El coste es una estimación por pregunta, en dólares.
const MODELOS = [
  { id: 'claude-opus-5-5', nombre: 'Claude Opus 5.5 (unos 0,08 $ por pregunta)' },
  { id: 'claude-sonnet-5-5', nombre: 'Claude Sonnet 5.5 (unos 0,04 $ por pregunta)' },
  { id: 'claude-haiku-5-5', nombre: 'Claude Haiku 5.5 (unos 0,002 $ por pregunta)' },
]

interface Respuesta {
  respuesta: string
  tokens_entrada: number
  tokens_salida: number
}

interface Props {
  /** Sin sesión iniciada no se puede preguntar. */
  pedirConSesion?: <T>(ruta: string, opciones?: RequestInit) => Promise<T>
}

export function Asistente({ pedirConSesion }: Props) {
  // La clave solo vive en memoria: al recargar o cerrar sesión se pierde.
  const [clave, setClave] = useState('')
  const [modelo, setModelo] = useState(MODELOS[0].id)
  const [pregunta, setPregunta] = useState('')
  const [respuesta, setRespuesta] = useState<Respuesta>()
  const [error, setError] = useState<string>()
  const [enviando, setEnviando] = useState(false)

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    if (!pedirConSesion) return
    setError(undefined)
    setRespuesta(undefined)
    setEnviando(true)
    try {
      setRespuesta(
        await pedirConSesion<Respuesta>('/asistente', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Clave-Anthropic': clave.trim(),
          },
          body: JSON.stringify({ pregunta, modelo }),
        }),
      )
    } catch (e) {
      setError(textoDeError(e))
    }
    setEnviando(false)
  }

  return (
    <section className="tarjeta asistente">
      <h2>Asistente con IA</h2>
      <p>
        Pregunta por las heladas, el calor o los datos de una estación. Funciona con tu propia
        clave de la API de Anthropic y el coste se cobra en tu cuenta.
      </p>
      {!pedirConSesion ? (
        <p className="nota">Entra en tu cuenta para usarlo.</p>
      ) : (
        <form className="formulario" onSubmit={enviar}>
          <label className="campo">
            Tu clave de Anthropic
            <input
              type="password"
              autoComplete="off"
              placeholder="sk-ant-..."
              required
              value={clave}
              onChange={(e) => setClave(e.target.value)}
            />
          </label>
          <p className="nota">
            La clave no se guarda: se envía al servidor de AgroAlerta solo para hacer tu pregunta.{' '}
            <a href="https://platform.claude.com/" target="_blank" rel="noopener noreferrer">
              Conseguir una clave
            </a>
          </p>
          <label className="campo">
            Modelo
            <select value={modelo} onChange={(e) => setModelo(e.target.value)}>
              {MODELOS.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.nombre}
                </option>
              ))}
            </select>
          </label>
          <label className="campo">
            Pregunta
            <textarea
              rows={3}
              required
              minLength={3}
              maxLength={500}
              placeholder="¿Qué estaciones tienen riesgo de helada esta semana?"
              value={pregunta}
              onChange={(e) => setPregunta(e.target.value)}
            />
          </label>
          <button type="submit" className="boton principal" disabled={enviando}>
            {enviando ? 'Pensando…' : 'Preguntar'}
          </button>
        </form>
      )}
      {error && (
        <p className="aviso error" role="alert">
          {error}
        </p>
      )}
      {respuesta && (
        <div role="status">
          {/* Se muestra como texto: nada de lo que escriba el modelo se interpreta. */}
          <p className="respuesta">{respuesta.respuesta}</p>
          <p className="nota">
            Respuesta generada por IA; puede equivocarse. Tokens usados:{' '}
            {respuesta.tokens_entrada} de entrada y {respuesta.tokens_salida} de salida.
          </p>
        </div>
      )}
    </section>
  )
}
