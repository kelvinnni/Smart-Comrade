import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  getInstitutionEntitlement,
  getInstitutionSubscription,
  grantInstitutionSubscription,
  listInstitutionSubscriptionHistory,
  listInstitutions,
  revokeInstitutionSubscription,
} from '../../services/adminService'
import { PageHeader, Card, Field, Loading, Empty, Badge, statusTone, inputClass } from '../../components/admin/AdminUI'
import { errorMessage, fmtDate } from '../../utils/format'

const EMPTY_FORM = {
  plan_type: 'yearly',
  period_start: '',
  period_end: '',
  seats: '',
  reference: '',
  notes: '',
}

export default function InstitutionSubscriptions() {
  const [institutions, setInstitutions] = useState([])
  const [institutionId, setInstitutionId] = useState('')
  const [current, setCurrent] = useState(null)
  const [entitlement, setEntitlement] = useState(null)
  const [history, setHistory] = useState([])
  const [form, setForm] = useState(EMPTY_FORM)
  const [revokeReason, setRevokeReason] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    listInstitutions({ limit: 500 })
      .then(({ data }) => {
        const rows = Array.isArray(data) ? data : data?.items || []
        setInstitutions(rows)
        if (rows.length) setInstitutionId(rows[0].id)
      })
      .catch((error) => toast.error(errorMessage(error, 'Could not load institutions.')))
      .finally(() => setLoading(false))
  }, [])

  const load = useCallback(async () => {
    if (!institutionId) return
    setBusy(true)
    try {
      const [subResult, entResult, historyResult] = await Promise.allSettled([
        getInstitutionSubscription(institutionId),
        getInstitutionEntitlement(institutionId),
        listInstitutionSubscriptionHistory(institutionId),
      ])
      setCurrent(subResult.status === 'fulfilled' ? subResult.value.data : null)
      setEntitlement(entResult.status === 'fulfilled' ? entResult.value.data : null)
      setHistory(historyResult.status === 'fulfilled' ? historyResult.value.data || [] : [])
    } finally {
      setBusy(false)
    }
  }, [institutionId])

  useEffect(() => { load() }, [load])

  const submit = async (event) => {
    event.preventDefault()
    if (!institutionId) return
    setBusy(true)
    try {
      await grantInstitutionSubscription(institutionId, {
        plan_type: form.plan_type,
        period_start: form.period_start || null,
        period_end: form.period_end || null,
        seats: form.seats === '' ? null : Number(form.seats),
        reference: form.reference || null,
        notes: form.notes || null,
      })
      toast.success('Institution subscription granted. Every enrolled student is now covered.')
      setForm(EMPTY_FORM)
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not grant the institution subscription.'))
    } finally {
      setBusy(false)
    }
  }

  const revoke = async () => {
    if (revokeReason.trim().length < 5) {
      toast.error('Give a reason of at least 5 characters.')
      return
    }
    setBusy(true)
    try {
      await revokeInstitutionSubscription(institutionId, revokeReason.trim())
      toast.success('Institution subscription revoked.')
      setRevokeReason('')
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not revoke the subscription.'))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <Loading label="Loading institutions…" />

  return (
    <div className="space-y-6">
      <PageHeader
        title="Institution subscriptions"
        subtitle="Grant an entire institution access to the platform so its students do not need individual subscriptions."
      />

      <Card title="Select an institution">
        <Field label="Institution">
          <select className={inputClass} value={institutionId} onChange={(event) => setInstitutionId(event.target.value)}>
            {institutions.map((institution) => (
              <option key={institution.id} value={institution.id}>
                {institution.name} ({institution.code})
              </option>
            ))}
          </select>
        </Field>
      </Card>

      <Card title="Current entitlement" subtitle="Resolved live from the subscription grant and active enrollments.">
        {entitlement ? (
          <div className="sc-no-grid">
            <div className="flex items-center justify-between py-3">
              <span className="text-sm font-bold">Status</span>
              <Badge tone={entitlement.has_entitlement ? 'success' : statusTone(entitlement.status)}>{entitlement.status}</Badge>
            </div>
            <div className="flex items-center justify-between py-3">
              <span className="text-sm font-bold">Covered</span>
              <span className="text-sm">{entitlement.has_entitlement ? 'Yes — all eligible students' : entitlement.reason || 'No'}</span>
            </div>
            <div className="flex items-center justify-between py-3">
              <span className="text-sm font-bold">Active enrollments</span>
              <span className="text-sm">{entitlement.active_student_count ?? '—'}</span>
            </div>
            <div className="flex items-center justify-between py-3">
              <span className="text-sm font-bold">Seat cap</span>
              <span className="text-sm">{entitlement.seats ?? 'Unlimited'}</span>
            </div>
            <div className="flex items-center justify-between py-3">
              <span className="text-sm font-bold">Period ends</span>
              <span className="text-sm">{fmtDate(entitlement.period_end)}</span>
            </div>
          </div>
        ) : (
          <Empty>No entitlement data for this institution.</Empty>
        )}
      </Card>

      <Card title={current ? 'Replace the current grant' : 'Grant institution-wide access'}>
        <form onSubmit={submit} className="space-y-4">
          <Field label="Plan">
            <select className={inputClass} value={form.plan_type} onChange={(event) => setForm({ ...form, plan_type: event.target.value })}>
              <option value="yearly">Yearly</option>
              <option value="monthly">Monthly</option>
              <option value="custom">Custom period</option>
            </select>
          </Field>
          <Field label="Start date" hint="Leave blank to start today.">
            <input type="date" className={inputClass} value={form.period_start} onChange={(event) => setForm({ ...form, period_start: event.target.value })} />
          </Field>
          <Field label="End date" hint="Leave blank for one year (or one month on the monthly plan).">
            <input type="date" className={inputClass} value={form.period_end} onChange={(event) => setForm({ ...form, period_end: event.target.value })} />
          </Field>
          <Field label="Seat cap" hint="Blank covers every student in the institution.">
            <input type="number" min="0" className={inputClass} value={form.seats} onChange={(event) => setForm({ ...form, seats: event.target.value })} />
          </Field>
          <Field label="Reference" hint="Purchase order, invoice or memorandum reference.">
            <input className={inputClass} value={form.reference} onChange={(event) => setForm({ ...form, reference: event.target.value })} />
          </Field>
          <Field label="Notes">
            <textarea rows={3} className={inputClass} value={form.notes} onChange={(event) => setForm({ ...form, notes: event.target.value })} />
          </Field>
          <button type="submit" disabled={busy} className="bg-brand-teal px-4 py-2 text-sm font-bold text-white hover:bg-brand-teal-dark disabled:opacity-60">
            {busy ? 'Saving…' : 'Grant institution subscription'}
          </button>
        </form>
      </Card>

      {current && current.status !== 'revoked' && (
        <Card title="Revoke access" subtitle="Students at this institution immediately return to individual subscription rules.">
          <Field label="Reason">
            <textarea rows={2} className={inputClass} value={revokeReason} onChange={(event) => setRevokeReason(event.target.value)} />
          </Field>
          <button type="button" onClick={revoke} disabled={busy} className="mt-3 bg-error px-4 py-2 text-sm font-bold text-white disabled:opacity-60">
            Revoke subscription
          </button>
        </Card>
      )}

      <Card title="Grant history" subtitle="Every grant and revocation is retained for audit.">
        {history.length ? (
          <div className="sc-no-grid">
            {history.map((row) => (
              <div key={row.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <span className="text-sm">
                  <span className="font-bold">{row.plan_type}</span> · {fmtDate(row.period_start)} → {fmtDate(row.period_end)}
                </span>
                <span className="flex items-center gap-2 text-xs text-text-secondary">
                  <Badge tone={statusTone(row.status)}>{row.status}</Badge>
                  {row.revoke_reason ? ` ${row.revoke_reason}` : ''}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <Empty>No grant history for this institution.</Empty>
        )}
      </Card>
    </div>
  )
}
