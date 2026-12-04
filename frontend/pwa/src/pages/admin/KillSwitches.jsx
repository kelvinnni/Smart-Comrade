import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { listKillSwitches, activateKillSwitch, releaseKillSwitch } from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { AlertCircle, Pause, RefreshCw } from 'lucide-react';

const TARGET_TYPES = ['module', 'feature', 'region', 'institution'];
const SEVERITIES = ['critical', 'high', 'medium', 'low'];

export default function KillSwitches() {
  const authorize = useStepUp();
  const [switches, setSwitches] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activateOpen, setActivateOpen] = useState(false);
  const [releaseTarget, setReleaseTarget] = useState(null);
  const [releaseNote, setReleaseNote] = useState('');
  const [busy, setBusy] = useState(false);

  const form = useForm({
    defaultValues: {
      target_type: 'module', target_id: '', reason: '', severity: 'critical',
      scope_type: '', scope_id: '',
    },
  });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listKillSwitches();
      setSwitches(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load kill switches');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const activate = async (data) => {
    let token;
    try {
      token = await authorize('admin:killswitch', `Activating a kill switch on ${data.target_type} ${data.target_id}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        target_type: data.target_type,
        target_id: data.target_id,
        reason: data.reason,
        severity: data.severity,
      };
      if (data.scope_type) payload.scope_type = data.scope_type;
      if (data.scope_id) payload.scope_id = data.scope_id;
      await activateKillSwitch(payload, token);
      toast.success('Kill switch activated');
      setActivateOpen(false);
      form.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to activate kill switch');
    } finally {
      setBusy(false);
    }
  };

  const release = async () => {
    if (!releaseTarget) return;
    let token;
    try {
      token = await authorize('admin:killswitch', `Releasing the kill switch on ${releaseTarget.target_id}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await releaseKillSwitch(releaseTarget.id, releaseNote || null, token);
      toast.success('Kill switch released');
      setReleaseTarget(null);
      setReleaseNote('');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to release kill switch');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Kill Switches"
        subtitle="Instantly disable a module, feature, region or institution without a deployment."
        actions={
          <>
            <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
            <button
              onClick={() => { form.reset(); setActivateOpen(true); }}
              className="flex items-center gap-2 bg-error text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-error/90"
            >
              <AlertCircle size={16} /> Activate Kill Switch
            </button>
          </>
        }
      />

      <Card title={`Active Kill Switches (${switches.length})`} subtitle="Activation raises a critical security notification.">
        {loading ? (
          <Loading />
        ) : switches.length === 0 ? (
          <Empty>No active kill switches.</Empty>
        ) : (
          <Table head={['Target', 'Scope', 'Reason', 'Severity', 'Activated', 'By', 'Actions']} colSpan={7}>
            {switches.map((s) => (
              <tr key={s.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs">{s.target_type} / {s.target_id}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{s.scope_type || '—'} / {s.scope_id || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs max-w-[18rem] break-words">{s.reason}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(s.severity)}>{s.severity}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{s.activated_at}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{s.activated_by || '—'}</td>
                <td className="py-2">
                  <button
                    onClick={() => { setReleaseTarget(s); setReleaseNote(''); }}
                    className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline"
                  >
                    <Pause size={13} /> Release
                  </button>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {activateOpen && (
        <Modal title="Activate Kill Switch" subtitle="This takes effect immediately and notifies the security distribution list." onClose={() => setActivateOpen(false)}>
          <form onSubmit={form.handleSubmit(activate)} className="space-y-3">
            <Field label="Target Type">
              <select {...form.register('target_type')} className={inputClass}>
                {TARGET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Target ID" hint="e.g. projects, assessments, or a region UUID.">
              <input {...form.register('target_id', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Severity">
              <select {...form.register('severity')} className={inputClass}>
                {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <div className="sc-no-grid">
              <Field label="Scope Type" hint="Optional">
                <select {...form.register('scope_type')} className={inputClass}>
                  <option value="">No scope</option>
                  {TARGET_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </Field>
              <Field label="Scope ID">
                <input {...form.register('scope_id')} className={inputClass} />
              </Field>
            </div>
            <Field label="Reason" hint="At least 5 characters; recorded and notified.">
              <textarea {...form.register('reason', { required: true, minLength: 5 })} className={inputClass} rows={3} required />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60">
                {busy ? 'Activating…' : 'Authorise & Activate'}
              </button>
              <button type="button" onClick={() => setActivateOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {releaseTarget && (
        <Modal title="Release Kill Switch" subtitle={`${releaseTarget.target_type} / ${releaseTarget.target_id}`} onClose={() => setReleaseTarget(null)}>
          <div className="space-y-3">
            <Field label="Release Note">
              <textarea value={releaseNote} onChange={(e) => setReleaseNote(e.target.value)} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} onClick={release} className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Releasing…' : 'Authorise & Release'}
              </button>
              <button onClick={() => setReleaseTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
