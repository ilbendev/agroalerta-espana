interface Props {
  provincias: string[]
  elegida: string
  onElegir: (provincia: string) => void
}

export function SelectorProvincia({ provincias, elegida, onElegir }: Props) {
  return (
    <div className="tarjeta selector-provincia">
      <label className="campo">
        Provincia
        <select value={elegida} onChange={(e) => onElegir(e.target.value)}>
          <option value="">Toda España</option>
          {provincias.map((provincia) => (
            <option key={provincia} value={provincia}>
              {provincia}
            </option>
          ))}
        </select>
      </label>
      <p className="nota">El mapa, los avisos y la lista de estaciones se ajustan a tu elección.</p>
    </div>
  )
}
