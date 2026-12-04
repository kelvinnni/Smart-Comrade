import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { RefreshCw, Search, UserRoundCheck, UsersRound } from 'lucide-react'
import { listMentors, listMentorships, requestMentorship } from '../../services/appService'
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

export default function MentorshipPage() {
  const [mentors, setMentors] = useState([])
  const [mentorships, setMentorships] = useState([])
  const [filters, setFilters] = useState({ search: '', archetype: '', mentorship_type: '' })
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [sending, setSending] = useState(false)
  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: { mentorship_type: 'academic' },
  })

  const load = async () => {
    setLoading(true)
    const settled = await Promise.allSettled([
      listMentors({ limit: 100 }),
      listMentorships(),
    ])
    if (settled[0].status === 'fulfilled') setMentors(settled[0].value.data || [])
    else toast.error(errorMessage(settled[0].reason, 'Could not load the mentor directory.'))
    if (settled[1].status === 'fulfilled') setMentorships(settled[1].value.data || [])
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const openRequest = (mentor) => {
    setSelected(mentor)
    reset({
      mentorship_type: mentor.mentorship_types?.[0] || 'academic',
      scope: '',
      message: '',
      expected_duration: '',
    })
  }

  const submitRequest = async (data) => {
    setSending(true)
    try {
      await requestMentorship({
        mentor_profile_id: selected.mentor_profile_id,
        scope: data.scope,
        mentorship_type: data.mentorship_type,
        message: data.message || undefined,
        expected_duration: data.expected_duration || undefined,
      })
      toast.success('Mentorship request sent.')
      setSelected(null)
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not send the mentorship request.'))
    } finally {
      setSending(false)
    }
  }

  const visible = mentors.filter((mentor) => {
    const text = `${mentor.display_name} ${mentor.headline || ''} ${(mentor.expertise_fields || []).join(' ')}`.toLowerCase()
    return (
      text.includes(filters.search.toLowerCase()) &&
      (!filters.archetype || mentor.archetype === filters.archetype) &&
      (!filters.mentorship_type || (mentor.mentorship_types || []).includes(filters.mentorship_type))
    )
  })

  return (
    <div className="space-y-6">
      <PageHeader
        title="Mentorship"
        subtitle="The directory is cross-institution. Eligibility, subscription gating and mentor capacity are enforced by the backend."
        actions={<button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>}
      />

      <div className="sc-no-grid rounded-2xl border border-border bg-surface p-4">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-3 text-text-secondary" />
          <input className={`${inputClass} pl-9`} placeholder="Search mentors or expertise" value={filters.search} onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))} />
        </div>
        <select className={inputClass} value={filters.archetype} onChange={(event) => setFilters((current) => ({ ...current, archetype: event.target.value }))}>
          <option value="">All archetypes</option>
          <option value="theory_dominant">Theory dominant</option>
          <option value="practical_dominant">Practical dominant</option>
          <option value="all_rounder">All-rounder</option>
        </select>
        <select className={inputClass} value={filters.mentorship_type} onChange={(event) => setFilters((current) => ({ ...current, mentorship_type: event.target.value }))}>
          <option value="">All types</option>
          {['academic', 'career', 'technical', 'entrepreneurship', 'research', 'innovation'].map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
        </select>
      </div>

      {loading ? (
        <Spinner label="Loading mentorship…" />
      ) : !visible.length ? (
        <Empty title="No mentors match" description="Try a different search or filter." icon={UsersRound} />
      ) : (
        <div className="sc-no-grid">
          {visible.map((mentor) => (
            <Card key={mentor.mentor_profile_id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold text-text-primary font-heading">{mentor.display_name}</h2>
                  <p className="text-sm text-text-secondary">{mentor.headline || mentor.institution_name || 'Certified mentor'}</p>
                </div>
                <Badge tone="success">{humanise(mentor.archetype)}</Badge>
              </div>
              <p className="mt-2 line-clamp-3 text-sm text-text-secondary">{mentor.bio || 'No profile summary provided.'}</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {(mentor.expertise_fields || []).slice(0, 4).map((field) => <Badge key={field} tone="neutral">{field}</Badge>)}
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-border pt-3 text-xs text-text-secondary">
                <span>{mentor.average_rating ? `${Number(mentor.average_rating).toFixed(1)} ★` : 'No ratings'} · {mentor.capacity?.open_slots ?? 0} open slot(s)</span>
                <button type="button" onClick={() => openRequest(mentor)} disabled={!mentor.capacity?.open_slots} className={buttonPrimary}>
                  Request
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card title="My mentorships" subtitle="Requests and active relationships where you are the mentee.">
        {!mentorships.length ? (
          <Empty title="No mentorships yet" description="Request a mentor from the directory above." icon={UserRoundCheck} />
        ) : (
          <div className="space-y-3">
            {mentorships.map((relationship) => (
              <div key={relationship.id} className="rounded-xl border border-border p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="font-bold text-text-primary">{relationship.scope}</p>
                    <p className="text-xs text-text-secondary">{humanise(relationship.type)} · {relationship.started_at ? `started ${fmtDate(relationship.started_at)}` : 'not started'}</p>
                  </div>
                  <Badge>{humanise(relationship.status)}</Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(selected)} title={`Request mentorship from ${selected?.display_name || ''}`} onClose={() => setSelected(null)}>
        <form onSubmit={handleSubmit(submitRequest)} className="space-y-4">
          <Field label="What is this mentorship for?" error={errors.scope?.message}>
            <textarea rows={3} className={inputClass} {...register('scope', { required: 'Define the scope', minLength: { value: 5, message: 'Write at least 5 characters' } })} />
          </Field>
          <Field label="Mentorship type">
            <select className={inputClass} {...register('mentorship_type')}>
              {['academic', 'career', 'technical', 'entrepreneurship', 'research', 'innovation'].map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
            </select>
          </Field>
          <Field label="Message (optional)">
            <textarea rows={3} className={inputClass} {...register('message')} />
          </Field>
          <Field label="Expected duration (optional)">
            <input className={inputClass} {...register('expected_duration')} placeholder="e.g. one semester" />
          </Field>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSelected(null)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={sending} className={buttonPrimary}>{sending ? 'Sending…' : 'Send request'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
