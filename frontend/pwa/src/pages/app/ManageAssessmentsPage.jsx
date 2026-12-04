import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { PenLine, Plus, RefreshCw } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import {
  createDirectedAssessment,
  createSystemWideAssessment,
  listAssessments,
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
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const CATEGORIES = ['knowledge', 'written', 'practical', 'programming', 'logic', 'skills', 'project', 'practice']
const TYPES = ['quiz', 'assignment', 'examination', 'practical', 'practice']
const SCOPES = ['unit_offering', 'group', 'institution', 'course_year', 'county', 'region']

const toIso = (value) => (value ? new Date(value).toISOString() : null)

export default function ManageAssessmentsPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)

  const { register, handleSubmit, watch, reset, formState: { errors } } = useForm({
    defaultValues: {
      mode: 'directed',
      category: 'written',
      type: 'assignment',
      audience_scope: user?.user_type === 'lecturer' ? 'unit_offering' : 'institution',
      max_attempts: 1,
      auto_grading_enabled: false,
      wall_clock_hard_end: true,
    },
  })
  const mode = watch('mode')
  const questionType = watch('type')

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listAssessments({ mine: true, limit: 500 })
      setItems(data || [])
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load authored assessments.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openCreate = () => {
    reset({
      mode: 'directed',
      category: 'written',
      type: 'assignment',
      audience_scope: user?.user_type === 'lecturer' ? 'unit_offering' : 'institution',
      max_attempts: 1,
      auto_grading_enabled: false,
      wall_clock_hard_end: true,
      title: '',
      description: '',
      audience_ref_id: '',
      start_at: '',
      end_at: '',
      duration_minutes: '',
      passing_score: '',
      difficulty: 'intermediate',
      estimated_duration_minutes: '',
    })
    setOpen(true)
  }

  const create = async (data) => {
    setSaving(true)
    try {
      const base = {
        title: data.title,
        description: data.description || null,
        category: data.category,
        type: data.type,
        start_at: toIso(data.start_at),
        end_at: toIso(data.end_at),
        duration_minutes: data.duration_minutes ? Number(data.duration_minutes) : null,
        max_attempts: Number(data.max_attempts || 1),
        passing_score: data.passing_score === '' ? null : Number(data.passing_score),
        auto_grading_enabled: Boolean(data.auto_grading_enabled),
      }

      let response
      if (mode === 'directed') {
        response = await createDirectedAssessment({
          ...base,
          audience_scope: data.audience_scope,
          audience_ref_id: data.audience_ref_id || undefined,
          audience_resolution: 'snapshot',
          wall_clock_hard_end: Boolean(data.wall_clock_hard_end),
        })
      } else {
        response = await createSystemWideAssessment({
          ...base,
          difficulty: data.difficulty,
          estimated_duration_minutes: data.estimated_duration_minutes
            ? Number(data.estimated_duration_minutes)
            : null,
        })
      }

      toast.success('Draft created. Add questions, then publish.')
      setOpen(false)
      navigate(`/app/teaching/${response.data.id}`)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not create the assessment.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Assessment administration"
        subtitle="Create drafts, add questions, publish to an audience, and grade inside the PWA. The backend enforces which roles may author for which scope."
        actions={
          <>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
            <button type="button" onClick={openCreate} className={buttonPrimary}><Plus size={16} /> New assessment</button>
          </>
        }
      />

      <div className="rounded-xl border border-brand-teal/20 bg-brand-teal/5 p-4 text-sm text-text-secondary">
        Directed assessments should target a unit offering for lecturer accounts. System-wide assessments are voluntary catalog entries.
      </div>

      {loading ? (
        <Spinner label="Loading authored assessments…" />
      ) : !items.length ? (
        <Empty title="You have not authored an assessment yet" description="Create a draft to start building questions." icon={PenLine} action={<button type="button" onClick={openCreate} className={buttonPrimary}><Plus size={16} /> New assessment</button>} />
      ) : (
        <div className="space-y-3">
          {items.map((assessment) => (
            <Card key={assessment.id}>
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="mb-1 flex flex-wrap gap-1.5">
                    <Badge>{humanise(assessment.status)}</Badge>
                    <Badge tone="neutral">{humanise(assessment.assessment_mode)}</Badge>
                    <Badge tone="neutral">{humanise(assessment.type)}</Badge>
                  </div>
                  <h2 className="text-lg font-bold text-text-primary font-heading">{assessment.title}</h2>
                  <p className="mt-1 text-xs text-text-secondary">
                    {humanise(assessment.category)} · created {fmtDate(assessment.created_at)}
                    {assessment.end_at ? ` · closes ${fmtDate(assessment.end_at)}` : ''}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/app/teaching/${assessment.id}`} className={buttonSecondary}>
                    {assessment.status === 'draft' ? 'Build' : 'Open'}
                  </Link>
                  <Link to={`/app/teaching/grading?assessment=${assessment.id}`} className={buttonSecondary}>Grading</Link>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} title="Create assessment draft" onClose={() => setOpen(false)} wide>
        <form onSubmit={handleSubmit(create)} className="sc-form gap-4">
          <div className="sm:col-span-2">
            <Field label="Title" error={errors.title?.message}>
              <input className={inputClass} {...register('title', { required: 'Title is required', minLength: { value: 3, message: 'Use at least 3 characters' } })} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Description">
              <textarea rows={3} className={inputClass} {...register('description')} />
            </Field>
          </div>
          <Field label="Mode">
            <select className={inputClass} {...register('mode')}>
              <option value="directed">Directed (audience)</option>
              <option value="system_wide">System-wide (catalog)</option>
            </select>
          </Field>
          <Field label="Type" hint={questionType === 'assignment' ? 'Assignment-type work appears in the Assignments workspace.' : undefined}>
            <select className={inputClass} {...register('type')}>
              {TYPES.map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
            </select>
          </Field>
          <Field label="Category">
            <select className={inputClass} {...register('category')}>
              {CATEGORIES.map((category) => <option key={category} value={category}>{humanise(category)}</option>)}
            </select>
          </Field>
          {mode === 'directed' ? (
            <>
              <Field label="Audience scope">
                <select className={inputClass} {...register('audience_scope')}>
                  {SCOPES.map((scope) => <option key={scope} value={scope}>{humanise(scope)}</option>)}
                </select>
              </Field>
              <div className="sm:col-span-2">
                <Field label="Audience reference ID" hint="Unit offering ID, group ID, institution ID, course ID, county ID or region ID matching the scope." error={errors.audience_ref_id?.message}>
                  <input className={inputClass} {...register('audience_ref_id', { required: 'Audience reference is required' })} />
                </Field>
              </div>
            </>
          ) : (
            <>
              <Field label="Difficulty">
                <select className={inputClass} {...register('difficulty')}>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </Field>
              <Field label="Estimated duration (minutes)">
                <input type="number" min="1" className={inputClass} {...register('estimated_duration_minutes')} />
              </Field>
            </>
          )}
          <Field label="Starts at">
            <input type="datetime-local" className={inputClass} {...register('start_at')} />
          </Field>
          <Field label="Ends at">
            <input type="datetime-local" className={inputClass} {...register('end_at')} />
          </Field>
          <Field label="Duration (minutes)">
            <input type="number" min="1" max="1440" className={inputClass} {...register('duration_minutes')} />
          </Field>
          <Field label="Maximum attempts">
            <input type="number" min="1" max="20" className={inputClass} {...register('max_attempts')} />
          </Field>
          <Field label="Passing score (%)">
            <input type="number" min="0" max="100" step="0.1" className={inputClass} {...register('passing_score')} />
          </Field>
          <label className="flex items-center gap-2 self-end text-sm text-text-secondary">
            <input type="checkbox" {...register('auto_grading_enabled')} /> Enable auto-grading of objective questions
          </label>
          {mode === 'directed' && (
            <label className="flex items-center gap-2 text-sm text-text-secondary sm:col-span-2">
              <input type="checkbox" {...register('wall_clock_hard_end')} /> Hard stop at the closing time
            </label>
          )}
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={saving} className={buttonPrimary}>{saving ? 'Creating…' : 'Create draft'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
