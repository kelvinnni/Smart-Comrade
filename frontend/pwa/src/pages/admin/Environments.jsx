import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listEnvironments, getEnvironment, setEnvironment, rotateEnvironment,
  reviewEnvironment, deleteEnvironment, runReviewCycle, checkSandboxInProduction,
  getDueReviewEnv,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, Eye, RefreshCw, RotateCw, Trash2, ShieldAlert } from 'lucide-react';

const ENVIRONMENTS = ['production', 'staging', 'sandbox'];

const emptyConfig = {
  config_key: '', value: '', environment: 'production', provider: '',
  is_secret: true, scope_type: '', scope_id: '', rotation_days: 30,
};

export default function Environments() {
  const authorize = useStepUp();
  const [envs, setEnvs] = useState([]);
  const [dueReview, setDueReview] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ environment: '', provider: '', include_deleted: false });
  const [selected, setSelected] = useState(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [rotateTarget, setRotateTarget] = useState(null);
  const [rotateValue, setRotateValue] = useState('');
  const [rotateReason, setRotateReason] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteReason, setDeleteReason] = useState('');
  const [busy, setBusy] = useState(false);

  const configForm = useForm({ defaultValues: emptyConfig });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.environment) params.environment = filter.environment;
      if (filter.provider) params.provider = filter.provider;
      if (filter.include_deleted) params.include_deleted = true;
      const [res, due] = await Promise.all([
        listEnvironments(params),
        getDueReviewEnv(),
      ]);
      setEnvs(res.data || []);
      setDueReview(due.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load environment configuration');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const view = async (row, decrypt = false) => {
    try {
      const res = await getEnvironment(row.config_key, row.environment, decrypt);
      setSelected(res.data || null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to read environment config');
    }
  };

  const save = async (data) => {
    let token;
    try {
      token = await authorize('admin:financial', `Saving environment config “${data.config_key}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        config_key: data.config_key.trim(),
        value: data.value,
        environment: data.environment,
        is_secret: Boolean(data.is_secret),
      };
      if (data.provider) payload.provider = data.provider;
      if (data.scope_type) payload.scope_type = data.scope_type;
      if (data.scope_id) payload.scope_id = data.scope_id;
      if (data.rotation_days) payload.rotation_days = Number(data.rotation_days);
      await setEnvironment(payload, token);
      toast.success('Environment config saved');
      setCreateOpen(false);
      configForm.reset(emptyConfig);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save environment config');
    } finally {
      setBusy(false);
    }
  };

  const rotate = async () => {
    if (!rotateTarget) return;
    let token;
    try {
      token = await authorize('admin:financial', `Rotating “${rotateTarget.config_key}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await rotateEnvironment(rotateTarget.id, rotateValue, rotateReason || null, token);
      toast.success('Credential rotated');
      setRotateTarget(null);
      setRotateValue('');
      setRotateReason('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Rotation failed');
    } finally {
      setBusy(false);
    }
  };

  const markReviewed = async (row) => {
    let token;
    try {
      token = await authorize('admin:financial', `Reviewing “${row.config_key}”`);
    } catch {
      return;
    }
    try {
      await reviewEnvironment(row.id, token);
      toast.success('Marked reviewed');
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
      token = await authorize('admin:financial', `Soft-deleting “${deleteTarget.config_key}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await deleteEnvironment(deleteTarget.id, deleteReason, token);
      toast.success('Environment config soft-deleted');
      setDeleteTarget(null);
      setDeleteReason('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Delete failed');
    } finally {
      setBusy(false);
    }
  };

  const system = async (fn, label) => {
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
        title="Environment Configuration"
        subtitle="Encrypted, environment-scoped credentials with a 30-day review cycle."
        actions={
          <button
            onClick={() => { configForm.reset(emptyConfig); setCreateOpen(true); }}
            className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
          >
            <Plus size={16} /> New Config
          </button>
        }
      />

      {dueReview.length > 0 && (
        <div className="bg-warning/10 border border-warning/30 rounded-xl p-4 flex items-start gap-3">
          <ShieldAlert size={18} className="text-warning shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-bold text-warning">{dueReview.length} configuration(s) are due for review</p>
            <p className="text-xs text-text-secondary">Open each row and mark it reviewed, or rotate its value.</p>
          </div>
        </div>
      )}

      <Card title="Filter">
        <div className="sc-no-grid">
          <select value={filter.environment} onChange={(e) => setFilter({ ...filter, environment: e.target.value })} className={inputClass}>
            <option value="">All environments</option>
            {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
          </select>
          <input value={filter.provider} onChange={(e) => setFilter({ ...filter, provider: e.target.value })} placeholder="Provider" className={inputClass} />
          <label className="flex items-center gap-2 text-sm text-text-secondary">
            <input type="checkbox" checked={filter.include_deleted} onChange={(e) => setFilter({ ...filter, include_deleted: e.target.checked })} />
            Include soft-deleted
          </label>
          <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </Card>

      <Card title="Environment Credentials">
        {loading ? (
          <Loading />
        ) : envs.length === 0 ? (
          <Empty>No environment configuration found.</Empty>
        ) : (
          <Table head={['Key', 'Env', 'Provider', 'Scope', 'Status', 'Secret', 'Next review', 'Actions']} colSpan={8}>
            {envs.map((row) => (
              <tr key={row.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs">{row.config_key}</td>
                <td className="py-2 pr-3 text-text-secondary">{row.environment}</td>
                <td className="py-2 pr-3 text-text-secondary">{row.provider || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{row.scope_type || '—'} / {row.scope_id || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(row.status)}>{row.status}</Badge></td>
                <td className="py-2 pr-3">
                  <Badge tone={row.is_secret ? 'warning' : 'neutral'}>{row.is_secret ? 'encrypted' : 'plain'}</Badge>
                </td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{row.next_review_at || '—'}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => view(row)} className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline">
                      <Eye size={13} /> View
                    </button>
                    <button onClick={() => { setRotateTarget(row); setRotateValue(''); setRotateReason(''); }} className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline">
                      <RotateCw size={13} /> Rotate
                    </button>
                    <button onClick={() => markReviewed(row)} className="text-text-secondary text-xs font-bold hover:underline">
                      Review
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

      {selected && (
        <Card
          title={`${selected.config_key} — ${selected.environment}`}
          subtitle="Secret values are masked unless decrypted explicitly."
          actions={
            <button
              onClick={() => view(selected, true)}
              className="flex items-center gap-2 border border-brand-teal text-brand-teal px-3 py-2 rounded-lg text-xs font-bold hover:bg-brand-teal/5"
            >
              <Eye size={14} /> Reveal Value
            </button>
          }
        >
          <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto whitespace-pre-wrap break-all">
            {JSON.stringify(selected, null, 2)}
          </pre>
        </Card>
      )}

      <div className="sc-no-grid">
        <Card title="Review Cycle">
          <button onClick={() => system(runReviewCycle, 'Review cycle')} className="w-full border border-border px-4 py-3 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            Run 30-day review cycle
          </button>
        </Card>
        <Card title="Sandbox Credential Check">
          <button onClick={() => system(() => checkSandboxInProduction('production'), 'Sandbox check')} className="w-full border border-border px-4 py-3 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            Check production for sandbox credentials
          </button>
        </Card>
      </div>

      {createOpen && (
        <Modal title="Add or Update Environment Config" subtitle="Secret values are envelope-encrypted at rest." onClose={() => setCreateOpen(false)} wide>
          <form onSubmit={configForm.handleSubmit(save)} className="sc-form gap-3">
            <Field label="Config Key" className="md:col-span-2">
              <input {...configForm.register('config_key', { required: true })} className={inputClass} placeholder="e.g. mpesa_consumer_key" required />
            </Field>
            <Field label="Value" className="md:col-span-2">
              <textarea {...configForm.register('value', { required: true })} className={`${inputClass} font-mono`} rows={3} required />
            </Field>
            <Field label="Environment">
              <select {...configForm.register('environment')} className={inputClass}>
                {ENVIRONMENTS.map((env) => <option key={env} value={env}>{env}</option>)}
              </select>
            </Field>
            <Field label="Provider">
              <input {...configForm.register('provider')} className={inputClass} placeholder="e.g. M-Pesa" />
            </Field>
            <Field label="Scope Type">
              <select {...configForm.register('scope_type')} className={inputClass}>
                <option value="">No scope</option>
                {['region', 'county', 'institution'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope ID">
              <input {...configForm.register('scope_id')} className={inputClass} />
            </Field>
            <Field label="Rotation Days" hint="Defaults to 30 days.">
              <input type="number" min="1" {...configForm.register('rotation_days')} className={inputClass} />
            </Field>
            <label className="flex items-center gap-2 text-sm text-text-secondary mt-6">
              <input type="checkbox" {...configForm.register('is_secret')} />
              Store as an encrypted secret
            </label>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Authorise & Save'}
              </button>
              <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {rotateTarget && (
        <Modal title="Rotate Credential" subtitle={`${rotateTarget.config_key} (${rotateTarget.environment})`} onClose={() => setRotateTarget(null)}>
          <div className="space-y-3">
            <Field label="New Value">
              <textarea value={rotateValue} onChange={(e) => setRotateValue(e.target.value)} className={`${inputClass} font-mono`} rows={3} />
            </Field>
            <Field label="Reason">
              <input value={rotateReason} onChange={(e) => setRotateReason(e.target.value)} className={inputClass} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy || !rotateValue} onClick={rotate} className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Rotating…' : 'Authorise & Rotate'}
              </button>
              <button onClick={() => setRotateTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </div>
        </Modal>
      )}

      {deleteTarget && (
        <Modal title="Soft-Delete Config" subtitle={`${deleteTarget.config_key} (${deleteTarget.environment})`} onClose={() => setDeleteTarget(null)}>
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
