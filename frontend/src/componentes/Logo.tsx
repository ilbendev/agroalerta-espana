import { useId } from 'react'

/** Una hoja con un punto de aviso: el campo y las alertas. */
export function Logo({ tamano = 40 }: { tamano?: number }) {
  const id = useId()
  return (
    <svg
      className="logo"
      width={tamano}
      height={tamano}
      viewBox="0 0 64 64"
      role="img"
      aria-label="Logotipo de AgroAlerta"
    >
      <defs>
        <linearGradient id={`${id}-fondo`} x1="8" y1="4" x2="58" y2="62" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#22c55e" />
          <stop offset="1" stopColor="#0f766e" />
        </linearGradient>
        <linearGradient id={`${id}-hoja`} x1="32" y1="12" x2="32" y2="54" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#ffffff" />
          <stop offset="1" stopColor="#d1fae5" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill={`url(#${id}-fondo)`} />
      <path d="M0 22C14 8 40 4 64 12V0H16C6 0 0 6 0 16z" fill="#fff" opacity="0.1" />
      <path d="M32 10C49 20 51 40 34 54c-.6.4-1.3.7-2 1C14 44 15 22 32 10z" fill={`url(#${id}-hoja)`} />
      <path d="M32 54V19" fill="none" stroke="#0f766e" strokeWidth="2.4" strokeLinecap="round" />
      <path
        d="M32 41l8-7.5M32 41l-8-7.5M32 32l6.5-6M32 32l-6.5-6M32 49l6-5.5M32 49l-6-5.5"
        fill="none"
        stroke="#0f766e"
        strokeWidth="1.6"
        strokeLinecap="round"
        opacity="0.75"
      />
      <circle cx="49" cy="15" r="6.5" fill="#f59e0b" stroke="#fff" strokeWidth="2.5" />
    </svg>
  )
}
