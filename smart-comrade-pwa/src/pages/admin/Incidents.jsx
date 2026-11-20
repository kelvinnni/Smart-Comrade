import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listIncidents, openIncident, advanceIncident, recordLessonsLearned,
} from '../../services/adminService';
import { AlertCircle, Clock, Play, Shield } from 'lucide-react';

const SEVERITY_COLORS = {
  critical: 'bg-error/10 text-error',
  high: 'bg-warning/10 text-warning',
  medium: 'bg-brand-teal/10 text-brand-teal',
  low: 'bg-success/10 text-success',
};

export default function Incidents() {
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    incident_type: '', title: '', description: '', severity: 'medium', related: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await listIncidents();
      setIncidents(res.data || []);
    } catch (e) {
      toast.error('Failed to load incidents');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const create = async (data) => {
    try {
      const related = data.related ? JSON.parse(data.related) : {};
      await openIncident({ ...data, related });
      toast.success('Incident opened');
      setModal(false);
      reset({ incident_type: '', title: '', description: '', severity: 'medium', related: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to open incident');
    }
  };

  const advance = async (id, status, note, assigned) => {
    try {
      await advanceIncident(id, { status, note, assigned_to: assigned });
      toast.success('Incident advanced');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to advance');
    }
  };

  const lessons = async (id, text) => {
    try {
      await recordLessonsLearned(id, { lessons: text });
      toast.success('Lessons recorded');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to record lessons');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Security Incidents</h2>
          <p className="text-text-secondary">Identify, classify, contain, investigate, and resolve incidents.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ incident_type: '', title: '', description: '', severity: 'medium', related: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <AlertCircle size={16} /> Open Incident
        </button>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Incident List</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : incidents.length === 0 ? (
          <p className="text-text-secondary text-sm">No incidents found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">ID</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Title</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Type</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Severity</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Detected</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {incidents.map((i) => (
                  <tr key={i.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono text-xs">{i.id}</td>
                    <td className="py-2 text-text-primary">{i.title}</td>
                    <td className="py-2 text-text-secondary">{i.incident_type}</td>
                    <td className="py-2">
                      <span className={`px-2 py-1 rounded text-xs font-bold ${SEVERITY_COLORS[i.severity] || SEVERITY_COLORS.medium}`}>{i.severity}</span>
                    </td>
                    <td className="py-2 text-text-secondary">{i.status}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{i.detected_at}</td>
                    <td className="py-2">
                      <button
                        onClick={() => advance(i.id, window.prompt('New status:'), window.prompt('Note:'), window.prompt('Assigned to:'))}
                        className="text-brand-teal text-xs font-bold hover:underline"
                      >
                        <Play size={14} /> Advance
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Open Security Incident</h3>
            <form onSubmit={handleSubmit(create)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Incident Type</label>
                <input {...register('incident_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="e.g. data_breach" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Title</label>
                <input {...register('title')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Description</label>
                <textarea {...register('description')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Severity</label>
                <select {...register('severity')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Related (JSON)</label>
                <input {...register('related')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder='{"module": "financial"}' />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Open Incident</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
