import { lazy, Suspense } from 'react'
import type { PuntoDia } from '../lib/series'

// La librería de gráficas es lo más pesado: se descarga aparte para que el mapa
// y los avisos aparezcan antes.
const Graficas = lazy(() => import('./Graficas').then((m) => ({ default: m.Graficas })))

export function GraficasDiferidas({ dias }: { dias: PuntoDia[] }) {
  return (
    <Suspense fallback={<p className="aviso">Cargando gráficas…</p>}>
      <Graficas dias={dias} />
    </Suspense>
  )
}
