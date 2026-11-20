import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard, BarChart3, Settings, Users, Shield, FileText,
  AlertCircle, Activity, Clock, CreditCard, Database, Lock,
  Mail, LogOut, Monitor, PieChart, TrendingUp, Rocket,
} from 'lucide-react';

const NAV = [
  { name: 'Dashboard', path: '/admin/dashboard', icon: LayoutDashboard },
  { name: 'Analytics', path: '/admin/analytics', icon: Activity },
  { name: 'Pricing', path: '/admin/pricing', icon: CreditCard },
  { name: 'Environments', path: '/admin/environments', icon: Database },
  { name: 'Idempotency', path: '/admin/idempotency', icon: Lock },
  { name: 'Rollout', path: '/admin/rollout', icon: Rocket },
  { name: 'Kill Switches', path: '/admin/kill-switches', icon: AlertCircle },
  { name: 'Encryption', path: '/admin/encryption', icon: Shield },
  { name: 'Reports', path: '/admin/reports', icon: FileText },
  { name: 'Moderation', path: '/admin/moderation', icon: Mail },
  { name: 'Incidents', path: '/admin/incidents', icon: TrendingUp },
  { name: 'Users', path: '/admin/users', icon: Users },
  { name: 'System Config', path: '/admin/config', icon: Settings },
  { name: 'Audit Logs', path: '/admin/audit', icon: Clock },
  { name: 'Invitations', path: '/admin/invitations', icon: Monitor },
  { name: 'Roles', path: '/admin/roles', icon: PieChart },
];

export default function AdminLayout() {
  const { user, logout, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  useEffect(() => {
    if (!isAuthenticated || !['super_admin', 'admin'].includes(user?.user_type)) {
      navigate('/login');
    }
  }, [isAuthenticated, user, navigate]);

  if (!isAuthenticated || !['super_admin', 'admin'].includes(user?.user_type)) {
    return null;
  }

  return (
    <div className="min-h-screen flex bg-background font-serif text-text-primary">
      {/* Sidebar */}
      <aside className="hidden md:flex w-64 flex-col border-r border-brand-teal/20 bg-surface shrink-0">
        <div className="p-6 border-b border-brand-teal/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-brand-teal rounded-lg flex items-center justify-center text-white font-bold text-xl font-heading">
              SC
            </div>
            <div>
              <h2 className="text-xl font-bold text-white font-heading tracking-tight">SMART <span className="text-brand-accent">COMRADE</span></h2>
              <p className="text-xs text-brand-teal/60 font-bold uppercase tracking-wider">Super Admin Console</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto p-4 space-y-1">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.path || location.pathname.startsWith(item.path + '/');
            return (
              <button
                key={item.name}
                onClick={() => navigate(item.path)}
                className={`flex items-center gap-3 px-4 py-3 text-sm font-bold rounded-lg transition-colors ${
                  active
                    ? 'bg-brand-teal text-white shadow-md'
                    : 'text-text-secondary hover:bg-brand-teal/5 hover:text-brand-teal'
                }`}
              >
                <Icon size={18} />
                {item.name}
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-brand-teal/10">
          <button
            onClick={handleLogout}
            className="flex items-center gap-3 w-full px-4 py-3 text-sm font-bold text-error hover:bg-error/10 rounded-lg transition-colors"
          >
            <LogOut size={18} /> Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile overlay */}
      <div className="md:hidden fixed inset-0 z-40 bg-black/60 hidden" />

      {/* Main content */}
      <main className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-surface/95 backdrop-blur border-b border-border px-8 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-text-primary font-heading">Super Admin</h1>
            <p className="text-text-secondary text-sm">Platform governance and system administration</p>
          </div>
          <div className="flex items-center gap-4">
            <span className="hidden sm:block text-sm text-text-secondary">
              {user?.first_name} {user?.last_name} &bull; {user?.email}
            </span>
            <button
              onClick={handleLogout}
              className="px-4 py-2 text-sm font-bold text-error border border-error/20 rounded-lg hover:bg-error/10 transition-colors"
            >
              Sign Out
            </button>
          </div>
        </header>

        <div className="flex-1 overflow-x-auto overflow-y-auto p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
