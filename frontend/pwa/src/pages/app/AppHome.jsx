import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { BriefcaseBusiness, Handshake, FolderKanban, Bell, ClipboardList, BarChart3 } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { getExternalDashboard, getExternalProfile, listMyAssessments, listMyResults } from '../../services/appService'
import { Badge, Card, PageHeader, Spinner } from '../../components/app/AppUI'
import { fmtDateTime, humanise } from '../../utils/format'

function Row({ to, icon: Icon, title, description, meta }) {
  return (
    <Link to={to} className="flex items-start justify-between gap-4 border-b border-border py-4 last:border-b-0 hover:text-brand-teal">
      <span className="flex items-start gap-3">
        <Icon size={18} className="mt-0.5 shrink-0 text-brand-teal" />
        <span>
          <span className="block font-bold">{title}</span>
          <span className="mt-0.5 block text-sm text-text-secondary">{description}</span>
        </span>
      </span>
      {meta && <span className="shrink-0">{meta}</span>}
    </Link>
  )
}

export default function AppHome() {
  const { user } = useAuth()
  const [profile, setProfile] = useState(null)
  const [dashboard, setDashboard] = useState(null)
  const [assessments, setAssessments] = useState([])
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(true)
  const isStudent = ['student', 'solo_learner'].includes(user?.user_type)
  const isExternal = user?.user_type === 'external'
  const isTeaching = ['lecturer', 'admin', 'super_admin'].includes(user?.user_type)

  useEffect(() => {
    const requests = isStudent
      ? Promise.allSettled([listMyAssessments(), listMyResults()]).then(([a, r]) => {
          if (a.status === 'fulfilled') setAssessments(a.value.data || [])
          if (r.status === 'fulfilled') setResults(r.value.data || [])
        })
      : isExternal
        ? Promise.allSettled([getExternalProfile(), getExternalDashboard()]).then(([p, d]) => {
            if (p.status === 'fulfilled') setProfile(p.value.data)
            if (d.status === 'fulfilled') setDashboard(d.value.data)
          })
        : Promise.resolve()

    requests.catch(() => {}).finally(() => setLoading(false))
  }, [isStudent, isExternal])

  if (isStudent) return <StudentOverview user={user} assessments={assessments} results={results} loading={loading} />
  if (isTeaching) return <TeachingOverview user={user} />

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${user?.first_name || 'Comrade'}`}
        subtitle="Your external engagement workspace for mentorship, opportunities and approved projects."
        actions={<Link to="/app/opportunities" className="bg-brand-teal px-4 py-2 text-sm font-bold text-white hover:bg-brand-teal-dark">Explore opportunities</Link>}
      />

      {(user?.account_status === 'pending_approval' || user?.email_verified === false) && (
        <p className="border-l-2 border-warning py-2 pl-3 text-sm text-warning">
          <strong>Account verification is incomplete.</strong>{' '}
          {user?.email_verified === false ? 'Verify your email from the link sent at registration.' : 'Your account is awaiting administrator approval.'}
        </p>
      )}

      <section>
        <p className="sc-eyebrow mb-2">Account</p>
        <div className="flex items-center justify-between border-b border-border py-4">
          <div>
            <p className="font-bold">Verification</p>
            <p className="text-sm text-text-secondary">{profile?.organization_name || 'Complete your profile to provide organization details.'}</p>
          </div>
          <Badge tone={profile?.verification_status === 'approved' ? 'success' : 'warning'}>{profile?.verification_status || 'pending'}</Badge>
        </div>
        <div className="flex items-center justify-between border-b border-border py-4">
          <p className="font-bold">Active relationships</p>
          <p className="font-heading text-2xl font-bold">{dashboard?.analytics?.active_relationships ?? '—'}</p>
        </div>
        <div className="flex items-center justify-between py-4">
          <p className="font-bold">Pending requests</p>
          <p className="font-heading text-2xl font-bold">{dashboard?.analytics?.pending_requests ?? '—'}</p>
        </div>
      </section>

      <Card title="Your engagement" subtitle="Each workspace opens as a list, not a dashboard of tiles.">
        <Row to="/app/mentorship" icon={Handshake} title="Mentorship" description="Manage mentor relationships and support." />
        <Row to="/app/opportunities" icon={BriefcaseBusiness} title="Opportunities" description="Share opportunities and explore partnerships." />
        <Row to="/app/projects" icon={FolderKanban} title="Projects" description="Discover approved work and collaborate." />
        <Row to="/app/notifications" icon={Bell} title="Notifications" description="Updates requiring your attention." />
      </Card>
    </div>
  )
}

function TeachingOverview({ user }) {
  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome, ${user?.first_name || 'Comrade'}`}
        subtitle="Your teaching and assessment workspace."
        actions={<Link to="/app/teaching" className="bg-brand-teal px-4 py-2 text-sm font-bold text-white hover:bg-brand-teal-dark">Manage assessments</Link>}
      />
      <Card title="Teaching">
        <Row to="/app/teaching" icon={ClipboardList} title="Assessment management" description="Create and publish assessments for eligible learners." />
        <Row to="/app/teaching/grading" icon={BarChart3} title="Grading" description="Review submitted work and manage grading." />
        <Row to="/app/teaching/classes" icon={Bell} title="Classes" description="Scheduled classes and attendance." />
      </Card>
    </div>
  )
}

function StudentOverview({ user, assessments, results, loading }) {
  const upcoming = assessments.filter((item) => item.start_at || item.end_at).slice(0, 5)
  return (
    <div className="space-y-6">
      <PageHeader
        title={`Good day, ${user?.first_name || 'Comrade'}`}
        subtitle="Assessment awareness and results. Formal assessment execution is handled here in the PWA."
        actions={<Link to="/app/assessments" className="bg-brand-teal px-4 py-2 text-sm font-bold text-white hover:bg-brand-teal-dark">Open assessments</Link>}
      />

      <section>
        <div className="flex items-center justify-between border-b border-border py-4">
          <span className="flex items-center gap-2 font-bold"><ClipboardList size={18} className="text-brand-teal" /> Available assessments</span>
          <span className="font-heading text-2xl font-bold">{assessments.length}</span>
        </div>
        <div className="flex items-center justify-between py-4">
          <span className="flex items-center gap-2 font-bold"><BarChart3 size={18} className="text-brand-teal" /> Released results</span>
          <span className="font-heading text-2xl font-bold">{results.length}</span>
        </div>
      </section>

      <Card title="Upcoming assessments" subtitle="Scheduled work that is open to your account.">
        {loading ? (
          <Spinner />
        ) : upcoming.length ? (
          upcoming.map((item) => (
            <Link key={item.id} to={`/app/assessments/${item.id}`} className="flex items-center justify-between gap-4 border-b border-border py-3 last:border-b-0">
              <span>
                <span className="block font-bold">{item.title}</span>
                <span className="text-xs text-text-secondary">
                  {humanise(item.type)}
                  {item.end_at ? ` · closes ${fmtDateTime(item.end_at)}` : ''}
                </span>
              </span>
              <Badge>{humanise(item.attempt_status || 'not attempted')}</Badge>
            </Link>
          ))
        ) : (
          <p className="py-4 text-sm text-text-secondary">No scheduled assessments are available.</p>
        )}
      </Card>
    </div>
  )
}
