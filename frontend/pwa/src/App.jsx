import { Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { AuthProvider } from './context/AuthContext'
import MainLayout from './components/layout/MainLayout'
import AdminLayout from './components/layout/AdminLayout'
import AppLayout from './components/layout/AppLayout'
import RequireAuth from './components/auth/RequireAuth'
import LandingPage from './pages/LandingPage'
import PublicProjectsPage from './pages/PublicProjectsPage'
import ResourcesPage from './pages/ResourcesPage'
import TermsPage from './pages/TermsPage'
import PrivacyPage from './pages/PrivacyPage'
import LoginPage from './pages/auth/LoginPage'
import RegisterPage from './pages/auth/RegisterPage'
import VerifyEmailPage from './pages/auth/VerifyEmailPage'
import ForgotPasswordPage from './pages/auth/ForgotPasswordPage'
import ResetPasswordPage from './pages/auth/ResetPasswordPage'
import AcceptInvitationPage from './pages/auth/AcceptInvitationPage'
import ReactivateAccountPage from './pages/auth/ReactivateAccountPage'
import TwoFactorSettingsPage from './pages/auth/TwoFactorSettingsPage'
import NotificationPreferencesPage from './pages/auth/NotificationPreferencesPage'
import AccountDeactivationPage from './pages/auth/AccountDeactivationPage'
import DeactivatedPage from './pages/auth/DeactivatedPage'

/* Authenticated PWA pages */
import AppHome from './pages/app/AppHome'
import AssessmentsPage from './pages/app/AssessmentsPage'
import AssessmentTakePage from './pages/app/AssessmentTakePage'
import AssignmentsPage from './pages/app/AssignmentsPage'
import ResultsPage from './pages/app/ResultsPage'
import CatalogPage from './pages/app/CatalogPage'
import ManageAssessmentsPage from './pages/app/ManageAssessmentsPage'
import AssessmentBuilderPage from './pages/app/AssessmentBuilderPage'
import GradingPage from './pages/app/GradingPage'
import NotificationsPage from './pages/app/NotificationsPage'
import ProfilePage from './pages/app/ProfilePage'
import EventsPage from './pages/app/EventsPage'
import OpportunitiesPage from './pages/app/OpportunitiesPage'
import ProductivityPage from './pages/app/ProductivityPage'
import RecordsPage from './pages/app/RecordsPage'
import ResourcePage from './pages/app/ResourcePage'
import MentorshipPage from './pages/app/MentorshipPage'
import ProjectsPage from './pages/app/ProjectsPage'
import TeachingClassesPage from './pages/app/TeachingClassesPage'

/* Admin pages */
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
import AcademicStructure from './pages/admin/AcademicStructure'
import Institutions from './pages/admin/Institutions'
import SchoolsCoursesUnits from './pages/admin/SchoolsCoursesUnits'
import AcademicYearsSemesters from './pages/admin/AcademicYearsSemesters'
import EnrollmentsMemberships from './pages/admin/EnrollmentsMemberships'
import InstitutionTransitions from './pages/admin/InstitutionTransitions'
import InstitutionSubscriptions from './pages/admin/InstitutionSubscriptions'
import UnitProposalQueue from './pages/admin/UnitProposalQueue'
import BreakGlass from './pages/admin/BreakGlass'
import RegionalDashboard from './pages/admin/RegionalDashboard'
import RegionalApprovals from './pages/admin/RegionalApprovals'

function HubRedirect() {
  return <Navigate to="/app" replace />
}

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

        {/* Auth Routes — one login for every role */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/accept-invitation" element={<AcceptInvitationPage />} />
        <Route path="/reactivate" element={<ReactivateAccountPage />} />
        <Route path="/deactivated" element={<DeactivatedPage />} />

        {/* Role-aware academic PWA */}
        <Route path="/app" element={<RequireAuth allowedTypes={['student', 'solo_learner', 'external', 'lecturer', 'admin', 'super_admin']} />}>
          <Route element={<AppLayout />}>
            <Route index element={<AppHome />} />
            <Route path="assessments" element={<AssessmentsPage />} />
            <Route path="assessments/:assessmentId" element={<AssessmentTakePage />} />
            <Route path="assignments" element={<AssignmentsPage />} />
            <Route path="results" element={<ResultsPage />} />
            <Route path="catalog" element={<CatalogPage />} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="events" element={<EventsPage />} />
            <Route path="opportunities" element={<OpportunitiesPage />} />
            <Route path="productivity" element={<ProductivityPage />} />
            <Route path="records" element={<RecordsPage />} />
            <Route path="records/:slug" element={<ResourcePage />} />
            <Route path="mentorship" element={<MentorshipPage />} />
            <Route path="projects" element={<ProjectsPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="settings/two-factor" element={<TwoFactorSettingsPage />} />
            <Route path="settings/notifications" element={<NotificationPreferencesPage />} />
            <Route path="settings/deactivate" element={<AccountDeactivationPage />} />
            <Route path="teaching" element={<ManageAssessmentsPage />} />
            <Route path="teaching/classes" element={<TeachingClassesPage />} />
            <Route path="teaching/grading" element={<GradingPage />} />
            <Route path="teaching/:assessmentId" element={<AssessmentBuilderPage />} />
          </Route>
        </Route>

        <Route path="/assessment/:assessmentId" element={<RequireAuth allowedTypes={['student', 'solo_learner', 'lecturer', 'admin', 'super_admin']} />}>
          <Route element={<AppLayout />}><Route index element={<AssessmentTakePage />} /></Route>
        </Route>

        {/* Super Admin Routes */}
        <Route path="/admin/*" element={<RequireAuth allowedTypes={[]} allowedRoles={['regional_admin', 'super_admin']} />}>
          <Route element={<AdminLayout />}>
          <Route path="regional" element={<RegionalDashboard />} />
          <Route path="regional/approvals" element={<RegionalApprovals />} />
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
          <Route path="academic-structure" element={<AcademicStructure />} />
          <Route path="institutions" element={<Institutions />} />
          <Route path="schools-courses-units" element={<SchoolsCoursesUnits />} />
          <Route path="academic-years-semesters" element={<AcademicYearsSemesters />} />
          <Route path="enrollments" element={<EnrollmentsMemberships />} />
          <Route path="institution-transitions" element={<InstitutionTransitions />} />
          <Route path="institution-subscriptions" element={<InstitutionSubscriptions />} />
          <Route path="unit-approvals" element={<UnitProposalQueue />} />
          <Route path="break-glass" element={<BreakGlass />} />
          <Route path="invitations" element={<Users />} />
          <Route index element={<Dashboard />} />
          </Route>
        </Route>

        {/* Hub redirects from backend */}
        <Route path="/hub/super-admin" element={<AdminLayout />}>
          <Route index element={<Dashboard />} />
        </Route>
        <Route path="/hub/:hub" element={<HubRedirect />} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  )
}

export default App
