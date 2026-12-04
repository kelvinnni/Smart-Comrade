import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { FileText, RefreshCw } from 'lucide-react'
import { listMyAssessments } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import AssessmentList from '../../components/app/AssessmentList'
import { PageHeader, Spinner, buttonSecondary } from '../../components/app/AppUI'

export default function AssignmentsPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listMyAssessments()
      setItems((data || []).filter((item) => item.type === 'assignment'))
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load assignments.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  return (
    <div className="space-y-6">
      <PageHeader
        title="Assignments"
        subtitle="Assignment-type work uses the same PWA attempt, submission and evaluation lifecycle as other assessments."
        actions={
          <button type="button" onClick={load} className={buttonSecondary}>
            <RefreshCw size={16} /> Refresh
          </button>
        }
      />

      {loading ? (
        <Spinner label="Loading assignments…" />
      ) : (
        <AssessmentList
          items={items}
          emptyTitle="No assignments available"
          emptyDescription="When a lecturer publishes assignment-type work to your audience, it will appear here with its deadline and submission state."
        />
      )}

      <div className="rounded-xl border border-brand-teal/20 bg-brand-teal/5 p-4 text-sm text-text-secondary">
        <FileText size={16} className="mr-1 inline text-brand-teal" />
        File-upload questions accept a URL to an uploaded file. Text and essay answers are saved directly against your attempt.
      </div>
    </div>
  )
}
