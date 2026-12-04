import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { Archive, Plus, Send, Trash2, XCircle } from 'lucide-react'
import {
  archiveAssessment,
  closeAssessment,
  createQuestion,
  deleteQuestion,
  getAssessment,
  listAssessmentAudience,
  listAssessmentQuestions,
  publishAssessment,
  updateAssessment,
} from '../../services/appService'
import { errorMessage, fmtDate, humanise } from '../../utils/format'
import {
  Badge,
  Card,
  Empty,
  Field,
  Modal,
  PageHeader,
  Spinner,
  buttonDanger,
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const QUESTION_TYPES = ['mcq', 'true_false', 'fill_blank', 'essay', 'file_upload']
const toIso = (value) => (value ? new Date(value).toISOString() : null)

export default function AssessmentBuilderPage() {
  const { assessmentId } = useParams()
  const [assessment, setAssessment] = useState(null)
  const [questions, setQuestions] = useState([])
  const [audience, setAudience] = useState([])
  const [loading, setLoading] = useState(true)
  const [working, setWorking] = useState(false)
  const [questionOpen, setQuestionOpen] = useState(false)
  const [editOpen, setEditOpen] = useState(false)

  const questionForm = useForm({
    defaultValues: {
      question_type: 'essay',
      difficulty: 'intermediate',
      point_value: 1,
      order_index: 0,
      options_text: '',
      correct_answer: '',
    },
  })
  const questionType = questionForm.watch('question_type')

  const editForm = useForm()

  const load = async () => {
    setLoading(true)
    try {
      const [assessmentResponse, questionResponse] = await Promise.all([
        getAssessment(assessmentId),
        listAssessmentQuestions(assessmentId),
      ])
      setAssessment(assessmentResponse.data)
      setQuestions(questionResponse.data || [])
      if (assessmentResponse.data.audience_scope) {
        try {
          const audienceResponse = await listAssessmentAudience(assessmentId)
          setAudience(audienceResponse.data || [])
        } catch {
          setAudience([])
        }
      }
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load the assessment.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [assessmentId])

  const transition = async (action, label) => {
    if (!window.confirm(`${label}?`)) return
    setWorking(true)
    try {
      if (action === 'publish') await publishAssessment(assessmentId, true)
      if (action === 'close') await closeAssessment(assessmentId)
      if (action === 'archive') await archiveAssessment(assessmentId)
      toast.success(`${label} completed.`)
      await load()
    } catch (error) {
      toast.error(errorMessage(error, `${label} failed.`))
    } finally {
      setWorking(false)
    }
  }

  const addQuestion = async (data) => {
    setWorking(true)
    try {
      let options = null
      if (data.question_type === 'true_false') {
        options = ['True', 'False']
      } else if (data.question_type === 'mcq') {
        options = String(data.options_text || '')
          .split('\n')
          .map((line) => line.trim())
          .filter(Boolean)
      }

      let correct = null
      if (['mcq', 'true_false', 'fill_blank'].includes(data.question_type)) {
        if (!String(data.correct_answer || '').trim()) {
          toast.error('Provide the correct answer for this question type.')
          setWorking(false)
          return
        }
        correct = { value: String(data.correct_answer).trim() }
      }

      await createQuestion(assessmentId, {
        question_type: data.question_type,
        text: data.text,
        options_json: options,
        correct_answer_json: correct,
        point_value: Number(data.point_value || 1),
        order_index: Number(data.order_index || questions.length),
        difficulty: data.difficulty,
      })
      toast.success('Question added.')
      setQuestionOpen(false)
      questionForm.reset({
        question_type: 'essay',
        difficulty: 'intermediate',
        point_value: 1,
        order_index: questions.length + 1,
        options_text: '',
        correct_answer: '',
        text: '',
      })
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not add the question.'))
    } finally {
      setWorking(false)
    }
  }

  const removeQuestion = async (questionId) => {
    if (!window.confirm('Delete this question?')) return
    try {
      await deleteQuestion(assessmentId, questionId)
      toast.success('Question deleted.')
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not delete the question.'))
    }
  }

  const openEdit = () => {
    editForm.reset({
      title: assessment.title,
      description: assessment.description || '',
      start_at: assessment.start_at ? assessment.start_at.slice(0, 16) : '',
      end_at: assessment.end_at ? assessment.end_at.slice(0, 16) : '',
      duration_minutes: assessment.duration_minutes || '',
      max_attempts: assessment.max_attempts,
      passing_score: assessment.passing_score ?? '',
    })
    setEditOpen(true)
  }

  const saveEdit = async (data) => {
    setWorking(true)
    try {
      await updateAssessment(assessmentId, {
        title: data.title,
        description: data.description || null,
        start_at: toIso(data.start_at),
        end_at: toIso(data.end_at),
        duration_minutes: data.duration_minutes ? Number(data.duration_minutes) : null,
        max_attempts: Number(data.max_attempts),
        passing_score: data.passing_score === '' ? null : Number(data.passing_score),
      })
      toast.success('Assessment updated.')
      setEditOpen(false)
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not update the assessment.'))
    } finally {
      setWorking(false)
    }
  }

  if (loading) return <Spinner label="Loading assessment builder…" />
  if (!assessment) return <Card><p className="text-sm text-text-secondary">Assessment not found.</p></Card>

  const isDraft = assessment.status === 'draft'

  return (
    <div className="space-y-6">
      <Link to="/app/teaching" className="inline-flex items-center gap-2 text-sm font-bold text-brand-teal hover:underline">
        Back to authored assessments
      </Link>

      <PageHeader
        title={assessment.title}
        subtitle={assessment.description || 'Add questions and publish when the assessment is ready.'}
        actions={
          <div className="flex flex-wrap gap-2">
            <Badge>{humanise(assessment.status)}</Badge>
            {isDraft && <button type="button" onClick={openEdit} className={buttonSecondary}>Edit details</button>}
            {isDraft && (
              <button type="button" onClick={() => transition('publish', 'Publish assessment')} disabled={working} className={buttonPrimary}>
                <Send size={16} /> Publish
              </button>
            )}
            {['published', 'in_progress'].includes(assessment.status) && (
              <button type="button" onClick={() => transition('close', 'Close assessment')} disabled={working} className={buttonSecondary}>
                <XCircle size={16} /> Close
              </button>
            )}
            {assessment.status !== 'archived' && (
              <button type="button" onClick={() => transition('archive', 'Archive assessment')} disabled={working} className={buttonDanger}>
                <Archive size={16} /> Archive
              </button>
            )}
          </div>
        }
      />

      <div className="sc-no-grid">
        {[
          ['Mode', humanise(assessment.assessment_mode)],
          ['Type', humanise(assessment.type)],
          ['Category', humanise(assessment.category)],
          ['Duration', assessment.duration_minutes ? `${assessment.duration_minutes} min` : 'Untimed'],
          ['Attempts', assessment.max_attempts],
        ].map(([label, value]) => (
          <div key={label} className="rounded-xl border border-border bg-surface p-4">
            <p className="text-xs font-bold uppercase tracking-wide text-text-secondary">{label}</p>
            <p className="mt-1 font-bold text-text-primary">{value}</p>
          </div>
        ))}
      </div>

      <Card
        title={`Questions (${questions.length})`}
        subtitle={isDraft ? 'Draft questions are editable. Publish when the paper is complete.' : 'Published questions are locked.'}
        actions={isDraft ? <button type="button" onClick={() => setQuestionOpen(true)} className={buttonPrimary}><Plus size={16} /> Add question</button> : null}
      >
        {!questions.length ? (
          <Empty title="No questions yet" description="Add at least one question before publishing." icon={Plus} />
        ) : (
          <div className="space-y-3">
            {questions.map((question, index) => (
              <div key={question.id} className="rounded-xl border border-border p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <p className="text-xs font-bold text-text-secondary">
                      Question {index + 1} · {humanise(question.question_type)} · {question.point_value} marks
                    </p>
                    <p className="mt-1 whitespace-pre-wrap text-sm text-text-primary">{question.text}</p>
                    {question.options_json?.length > 0 && (
                      <ul className="mt-2 list-inside list-disc text-xs text-text-secondary">
                        {question.options_json.map((option, optionIndex) => (
                          <li key={optionIndex}>{typeof option === 'string' ? option : JSON.stringify(option)}</li>
                        ))}
                      </ul>
                    )}
                  </div>
                  {isDraft && (
                    <button type="button" onClick={() => removeQuestion(question.id)} className="rounded-lg p-2 text-error hover:bg-error/10" aria-label="Delete question">
                      <Trash2 size={16} />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {assessment.audience_scope && (
        <Card title="Audience snapshot" subtitle={`${audience.length} eligible recipient${audience.length === 1 ? '' : 's'} captured at publish time.`}>
          {audience.length ? (
            <div className="max-h-64 overflow-y-auto text-xs text-text-secondary">
              {audience.map((row) => <p key={row.id} className="border-b border-border py-2 font-mono">{row.user_id}</p>)}
            </div>
          ) : (
            <p className="text-sm text-text-secondary">The audience snapshot is created when the assessment is published.</p>
          )}
        </Card>
      )}

      <div className="flex flex-wrap gap-3">
        <Link to={`/app/teaching/grading?assessment=${assessmentId}`} className={buttonSecondary}>Open grading</Link>
        <span className="text-xs text-text-secondary">Created {fmtDate(assessment.created_at)}</span>
      </div>

      <Modal open={questionOpen} title="Add question" onClose={() => setQuestionOpen(false)} wide>
        <form onSubmit={questionForm.handleSubmit(addQuestion)} className="sc-form gap-4">
          <Field label="Question type">
            <select className={inputClass} {...questionForm.register('question_type')}>
              {QUESTION_TYPES.map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
            </select>
          </Field>
          <Field label="Points">
            <input type="number" min="0" step="0.5" className={inputClass} {...questionForm.register('point_value')} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Question text" error={questionForm.formState.errors.text?.message}>
              <textarea rows={4} className={inputClass} {...questionForm.register('text', { required: 'Question text is required' })} />
            </Field>
          </div>
          {questionType === 'mcq' && (
            <div className="sm:col-span-2">
              <Field label="Options" hint="One option per line; at least two.">
                <textarea rows={4} className={inputClass} {...questionForm.register('options_text')} />
              </Field>
            </div>
          )}
          {['mcq', 'true_false', 'fill_blank'].includes(questionType) && (
            <div className="sm:col-span-2">
              <Field label="Correct answer" hint={questionType === 'true_false' ? 'Enter True or False.' : 'The exact answer used by auto-grading.'}>
                <input className={inputClass} {...questionForm.register('correct_answer')} />
              </Field>
            </div>
          )}
          <Field label="Difficulty">
            <select className={inputClass} {...questionForm.register('difficulty')}>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
          </Field>
          <Field label="Order index">
            <input type="number" min="0" className={inputClass} {...questionForm.register('order_index')} />
          </Field>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setQuestionOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={working} className={buttonPrimary}>{working ? 'Adding…' : 'Add question'}</button>
          </div>
        </form>
      </Modal>

      <Modal open={editOpen} title="Edit assessment details" onClose={() => setEditOpen(false)} wide>
        <form onSubmit={editForm.handleSubmit(saveEdit)} className="sc-form gap-4">
          <div className="sm:col-span-2">
            <Field label="Title"><input className={inputClass} {...editForm.register('title', { required: true })} /></Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Description"><textarea rows={3} className={inputClass} {...editForm.register('description')} /></Field>
          </div>
          <Field label="Starts at"><input type="datetime-local" className={inputClass} {...editForm.register('start_at')} /></Field>
          <Field label="Ends at"><input type="datetime-local" className={inputClass} {...editForm.register('end_at')} /></Field>
          <Field label="Duration (minutes)"><input type="number" min="1" className={inputClass} {...editForm.register('duration_minutes')} /></Field>
          <Field label="Maximum attempts"><input type="number" min="1" max="20" className={inputClass} {...editForm.register('max_attempts')} /></Field>
          <Field label="Passing score (%)"><input type="number" min="0" max="100" step="0.1" className={inputClass} {...editForm.register('passing_score')} /></Field>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setEditOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={working} className={buttonPrimary}>{working ? 'Saving…' : 'Save changes'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
