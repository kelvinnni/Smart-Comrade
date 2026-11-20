import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
  getSystemAnalytics, listReports, generateReport, runScheduledReports, createExport, getExportPayload,
} from '../../services/adminService';
import { FileText, Download, Clock, Play } from 'lucide-react';

export default function Reports() {
  const [analytics, setAnalytics] = useState(null);
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    report_type: 'users', fmt: 'json', scope_type: '', scope_id: '', parameters: '',
    scheduled: false, schedule_cron: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [aRes, rRes] = await Promise.all([getSystemAnalytics(30), listReports()]);
      setAnalytics(aRes.data || {});
      setReports(rRes.data || []);
    } catch (e) {
      toast.error('Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const genReport = async (data) => {
    try {
      const params = data.parameters ? JSON.parse(data.parameters) : {};
      await generateReport({ ...data, parameters: params });
      toast.success('Report generated');
      setModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Report generation failed');
    }
  };

  const createExportJob = async (data) => {
    try {
      const filters = data.filters ? JSON.parse(data.filters) : {};
      await createExport({ ...data, filters });
      toast.success('Export created');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Reports & Exports</h2>
          <p className="text-text-secondary">Generate structured reports and export platform data.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ report_type: 'users', fmt: 'json', scope_type: '', scope_id: '', parameters: '', scheduled: false, schedule_cron: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <FileText size={16} /> New Report
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        {analytics ? (
          <>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Total Users</p>
              <p className="text-2xl font-bold text-text-primary">{analytics.total_users ?? 0}</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Active Users</p>
              <p className="text-2xl font-bold text-text-primary">{analytics.active_users ?? 0}</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Reports</p>
              <p className="text-2xl font-bold text-text-primary">{reports.length}</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <button
                onClick={runScheduledReports}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
              >
                <Play size={16} /> Run Scheduled
              </button>
            </div>
          </>
        ) : (
          <>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Total Users</p>
              <p className="text-2xl font-bold text-text-primary">—</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Active Users</p>
              <p className="text-2xl font-bold text-text-primary">—</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Reports</p>
              <p className="text-2xl font-bold text-text-primary">—</p>
            </div>
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <button
                onClick={runScheduledReports}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
              >
                <Play size={16} /> Run Scheduled
              </button>
            </div>
          </>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <h3 className="text-lg font-bold text-text-primary font-heading mb-4">User Growth (Line)</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics?.user_growth || [
                { name: 'Week 1', users: 100 },
                { name: 'Week 2', users: 150 },
                { name: 'Week 3', users: 200 },
                { name: 'Week 4', users: 275 },
              ]}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" stroke="#94a3b8" tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} />
                <Tooltip />
                <Line type="monotone" dataKey="users" stroke="#0F766E" strokeWidth={3} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Recent Reports</h3>
          {reports.length === 0 ? (
            <p className="text-text-secondary text-sm">No reports found.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="border-b border-border">
                    <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Type</th>
                    <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Format</th>
                    <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                    <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {reports.map((r) => (
                    <tr key={r.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                      <td className="py-2 text-text-primary">{r.report_type}</td>
                      <td className="py-2 text-text-secondary">{r.format}</td>
                      <td className="py-2">
                        <span className={`px-2 py-1 rounded text-xs font-bold ${
                          r.status === 'completed' ? 'bg-success/10 text-success' :
                          r.status === 'pending' ? 'bg-warning/10 text-warning' :
                          'bg-error/10 text-error'
                        }`}>{r.status}</span>
                      </td>
                      <td className="py-2 text-text-secondary font-mono text-xs">{r.created_at}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Generate Report</h3>
            <form onSubmit={handleSubmit(genReport)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Report Type</label>
                <select {...register('report_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                  <option value="users">Users</option>
                  <option value="academics">Academics</option>
                  <option value="finances">Finances</option>
                  <option value="engagement">Engagement</option>
                  <option value="security">Security</option>
                  <option value="governance">Governance</option>
                  <option value="institutions">Institutions</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Format</label>
                <select {...register('fmt')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                  <option value="json">JSON</option>
                  <option value="csv">CSV</option>
                  <option value="excel">Excel</option>
                  <option value="pdf">PDF</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Parameters (JSON)</label>
                <textarea {...register('parameters')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder='{"days": 30}' />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Generate</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
