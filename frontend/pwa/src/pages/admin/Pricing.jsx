import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listFees, getFeeHistory, getActiveFee, setFee, reviewFee, deleteFee,
  verifyAmount, activateDueFees, reviewDueFees,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, History, Trash2, CheckCircle2, RefreshCw, Clock } from 'lucide-react';

const ENVIRONMENTS = ['production', 'staging', 'sandbox'];
const CURRENCIES = ['KES', 'USD', 'EUR', 'GBP', 'UGX', 'TZS'];
const FEES = [
  ['group_subscription_monthly', 'Group Monthly Subscription'], ['group_subscription_annual', 'Group Annual Subscription'],
  ['solo_subscription_monthly', 'Solo Learner Monthly Subscription'], ['solo_subscription_annual', 'Solo Learner Annual Subscription'],
  ['extra_member_fee', 'Extra Member Fee'], ['event_ad_public', 'Public Event Advertisement'],
  ['event_ad_county', 'County Event Advertisement'], ['event_ad_national', 'National Event Advertisement'],
  ['nomination_school', 'School Nomination'], ['nomination_institution', 'Institution Nomination'],
  ['nomination_county', 'County Nomination'], ['club_election_fee', 'Club Election Fee'],
  ['club_promotion_fee', 'Club Promotion Fee'], ['transfer_ordinary', 'Ordinary Transfer'],
  ['transfer_elected', 'Elected Transfer'], ['group_to_solo_exit', 'Group to Solo Exit'],
  ['group_leader_vacancy', 'Group Leader Vacancy'], ['jitsi_hosting_30min', 'Thirty Minute Video Hosting'],
  ['ai_pass_student_daily', 'Student Daily AI Pass'], ['ai_pass_mentor_daily', 'Mentor Daily AI Pass'],
  ['ai_pass_mentor_monthly', 'Mentor Monthly AI Pass'],
];
const feeLabel = (value) => FEES.find(([key]) => key === value)?.[1] || String(value || '').replaceAll('_', ' ');

const emptyFee = {
  fee_name: '', amount: '', environment: 'production', currency: 'KES',
  effective_from: '', scope_type: '', scope_id: '', reason: '', replace_from_now: true,
};

