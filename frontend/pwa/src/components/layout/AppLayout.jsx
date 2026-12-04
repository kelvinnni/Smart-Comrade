import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Bell,
  Briefcase,
  CalendarDays,
  ClipboardList,
  FolderKanban,
  FileText,
  BarChart3,
  BookOpenCheck,
  GraduationCap,
  LogOut,
  PenLine,
  Search,
  ShieldCheck,
  Table2,
  Timer,
  User,
  UsersRound,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import ThemeToggle from './ThemeToggle'

function roleLabel(user) {
  if (!user) return 'Member'
  if (user.user_type === 'super_admin' || user.user_type === 'admin') return 'Administrator'
  if (user.external_subtype) return user.external_subtype.replace(/_/g, ' ')
  return (user.user_type || 'member').replace(/_/g, ' ')
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const isTeaching = ['lecturer', 'admin', 'super_admin'].includes(user?.user_type)
  const isAdmin = ['admin', 'super_admin'].includes(user?.user_type)
  const isExternal = user?.user_type === 'external'

  const links = [
    { to: '/app', label: 'Overview', icon: BarChart3, end: true },
    ...(!isExternal
      ? [
          { to: '/app/assessments', label: 'Assessments', icon: ClipboardList },
          { to: '/app/assignments', label: 'Assignments', icon: FileText },
          { to: '/app/results', label: 'Results', icon: BarChart3 },
          { to: '/app/catalog', label: 'Practice', icon: BookOpenCheck },
          { to: '/app/productivity', label: 'Productivity', icon: Timer },
          { to: '/app/events', label: 'Events', icon: CalendarDays },
          { to: '/app/projects', label: 'Projects', icon: FolderKanban },
        ]
      : [
          { to: '/app/events', label: 'Events', icon: CalendarDays },
          { to: '/app/projects', label: 'Projects', icon: FolderKanban },
          { to: '/app/mentorship', label: 'Mentorship', icon: UsersRound },
          { to: '/app/opportunities', label: 'Opportunities', icon: Briefcase },
        ]),
    { to: '/app/records', label: 'All records', icon: Table2 },
    { to: '/app/notifications', label: 'Notifications', icon: Bell },
    { to: '/app/profile', label: 'Profile', icon: User },
    ...(isTeaching
      ? [
          { to: '/app/teaching', label: 'Teaching', icon: PenLine, end: true },
          { to: '/app/teaching/classes', label: 'Classes', icon: CalendarDays },
          { to: '/app/teaching/grading', label: 'Grading', icon: GraduationCap },
        ]
      : []),
  ]

  const bottomLinks = [
    { to: '/app', label: 'Home', icon: BarChart3, end: true },
    ...(!isExternal
      ? [
          { to: '/app/assessments', label: 'Academics', icon: ClipboardList },
          { to: '/app/events', label: 'Events', icon: CalendarDays },
        ]
      : [
          { to: '/app/opportunities', label: 'External', icon: Briefcase },
          { to: '/app/events', label: 'Events', icon: CalendarDays },
        ]),
    { to: '/app/projects', label: 'Projects', icon: FolderKanban },
    { to: '/app/profile', label: 'Profile', icon: User },
  ]

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  const submitSearch = (event) => {
    event.preventDefault()
    const term = search.trim()
    if (term) navigate(`/app/search?q=${encodeURIComponent(term)}`)
  }

  return (
    <div className="min-h-screen bg-background font-serif md:flex">
      {/* Primary navigation lives in the sidebar; the header keeps search and account actions. */}
      <aside className="hidden border-r border-border bg-surface/95 backdrop-blur md:sticky md:top-0 md:flex md:h-screen md:w-60 md:shrink-0 md:flex-col">
        <NavLink to="/app" className="flex items-center gap-2 px-4 py-4">
          <span className="flex h-9 w-9 items-center justify-center bg-brand-teal font-heading text-sm font-bold text-white">SC</span>
          <span className="font-heading text-sm font-bold tracking-wide text-text-primary">SMART COMRADE</span>
        </NavLink>
        <nav className="flex flex-1 flex-col gap-1 overflow-y-auto px-2 pb-4" aria-label="Primary navigation">
          {links.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-md px-3 py-2 text-sm font-bold transition-colors ${
                  isActive ? 'bg-brand-teal/10 text-brand-teal' : 'text-text-secondary hover:bg-border/40 hover:text-text-primary'
                }`
              }
            >
              <Icon size={16} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-border px-3 py-3">
          <p className="text-xs text-text-secondary">
            {user?.first_name} {user?.last_name} · {roleLabel(user)}
          </p>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-30 border-b border-border bg-surface/95 backdrop-blur">
          <div className="mx-auto flex w-full max-w-6xl items-center gap-3 px-4 py-3">
            <NavLink to="/app" className="flex items-center gap-2 md:hidden">
              <span className="flex h-9 w-9 items-center justify-center bg-brand-teal font-heading text-sm font-bold text-white">SC</span>
              <span className="hidden font-heading text-sm font-bold tracking-wide text-text-primary sm:block">SMART COMRADE</span>
            </NavLink>
            <p className="hidden sc-eyebrow md:block">
              {isExternal ? 'External engagement' : isTeaching ? 'Teaching workspace' : 'Formal academic environment'}
            </p>

            <form onSubmit={submitSearch} className="ml-auto flex min-w-0 flex-1 items-center gap-2 sm:max-w-sm">
              <Search size={16} className="text-text-secondary" />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search assessments, events, people…"
                className="min-w-0 flex-1 border-0 border-b border-border bg-transparent px-1 py-1.5 text-sm focus:border-brand-teal focus:outline-none"
                aria-label="Search Smart Comrade"
              />
            </form>

            <ThemeToggle />
            {isAdmin && (
              <NavLink to="/admin/dashboard" className="hidden items-center gap-1 text-sm font-bold text-brand-teal hover:underline sm:flex">
                <ShieldCheck size={16} /> Console
              </NavLink>
            )}
            <button type="button" onClick={handleLogout} className="p-2 text-text-secondary hover:text-error" aria-label="Sign out">
              <LogOut size={18} />
            </button>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl px-4 py-6 pb-24 md:pb-6">
          <Outlet />
        </main>
      </div>

      <nav className="sc-bottom-nav fixed inset-x-0 bottom-0 z-30 md:hidden" aria-label="Primary navigation">
        {bottomLinks.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex flex-1 flex-col items-center gap-1 py-2 text-[0.68rem] font-bold ${
                isActive ? 'text-brand-teal' : 'text-text-secondary'
              }`
            }
          >
            <Icon size={18} /> {label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
