import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { PaginaAcceso } from './PaginaAcceso'

afterEach(cleanup)

function rellenar(contrasena: string, repetida: string) {
  fireEvent.change(screen.getByLabelText('Correo'), { target: { value: 'ana@example.com' } })
  fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: contrasena } })
  fireEvent.change(screen.getByLabelText('Repite la contraseña'), { target: { value: repetida } })
  fireEvent.click(screen.getByRole('button', { name: 'Crear cuenta' }))
}

test('no crea la cuenta si las contraseñas no coinciden', () => {
  const enviar = vi.fn(async () => {})
  render(<PaginaAcceso modo="registro" caducada={false} onEnviar={enviar} onNavegar={vi.fn()} />)

  rellenar('contrasena-1', 'contrasena-2')

  expect(screen.getByRole('alert').textContent).toBe('Las contraseñas no coinciden.')
  expect(enviar).not.toHaveBeenCalled()
})

test('envía el correo y la contraseña al crear la cuenta', () => {
  const enviar = vi.fn(async () => {})
  render(<PaginaAcceso modo="registro" caducada={false} onEnviar={enviar} onNavegar={vi.fn()} />)

  rellenar('contrasena-1', 'contrasena-1')

  expect(enviar).toHaveBeenCalledWith('ana@example.com', 'contrasena-1')
})

test('el enlace para cambiar de página no recarga la web', () => {
  const navegar = vi.fn()
  render(<PaginaAcceso modo="entrar" caducada={false} onEnviar={vi.fn()} onNavegar={navegar} />)

  fireEvent.click(screen.getByRole('link', { name: 'Crear cuenta' }))

  expect(navegar).toHaveBeenCalledWith('/registro')
})
