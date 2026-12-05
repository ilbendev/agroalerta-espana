import { useState, type FormEvent } from 'react'
import { textoDeError } from '../api/cliente'

export type ModoAcceso = 'entrar' | 'registro'

interface Props {
  modo: ModoAcceso
  onEnviar: (email: string, contrasena: string) => Promise<void>
  onCancelar: () => void
}

export function FormularioAcceso({ modo, onEnviar, onCancelar }: Props) {
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [error, setError] = useState<string>()
  const [enviando, setEnviando] = useState(false)
  const registro = modo === 'registro'

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setError(undefined)
    setEnviando(true)
    try {
      await onEnviar(email, contrasena)
    } catch (e) {
      setError(textoDeError(e))
      setEnviando(false)
    }
  }

  return (
    <form className="tarjeta formulario" onSubmit={enviar}>
      <h2>{registro ? 'Crear cuenta' : 'Entrar'}</h2>
      <label className="campo">
        Correo
        <input
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </label>
      <label className="campo">
        Contraseña
        <input
          type="password"
          autoComplete={registro ? 'new-password' : 'current-password'}
          required
          minLength={registro ? 8 : undefined}
          maxLength={128}
          value={contrasena}
          onChange={(e) => setContrasena(e.target.value)}
        />
      </label>
      {registro && <p className="nota">Al menos 8 caracteres.</p>}
      {error && (
        <p className="aviso error" role="alert">
          {error}
        </p>
      )}
      <div className="botones">
        <button type="submit" className="boton principal" disabled={enviando}>
          {registro ? 'Crear cuenta' : 'Entrar'}
        </button>
        <button type="button" className="boton" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </form>
  )
}
