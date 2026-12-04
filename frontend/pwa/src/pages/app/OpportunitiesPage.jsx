import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { Briefcase, ExternalLink, Plus, RefreshCw, Sparkles } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import {
  createOpportunity,
  listOpportunities,
  listOpportunitiesForMe,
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

const OPPORTUNITY_TYPES = [
  'internship', 'industrial_attachment', 'scholarship', 'fellowship', 'competition',
  'training_programme', 'research_opportunity', 'mentorship_programme', 'volunteering',
  'apprenticeship', 'employment',
]

const EXTERNAL_TYPES = ['external', 'investor', 'organization', 'alumni', 'mentor', 'specialist']

export default function OpportunitiesPage() {
  const { user } = useAuth()
  const [items, setItems] = useState([])
  const [matches, setMatches] = useState([])
  const [loading, setLoading] = useState(true)
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [filters, setFilters] = useState({ search: '', type: '', remoteOnly: false })

  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: { opportunity_type: 'internship', is_remote: false },
  })

  const canPost = EXTERNAL_TYPES.includes(user?.user_type)

  const load = async () => {
    setLoading(true)
    const settled = await Promise.allSettled([
      listOpportunities({ limit: 100 }),
      listOpportunitiesForMe(20),
    ])
    if (settled[0].status === 'fulfilled') setItems(settled[0].value.data || [])
    else toast.error(errorMessage(settled[0].reason, 'Could not load opportunities.'))
    if (settled[1].status === 'fulfilled') setMatches(settled[1].value.data || [])
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const filtered = items.filter((item) => {
    const text = `${item.title} ${item.organization || ''} ${item.location || ''}`.toLowerCase()
    return (
      text.includes(filters.search.toLowerCase()) &&
      (!filters.type || item.type === filters.type) &&
      (!filters.remoteOnly || item.is_remote)
    )
  })

  const create = async (data) => {
    setSaving(true)
    try {
      await createOpportunity({
        opportunity_type: data.opportunity_type,
        title: data.title,
        description: data.description || undefined,
        organization_name: data.organization_name || undefined,
        location: data.location || undefined,
        is_remote: Boolean(data.is_remote),
        deadline: data.deadline ? new Date(data.deadline).toISOString() : undefined,
        application_url: data.application_url || undefined,
        duration: data.duration || undefined,
        benefits: data.benefits || undefined,
        requirements: String(data.requirements || '')
          .split('\n')
          .map((item) => item.trim())
          .filter(Boolean),
      })
      toast.success('Opportunity submitted for review.')
      setOpen(false)
      reset({ opportunity_type: 'internship', is_remote: false })
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not submit the opportunity.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Opportunities"
        subtitle="Verified opportunities published to students, plus suggestions based on the backend's matching rules."
        actions={
          <>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
            {canPost && <button type="button" onClick={() => setOpen(true)} className={buttonPrimary}><Plus size={16} /> Post opportunity</button>}
          </>
        }
      />

      <div className="sc-no-grid rounded-2xl border border-border bg-surface p-4">
        <input className={inputClass} placeholder="Search title, organization or location" value={filters.search} onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))} />
        <select className={inputClass} value={filters.type} onChange={(event) => setFilters((current) => ({ ...current, type: event.target.value }))}>
          <option value="">All types</option>
          {OPPORTUNITY_TYPES.map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
        </select>
        <label className="flex items-center gap-2 text-sm font-bold text-text-primary">
          <input type="checkbox" checked={filters.remoteOnly} onChange={(event) => setFilters((current) => ({ ...current, remoteOnly: event.target.checked }))} /> Remote
        </label>
      </div>

      {matches.length > 0 && (
        <Card title="Suggested for you" subtitle="Suggestions are produced by the backend; the opportunity provider remains responsible for selection.">
          <div className="sc-no-grid">
            {matches.map((match) => (
              <div key={match.opportunity_id} className="rounded-xl border border-brand-teal/20 bg-brand-teal/5 p-3">
                <p className="flex items-center gap-1.5 text-xs font-bold text-brand-teal"><Sparkles size={14} /> {humanise(match.type)}</p>
                <p className="mt-1 font-bold text-text-primary">{match.title}</p>
                <p className="text-xs text-text-secondary">{match.organization || 'Independent opportunity'}</p>
                <p className="mt-1 text-xs text-text-secondary">{match.deadline ? `Closes ${fmtDate(match.deadline)}` : 'No deadline'}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      {loading ? (
        <Spinner label="Loading opportunities…" />
      ) : !filtered.length ? (
        <Empty title="No opportunities match" description="Try a different search or filter." icon={Briefcase} />
      ) : (
        <div className="sc-no-grid">
          {filtered.map((item) => (
            <Card key={item.id}>
              <div className="mb-2 flex flex-wrap gap-1.5">
                <Badge tone="info">{humanise(item.type)}</Badge>
                {item.is_remote && <Badge tone="success">Remote</Badge>}
              </div>
              <h2 className="text-lg font-bold text-text-primary font-heading">{item.title}</h2>
              <p className="mt-1 text-sm text-text-secondary">{item.organization || 'Independent opportunity'}</p>
              <p className="mt-1 text-xs text-text-secondary">{item.location || 'Location not specified'}{item.deadline ? ` · closes ${fmtDate(item.deadline)}` : ''}</p>
              {item.application_url && (
                <a href={item.application_url} target="_blank" rel="noreferrer" className="mt-4 inline-flex items-center gap-1 text-sm font-bold text-brand-teal hover:underline">
                  Apply <ExternalLink size={14} />
                </a>
              )}
            </Card>
          ))}
        </div>
      )}

      <Modal open={open} title="Post an opportunity" onClose={() => setOpen(false)} wide>
        <form onSubmit={handleSubmit(create)} className="sc-form gap-4">
          <Field label="Opportunity type">
            <select className={inputClass} {...register('opportunity_type')}>
              {OPPORTUNITY_TYPES.map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
            </select>
          </Field>
          <div className="sm:col-span-2">
            <Field label="Title" error={errors.title?.message}>
              <input className={inputClass} {...register('title', { required: 'Title is required' })} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Description"><textarea rows={4} className={inputClass} {...register('description')} /></Field>
          </div>
          <Field label="Organization name"><input className={inputClass} {...register('organization_name')} /></Field>
          <Field label="Location"><input className={inputClass} {...register('location')} /></Field>
          <Field label="Deadline"><input type="datetime-local" className={inputClass} {...register('deadline')} /></Field>
          <Field label="Duration"><input className={inputClass} {...register('duration')} placeholder="e.g. 3 months" /></Field>
          <div className="sm:col-span-2">
            <Field label="Application URL"><input className={inputClass} {...register('application_url')} placeholder="https://…" /></Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Requirements" hint="One per line"><textarea rows={3} className={inputClass} {...register('requirements')} /></Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Benefits"><textarea rows={2} className={inputClass} {...register('benefits')} /></Field>
          </div>
          <label className="flex items-center gap-2 text-sm font-bold text-text-primary sm:col-span-2">
            <input type="checkbox" {...register('is_remote')} /> Remote opportunity
          </label>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={saving} className={buttonPrimary}>{saving ? 'Submitting…' : 'Submit for review'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
