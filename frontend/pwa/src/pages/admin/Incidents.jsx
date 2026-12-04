import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listIncidents, openIncident, advanceIncident, recordLessonsLearned,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { AlertCircle, RefreshCw, BookOpen } from 'lucide-react';

const SEVERITIES = ['low', 'medium', 'high', 'critical'];
const STATUSES = ['open', 'contained', 'investigating', 'resolved', 'closed'];

export default function Incidents() {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState({ status: '', severity: '' });
  const [openOpen, setOpenOpen] = useState(false);
  const [advanceTarget, setAdvanceTarget] = useState(null);
  const [lessonsTarget, setLessonsTarget] = useState(null);
  const [busy, setBusy] = useState(false);

  const createForm = useForm({
    defaultValues: {
      incident_type: '', title: '', description: '', severity: 'medium',
      related: '', detected_at: '',
    },
  });
  const advanceForm = useForm({ defaultValues: { status: 'investigating', note: '', assigned_to: '' } });
  const lessonsForm = useForm({ defaultValues: { lessons: '' } });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filter.status) params.status = filter.status;
      if (filter.severity) params.severity = filter.severity;
      const res = await listIncidents(params);
      setIncidents(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load incidents');
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const create = async (data) => {
    let related;
    if (data.related?.trim()) {
      try {
        related = JSON.parse(data.related);
      } catch {
        toast.error('Related data must be valid JSON.');
        return;
      }
    }
    setBusy(true);
    try {
      const payload = {
        incident_type: data.incident_type,
        title: data.title,
        severity: data.severity,
      };
      if (data.description) payload.description = data.description;
      if (related) payload.related = related;
      if (data.detected_at) payload.detected_at = new Date(data.detected_at).toISOString();
      await openIncident(payload);
      toast.success('Security incident opened');
      setOpenOpen(false);
      createForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to open incident');
    } finally {
      setBusy(false);
    }
  };

  const advance = async (data) => {
    if (!advanceTarget) return;
    setBusy(true);
    try {
      const payload = { status: data.status };
      if (data.note) payload.note = data.note;
      if (data.assigned_to) payload.assigned_to = data.assigned_to;
      await advanceIncident(advanceTarget.id, payload);
      toast.success('Incident advanced');
      setAdvanceTarget(null);
      advanceForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to advance incident');
    } finally {
      setBusy(false);
    }
  };

  const lessons = async (data) => {
    if (!lessonsTarget) return;
    setBusy(true);
    try {
      await recordLessonsLearned(lessonsTarget.id, { lessons: data.lessons });
      toast.success('Lessons learned recorded');
      setLessonsTarget(null);
      lessonsForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to record lessons');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Security Incidents"
        subtitle="Identify, classify, contain, investigate and resolve security incidents."
        actions={
          <>
            <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
            <button onClick={() => { createForm.reset(); setOpenOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <AlertCircle size={16} /> Open Incident
            </button>
          </>
        }
      />

      <Card title="Filters">
        <div className="sc-no-grid">
          <select value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })} className={inputClass}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={filter.severity} onChange={(e) => setFilter({ ...filter, severity: e.target.value })} className={inputClass}>
            <option value="">All severities</option>
            {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} /> Apply
          </button>
        </div>
      </Card>

      <Card title={`Incident Register (${incidents.length})`}>
        {loading ? (
          <Loading />
        ) : incidents.length === 0 ? (
          <Empty>No incidents match the filter.</Empty>
        ) : (
          <Table head={['Title', 'Type', 'Severity', 'Status', 'Detected', 'Resolved', 'Actions']} colSpan={7}>
            {incidents.map((i) => (
              <tr key={i.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{i.title}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{i.type || i.incident_type || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(i.severity)}>{i.severity}</Badge></td>
                <td className="py-2 pr-3"><Badge tone={statusTone(i.status)}>{i.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{i.detected_at}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{i.resolved_at || '—'}</td>
                <td className="py-2">
                  <div className="flex flex-wrap gap-2">
                    <button onClick={() => { advanceForm.reset({ status: i.status, note: '', assigned_to: '' }); setAdvanceTarget(i); }} className="text-brand-teal text-xs font-bold hover:underline">
                      Advance
                    </button>
                    <button onClick={() => { lessonsForm.reset(); setLessonsTarget(i); }} className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline">
                      <BookOpen size={13} /> Lessons
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {openOpen && (
        <Modal title="Open Security Incident" subtitle="High and critical incidents raise a critical security notification." onClose={() => setOpenOpen(false)} wide>
          <form onSubmit={createForm.handleSubmit(create)} className="sc-form gap-3">
            <Field label="Incident Type">
              <input {...createForm.register('incident_type', { required: true })} className={inputClass} placeholder="e.g. data_breach" required />
            </Field>
            <Field label="Severity">
              <select {...createForm.register('severity')} className={inputClass}>
                {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Title" className="md:col-span-2">
              <input {...createForm.register('title', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Description" className="md:col-span-2">
              <textarea {...createForm.register('description')} className={inputClass} rows={4} />
            </Field>
            <Field label="Detected At">
              <input type="datetime-local" {...createForm.register('detected_at')} className={inputClass} />
            </Field>
            <Field label="Related (JSON)">
              <input {...createForm.register('related')} className={`${inputClass} font-mono`} placeholder='{"module": "financial"}' />
            </Field>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Opening…' : 'Open Incident'}
              </button>
              <button type="button" onClick={() => setOpenOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {advanceTarget && (
        <Modal title="Advance Incident" subtitle={advanceTarget.title} onClose={() => setAdvanceTarget(null)}>
          <form onSubmit={advanceForm.handleSubmit(advance)} className="space-y-3">
            <Field label="New Status">
              <select {...advanceForm.register('status', { required: true })} className={inputClass}>
                {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Note">
              <textarea {...advanceForm.register('note')} className={inputClass} rows={3} />
            </Field>
            <Field label="Assign To (user ID)">
              <input {...advanceForm.register('assigned_to')} className={inputClass} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Advancing…' : 'Advance'}
              </button>
              <button type="button" onClick={() => setAdvanceTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {lessonsTarget && (
        <Modal title="Record Lessons Learned" subtitle={lessonsTarget.title} onClose={() => setLessonsTarget(null)}>
          <form onSubmit={lessonsForm.handleSubmit(lessons)} className="space-y-3">
            <Field label="Lessons Learned">
              <textarea {...lessonsForm.register('lessons', { required: true })} className={inputClass} rows={6} required />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Save Lessons'}
              </button>
              <button type="button" onClick={() => setLessonsTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
