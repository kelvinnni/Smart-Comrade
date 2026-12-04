import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  getModerationQueue, openModerationCase, decideModerationCase,
  appealModerationCase, decideModerationAppeal,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Mail, Gavel, RefreshCw } from 'lucide-react';

const CONTENT_TYPES = [
  'message', 'announcement', 'project', 'assessment', 'profile', 'event',
  'mentorship_session', 'opportunity', 'community_message',
];
const ACTIONS = [
  'no_action', 'edit_content', 'remove_content', 'warn_user',
  'temporarily_restrict', 'permanently_remove', 'escalate',
];
const STATUSES = ['open', 'resolved', 'escalated'];

export default function Moderation() {
  const authorize = useStepUp();
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ status: 'open', content_type: '' });
  const [openCaseOpen, setOpenCaseOpen] = useState(false);
  const [decideTarget, setDecideTarget] = useState(null);
  const [appealTarget, setAppealTarget] = useState(null);
  const [appealDecisionTarget, setAppealDecisionTarget] = useState(null);
  const [busy, setBusy] = useState(false);

  const caseForm = useForm({ defaultValues: { content_type: 'message', content_id: '', reason: '', evidence: '' } });
  const decideForm = useForm({ defaultValues: { action: 'warn_user', action_reason: '' } });
  const appealForm = useForm({ defaultValues: { reason: '' } });
  const appealDecisionForm = useForm({ defaultValues: { outcome: 'granted', notes: '' } });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.status) params.status = filter.status;
      if (filter.content_type) params.content_type = filter.content_type;
      const res = await getModerationQueue(params);
      setQueue(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load moderation queue');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const openCase = async (data) => {
    let evidence;
    if (data.evidence?.trim()) {
      try {
        evidence = JSON.parse(data.evidence);
      } catch {
        toast.error('Evidence must be valid JSON.');
        return;
      }
    }
    setBusy(true);
    try {
      const payload = {
        content_type: data.content_type,
        content_id: data.content_id,
        reason: data.reason,
      };
      if (evidence) payload.evidence = evidence;
      await openModerationCase(payload);
      toast.success('Moderation case opened');
      setOpenCaseOpen(false);
      caseForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to open moderation case');
    } finally {
      setBusy(false);
    }
  };

  const decide = async (data) => {
    if (!decideTarget) return;
    let token;
    try {
      token = await authorize('admin:moderation', `Deciding moderation case ${decideTarget.id}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await decideModerationCase(
        decideTarget.id,
        { action: data.action, action_reason: data.action_reason || null },
        token,
      );
      toast.success('Case decided');
      setDecideTarget(null);
      decideForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to decide case');
    } finally {
      setBusy(false);
    }
  };

  const appeal = async (data) => {
    if (!appealTarget) return;
    setBusy(true);
    try {
      await appealModerationCase(appealTarget.id, { reason: data.reason });
      toast.success('Appeal submitted');
      setAppealTarget(null);
      appealForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to submit appeal');
    } finally {
      setBusy(false);
    }
  };

  const decideAppeal = async (data) => {
    if (!appealDecisionTarget) return;
    let token;
    try {
      token = await authorize('admin:moderation', `Deciding appeal for case ${appealDecisionTarget.id}`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await decideModerationAppeal(
        appealDecisionTarget.id,
        { outcome: data.outcome, notes: data.notes || null },
        token,
      );
      toast.success('Appeal decided');
      setAppealDecisionTarget(null);
      appealDecisionForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to decide appeal');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Content Moderation"
        subtitle="Centralised review of messages, announcements, projects, assessments, profiles and events."
        actions={
          <>
            <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
            <button onClick={() => { caseForm.reset(); setOpenCaseOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <Mail size={16} /> Open Case
            </button>
          </>
        }
      />

      <Card title="Queue Filters">
        <div className="sc-no-grid">
          <select value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })} className={inputClass}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={filter.content_type} onChange={(e) => setFilter({ ...filter, content_type: e.target.value })} className={inputClass}>
            <option value="">All content types</option>
            {CONTENT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} /> Apply
          </button>
        </div>
      </Card>

      <Card title={`Moderation Queue (${queue.length})`} subtitle="An appeal must be decided by a different administrator.">
        {loading ? (
          <Loading />
        ) : queue.length === 0 ? (
          <Empty>No moderation cases match the filter.</Empty>
        ) : (
          <Table head={['Content', 'Content ID', 'Reason', 'Status', 'Action', 'Created', 'Actions']} colSpan={7}>
            {queue.map((c) => (
              <tr key={c.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{c.content_type}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{c.content_id}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs max-w-[16rem] break-words">{c.reason}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(c.status)}>{c.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{c.action || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{c.created_at}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => { decideForm.reset({ action: 'warn_user', action_reason: '' }); setDecideTarget(c); }} className="text-brand-teal text-xs font-bold hover:underline">
                      Decide
                    </button>
                    <button onClick={() => { appealForm.reset(); setAppealTarget(c); }} className="text-text-secondary text-xs font-bold hover:underline">
                      Appeal
                    </button>
                    <button onClick={() => { appealDecisionForm.reset({ outcome: 'granted', notes: '' }); setAppealDecisionTarget(c); }} className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline">
                      <Gavel size={13} /> Appeal decision
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {openCaseOpen && (
        <Modal title="Open Moderation Case" subtitle="Evidence is optional JSON." onClose={() => setOpenCaseOpen(false)} wide>
          <form onSubmit={caseForm.handleSubmit(openCase)} className="sc-form gap-3">
            <Field label="Content Type">
              <select {...caseForm.register('content_type')} className={inputClass}>
                {CONTENT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Content ID">
              <input {...caseForm.register('content_id', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Reason" className="md:col-span-2">
              <input {...caseForm.register('reason', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Evidence (JSON)" className="md:col-span-2">
              <textarea {...caseForm.register('evidence')} className={`${inputClass} font-mono`} rows={3} placeholder='{"reported_by": "..."}' />
            </Field>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Opening…' : 'Open Case'}
              </button>
              <button type="button" onClick={() => setOpenCaseOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {decideTarget && (
        <Modal title="Decide Moderation Case" subtitle={`${decideTarget.content_type} / ${decideTarget.content_id}`} onClose={() => setDecideTarget(null)}>
          <form onSubmit={decideForm.handleSubmit(decide)} className="space-y-3">
            <Field label="Action">
              <select {...decideForm.register('action')} className={inputClass}>
                {ACTIONS.map((a) => <option key={a} value={a}>{a}</option>)}
              </select>
            </Field>
            <Field label="Action Reason">
              <textarea {...decideForm.register('action_reason')} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Applying…' : 'Authorise & Decide'}
              </button>
              <button type="button" onClick={() => setDecideTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {appealTarget && (
        <Modal title="Submit Appeal" subtitle={`Case ${appealTarget.id}`} onClose={() => setAppealTarget(null)}>
          <form onSubmit={appealForm.handleSubmit(appeal)} className="space-y-3">
            <Field label="Appeal Reason">
              <textarea {...appealForm.register('reason', { required: true })} className={inputClass} rows={4} required />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Submitting…' : 'Submit Appeal'}
              </button>
              <button type="button" onClick={() => setAppealTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {appealDecisionTarget && (
        <Modal title="Decide Appeal" subtitle="The administrator who decided the case cannot decide its appeal." onClose={() => setAppealDecisionTarget(null)}>
          <form onSubmit={appealDecisionForm.handleSubmit(decideAppeal)} className="space-y-3">
            <Field label="Outcome">
              <select {...appealDecisionForm.register('outcome')} className={inputClass}>
                <option value="granted">granted</option>
                <option value="denied">denied</option>
              </select>
            </Field>
            <Field label="Notes">
              <textarea {...appealDecisionForm.register('notes')} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Deciding…' : 'Authorise & Decide Appeal'}
              </button>
              <button type="button" onClick={() => setAppealDecisionTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
