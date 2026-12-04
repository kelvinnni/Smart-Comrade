import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { CheckCircle2, GraduationCap, RefreshCw } from 'lucide-react'
import {
  autoGradeAttempt,
  finaliseAttempt,
  getAssessmentAnalytics,
  gradeResponse,
  listAssessmentQuestions,
  listAssessments,
  listPendingGrading,
  markResultOfficial,
} from '../../services/appService'
import { errorMessage, humanise } from '../../utils/format'
import {
  Badge,
  Card,
  Empty,
  Field,
  PageHeader,
  Spinner,
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

export default function GradingPage() {
  const [params] = useSearchParams()
  const [assessments, setAssessments] = useState([])
  const [selectedId, setSelectedId] = useState(params.get('assessment') || '')
  const [pending, setPending] = useState([])
  const [questions, setQuestions] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [attemptsSeen, setAttemptsSeen] = useState([])
  const [drafts, setDrafts] = useState({})
  const [lastResult, setLastResult] = useState(null)
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)

  useEffect(() => {
    const loadAssessments = async () => {
      try {
        const { data } = await listAssessments({ mine: true, limit: 500 })
        setAssessments(data || [])
        if (!selectedId && data?.length) setSelectedId(data[0].id)
      } catch (error) {
        toast.error(errorMessage(error, 'Could not load authored assessments.'))
      } finally {
        setLoading(false)
      }
    }
    loadAssessments()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const loadDetail = async () => {
    if (!selectedId) return
    setLoading(true)
    const settled = await Promise.allSettled([
      listPendingGrading(selectedId),
      listAssessmentQuestions(selectedId),
      getAssessmentAnalytics(selectedId),
    ])
    if (settled[0].status === 'fulfilled') {
      const rows = settled[0].value.data || []
      setPending(rows)
      setAttemptsSeen((current) => [...new Set([...current, ...rows.map((row) => row.attempt_id)])])
      setDrafts((current) => {
        const next = { ...current }
        rows.forEach((row) => {
          if (!next[row.id]) next[row.id] = { score: row.score_earned ?? 0, feedback: row.feedback || '' }
        })
        return next
      })
    } else {
      toast.error(errorMessage(settled[0].reason, 'Could not load the grading queue.'))
    }
    if (settled[1].status === 'fulfilled') setQuestions(settled[1].value.data || [])
    if (settled[2].status === 'fulfilled') setAnalytics(settled[2].value.data || null)
    setLoading(false)
  }

  useEffect(() => {
    setAttemptsSeen([])
    setLastResult(null)
    setPending([])
    setQuestions([])
    setAnalytics(null)
    setDrafts({})
    loadDetail()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId])

  const questionById = Object.fromEntries(questions.map((question) => [question.id, question]))

  const saveGrade = async (response) => {
    const draft = drafts[response.id]
    setWorking(true)
    try {
      await gradeResponse(response.id, {
        score_earned: Number(draft?.score || 0),
        feedback: draft?.feedback || null,
      })
      toast.success('Response graded.')
      await loadDetail()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not grade the response.'))
    } finally {
      setWorking(false)
    }
  }

  const runAutoGrade = async (attemptId) => {
    setWorking(true)
    try {
      const { data } = await autoGradeAttempt(attemptId)
      toast.success(`${data.responses_graded} objective response(s) auto-graded.`)
      await loadDetail()
    } catch (error) {
      toast.error(errorMessage(error, 'Auto-grading failed.'))
    } finally {
      setWorking(false)
    }
  }

  const finalise = async (attemptId) => {
    setWorking(true)
    try {
      const { data } = await finaliseAttempt(attemptId)
      setLastResult(data)
      toast.success('Result created for this attempt.')
      await loadDetail()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not finalise the attempt. Grade every response first.'))
    } finally {
      setWorking(false)
    }
  }

  const makeOfficial = async () => {
    if (!lastResult) return
    setWorking(true)
    try {
      await markResultOfficial(lastResult.id)
      toast.success('Result marked official.')
      setLastResult({ ...lastResult, is_official: true })
    } catch (error) {
      toast.error(errorMessage(error, 'Could not mark the result official.'))
    } finally {
      setWorking(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Grading"
        subtitle="Grade submitted responses, run objective auto-grading, and finalise results. The backend decides which attempts you may access."
        actions={<button type="button" onClick={loadDetail} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>}
      />

      <Card>
        <Field label="Assessment">
          <select className={inputClass} value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
            <option value="">Select an authored assessment</option>
            {assessments.map((assessment) => (
              <option key={assessment.id} value={assessment.id}>
                {assessment.title} ({humanise(assessment.status)})
              </option>
            ))}
          </select>
        </Field>
        <Link to="/app/teaching" className="mt-3 inline-block text-sm font-bold text-brand-teal hover:underline">Back to authored assessments</Link>
      </Card>

      {selectedId && analytics && (
        <div className="sc-no-grid">
          {[
            ['Attempts', analytics.total_attempts],
            ['Students', analytics.distinct_students],
            ['Average score', analytics.average_score != null ? `${Number(analytics.average_score).toFixed(1)}%` : '—'],
            ['Pass rate', analytics.pass_rate != null ? `${Number(analytics.pass_rate).toFixed(1)}%` : '—'],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl border border-border bg-surface p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-text-secondary">{label}</p>
              <p className="mt-1 text-2xl font-bold text-text-primary">{value ?? '—'}</p>
            </div>
          ))}
        </div>
      )}

      {loading ? (
        <Spinner label="Loading grading queue…" />
      ) : !selectedId ? (
        <Empty title="Select an assessment" description="Only assessments you authored are available for grading." icon={GraduationCap} />
      ) : (
        <Card title={`Pending responses (${pending.length})`} subtitle="Responses disappear from this queue once graded.">
          {!pending.length ? (
            <p className="py-4 text-sm text-text-secondary">No ungraded responses remain.</p>
          ) : (
            <div className="space-y-4">
              {pending.map((response) => {
                const question = questionById[response.question_id]
                const draft = drafts[response.id] || { score: 0, feedback: '' }
                return (
                  <div key={response.id} className="rounded-xl border border-border p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-xs font-bold text-text-secondary">Attempt {response.attempt_id.slice(0, 8)}…</p>
                      <Badge tone="warning">{question ? `${question.point_value} marks available` : 'Question not loaded'}</Badge>
                    </div>
                    {question && <p className="mt-2 text-sm font-bold text-text-primary">{question.text}</p>}
                    <p className="mt-2 whitespace-pre-wrap rounded-lg bg-background p-3 text-sm text-text-secondary">
                      {response.response_text || response.response_file_url || 'No answer submitted.'}
                    </p>
                    <div className="sc-no-grid mt-3">
                      <Field label="Score">
                        <input
                          type="number"
                          min="0"
                          max={question?.point_value ?? undefined}
                          step="0.5"
                          className={inputClass}
                          value={draft.score}
                          onChange={(event) => setDrafts((current) => ({ ...current, [response.id]: { ...draft, score: event.target.value } }))}
                        />
                      </Field>
                      <Field label="Feedback">
                        <input
                          className={inputClass}
                          value={draft.feedback}
                          onChange={(event) => setDrafts((current) => ({ ...current, [response.id]: { ...draft, feedback: event.target.value } }))}
                          placeholder="Optional feedback for the student"
                        />
                      </Field>
                      <button type="button" onClick={() => saveGrade(response)} disabled={working} className={`${buttonPrimary} self-end`}>
                        Save grade
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </Card>
      )}

      {selectedId && attemptsSeen.length > 0 && (
        <Card title="Finalise attempts" subtitle="Auto-grade objective answers, then create the result. Mark it official once released.">
          <div className="space-y-3">
            {attemptsSeen.map((attemptId) => {
              const remaining = pending.filter((row) => row.attempt_id === attemptId).length
              return (
                <div key={attemptId} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3">
                  <div>
                    <p className="font-mono text-xs text-text-secondary">{attemptId}</p>
                    <p className="mt-1 text-xs text-text-secondary">{remaining ? `${remaining} ungraded response(s)` : 'All responses graded'}</p>
                  </div>
                  <div className="flex gap-2">
                    <button type="button" onClick={() => runAutoGrade(attemptId)} disabled={working} className={buttonSecondary}>Auto-grade</button>
                    <button type="button" onClick={() => finalise(attemptId)} disabled={working || remaining > 0} className={buttonPrimary}>Finalise result</button>
                  </div>
                </div>
              )
            })}
          </div>

          {lastResult && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-success/10 p-4">
              <div className="flex items-center gap-2 text-sm font-bold text-success">
                <CheckCircle2 size={18} />
                Result {lastResult.percentage}% · {lastResult.passed ? 'passed' : 'not passed'}
              </div>
              {!lastResult.is_official && (
                <button type="button" onClick={makeOfficial} disabled={working} className={buttonSecondary}>Mark official</button>
              )}
            </div>
          )}
        </Card>
      )}
    </div>
  )
}
