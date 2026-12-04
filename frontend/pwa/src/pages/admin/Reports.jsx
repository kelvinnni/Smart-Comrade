import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  getSystemAnalytics, listReports, generateReport, runScheduledReports,
  createExport, getExportPayload,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { FileText, Download, Play, Database } from 'lucide-react';

const REPORT_TYPES = ['users', 'academics', 'finances', 'engagement', 'security', 'governance', 'institutions'];
const REPORT_FORMATS = ['pdf', 'csv', 'xlsx', 'json'];
const EXPORT_TYPES = ['user', 'academic', 'group', 'assessment', 'project', 'financial'];
const EXPORT_FORMATS = ['csv', 'xlsx', 'json'];

export default function Reports() {
  const [analytics, setAnalytics] = useState(null);
  const [reports, setReports] = useState([]);
  const [exports, setExports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reportOpen, setReportOpen] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  const [summary, setSummary] = useState(null);
  const [busy, setBusy] = useState(false);

  const reportForm = useForm({
    defaultValues: {
      report_type: 'users', fmt: 'json', scope_type: '', scope_id: '',
      parameters: '', scheduled: false, schedule_cron: '',
    },
  });
  const exportForm = useForm({
    defaultValues: { export_type: 'user', fmt: 'csv', filters: '', scope_type: '', scope_id: '' },
  });
  const scheduled = reportForm.watch('scheduled');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [aRes, rRes] = await Promise.all([getSystemAnalytics(30), listReports(200)]);
      setAnalytics(aRes.data || null);
      setReports(rRes.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load reporting data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const parseJson = (text, label) => {
    if (!text || !text.trim()) return undefined;
    try {
      return JSON.parse(text);
    } catch {
      throw new Error(`${label} must be valid JSON.`);
    }
  };

  const generate = async (data) => {
    setBusy(true);
    try {
      let parameters;
      try {
        parameters = parseJson(data.parameters, 'Parameters');
      } catch (err) {
        toast.error(err.message);
        return;
      }
      const payload = {
        report_type: data.report_type,
        fmt: data.fmt,
        scheduled: Boolean(data.scheduled),
      };
      if (parameters) payload.parameters = parameters;
      if (data.scope_type) payload.scope_type = data.scope_type;
      if (data.scope_id) payload.scope_id = data.scope_id;
      if (data.scheduled) payload.schedule_cron = data.schedule_cron;
      const res = await generateReport(payload);
      setSummary(res.data || null);
      toast.success('Report generated');
      setReportOpen(false);
      reportForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Report generation failed');
    } finally {
      setBusy(false);
    }
  };

  const runScheduled = async () => {
    try {
      const res = await runScheduledReports();
      toast.success(`Generated ${res.data?.generated ?? 0} scheduled report(s)`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Scheduled report run failed');
    }
  };

  const createExportJob = async (data) => {
    setBusy(true);
    try {
      let filters;
      try {
        filters = parseJson(data.filters, 'Filters');
      } catch (err) {
        toast.error(err.message);
        return;
      }
      const payload = { export_type: data.export_type, fmt: data.fmt };
      if (filters) payload.filters = filters;
      if (data.scope_type) payload.scope_type = data.scope_type;
      if (data.scope_id) payload.scope_id = data.scope_id;
      const res = await createExport(payload);
      setExports((prev) => [
        { ...res.data, export_type: data.export_type, fmt: data.fmt },
        ...prev,
      ]);
      toast.success(
        res.data?.status === 'completed'
          ? `Export ready (${res.data.record_count} records)`
          : `Export ${res.data?.status || 'queued'}`,
      );
      setExportOpen(false);
      exportForm.reset();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Export failed');
    } finally {
      setBusy(false);
    }
  };

  const downloadExport = async (job) => {
    try {
      const res = await getExportPayload(job.id);
      const payload = res.data || {};
      const content = typeof payload.content === 'string'
        ? payload.content
        : JSON.stringify(payload.content, null, 2);
      const mime = payload.format === 'json' ? 'application/json' : 'text/csv';
      const blob = new Blob([content], { type: `${mime};charset=utf-8` });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${payload.export_type || 'export'}-${job.id}.${payload.format || job.fmt || 'csv'}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('Export downloaded');
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to fetch export payload');
    }
  };

  const users = analytics?.users || {};

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports & Data Export"
        subtitle="On-demand and scheduled structured reports plus authorised data exports."
        actions={
          <>
            <button onClick={runScheduled} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <Play size={14} /> Run Scheduled
            </button>
            <button onClick={() => { exportForm.reset(); setExportOpen(true); }} className="flex items-center gap-2 border border-brand-teal text-brand-teal px-3 py-2 rounded-lg text-sm font-bold hover:bg-brand-teal/5">
              <Database size={14} /> New Export
            </button>
            <button onClick={() => { reportForm.reset(); setReportOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <FileText size={16} /> Generate Report
            </button>
          </>
        }
      />

      <div className="sc-no-grid">
        {[
          ['Total users', users.total],
          ['Active users', users.active],
          ['Reports', reports.length],
          ['Exports this session', exports.length],
        ].map(([label, value]) => (
          <div key={label} className="bg-surface border border-brand-teal/10 rounded-xl p-4">
            <p className="text-text-secondary text-[11px] font-bold uppercase tracking-wider">{label}</p>
            <p className="text-2xl font-bold text-text-primary">{value ?? '—'}</p>
          </div>
        ))}
      </div>

      {summary && (
        <Card title="Last Generated Report">
          <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto max-h-72 whitespace-pre-wrap">
            {JSON.stringify(summary, null, 2)}
          </pre>
        </Card>
      )}

      <Card title="Report History">
        {loading ? (
          <Loading />
        ) : reports.length === 0 ? (
          <Empty>No reports generated yet.</Empty>
        ) : (
          <Table head={['Type', 'Format', 'Status', 'Scheduled', 'Next run', 'Created']} colSpan={6}>
            {reports.map((r) => (
              <tr key={r.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{r.report_type}</td>
                <td className="py-2 pr-3 text-text-secondary uppercase text-xs">{r.format}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(r.status)}>{r.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary">{r.scheduled ? 'yes' : 'no'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{r.next_run_at || '—'}</td>
                <td className="py-2 text-text-secondary font-mono text-xs">{r.created_at}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      <Card title="Export Jobs" subtitle="Exports are generated synchronously; download them as soon as they are completed.">
        {exports.length === 0 ? (
          <Empty>No exports created in this session.</Empty>
        ) : (
          <Table head={['Type', 'Format', 'Status', 'Records', 'Error', 'Actions']} colSpan={6}>
            {exports.map((job) => (
              <tr key={job.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs">{job.export_type}</td>
                <td className="py-2 pr-3 text-text-secondary uppercase text-xs">{job.fmt}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(job.status)}>{job.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary">{job.record_count ?? '—'}</td>
                <td className="py-2 pr-3 text-error text-xs">{job.error || '—'}</td>
                <td className="py-2">
                  <button
                    disabled={job.status !== 'completed'}
                    onClick={() => downloadExport(job)}
                    className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline disabled:opacity-40"
                  >
                    <Download size={13} /> Download
                  </button>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {reportOpen && (
        <Modal title="Generate Report" subtitle="Reports cover users, academics, finances, engagement, security, governance and institutions." onClose={() => setReportOpen(false)} wide>
          <form onSubmit={reportForm.handleSubmit(generate)} className="sc-form gap-3">
            <Field label="Report Type">
              <select {...reportForm.register('report_type')} className={inputClass}>
                {REPORT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Format">
              <select {...reportForm.register('fmt')} className={inputClass}>
                {REPORT_FORMATS.map((f) => <option key={f} value={f}>{f}</option>)}
              </select>
            </Field>
            <Field label="Scope Type">
              <select {...reportForm.register('scope_type')} className={inputClass}>
                <option value="">Platform-wide</option>
                {['region', 'county', 'institution', 'school'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope ID">
              <input {...reportForm.register('scope_id')} className={inputClass} />
            </Field>
            <Field label="Parameters (JSON)" className="md:col-span-2">
              <textarea {...reportForm.register('parameters')} className={`${inputClass} font-mono`} rows={3} placeholder='{"days": 30}' />
            </Field>
            <label className="flex items-center gap-2 text-sm text-text-secondary">
              <input type="checkbox" {...reportForm.register('scheduled')} />
              Schedule this report
            </label>
            {scheduled && (
              <Field label="Cron Expression" hint="Required for scheduled reports.">
                <input {...reportForm.register('schedule_cron', { required: scheduled })} className={inputClass} placeholder="0 6 * * 1" />
              </Field>
            )}
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Generating…' : 'Generate Report'}
              </button>
              <button type="button" onClick={() => setReportOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {exportOpen && (
        <Modal title="Create Data Export" subtitle="Only authorised export types are accepted." onClose={() => setExportOpen(false)} wide>
          <form onSubmit={exportForm.handleSubmit(createExportJob)} className="sc-form gap-3">
            <Field label="Export Type">
              <select {...exportForm.register('export_type')} className={inputClass}>
                {EXPORT_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Format">
              <select {...exportForm.register('fmt')} className={inputClass}>
                {EXPORT_FORMATS.map((f) => <option key={f} value={f}>{f}</option>)}
              </select>
            </Field>
            <Field label="Filters (JSON)" className="md:col-span-2">
              <textarea {...exportForm.register('filters')} className={`${inputClass} font-mono`} rows={3} placeholder='{"institution_id": "..."}' />
            </Field>
            <Field label="Scope Type">
              <select {...exportForm.register('scope_type')} className={inputClass}>
                <option value="">Unscoped</option>
                {['region', 'county', 'institution'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </Field>
            <Field label="Scope ID">
              <input {...exportForm.register('scope_id')} className={inputClass} />
            </Field>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Exporting…' : 'Create Export'}
              </button>
              <button type="button" onClick={() => setExportOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
