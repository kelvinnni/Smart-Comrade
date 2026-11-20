import { Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider } from './context/AuthContext'
import MainLayout from './components/layout/MainLayout'
import AdminLayout from './components/layout/AdminLayout'
import LandingPage from './pages/LandingPage'
import PublicProjectsPage from './pages/PublicProjectsPage'
import ResourcesPage from './pages/ResourcesPage'
import TermsPage from './pages/TermsPage'
import PrivacyPage from './pages/PrivacyPage'
import LoginPage from './pages/auth/LoginPage'

/* Super Admin pages */
import Dashboard from './pages/admin/Dashboard'
import Analytics from './pages/admin/Analytics'
import Pricing from './pages/admin/Pricing'
import Environments from './pages/admin/Environments'
import Idempotency from './pages/admin/Idempotency'
import Rollout from './pages/admin/Rollout'
import KillSwitches from './pages/admin/KillSwitches'
import Encryption from './pages/admin/Encryption'
import Reports from './pages/admin/Reports'
import Moderation from './pages/admin/Moderation'
import Incidents from './pages/admin/Incidents'
import Users from './pages/admin/Users'
import SystemConfig from './pages/admin/SystemConfig'
import Audit from './pages/admin/Audit'
import Roles from './pages/admin/Roles'

function App() {
  return (
    <AuthProvider>
      <Toaster position="top-right" />

      <Routes>
        {/* Public Site Routes */}
        <Route path="/" element={<MainLayout />}>
          <Route index element={<LandingPage />} />
          <Route path="projects" element={<PublicProjectsPage />} />
          <Route path="resources" element={<ResourcesPage />} />
          <Route path="terms" element={<TermsPage />} />
          <Route path="privacy" element={<PrivacyPage />} />
        </Route>

        {/* Auth Routes */}
        <Route path="/login" element={<LoginPage />} />

        {/* Super Admin Routes */}
        <Route path="/admin/*" element={<AdminLayout />}>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="analytics" element={<Analytics />} />
          <Route path="pricing" element={<Pricing />} />
          <Route path="environments" element={<Environments />} />
          <Route path="idempotency" element={<Idempotency />} />
          <Route path="rollout" element={<Rollout />} />
          <Route path="kill-switches" element={<KillSwitches />} />
          <Route path="encryption" element={<Encryption />} />
          <Route path="reports" element={<Reports />} />
          <Route path="moderation" element={<Moderation />} />
          <Route path="incidents" element={<Incidents />} />
          <Route path="users" element={<Users />} />
          <Route path="config" element={<SystemConfig />} />
          <Route path="audit" element={<Audit />} />
          <Route path="roles" element={<Roles />} />
          <Route index element={<Dashboard />} />
        </Route>

        {/* Hub redirects from backend (e.g. /hub/super-admin) */}
        <Route path="/hub/super-admin" element={<AdminLayout />}>
          <Route index element={<Dashboard />} />
        </Route>
      </Routes>
    </AuthProvider>
  )
}

export default App
