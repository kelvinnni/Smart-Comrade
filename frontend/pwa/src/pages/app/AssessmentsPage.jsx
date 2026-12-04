import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { ClipboardList, RefreshCw } from 'lucide-react'
import { listMyAssessments } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import AssessmentList from '../../components/app/AssessmentList'
import { PageHeader, Spinner, buttonSecondary } from '../../components/app/AppUI'

const TABS = [
  { value: 'all', label: 'All' },
  { value: 'assignment', label: 'Assignments' },
  { value: 'examination', label: 'Examinations' },
  { value: 'quiz', label: 'Quizzes' },
  { value: 'practice', label: 'Practice' },
]

export default function AssessmentsPage() {
  const [items, setItems] = useState([])
  const [tab, setTab] = useState('all')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listMyAssessments()
      setItems(data || [])
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load assessments.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const filtered = tab === 'all' ? items : items.filter((item) => item.type === tab)

  return (
    <div className="space-y-6">
      <PageHeader
        title="Assessments"
        subtitle="This PWA is the sole execution environment for timed and evaluated academic work. Your account only sees assessments the backend has released to you."
        actions={
          <button type="button" onClick={load} className={buttonSecondary}>
            <RefreshCw size={16} /> Refresh
          </button>
        }
      />

      <div className="flex flex-wrap gap-2">
        {TABS.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            onClick={() => setTab(value)}
            className={`rounded-full border px-4 py-1.5 text-sm font-bold ${
              tab === value ? 'border-brand-teal bg-brand-teal text-white' : 'border-border bg-surface text-text-secondary hover:bg-background'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <Spinner label="Loading your assessments…" />
      ) : (
        <AssessmentList
          items={filtered}
          emptyTitle={tab === 'all' ? 'No assessments available' : `No ${tab} assessments`}
          emptyDescription="Published work appears here once it is in your audience and the assessment window permits access."
        />
      )}

      <div className="rounded-xl border border-border bg-surface p-4 text-xs text-text-secondary">
        <ClipboardList size={15} className="mr-1 inline text-brand-teal" />
        Submissions are recorded server-side. Keep this tab open while a timed attempt is running; the timer is enforced by the backend.
      </div>
    </div>
  )
}
