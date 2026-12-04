import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

export default function RequireAuth({ allowedTypes, allowedRoles }) {
  const { isAuthenticated, isLoading, user } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <span className="h-8 w-8 animate-spin rounded-full border-4 border-brand-teal border-t-transparent" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  const typeAllowed = !allowedTypes || allowedTypes.includes(user?.user_type)
  const roleAllowed = allowedRoles?.some((role) => user?.role_codes?.includes(role))
  if (!typeAllowed && !roleAllowed) {
    return <Navigate to="/" replace />
  }

  return <Outlet />
}
