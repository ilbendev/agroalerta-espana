import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { BotonArriba } from './BotonArriba'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('solo aparece al bajar y sube al principio', () => {
  const subir = vi.fn()
  vi.stubGlobal('scrollTo', subir)
  vi.stubGlobal('scrollY', 0)
  render(<BotonArriba />)
  expect(screen.queryByRole('button', { name: 'Subir arriba' })).toBeNull()

  vi.stubGlobal('scrollY', 900)
  fireEvent.scroll(window)
  fireEvent.click(screen.getByRole('button', { name: 'Subir arriba' }))

  expect(subir).toHaveBeenCalledWith({ top: 0 })
})