export default function Pricing() {
  const authorize = useStepUp();
  const [fees, setFees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ fee_name: '', environment: '', include_deleted: false });
  const [selected, setSelected] = useState(null);
  const [history, setHistory] = useState([]);
  const [active, setActive] = useState(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteReason, setDeleteReason] = useState('');
  const [verify, setVerify] = useState({ fee_name: '', amount: '', environment: 'production', result: null });
  const [busy, setBusy] = useState(false);

  const feeForm = useForm({ defaultValues: emptyFee });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.fee_name) params.fee_name = filter.fee_name;
      if (filter.environment) params.environment = filter.environment;
      if (filter.include_deleted) params.include_deleted = true;
      const res = await listFees(params);
      setFees(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load fee schedules');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const inspect = async (feeName, environment) => {
    setSelected({ fee_name: feeName, environment });
    try {
      const [hRes, aRes] = await Promise.all([
        getFeeHistory(feeName, environment),
        getActiveFee(feeName, environment),
      ]);
      setHistory(hRes.data || []);
      setActive(aRes.data || null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load fee history');
    }
  };

  const create = async (data) => {
    let token;
    try {
      token = await authorize('admin:financial', `Setting fee ${feeLabel(data.fee_name)}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        fee_name: data.fee_name,
        amount: Number(data.amount),
        currency: data.currency,
        environment: data.environment,
        reason: data.reason,
        replace_from_now: Boolean(data.replace_from_now),
      };
      if (data.effective_from) payload.effective_from = new Date(data.effective_from).toISOString();
      if (data.scope_type) payload.scope_type = data.scope_type;
      if (data.scope_id) payload.scope_id = data.scope_id;
      await setFee(payload, token);
      toast.success('Fee schedule saved');
      setCreateOpen(false);
      feeForm.reset(emptyFee);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save fee schedule');
    } finally {
      setBusy(false);
    }
  };

  const review = async (fee) => {
    let token;
    try {
      token = await authorize('admin:financial', `Reviewing fee ${feeLabel(fee.fee_name)}`);
    } catch {
      return;
    }
    try {
      await reviewFee(fee.id, token);
      toast.success('Fee marked reviewed');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Review failed');
    }
  };

  const remove = async () => {
    if (!deleteTarget) return;
    if (deleteReason.trim().length < 5) {
      toast.error('A deletion reason of at least 5 characters is required.');
      return;
    }
    let token;
    try {
      token = await authorize('admin:financial', `Deleting fee ${feeLabel(deleteTarget.fee_name)}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await deleteFee(deleteTarget.id, deleteReason, token);
      toast.success('Fee schedule removed from active pricing');
      setDeleteTarget(null);
      setDeleteReason('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Delete failed');
    } finally {
      setBusy(false);
    }
  };

  const runVerify = async () => {
    if (!verify.fee_name || verify.amount === '') return;
    try {
      const res = await verifyAmount(verify.fee_name, Number(verify.amount), verify.environment);
      setVerify({ ...verify, result: res.data });
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Amount verification failed');
    }
  };

  const runSystem = async (fn, label) => {
    try {
      const res = await fn();
      toast.success(`${label}: ${JSON.stringify(res.data)}`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pricing & Fee Schedules"
        subtitle="Versioned fees for each environment. Records are retained for history."
        actions={
          <button
            onClick={() => { feeForm.reset(emptyFee); setCreateOpen(true); }}
            className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
          >
            <Plus size={16} /> New Fee Version
          </button>
        }
      />

      <Card title="Filter Schedules">
        <div className="sc-no-grid">
          <select
            value={filter.fee_name}
            onChange={(e) => setFilter({ ...filter, fee_name: e.target.value })}
            className={inputClass}
          ><option value="">All fee types</option>{FEES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select>
          <select
            value={filter.environment}
            onChange={(e) => setFilter({ ...filter, environment: e.target.value })}
            className={inputClass}
          >
            <option value="">All environments</option>
            {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm text-text-secondary">
            <input
              type="checkbox"
              checked={filter.include_deleted}
              onChange={(e) => setFilter({ ...filter, include_deleted: e.target.checked })}
            />
            Include removed schedules
          </label>
          <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </Card>

      <Card title="Fee Schedules">
        {loading ? (
          <Loading />
        ) : fees.length === 0 ? (
          <Empty>No fee schedules found.</Empty>
        ) : (
          <Table head={['Fee', 'Amount', 'Env', 'Status', 'Version', 'Effective', 'Next review', 'Actions']} colSpan={8}>
            {fees.map((fee) => (
              <tr key={fee.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary text-xs">{feeLabel(fee.fee_name)}</td>
                <td className="py-2 pr-3 text-text-primary">{fee.amount} {fee.currency}</td>
                <td className="py-2 pr-3 text-text-secondary">{fee.environment}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(fee.status)}>{fee.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary font-mono">v{fee.version}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{fee.effective_from || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{fee.next_review_at || '—'}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => inspect(fee.fee_name, fee.environment)}
                      className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline"
                    >
                      <History size={13} /> History
                    </button>
                    <button
                      onClick={() => review(fee)}
                      className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline"
                    >
                      <CheckCircle2 size={13} /> Review
                    </button>
                    <button
                      onClick={() => setDeleteTarget(fee)}
                      className="flex items-center gap-1 text-error text-xs font-bold hover:underline"
                    >
                      <Trash2 size={13} /> Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {selected && (
        <Card
          title={`${feeLabel(selected.fee_name)} at ${selected.environment}`}
          subtitle="Every version is retained so historical transactions stay interpretable."
        >
          {active && (
            <div className="mb-4 p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
              <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Active price</p>
              <p className="text-xl font-bold text-text-primary">
                {active.amount} {active.currency}
              </p>
              <p className="text-xs text-text-secondary">
                Effective {active.effective_from || '—'} · source {active.source || 'schedule'}
              </p>
            </div>
          )}
          {history.length === 0 ? (
            <Empty>No versions recorded for this fee.</Empty>
          ) : (
            <Table head={['Version', 'Amount', 'Status', 'Effective', 'Ends', 'Reason', 'Deleted']} colSpan={7}>
              {history.map((h) => (
                <tr key={h.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono">v{h.version}</td>
                  <td className="py-2 pr-3 text-text-primary">{h.amount} {h.currency}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(h.status)}>{h.status}</Badge></td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{h.effective_from}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{h.effective_to || '—'}</td>
                  <td className="py-2 pr-3 text-text-secondary text-xs">{h.reason || '—'}</td>
                  <td className="py-2 text-text-secondary text-xs">{h.deleted_at ? h.delete_reason || 'deleted' : '—'}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      )}

      <div className="sc-no-grid">
        <Card title="Verify an Amount" subtitle="Checks a proposed amount against the active schedule.">
          <div className="space-y-3">
            <Field label="Fee Type">
              <select value={verify.fee_name} onChange={(e) => setVerify({ ...verify, fee_name: e.target.value })} className={inputClass}>
                <option value="">Choose a fee type</option>{FEES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
            </Field>
            <div className="sc-no-grid">
              <Field label="Amount">
                <input type="number" step="0.01" value={verify.amount} onChange={(e) => setVerify({ ...verify, amount: e.target.value })} className={inputClass} />
              </Field>
              <Field label="Environment">
                <select value={verify.environment} onChange={(e) => setVerify({ ...verify, environment: e.target.value })} className={inputClass}>
                  {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
                </select>
              </Field>
            </div>
            <button onClick={runVerify} className="w-full border border-brand-teal text-brand-teal py-2 font-bold rounded-lg hover:bg-brand-teal/5">
              Verify Amount
            </button>
            {verify.result && (
              <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto">
                {JSON.stringify(verify.result, null, 2)}
              </pre>
            )}
          </div>
        </Card>

        <Card title="Scheduled Maintenance" subtitle="These sweeps also run from the scheduled jobs.">
          <div className="space-y-3">
            <button onClick={() => runSystem(activateDueFees, 'Activated due schedules')} className="w-full flex items-center justify-between border border-border px-4 py-3 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <span>Activate due schedules</span><Clock size={15} />
            </button>
            <button onClick={() => runSystem(reviewDueFees, 'Review-due fees')} className="w-full flex items-center justify-between border border-border px-4 py-3 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <span>List fees awaiting review</span><RefreshCw size={15} />
            </button>
          </div>
        </Card>
      </div>

      {createOpen && (
        <Modal
          title="Set a Fee Version"
          subtitle="A new version is created; existing versions are preserved."
          onClose={() => setCreateOpen(false)}
          wide
        >
          <form onSubmit={feeForm.handleSubmit(create)} className="sc-form gap-3">
            <Field label="Fee Type" className="md:col-span-2">
              <select {...feeForm.register('fee_name', { required: true })} className={inputClass} required>
                <option value="">Choose a fee type</option>{FEES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </select>
            </Field>
            <Field label="Amount">
              <input type="number" step="0.01" min="0" {...feeForm.register('amount', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Currency">
              <select {...feeForm.register('currency')} className={inputClass}>
                {CURRENCIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </Field>
            <Field label="Environment">
              <select {...feeForm.register('environment')} className={inputClass}>
                {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
              </select>
            </Field>
            <Field label="Effective From" hint="Leave empty to activate immediately.">
              <input type="datetime-local" {...feeForm.register('effective_from')} className={inputClass} />
            </Field>
            <Field label="Scope Type" hint="Optional: region, county, institution.">
              <select {...feeForm.register('scope_type')} className={inputClass}>
                <option value="">No scope</option>
                {['region', 'county', 'institution'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope ID">
              <input {...feeForm.register('scope_id')} className={inputClass} />
            </Field>
            <Field label="Reason" className="md:col-span-2" hint="At least 5 characters; recorded in the financial audit log.">
              <textarea {...feeForm.register('reason', { required: true, minLength: 5 })} className={inputClass} rows={2} required />
            </Field>
            <label className="md:col-span-2 flex items-center gap-2 text-sm text-text-secondary">
              <input type="checkbox" {...feeForm.register('replace_from_now')} />
              Replace the current active price from now
            </label>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Authorise & Save Fee'}
              </button>
              <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {deleteTarget && (
        <Modal title="Delete Fee Schedule" subtitle={`${feeLabel(deleteTarget.fee_name)} (${deleteTarget.environment})`} onClose={() => setDeleteTarget(null)}>
          <div className="space-y-3">
            <Field label="Delete Reason" hint="At least 5 characters.">
              <textarea value={deleteReason} onChange={(e) => setDeleteReason(e.target.value)} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} onClick={remove} className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60">
                {busy ? 'Deleting…' : 'Authorise & Delete'}
              </button>
              <button onClick={() => setDeleteTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
