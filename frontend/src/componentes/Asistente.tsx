import { useState, type FormEvent } from 'react'
import { textoDeError } from '../api/cliente'
import { PROVEEDORES } from '../lib/proveedores'

// El coste es una estimación por pregunta, en dólares. Nombres cortos: en móvil no caben más.
const MODELOS_ANTHROPIC = [
  { id: 'claude-opus-5-5', nombre: 'Opus 5.5 · 0,08 $/pregunta' },
  { id: 'claude-sonnet-5-5', nombre: 'Sonnet 5.5 · 0,04 $/pregunta' },
  { id: 'claude-haiku-5-5', nombre: 'Haiku 5.5 · 0,002 $/pregunta' },
]

interface Respuesta {
  respuesta: string
  tokens_entrada: number
  tokens_salida: number
}

interface Props {
  /** Sin sesión iniciada no se puede preguntar. */
  pedirConSesion?: <T>(ruta: string, opciones?: RequestInit) => Promise<T>
  onRegistro: () => void
}

export function Asistente({ pedirConSesion, onRegistro }: Props) {
  const [proveedor, setProveedor] = useState(PROVEEDORES[0])
  // La clave solo vive en memoria: al recargar o cerrar sesión se pierde.
  const [clave, setClave] = useState('')
  const [modelo, setModelo] = useState(MODELOS_ANTHROPIC[0].id)
  const [modelos, setModelos] = useState<string[]>([])
  const [pregunta, setPregunta] = useState('')
  const [respuesta, setRespuesta] = useState<Respuesta>()
  const [error, setError] = useState<string>()
  const [enviando, setEnviando] = useState(false)
  const [buscando, setBuscando] = useState(false)
  const anthropic = proveedor.id === 'anthropic'
  const nombre = proveedor.nombre.split(' (')[0]

  function cambiarProveedor(id: string) {
    const nuevo = PROVEEDORES.find((p) => p.id === id) ?? PROVEEDORES[0]
    setProveedor(nuevo)
    // La clave se borra: la de un proveedor nunca debe enviarse a otro.
    setClave('')
    setModelo(nuevo.id === 'anthropic' ? MODELOS_ANTHROPIC[0].id : '')
    setModelos([])
    setRespuesta(undefined)
    setError(undefined)
  }

  function enviarConClave<T>(ruta: string, cuerpo: object) {
    return pedirConSesion!<T>(ruta, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Clave-IA': clave.trim() },
      body: JSON.stringify(cuerpo),
    })
  }

  async function buscarModelos() {
    setError(undefined)
    setBuscando(true)
    try {
      const { modelos: lista } = await enviarConClave<{ modelos: string[] }>('/asistente/modelos', {
        proveedor: proveedor.id,
      })
      setModelos(lista)
      if (lista.length === 0) setError(`${nombre} no ha devuelto ningún modelo.`)
    } catch (e) {
      setError(textoDeError(e))
    }
    setBuscando(false)
  }

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    if (!pedirConSesion) return
    setError(undefined)
    setRespuesta(undefined)
    setEnviando(true)
    try {
      setRespuesta(
        await enviarConClave<Respuesta>('/asistente', {
          pregunta,
          proveedor: proveedor.id,
          modelo: modelo.trim(),
        }),
      )
    } catch (e) {
      setError(textoDeError(e))
    }
    setEnviando(false)
  }

  return (
    <section
      className={`tarjeta asistente ${pedirConSesion ? '' : 'invitacion'}`}
      id="asistente"
    >
      <h2>Asistente con IA</h2>
      <p>
        Pregunta por las heladas, el calor o los datos de una estación. Funciona con la IA que tú
        elijas y tu propia clave; el coste, si lo hay, se cobra en tu cuenta.
      </p>
      {!pedirConSesion ? (
        <div className="invitacion-accion">
          <button type="button" className="boton principal grande" onClick={onRegistro}>
            Crea tu cuenta para usarlo
          </button>
        </div>
      ) : (
        <form className="formulario" onSubmit={enviar}>
          <label className="campo">
            Proveedor de IA
            <select value={proveedor.id} onChange={(e) => cambiarProveedor(e.target.value)}>
              {PROVEEDORES.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.nombre}
                </option>
              ))}
            </select>
          </label>
          <label className="campo">
            Tu clave de API
            <input
              type="password"
              autoComplete="off"
              placeholder={anthropic ? 'sk-ant-...' : `Clave de ${nombre}`}
              required
              value={clave}
              onChange={(e) => {
                setClave(e.target.value)
                setModelos([])
              }}
            />
          </label>
          <p className="nota">
            La clave no se guarda: se envía al servidor de AgroAlerta solo para preguntar a {nombre}.{' '}
            <a href={proveedor.claves} target="_blank" rel="noopener noreferrer">
              Conseguir una clave
            </a>
          </p>
          <div className="campo-modelo">
            <label className="campo">
              Modelo
              {anthropic ? (
                <select value={modelo} onChange={(e) => setModelo(e.target.value)}>
                  {MODELOS_ANTHROPIC.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.nombre}
                    </option>
                  ))}
                </select>
              ) : modelos.length > 0 ? (
                <select value={modelo} required onChange={(e) => setModelo(e.target.value)}>
                  <option value="">Elige un modelo…</option>
                  {modelos.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  required
                  placeholder="Nombre del modelo"
                  value={modelo}
                  onChange={(e) => setModelo(e.target.value)}
                />
              )}
            </label>
            {!anthropic && (
              <button
                type="button"
                className="boton"
                disabled={buscando || clave.trim() === ''}
                onClick={buscarModelos}
              >
                {buscando ? 'Buscando…' : 'Ver modelos'}
              </button>
            )}
          </div>
          {!anthropic && (
            <p className="nota nota-modelo">
              Elige un modelo de chat que admita herramientas (<i>tool calling</i>).
            </p>
          )}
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
