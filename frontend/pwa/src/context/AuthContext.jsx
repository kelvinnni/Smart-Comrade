import { createContext, useContext, useEffect, useState } from 'react'
import api, { idleExpired } from '../services/api'

const AuthContext = createContext(null)
const resetTheme = () => {
  localStorage.setItem('smart_comrade_theme', 'light')
  document.documentElement.dataset.theme = 'light'
}

function readStoredUser() {
  try {
    const raw = localStorage.getItem('sc_user')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let cancelled = false

    const bootstrap = async () => {
      const token = sessionStorage.getItem('sc_token')
      if (!token) {
        resetTheme()
        setIsLoading(false)
        return
      }

      const stored = readStoredUser()
      if (stored) {
        setUser(stored)
        setIsAuthenticated(true)
      }

      try {
        const [{ data }, { data: access }] = await Promise.all([
          api.get('/auth/me'),
          api.get('/auth/me/roles'),
        ])
        if (cancelled) return
        const verifiedUser = { ...data, role_codes: access.role_codes || [], permission_codes: access.permission_codes || [] }
        setUser(verifiedUser)
        setIsAuthenticated(true)
        localStorage.setItem('sc_user', JSON.stringify(verifiedUser))
      } catch {
        if (cancelled) return
        sessionStorage.removeItem('sc_token')
        localStorage.removeItem('sc_user')
        setUser(null)
        setIsAuthenticated(false)
        resetTheme()
      } finally {
        if (!cancelled) setIsLoading(false)
      }
    }

    bootstrap()
    return () => {
      cancelled = true
    }
  }, [])

  const login = async (userData, token) => {
    sessionStorage.setItem('sc_token', token)
    let verifiedUser = userData
    try {
      const { data } = await api.get('/auth/me/roles')
      verifiedUser = { ...userData, role_codes: data.role_codes || [], permission_codes: data.permission_codes || [] }
    } catch {
      verifiedUser = { ...userData, role_codes: [], permission_codes: [] }
    }
    localStorage.setItem('sc_user', JSON.stringify(verifiedUser))
    setUser(verifiedUser)
    setIsAuthenticated(true)
    return verifiedUser
  }

  const refreshUser = async () => {
    const [{ data }, { data: access }] = await Promise.all([api.get('/auth/me'), api.get('/auth/me/roles')])
    const verifiedUser = { ...data, role_codes: access.role_codes || [], permission_codes: access.permission_codes || [] }
    localStorage.setItem('sc_user', JSON.stringify(verifiedUser))
    setUser(verifiedUser)
    setIsAuthenticated(true)
    return verifiedUser
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // Local session still has to be cleared if the server call fails.
    } finally {
      sessionStorage.removeItem('sc_token')
      localStorage.removeItem('sc_user')
      resetTheme()
      setUser(null)
      setIsAuthenticated(false)
    }
  }

  // Client-side idle expiry. The backend session remains authoritative; this
  // closes the tab's UI when the shared-device idle window elapses.
  useEffect(() => {
    if (!isAuthenticated) return undefined
    const timer = window.setInterval(() => {
      if (idleExpired()) logout()
    }, 60_000)
    return () => window.clearInterval(timer)
  }, [isAuthenticated])

  return (
    <AuthContext.Provider value={{ user, isAuthenticated, isLoading, login, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
