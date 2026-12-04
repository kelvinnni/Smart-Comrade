import { Outlet, useNavigate, useLocation, NavLink, Navigate } from 'react-router-dom';
import { useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { StepUpProvider } from '../../context/StepUpContext';
import ThemeToggle from './ThemeToggle';
import { LogOut } from 'lucide-react';

const NAV = [
  { name: 'Dashboard', path: '/admin/dashboard' },
  { name: 'Analytics', path: '/admin/analytics' },
  { name: 'Users', path: '/admin/users' },
  { name: 'Roles', path: '/admin/roles' },
  { name: 'Audit', path: '/admin/audit' },
  { name: 'Configuration', path: '/admin/config' },
  { name: 'Break-Glass', path: '/admin/break-glass' },
  { name: 'Pricing', path: '/admin/pricing' },
  { name: 'Environments', path: '/admin/environments' },
  { name: 'Idempotency', path: '/admin/idempotency' },
  { name: 'Rollout', path: '/admin/rollout' },
  { name: 'Kill switches', path: '/admin/kill-switches' },
  { name: 'Encryption', path: '/admin/encryption' },
  { name: 'Reports', path: '/admin/reports' },
  { name: 'Moderation', path: '/admin/moderation' },
  { name: 'Incidents', path: '/admin/incidents' },
  { name: 'Academic structure', path: '/admin/academic-structure' },
  { name: 'Institutions', path: '/admin/institutions' },
  { name: 'Institution subscriptions', path: '/admin/institution-subscriptions' },
  { name: 'Schools & units', path: '/admin/schools-courses-units' },
  { name: 'Years & semesters', path: '/admin/academic-years-semesters' },
  { name: 'Enrollments', path: '/admin/enrollments' },
  { name: 'Transitions', path: '/admin/institution-transitions' },
  { name: 'Unit approvals', path: '/admin/unit-approvals' },
];

const REGIONAL_NAV = [
  { name: 'Regional dashboard', path: '/admin/regional' },
  { name: 'Approval queues', path: '/admin/regional/approvals' },
];

export default function AdminLayout() {
  const { user, logout, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const regionalOnly = user?.role_codes?.includes('regional_admin') && !['admin', 'super_admin'].includes(user?.user_type) && !user?.role_codes?.includes('super_admin');
  const canAdmin = ['super_admin', 'regional_admin'].some((role) => user?.role_codes?.includes(role));

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  useEffect(() => {
    if (!isAuthenticated || !canAdmin) navigate('/login');
  }, [isAuthenticated, canAdmin, navigate]);

  if (!isAuthenticated || !canAdmin) return null;
  if (regionalOnly && !location.pathname.startsWith('/admin/regional')) return <Navigate to="/admin/regional" replace />;

  const items = regionalOnly ? REGIONAL_NAV : NAV;

  return (
    <div className="min-h-screen bg-background font-serif text-text-primary lg:flex">
      {/* Sidebar: all administration modules live here instead of the header. */}
      <aside className="border-b border-border bg-surface/95 backdrop-blur lg:sticky lg:top-0 lg:h-screen lg:w-64 lg:shrink-0 lg:overflow-y-auto lg:border-b-0 lg:border-r">
        <div className="flex items-center gap-3 px-4 py-3">
          <span className="flex h-9 w-9 items-center justify-center bg-brand-teal font-heading text-sm font-bold text-white">SC</span>
          <div className="min-w-0">
            <p className="font-heading text-sm font-bold tracking-wide">SMART COMRADE</p>
            <p className="sc-eyebrow">{regionalOnly ? 'Regional administration' : 'Platform administration'}</p>
          </div>
        </div>
        <nav
          className="flex gap-0 overflow-x-auto px-2 pb-2 lg:flex-col lg:overflow-visible lg:px-2 lg:pb-4"
          aria-label="Administration modules"
        >
          {items.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `shrink-0 whitespace-nowrap rounded-md px-3 py-2 text-sm font-bold transition-colors lg:whitespace-normal ${
                  isActive
                    ? 'bg-brand-teal/10 text-brand-teal'
                    : 'text-text-secondary hover:bg-border/40 hover:text-text-primary'
                }`
              }
            >
              {item.name}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 border-b border-border bg-surface/95 backdrop-blur">
          <div className="flex w-full items-center gap-3 px-4 py-3">
            <span className="hidden text-xs text-text-secondary lg:block">
              {user?.first_name} {user?.last_name} · {user?.email}
            </span>
            <div className="ml-auto flex items-center gap-3">
              <ThemeToggle />
              <button onClick={handleLogout} className="flex items-center gap-1 text-sm font-bold text-error hover:underline">
                <LogOut size={15} /> Sign out
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl px-4 py-6">
          <StepUpProvider>
            <Outlet />
          </StepUpProvider>
        </main>
      </div>
    </div>
  );
}
