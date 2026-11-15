import { useState, type FormEvent } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { usePageTitle } from '@/hooks/usePageTitle'

export function LoginPage() {
  usePageTitle('Sign In')
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setIsSubmitting(true)
    try {
      await login({ email, password })
      const from = (location.state as { from?: string } | null)?.from ?? '/'
      navigate(from, { replace: true })
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Invalid credentials. Please verify your email and password.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const fillOwnerCredentials = () => {
    setEmail('test@example.com')
    setPassword('test12345')
    setError(null)
  }

  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-[#f8f7f4] px-4 py-12">
      <div className="w-full max-w-sm">
        {/* Brand Header */}
        <div className="mb-6 text-center">
          <div className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-[#0c3f32] to-[#04241b] border border-[#d4973b]/40 text-[#f6d78a] font-bold text-sm tracking-wider mb-3 shadow-xs">
            LT
          </div>
          <h1 className="text-xl font-semibold tracking-tight text-[#191c1b]">
            Luxe Threads Boutique
          </h1>
          <p className="mt-1 text-xs text-[#5e6662]">
            Sign in to access the enterprise management console
          </p>
        </div>

        {/* Card */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-6 shadow-xs">
          <form onSubmit={onSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-[#29312d] mb-1.5">
                Email address
              </label>
              <input
                required
                type="email"
                autoComplete="email"
                placeholder="name@luxethreads.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded border border-[#dcd9ce] bg-white px-3 py-2 text-sm text-[#191c1b] placeholder-[#8e9792] outline-none transition-colors focus:border-[#064e3b] focus:ring-1 focus:ring-[#064e3b]"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-[#29312d] mb-1.5">
                Password
              </label>
              <input
                required
                type="password"
                autoComplete="current-password"
                placeholder="••••••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded border border-[#dcd9ce] bg-white px-3 py-2 text-sm text-[#191c1b] placeholder-[#8e9792] outline-none transition-colors focus:border-[#064e3b] focus:ring-1 focus:ring-[#064e3b]"
              />
            </div>

            {error && (
              <div role="alert" className="rounded border border-[#fecdd3] bg-[#fef2f2] p-2.5 text-xs text-[#be123c]">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded bg-[#064e3b] py-2 text-sm font-medium text-white hover:bg-[#043d2e] transition-colors disabled:cursor-not-allowed disabled:opacity-60 shadow-xs"
            >
              {isSubmitting ? 'Authenticating…' : 'Sign In'}
            </button>
          </form>

          {/* Quick Development Demo Credentials Helper */}
          <div className="mt-5 pt-4 border-t border-[#f0eeea]">
            <p className="text-[11px] text-[#5e6662] mb-2 text-center font-medium">
              Demo Environment Auto-Fill
            </p>
            <button
              type="button"
              onClick={fillOwnerCredentials}
              className="w-full rounded border border-[#e8e6df] bg-[#f8f7f4] hover:bg-[#f2f0ea] hover:border-[#064e3b]/40 py-1.5 text-xs text-[#064e3b] font-medium transition-colors cursor-pointer"
            >
              Fill Credentials (test@example.com)
            </button>
          </div>
        </div>

        {/* Footer info */}
        <p className="mt-6 text-center text-xs text-[#8e9792]">
          Luxe Threads Management System • Phase 16 Production Ready
        </p>
      </div>
    </main>
  )
}
