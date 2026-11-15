import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { getCurrentUser, login as loginRequest, logout as logoutRequest } from '@/api/auth'
import { apiClient } from '@/api/client'
import type { LoginRequest, TokenResponse, User } from '@/types/api'

const TOKEN_KEY = 'boutique_access_token'

type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated'
interface AuthContextValue {
  status: AuthStatus
  token: string | null
  user: User | null
  login: (payload: LoginRequest) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY))
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>(() => (localStorage.getItem(TOKEN_KEY) ? 'loading' : 'unauthenticated'))

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY)
    setToken(null)
    setUser(null)
    setStatus('unauthenticated')
  }

  useEffect(() => {
    if (!token) return
    getCurrentUser()
      .then((currentUser) => {
        setUser(currentUser)
        setStatus('authenticated')
      })
      .catch(clearSession)
  }, [token])

  useEffect(() => {
    const onExpired = () => clearSession()
    window.addEventListener('auth:expired', onExpired)
    return () => window.removeEventListener('auth:expired', onExpired)
  }, [])

  async function login(payload: LoginRequest) {
    const response: TokenResponse = await loginRequest(payload)
    localStorage.setItem(TOKEN_KEY, response.access_token)
    setToken(response.access_token)
    setUser(response.user)
    setStatus('authenticated')
  }

  async function logout() {
    try {
      if (token) await logoutRequest()
    } finally {
      clearSession()
    }
  }

  const value = useMemo(() => ({ status, token, user, login, logout }), [status, token, user])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside AuthProvider')
  return value
}

export function configureAuthInterceptors() {
  apiClient.interceptors.request.use((config) => {
    const accessToken = localStorage.getItem(TOKEN_KEY)
    if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
    return config
  })
  apiClient.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401) window.dispatchEvent(new Event('auth:expired'))
      return Promise.reject(error)
    },
  )
}
