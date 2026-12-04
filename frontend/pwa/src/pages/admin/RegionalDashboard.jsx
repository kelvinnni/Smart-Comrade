import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, MapPinned, RefreshCw } from 'lucide-react'
import api from '../../services/api'
import { Link } from 'react-router-dom'

export default function RegionalDashboard() {
  const [snapshot, setSnapshot] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const refresh = async () => {
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/admin/rollout/region-view')
      setSnapshot(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Regional status could not be loaded.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { refresh() }, [])

  return (
    <section className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-sm font-bold uppercase tracking-wider text-brand-teal">Regional operations</p>
          <h2 className="mt-1 text-3xl font-bold text-text-primary">Regional dashboard</h2>
          <p className="mt-2 text-text-secondary">Review the effective rollout and service status for your assigned scope.</p>
          {snapshot?.jurisdiction?.name && <p className="mt-1 text-sm font-bold text-brand-teal">{snapshot.jurisdiction.name}</p>}
        </div>
        <button onClick={refresh} className="inline-flex items-center gap-2 rounded-lg border border-brand-teal/20 px-4 py-2 font-bold text-brand-teal hover:bg-brand-teal/5">
          <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Refresh
        </button>
      </div>

      {error && <div role="alert" className="rounded-lg border border-error/20 bg-error/5 p-4 text-error">{error}</div>}
      {loading && !snapshot ? <p className="text-text-secondary">Loading regional status…</p> : null}

      {snapshot && <>
        <Link to="/admin/regional/approvals" className="inline-flex items-center gap-2 rounded-lg bg-brand-teal px-4 py-2 text-sm font-bold text-background hover:bg-brand-teal-dark">Review regional approvals</Link>
        <div className="sc-no-grid">
          <article className="rounded-xl border border-border bg-surface p-5 shadow-sm">
            <div className="flex items-center gap-3 text-brand-teal"><MapPinned size={20} /><h3 className="font-bold">Effective rollout</h3></div>
            <p className="mt-4 text-2xl font-bold capitalize text-text-primary">{snapshot.effective?.state || 'Unknown'}</p>
            <p className="mt-1 text-sm text-text-secondary">Scope: {snapshot.effective?.scope_type || 'assigned region'}</p>
            <p className="mt-1 break-all text-xs text-text-secondary">Source: {snapshot.effective?.source || 'unavailable'}</p>
          </article>
          <article className="rounded-xl border border-border bg-surface p-5 shadow-sm">
            <div className="flex items-center gap-3 text-brand-teal"><Activity size={20} /><h3 className="font-bold">Enabled modules</h3></div>
            <p className="mt-4 text-2xl font-bold text-text-primary">{snapshot.effective?.enabled_modules?.length ?? 'Default'}</p>
            <p className="mt-1 text-sm text-text-secondary">{snapshot.effective?.enabled_modules?.length ? snapshot.effective.enabled_modules.join(', ') : 'Platform defaults apply'}</p>
          </article>
        </div>
        <div className="rounded-xl border border-border bg-surface p-5 shadow-sm">
          <div className="mb-4 flex items-center gap-3 text-brand-teal"><AlertTriangle size={20} /><h3 className="font-bold">Active service controls</h3></div>
          {snapshot.kill_switches?.length ? <ul className="divide-y divide-border">{snapshot.kill_switches.map((item) => <li key={item.id || item.scope_id} className="py-3 text-sm text-text-primary">{item.target_type}: {item.target_id} — {item.reason || 'Active'}</li>)}</ul> : <p className="text-sm text-text-secondary">No active service controls were reported for this view.</p>}
        </div>
        <p className="text-xs text-text-secondary">This dashboard is read-only. Rollout changes remain restricted to authorized platform administrators.</p>
      </>}
    </section>
  )
}
