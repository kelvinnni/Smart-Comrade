import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listRollouts, upsertRollout, reviewRollout, deleteRollout,
  runRolloutReviewCycle, getEffectiveRollout, getRolloutHistory,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, RefreshCw, Trash2, CheckCircle2 } from 'lucide-react';

const STATES = ['disabled', 'internal', 'pilot', 'waitlist', 'general', 'paused'];
const SCOPES = ['global', 'region', 'county', 'institution', 'user'];
const ENVIRONMENTS = ['production', 'staging', 'sandbox'];

const emptyRollout = {
  state: 'pilot', scope_type: 'global', scope_id: '',
  enabled_modules: '', enabled_features: '', disabled_features: '',
  pricing_environment: 'production', payment_environment: 'production',
  effective_from: '', reason: '',
};

const toCsv = (value) => (value || []).join(', ');

export default function Rollout() {
  const authorize = useStepUp();
  const [rollouts, setRollouts] = useState([]);
  const [effective, setEffective] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ scope_type: '', state: '', include_deleted: false });
  const [editing, setEditing] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteReason, setDeleteReason] = useState('');
  const [busy, setBusy] = useState(false);

  const form = useForm({ defaultValues: emptyRollout });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.scope_type) params.scope_type = filter.scope_type;
      if (filter.state) params.state = filter.state;
      if (filter.include_deleted) params.include_deleted = true;
      const [rRes, eRes, hRes] = await Promise.all([
        listRollouts(params),
        getEffectiveRollout(),
        getRolloutHistory(),
      ]);
      setRollouts(rRes.data || []);
      setEffective(eRes.data || null);
      setHistory(hRes.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load rollout configuration');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const openCreate = () => {
    setEditing(null);
    form.reset(emptyRollout);
    setFormOpen(true);
  };

  const openEdit = (row) => {
    setEditing(row);
    form.reset({
      state: row.state,
      scope_type: row.scope_type,
      scope_id: row.scope_id || '',
      enabled_modules: toCsv(row.enabled_modules),
      enabled_features: toCsv(row.enabled_features),
      disabled_features: toCsv(row.disabled_features),
      pricing_environment: row.pricing_environment || 'production',
      payment_environment: row.payment_environment || 'production',
      effective_from: row.effective_from ? String(row.effective_from).slice(0, 16) : '',
      reason: row.reason || '',
    });
    setFormOpen(true);
  };

  const split = (value) =>
    (value || '').split(',').map((s) => s.trim()).filter(Boolean);

  const save = async (data) => {
    let token;
    try {
      token = await authorize('admin:rollout', `Saving rollout “${data.scope_type}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        state: data.state,
        scope_type: data.scope_type,
        scope_id: data.scope_type === 'global' ? null : data.scope_id || null,
        enabled_modules: split(data.enabled_modules),
        enabled_features: split(data.enabled_features),
        disabled_features: split(data.disabled_features),
        pricing_environment: data.pricing_environment,
        payment_environment: data.payment_environment,
        reason: data.reason,
      };
      if (data.effective_from) payload.effective_from = new Date(data.effective_from).toISOString();
      await upsertRollout(payload, token);
      toast.success('Rollout configuration saved');
      setFormOpen(false);
      setEditing(null);
      form.reset(emptyRollout);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save rollout');
    } finally {
      setBusy(false);
    }
  };

  const review = async (row) => {
    let token;
    try {
      token = await authorize('admin:rollout', `Reviewing rollout “${row.scope_type}”`);
    } catch {
      return;
    }
    try {
      await reviewRollout(row.id, token);
      toast.success('Rollout marked reviewed');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Review failed');
    }
  };

  const remove = async () => {
    if (!deleteTarget) return;
    if (deleteReason.trim().length < 5) {
      toast.error('A reason of at least 5 characters is required.');
      return;
    }
    let token;
    try {
      token = await authorize('admin:rollout', `Soft-deleting rollout “${deleteTarget.scope_type}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await deleteRollout(deleteTarget.id, deleteReason, token);
      toast.success('Rollout configuration soft-deleted');
      setDeleteTarget(null);
      setDeleteReason('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Delete failed');
    } finally {
      setBusy(false);
    }
  };

  const runCycle = async () => {
    try {
      const res = await runRolloutReviewCycle();
      toast.success(`Review cycle: ${JSON.stringify(res.data)}`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Review cycle failed');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Controlled Rollout"
        subtitle="Stage modules and features by region, county, institution or user."
        actions={
          <button onClick={openCreate} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
            <Plus size={16} /> New / Update Rollout
          </button>
        }
      />

      <div className="sc-no-grid">
        <Card title="Effective Rollout" subtitle="What the signed-in administrator currently resolves to." className="lg:col-span-1">
          {effective ? (
            <div className="space-y-3 text-sm">
              <div>
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">State</p>
                <Badge tone={statusTone(effective.state)}>{effective.state}</Badge>
              </div>
              <div>
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Scope</p>
                <p className="text-text-primary font-mono text-xs">{effective.scope_type} / {effective.scope_id || '—'}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Enabled modules</p>
                <p className="text-text-secondary text-xs">{toCsv(effective.enabled_modules) || 'all / not restricted'}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Disabled features</p>
                <p className="text-text-secondary text-xs">{toCsv(effective.disabled_features) || 'none'}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Source</p>
                <p className="text-text-secondary text-xs">{effective.source}</p>
              </div>
            </div>
          ) : (
            <Empty>No effective rollout resolved.</Empty>
          )}
          <button onClick={runCycle} className="mt-4 w-full border border-border px-3 py-2 rounded-lg text-xs font-bold text-text-secondary hover:bg-brand-teal/5">
            Run 30-day review cycle
          </button>
        </Card>

        <Card title="Filter Configs" className="lg:col-span-2">
          <div className="sc-no-grid">
            <select value={filter.scope_type} onChange={(e) => setFilter({ ...filter, scope_type: e.target.value })} className={inputClass}>
              <option value="">All scopes</option>
              {SCOPES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
            <select value={filter.state} onChange={(e) => setFilter({ ...filter, state: e.target.value })} className={inputClass}>
              <option value="">All states</option>
              {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
            <label className="flex items-center gap-2 text-sm text-text-secondary">
              <input type="checkbox" checked={filter.include_deleted} onChange={(e) => setFilter({ ...filter, include_deleted: e.target.checked })} />
              Include deleted
            </label>
            <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
          </div>
        </Card>
      </div>

      <Card title="Rollout Configurations">
        {loading ? (
          <Loading />
        ) : rollouts.length === 0 ? (
          <Empty>No rollout configurations found.</Empty>
        ) : (
          <Table head={['Scope', 'State', 'Modules', 'Pricing / Payment', 'Effective', 'Next review', 'Actions']} colSpan={7}>
            {rollouts.map((row) => (
              <tr key={row.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs">{row.scope_type} / {row.scope_id || 'global'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(row.state)}>{row.state}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{toCsv(row.enabled_modules) || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{row.pricing_environment} / {row.payment_environment}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{row.effective_from || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{row.next_review_at || '—'}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => openEdit(row)} className="text-brand-teal text-xs font-bold hover:underline">Edit</button>
                    <button onClick={() => review(row)} className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline">
                      <CheckCircle2 size={13} /> Review
                    </button>
                    <button onClick={() => setDeleteTarget(row)} className="flex items-center gap-1 text-error text-xs font-bold hover:underline">
                      <Trash2 size={13} /> Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      <Card title="Change History" subtitle="Every rollout transition is recorded with old and new state.">
        {history.length === 0 ? (
          <Empty>No rollout changes recorded.</Empty>
        ) : (
          <Table head={['Scope', 'From', 'To', 'Reason', 'Changed by', 'At']} colSpan={6}>
            {history.map((h) => (
              <tr key={h.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs">{h.scope_type} / {h.scope_id || 'global'}</td>
                <td className="py-2 pr-3 text-text-secondary">{h.old_state || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(h.new_state)}>{h.new_state}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{h.reason || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{h.changed_by || '—'}</td>
                <td className="py-2 text-text-secondary font-mono text-xs">{h.at}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {formOpen && (
        <Modal
          title={editing ? 'Update Rollout Configuration' : 'Create Rollout Configuration'}
          subtitle="A critical security notification is raised for every rollout state change."
          onClose={() => setFormOpen(false)}
          wide
        >
          <form onSubmit={form.handleSubmit(save)} className="sc-form gap-3">
            <Field label="State">
              <select {...form.register('state')} className={inputClass}>
                {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope Type">
              <select {...form.register('scope_type')} className={inputClass}>
                {SCOPES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope ID" hint="Required for every non-global scope.">
              <input {...form.register('scope_id')} className={inputClass} />
            </Field>
            <Field label="Effective From">
              <input type="datetime-local" {...form.register('effective_from')} className={inputClass} />
            </Field>
            <Field label="Enabled Modules" className="md:col-span-2" hint="Comma-separated module names.">
              <input {...form.register('enabled_modules')} className={inputClass} placeholder="projects, mentorship, productivity" />
            </Field>
            <Field label="Enabled Features" hint="Comma-separated.">
              <input {...form.register('enabled_features')} className={inputClass} />
            </Field>
            <Field label="Disabled Features" hint="Comma-separated.">
              <input {...form.register('disabled_features')} className={inputClass} />
            </Field>
            <Field label="Pricing Environment">
              <select {...form.register('pricing_environment')} className={inputClass}>
                {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
              </select>
            </Field>
            <Field label="Payment Environment">
              <select {...form.register('payment_environment')} className={inputClass}>
                {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
              </select>
            </Field>
            <Field label="Reason" className="md:col-span-2" hint="At least 5 characters.">
              <textarea {...form.register('reason', { required: true, minLength: 5 })} className={inputClass} rows={2} required />
            </Field>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Authorise & Save'}
              </button>
              <button type="button" onClick={() => setFormOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {deleteTarget && (
        <Modal title="Soft-Delete Rollout" subtitle={`${deleteTarget.scope_type} / ${deleteTarget.scope_id || 'global'}`} onClose={() => setDeleteTarget(null)}>
          <div className="space-y-3">
            <Field label="Delete Reason" hint="At least 5 characters.">
              <textarea value={deleteReason} onChange={(e) => setDeleteReason(e.target.value)} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} onClick={remove} className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60">
                {busy ? 'Deleting…' : 'Authorise & Delete'}
              </button>
              <button onClick={() => setDeleteTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
