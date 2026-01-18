import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { AlertCircle, Loader2 } from 'lucide-react'
import { Mail, Lock } from 'lucide-react'
import FloatingInput from '../components/FloatingInput'
import StrataLogo from '../components/StrataLogo'

export default function LoginPage() {
  const navigate = useNavigate()
  const login = useAuthStore((state) => state.login)
  const [email, setEmail] = useState('admin@miner.io')
  const [password, setPassword] = useState('admin123')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError('Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center px-4 relative overflow-hidden">
      {/* Ambient Background Orbs */}
      <div
        className="absolute top-1/4 -left-48 w-[500px] h-[500px] rounded-full blur-[128px] opacity-60 animate-float-orb-1"
        style={{ background: 'radial-gradient(circle, rgba(37, 99, 235, 0.4) 0%, transparent 70%)' }}
      />
      <div
        className="absolute bottom-1/3 -right-32 w-[400px] h-[400px] rounded-full blur-[128px] opacity-50 animate-float-orb-2"
        style={{ background: 'radial-gradient(circle, rgba(124, 58, 237, 0.35) 0%, transparent 70%)' }}
      />
      <div
        className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] rounded-full blur-[128px] opacity-30 animate-float-orb-3"
        style={{ background: 'radial-gradient(circle, rgba(6, 182, 212, 0.3) 0%, transparent 70%)' }}
      />

      {/* Glass Card */}
      <div className="w-full max-w-md relative z-10">
        <div
          className="relative rounded-2xl px-10 py-12 backdrop-blur-xl overflow-hidden"
          style={{
            background: 'linear-gradient(135deg, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0.03) 100%)',
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(255,255,255,0.08)',
          }}
        >
          {/* Top highlight line */}
          <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/25 to-transparent" />

          {/* Logo Section */}
          <div className="text-center mb-10 animate-fade-in-up">
            <div className="flex justify-center mb-5">
              <div
                className="relative p-4 rounded-2xl animate-logo-breathe animate-logo-glow"
                style={{
                  background: 'linear-gradient(135deg, rgba(37, 99, 235, 0.25) 0%, rgba(124, 58, 237, 0.2) 100%)',
                  border: '1px solid rgba(255,255,255,0.1)',
                }}
              >
                <StrataLogo size={80} variant="login" showGlow />
              </div>
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">Strata</h1>
            <p className="mt-2 text-white/50 text-sm">Welcome back</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Error Message */}
            {error && (
              <div className="flex items-center gap-3 p-4 rounded-xl bg-red-500/10 border border-red-500/20 animate-error-enter">
                <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
                <span className="text-red-400 text-sm">{error}</span>
              </div>
            )}

            {/* Email Input */}
            <div className="animate-fade-in-up animate-delay-100">
              <FloatingInput
                id="email"
                type="email"
                label="Email address"
                icon={Mail}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                error={!!error}
                required
                autoComplete="email"
              />
            </div>

            {/* Password Input */}
            <div className="animate-fade-in-up animate-delay-200">
              <FloatingInput
                id="password"
                type="password"
                label="Password"
                icon={Lock}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                error={!!error}
                required
                autoComplete="current-password"
              />
            </div>

            {/* Submit Button */}
            <div className="animate-fade-in-up animate-delay-300 pt-2">
              <button
                type="submit"
                disabled={loading}
                className={`
                  relative w-full py-3.5 rounded-xl font-medium text-white
                  transition-all duration-300 overflow-hidden
                  ${loading
                    ? 'bg-blue-600/50 cursor-not-allowed'
                    : 'bg-gradient-to-r from-blue-600 to-blue-500 hover:shadow-[0_0_30px_rgba(37,99,235,0.4)] hover:scale-[1.01]'
                  }
                `}
              >
                {/* Shimmer overlay */}
                {!loading && (
                  <div className="absolute inset-0 btn-shimmer" />
                )}

                {/* Button content */}
                <span className="relative flex items-center justify-center gap-2">
                  {loading ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spinner" />
                      <span>Signing in...</span>
                    </>
                  ) : (
                    'Sign in'
                  )}
                </span>
              </button>
            </div>
          </form>

          {/* Footer */}
          <div className="mt-8 text-center animate-fade-in-up animate-delay-400">
            <p className="text-white/40 text-xs">
              Secure authentication powered by Strata
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
