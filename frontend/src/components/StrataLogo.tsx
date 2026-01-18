interface StrataLogoProps {
  size?: number
  className?: string
  variant?: 'icon' | 'login'
  showGlow?: boolean
}

export default function StrataLogo({
  size = 32,
  className = '',
  variant = 'login',
  showGlow = false,
}: StrataLogoProps) {
  const isLogin = variant === 'login'
  const id = Math.random().toString(36).slice(2, 8)

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <defs>
        {/* Vertical gradient for the S layers */}
        <linearGradient id={`strataGrad-${id}`} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#93c5fd" />
          <stop offset="35%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#1e40af" />
        </linearGradient>

        {/* Glow effect */}
        {showGlow && (
          <filter id={`glow-${id}`} x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        )}
      </defs>

      {/* Layered S shape - 4 horizontal bars forming an abstract S */}
      <g filter={showGlow ? `url(#glow-${id})` : undefined}>
        {/* Top bar - curves right */}
        <path
          d="M16 8 H44 Q52 8 52 16 Q52 20 44 20 H24"
          fill="none"
          stroke={`url(#strataGrad-${id})`}
          strokeWidth={isLogin ? 6 : 5}
          strokeLinecap="round"
        />

        {/* Upper-mid bar - connects right side */}
        <path
          d="M28 24 H46 Q54 24 54 32"
          fill="none"
          stroke={`url(#strataGrad-${id})`}
          strokeWidth={isLogin ? 6 : 5}
          strokeLinecap="round"
        />

        {/* Lower-mid bar - connects left side */}
        <path
          d="M10 32 Q10 40 18 40 H36"
          fill="none"
          stroke={`url(#strataGrad-${id})`}
          strokeWidth={isLogin ? 6 : 5}
          strokeLinecap="round"
        />

        {/* Bottom bar - curves left */}
        <path
          d="M40 44 H20 Q12 44 12 52 Q12 56 20 56 H48"
          fill="none"
          stroke={`url(#strataGrad-${id})`}
          strokeWidth={isLogin ? 6 : 5}
          strokeLinecap="round"
        />
      </g>
    </svg>
  )
}
