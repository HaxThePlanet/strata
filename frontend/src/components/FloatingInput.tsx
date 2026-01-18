import { useState, forwardRef, type InputHTMLAttributes } from 'react'
import { Eye, EyeOff, type LucideIcon } from 'lucide-react'

interface FloatingInputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'className'> {
  label: string
  icon?: LucideIcon
  error?: boolean
}

const FloatingInput = forwardRef<HTMLInputElement, FloatingInputProps>(
  ({ label, icon: Icon, type = 'text', error, value, onFocus, onBlur, ...props }, ref) => {
    const [isFocused, setIsFocused] = useState(false)
    const [showPassword, setShowPassword] = useState(false)

    const hasValue = value !== undefined && value !== ''
    const isFloating = isFocused || hasValue
    const isPassword = type === 'password'
    const inputType = isPassword ? (showPassword ? 'text' : 'password') : type

    const handleFocus = (e: React.FocusEvent<HTMLInputElement>) => {
      setIsFocused(true)
      onFocus?.(e)
    }

    const handleBlur = (e: React.FocusEvent<HTMLInputElement>) => {
      setIsFocused(false)
      onBlur?.(e)
    }

    return (
      <div className="relative">
        {/* Input container */}
        <div
          className={`
            relative flex items-center rounded-xl transition-all duration-300
            bg-white/[0.03] border
            ${error
              ? 'border-red-500/50'
              : isFocused
                ? 'border-white/20 shadow-[0_0_0_4px_rgba(37,99,235,0.1)] bg-white/[0.05]'
                : 'border-white/[0.08] hover:border-white/[0.12]'
            }
          `}
        >
          {/* Icon */}
          {Icon && (
            <div className="pl-4">
              <Icon
                className={`
                  w-5 h-5 transition-colors duration-300
                  ${isFocused ? 'text-blue-400' : 'text-white/40'}
                `}
              />
            </div>
          )}

          {/* Input field */}
          <div className="relative flex-1">
            <input
              ref={ref}
              type={inputType}
              value={value}
              onFocus={handleFocus}
              onBlur={handleBlur}
              className={`
                w-full bg-transparent text-white
                ${Icon ? 'pl-3' : 'pl-4'} pr-4 pt-6 pb-2
                focus:outline-none
                placeholder-transparent
              `}
              placeholder={label}
              {...props}
            />

            {/* Floating label */}
            <label
              className={`
                absolute left-0 transition-all duration-300 pointer-events-none
                ${Icon ? 'ml-3' : 'ml-4'}
                ${isFloating
                  ? 'top-2 text-xs text-white/50'
                  : 'top-1/2 -translate-y-1/2 text-base text-white/40'
                }
              `}
            >
              {label}
            </label>
          </div>

          {/* Password toggle */}
          {isPassword && (
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="pr-4 text-white/40 hover:text-white/60 transition-colors duration-200"
              tabIndex={-1}
            >
              {showPassword ? (
                <EyeOff className="w-5 h-5" />
              ) : (
                <Eye className="w-5 h-5" />
              )}
            </button>
          )}
        </div>
      </div>
    )
  }
)

FloatingInput.displayName = 'FloatingInput'

export default FloatingInput
