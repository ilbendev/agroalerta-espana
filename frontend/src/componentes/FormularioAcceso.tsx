import { useState, type FormEvent } from 'react'
import { textoDeError } from '../api/cliente'

export type ModoAcceso = 'entrar' | 'registro'

interface Props {
  modo: ModoAcceso
  onEnviar: (email: string, contrasena: string) => Promise<void>
}

export function FormularioAcceso({ modo, onEnviar }: Props) {
  const [email, setEmail] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [repetida, setRepetida] = useState('')
  const [visible, setVisible] = useState(false)
  const [error, setError] = useState<string>()
  const [enviando, setEnviando] = useState(false)
  const registro = modo === 'registro'
  const tipo = visible ? 'text' : 'password'

  async function enviar(evento: FormEvent) {
    evento.preventDefault()
    setError(undefined)
    if (registro && contrasena !== repetida) {
      setError('Las contraseñas no coinciden.')
      return
    }
    setEnviando(true)
    try {
      await onEnviar(email, contrasena)
    } catch (e) {
      setError(textoDeError(e))
      setEnviando(false)
    }
  }

  return (
    <form className="formulario" onSubmit={enviar}>
      <label className="campo">
        Correo
        <input
          type="email"
          autoComplete="email"
          // Es la única tarea de la página, así que el cursor empieza aquí.
          autoFocus
          required
          placeholder="tu@correo.es"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
      </label>
      <label className="campo">
        Contraseña
        <input
          type={tipo}
          autoComplete={registro ? 'new-password' : 'current-password'}
          required
          minLength={registro ? 8 : undefined}
          maxLength={128}
          value={contrasena}
          onChange={(e) => setContrasena(e.target.value)}
        />
      </label>
      {registro && (
        <>
          <p className={`nota requisito ${contrasena.length >= 8 ? 'cumplido' : ''}`}>
            Al menos 8 caracteres.
          </p>
          <label className="campo">
            Repite la contraseña
            <input
              type={tipo}
              autoComplete="new-password"
              required
              maxLength={128}
              value={repetida}
              onChange={(e) => setRepetida(e.target.value)}
            />
          </label>
        </>
      )}
      <label className="casilla">
        <input type="checkbox" checked={visible} onChange={(e) => setVisible(e.target.checked)} />
        Mostrar contraseña
      </label>
      {error && (
        <p className="aviso error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" className="boton principal grande ancho" disabled={enviando}>
        {enviando ? 'Un momento…' : registro ? 'Crear cuenta' : 'Iniciar sesión'}
      </button>
    </form>
  )
}
