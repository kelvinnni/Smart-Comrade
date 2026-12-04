import { useEffect, useState } from 'react'
import { Check, RefreshCw, X } from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../../services/api'

export default function RegionalApprovals() {
  const [tab, setTab] = useState('clubs')
  const [clubs, setClubs] = useState([])
  const [proposals, setProposals] = useState([])
  const [reasons, setReasons] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refresh = async () => {
    setLoading(true)
    setError('')
    const results = await Promise.allSettled([
      api.get('/clubs/regional/pending'),
      api.get('/unit-proposals', { params: { mine: true, status: 'pending_regional_admin' } }),
    ])
    if (results[0].status === 'fulfilled') setClubs(results[0].value.data || [])
    if (results[1].status === 'fulfilled') setProposals(results[1].value.data || [])
    const failed = results.find((item) => item.status === 'rejected')
    if (failed) setError(failed.reason.response?.data?.detail || 'Some approval queues could not be loaded.')
    setLoading(false)
  }

  useEffect(() => { refresh() }, [])

  const decide = async (type, id, approved) => {
    const reason = reasons[`${type}:${id}`]?.trim()
    if (!approved && (!reason || reason.length < 5)) {
      toast.error('Enter a rejection reason of at least five characters.')
      return
    }
    try {
      if (type === 'club') {
        const params = approved ? {} : { reason }
        await api.post(`/clubs/${encodeURIComponent(id)}/regional-rep/${approved ? 'approve' : 'reject'}`, null, { params })
      } else if (approved) {
        await api.post(`/unit-proposals/${encodeURIComponent(id)}/approve`)
      } else {
        await api.post(`/unit-proposals/${encodeURIComponent(id)}/reject`, { reason })
      }
      toast.success(approved ? 'Approval recorded.' : 'Rejection recorded.')
      await refresh()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'The decision could not be recorded.')
    }
  }

  const rows = tab === 'clubs' ? clubs : proposals

  return <section className="space-y-6">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div><p className="text-sm font-bold uppercase tracking-wider text-brand-teal">Regional operations</p><h2 className="mt-1 text-3xl font-bold text-text-primary">Approval queues</h2><p className="mt-2 text-text-secondary">Review activity club requests and unit proposals assigned to your regional role.</p></div>
      <button onClick={refresh} className="inline-flex items-center gap-2 rounded-lg border border-brand-teal/20 px-4 py-2 font-bold text-brand-teal hover:bg-brand-teal/5"><RefreshCw size={16} className={loading ? 'animate-spin' : ''} />Refresh</button>
    </div>
    <div className="flex gap-2 border-b border-border">
      {[['clubs', `Activity clubs (${clubs.length})`], ['units', `Unit proposals (${proposals.length})`]].map(([key, label]) => <button key={key} onClick={() => setTab(key)} className={`border-b-2 px-3 py-2 text-sm font-bold ${tab === key ? 'border-brand-teal text-brand-teal' : 'border-transparent text-text-secondary'}`}>{label}</button>)}
    </div>
    {error && <p role="alert" className="rounded-lg border border-warning/30 bg-warning/10 p-3 text-sm text-warning">{error}</p>}
    {loading ? <p className="text-sm text-text-secondary">Loading approval queues…</p> : rows.length === 0 ? <div className="rounded-xl border border-border bg-surface p-8 text-center text-text-secondary">No items are waiting in this queue.</div> : <div className="space-y-4">{rows.map((row) => {
      const id = row.id
      const type = tab === 'clubs' ? 'club' : 'unit'
      return <article key={id} className="rounded-xl border border-border bg-surface p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3"><div><h3 className="font-bold text-text-primary">{row.name || row.title || `Proposal ${id.slice(0, 8)}`}</h3><p className="mt-1 text-xs text-text-secondary">{tab === 'clubs' ? row.description || 'Activity club request' : `${row.proposal_type === 'ocr_extraction' ? 'Automated timetable scan' : 'Unit proposal'} · ${row.items?.length || 0} unit items · Course ${row.course_id}`}</p></div><span className="rounded-full bg-warning/10 px-3 py-1 text-xs font-bold capitalize text-warning">{(row.approval_stage || row.status || 'pending').replaceAll('_', ' ')}</span></div>
        {tab === 'units' && <div className="mt-4 space-y-2">{(row.items || []).map((item) => <div key={item.id} className="rounded-lg border border-border bg-background p-3"><p className="font-bold text-text-primary">{item.proposed_code} · {item.proposed_name}</p><p className="mt-1 text-xs text-text-secondary">Year {item.year_level || row.year_level}{item.semester_number ? ` · Semester ${item.semester_number}` : ''}{item.source_page ? ` · Scan page ${item.source_page}` : ''}{item.confidence != null ? ` · Confidence ${Math.round(item.confidence * 100)}%` : ''}</p>{item.action === 'update' && <p className="mt-1 text-xs text-warning">This code matches an existing unit.</p>}</div>)}</div>}
        <div className="mt-4 flex flex-col gap-3 sm:flex-row"><input value={reasons[`${type}:${id}`] || ''} onChange={(event) => setReasons((current) => ({ ...current, [`${type}:${id}`]: event.target.value }))} placeholder="Rejection reason (required to reject)" className="min-w-0 flex-1 rounded-lg border border-border bg-background px-3 py-2 text-sm" /><div className="flex gap-2"><button onClick={() => decide(type, id, true)} className="inline-flex items-center gap-1 rounded-lg bg-brand-teal px-3 py-2 text-sm font-bold text-white hover:bg-brand-teal-dark"><Check size={15} />Approve</button><button onClick={() => decide(type, id, false)} className="inline-flex items-center gap-1 rounded-lg border border-error/30 px-3 py-2 text-sm font-bold text-error hover:bg-error/5"><X size={15} />Reject</button></div></div>
      </article>
    })}</div>}
  </section>
}
