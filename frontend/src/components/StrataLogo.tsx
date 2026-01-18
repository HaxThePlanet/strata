interface StrataLogoProps {
  size?: number
  className?: string
  variant?: 'icon' | 'login'
  showGlow?: boolean
}

export default function StrataLogo({
  size = 32,
  className = '',
  variant = 'icon',
  showGlow = false,
}: StrataLogoProps) {
  const isLogin = variant === 'login'
  const glowFilter = showGlow ? 'url(#glow)' : undefined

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
        {/* Gradient for outer hexagon stroke */}
        <linearGradient id="hexStroke" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#60a5fa" />
          <stop offset="50%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#1d4ed8" />
        </linearGradient>

        {/* Gradients for internal strata layers */}
        <linearGradient id="strataTop" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#60a5fa" />
          <stop offset="100%" stopColor="#93c5fd" />
        </linearGradient>

        <linearGradient id="strataMid" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#3b82f6" />
          <stop offset="100%" stopColor="#60a5fa" />
        </linearGradient>

        <linearGradient id="strataBottom" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#1d4ed8" />
          <stop offset="100%" stopColor="#3b82f6" />
        </linearGradient>

        {/* Glow effect for login variant */}
        {showGlow && (
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2" result="coloredBlur" />
            <feMerge>
              <feMergeNode in="coloredBlur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        )}

        {/* Clip path for hexagon shape */}
        <clipPath id="hexClip">
          <path d="M32 4 L56 18 L56 46 L32 60 L8 46 L8 18 Z" />
        </clipPath>
      </defs>

      {/* Outer hexagon */}
      <path
        d="M32 4 L56 18 L56 46 L32 60 L8 46 L8 18 Z"
        fill="none"
        stroke="url(#hexStroke)"
        strokeWidth={isLogin ? 2.5 : 2}
        filter={glowFilter}
      />

      {/* Internal strata layers (clipped to hexagon) */}
      <g clipPath="url(#hexClip)">
        {/* Top layer */}
        <rect
          x="16"
          y="18"
          width="32"
          height="6"
          rx="1.5"
          fill="url(#strataTop)"
          opacity="0.9"
        />

        {/* Middle layer */}
        <rect
          x="14"
          y="29"
          width="36"
          height="6"
          rx="1.5"
          fill="url(#strataMid)"
          opacity="0.95"
        />

        {/* Bottom layer */}
        <rect
          x="16"
          y="40"
          width="32"
          height="6"
          rx="1.5"
          fill="url(#strataBottom)"
          opacity="0.9"
        />
      </g>

      {/* Subtle inner highlight on hexagon */}
      <path
        d="M32 6 L54 19 L54 45 L32 58 L10 45 L10 19 Z"
        fill="none"
        stroke="rgba(255,255,255,0.1)"
        strokeWidth="1"
      />
    </svg>
  )
}
