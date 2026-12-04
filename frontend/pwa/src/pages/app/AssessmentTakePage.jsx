import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { CheckCircle2, Clock, Save, Send } from 'lucide-react'
import {
  getAssessment,
  getAssessmentCatalogEntry,
  getMyAssessmentSummary,
  startAssessmentAttempt,
  startCatalogAttempt,
  submitAttempt,
  submitAttemptResponse,
} from '../../services/appService'
import { errorMessage, fmtDateTime, fmtDuration, humanise } from '../../utils/format'
import { Badge, Card, PageHeader, Spinner, buttonPrimary, buttonSecondary, inputClass } from '../../components/app/AppUI'

function optionLabel(option) {
  if (typeof option === 'string') return option
  if (option == null) return ''
  return option.label ?? option.text ?? option.value ?? JSON.stringify(option)
}

export default function AssessmentTakePage() {
  const { assessmentId } = useParams()
  const [params] = useSearchParams()
  const catalogMode = params.get('catalog') === '1'

  const [meta, setMeta] = useState(null)
  const [attempt, setAttempt] = useState(null)
  const [answers, setAnswers] = useState({})
  const [loading, setLoading] = useState(true)
  const [starting, setStarting] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [finished, setFinished] = useState(false)
  const [secondsLeft, setSecondsLeft] = useState(null)
  const submittedRef = useRef(false)
  const answersRef = useRef(answers)

  useEffect(() => {
    answersRef.current = answers
  }, [answers])

  useEffect(() => {
    let active = true
    const load = async () => {
      setLoading(true)
      try {
        if (catalogMode) {
          const { data } = await getAssessmentCatalogEntry(assessmentId)
          if (!active) return
          setMeta({ ...data.full_assessment, ...data.entry, catalog: true })
        } else {
          const [summaryResponse, assessmentResponse] = await Promise.all([
            getMyAssessmentSummary(assessmentId),
            getAssessment(assessmentId),
          ])
          if (!active) return
          setMeta({ ...assessmentResponse.data, ...summaryResponse.data })
        }
      } catch (error) {
        toast.error(errorMessage(error, 'Could not open this assessment.'))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [assessmentId, catalogMode])

  const questions = attempt?.questions || []

  const storageKey = attempt ? `sc_attempt_${attempt.attempt_id}` : null
  useEffect(() => {
    if (!storageKey) return
    const stored = localStorage.getItem(storageKey)
    if (stored) {
      try {
        setAnswers(JSON.parse(stored))
      } catch {
        // Ignore malformed local drafts.
      }
    }
  }, [storageKey])

  useEffect(() => {
    if (!storageKey) return
    localStorage.setItem(storageKey, JSON.stringify(answers))
  }, [answers, storageKey])

  const doSubmit = async (automatic = false) => {
    if (!attempt || submittedRef.current) return
    if (!automatic && !window.confirm('Submit this attempt? You will not be able to change your answers afterwards.')) return
    submittedRef.current = true
    setSubmitting(true)
    try {
      const entries = Object.entries(answersRef.current).filter(([, value]) => String(value || '').trim() !== '')
      for (const [questionId, value] of entries) {
        const question = questions.find((item) => item.id === questionId)
        if (!question) continue
        if (question.question_type === 'file_upload') {
          await submitAttemptResponse(attempt.attempt_id, {
            question_id: questionId,
            response_file_url: value,
          })
        } else {
          await submitAttemptResponse(attempt.attempt_id, {
            question_id: questionId,
            response_text: value,
          })
        }
      }
      await submitAttempt(attempt.attempt_id)
      localStorage.removeItem(storageKey)
      setFinished(true)
      toast.success(automatic ? 'Time expired. Your attempt was submitted.' : 'Attempt submitted.')
    } catch (error) {
      submittedRef.current = false
      toast.error(errorMessage(error, 'Could not submit the attempt.'))
    } finally {
      setSubmitting(false)
    }
  }

  useEffect(() => {
    if (!attempt?.timer_expires_at || finished) return
    const tick = () => {
      const remaining = Math.max(0, Math.floor((new Date(attempt.timer_expires_at).getTime() - Date.now()) / 1000))
      setSecondsLeft(remaining)
      if (remaining === 0 && !submittedRef.current) doSubmit(true)
    }
    tick()
    const timer = setInterval(tick, 1000)
    return () => clearInterval(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attempt, finished])

  const start = async () => {
    setStarting(true)
    try {
      const { data } = catalogMode
        ? await startCatalogAttempt(assessmentId)
        : await startAssessmentAttempt(assessmentId)
      setAttempt(data)
      setFinished(false)
      submittedRef.current = false
    } catch (error) {
      toast.error(errorMessage(error, 'Could not start the attempt.'))
    } finally {
      setStarting(false)
    }
  }

  const saveAnswer = async (question) => {
    if (!attempt) return
    const value = answers[question.id]
    try {
      if (question.question_type === 'file_upload') {
        await submitAttemptResponse(attempt.attempt_id, {
          question_id: question.id,
          response_file_url: value || '',
        })
      } else {
        await submitAttemptResponse(attempt.attempt_id, {
          question_id: question.id,
          response_text: value || '',
        })
      }
      toast.success('Answer saved.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not save the answer.'))
    }
  }

  const timerText = useMemo(() => (secondsLeft == null ? null : fmtDuration(secondsLeft)), [secondsLeft])

  if (loading) return <Spinner label="Opening assessment…" />

  if (!meta) {
    return (
      <div className="space-y-4">
        <Link to="/app/assessments" className="inline-flex items-center gap-2 text-sm font-bold text-brand-teal hover:underline">
          Back to assessments
        </Link>
        <Card><p className="text-sm text-text-secondary">This assessment could not be loaded.</p></Card>
      </div>
    )
  }

  if (finished) {
    return (
      <div className="mx-auto max-w-xl space-y-4 py-10 text-center">
        <CheckCircle2 size={58} className="mx-auto text-success" />
        <h1 className="text-2xl font-bold text-text-primary font-heading">Attempt submitted</h1>
        <p className="text-sm text-text-secondary">
          Your submission was recorded by the backend. Evaluation and result release are controlled by the assessor.
        </p>
        <div className="flex justify-center gap-3">
          <Link to="/app/results" className={buttonPrimary}>View results</Link>
          <Link to="/app/assessments" className={buttonSecondary}>Back to assessments</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Link to={catalogMode ? '/app/catalog' : '/app/assessments'} className="inline-flex items-center gap-2 text-sm font-bold text-brand-teal hover:underline">
        Back
      </Link>

      <PageHeader
        title={meta.title}
        subtitle={meta.description || 'Read the instructions carefully before starting.'}
        actions={
          <div className="flex items-center gap-2">
            <Badge>{humanise(meta.type)}</Badge>
            <Badge tone="neutral">{humanise(meta.category)}</Badge>
            {attempt && timerText && (
              <span className="inline-flex items-center gap-1 rounded-full bg-warning/10 px-3 py-1 text-sm font-bold text-warning">
                <Clock size={15} /> {timerText}
              </span>
            )}
          </div>
        }
      />

      {!attempt ? (
        <div className="sc-no-grid">
          <Card title="Assessment rules">
            <ul className="space-y-3 text-sm text-text-secondary">
              <li>Assessment execution happens only in this PWA. The attempt timer is enforced by the backend.</li>
              <li>Answers are saved against your attempt; you can save individual answers before submitting.</li>
              <li>The attempt is final once submitted. Results and feedback are released by the assessor.</li>
              <li>Do not open the same assessment in another tab or device while an attempt is in progress.</li>
            </ul>
            <button type="button" onClick={start} disabled={starting} className={`${buttonPrimary} mt-6`}>
              {starting ? 'Starting…' : meta.attempt_status === 'in_progress' ? 'Resume attempt' : 'Start assessment'}
            </button>
          </Card>
          <Card title="Details">
            <dl className="space-y-3 text-sm">
              <div><dt className="font-bold text-text-primary">Duration</dt><dd className="text-text-secondary">{meta.duration_minutes ? `${meta.duration_minutes} minutes` : 'Untimed'}</dd></div>
              <div><dt className="font-bold text-text-primary">Opens</dt><dd className="text-text-secondary">{meta.start_at ? fmtDateTime(meta.start_at) : 'Open now'}</dd></div>
              <div><dt className="font-bold text-text-primary">Closes</dt><dd className="text-text-secondary">{meta.end_at ? fmtDateTime(meta.end_at) : 'No deadline'}</dd></div>
              <div><dt className="font-bold text-text-primary">Current state</dt><dd className="text-text-secondary">{humanise(meta.attempt_status || 'not attempted')}</dd></div>
              {meta.creator_name && <div><dt className="font-bold text-text-primary">Assessor</dt><dd className="text-text-secondary">{meta.creator_name}</dd></div>}
            </dl>
          </Card>
        </div>
      ) : !questions.length ? (
        <Card><p className="text-sm text-text-secondary">This assessment has no questions yet. Contact the assessor.</p></Card>
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-warning/30 bg-warning/10 p-3 text-sm text-warning">
            Attempt {attempt.attempt_number} is in progress. {secondsLeft != null ? `Time remaining: ${timerText}.` : 'This attempt is untimed.'}
          </div>

          {questions.map((question, index) => {
            const value = answers[question.id] || ''
            const options = question.options_json || []
            return (
              <Card key={question.id} title={`Question ${index + 1}`} subtitle={`${humanise(question.question_type)} · ${question.point_value} point${Number(question.point_value) === 1 ? '' : 's'}`}>
                <p className="whitespace-pre-wrap text-sm text-text-primary">{question.text}</p>

                <div className="mt-4">
                  {question.question_type === 'mcq' || question.question_type === 'true_false' ? (
                    <div className="space-y-2">
                      {options.map((option, optionIndex) => {
                        const label = optionLabel(option)
                        return (
                          <label key={`${question.id}-${optionIndex}`} className={`flex cursor-pointer items-center gap-2 rounded-lg border p-3 text-sm ${value === label ? 'border-brand-teal bg-brand-teal/5' : 'border-border'}`}>
                            <input
                              type="radio"
                              name={question.id}
                              value={label}
                              checked={value === label}
                              onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                            />
                            {label}
                          </label>
                        )
                      })}
                    </div>
                  ) : question.question_type === 'essay' ? (
                    <textarea
                      rows={6}
                      className={inputClass}
                      placeholder="Write your answer"
                      value={value}
                      onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                    />
                  ) : question.question_type === 'file_upload' ? (
                    <input
                      className={inputClass}
                      placeholder="Paste the URL of your uploaded file"
                      value={value}
                      onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                    />
                  ) : (
                    <input
                      className={inputClass}
                      placeholder="Your answer"
                      value={value}
                      onChange={(event) => setAnswers((current) => ({ ...current, [question.id]: event.target.value }))}
                    />
                  )}
                </div>

                <button type="button" onClick={() => saveAnswer(question)} className={`${buttonSecondary} mt-3`}>
                  <Save size={15} /> Save answer
                </button>
              </Card>
            )
          })}

          <div className="flex flex-wrap justify-end gap-3">
            <button type="button" onClick={() => doSubmit(false)} disabled={submitting} className={buttonPrimary}>
              <Send size={16} /> {submitting ? 'Submitting…' : 'Submit attempt'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
