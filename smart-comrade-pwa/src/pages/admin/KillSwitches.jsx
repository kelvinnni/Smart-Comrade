import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { listKillSwitches, activateKillSwitch, releaseKillSwitch } from '../../services/adminService';
import { AlertCircle, Clock, Play, Pause } from 'lucide-react';

export default function KillSwitches() {
  const [switches, setSwitches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    target_type: 'module', target_id: '', reason: '', severity: 'critical', scope_type: '', scope_id: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await listKillSwitches();
      setSwitches(res.data || []);
    } catch (e) {
      toast.error('Failed to load kill switches');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const activate = async (data) => {
    try {
      await activateKillSwitch(data);
      toast.success('Kill switch activated');
      setModal(false);
      reset({ target_type: 'module', target_id: '', reason: '', severity: 'critical', scope_type: '', scope_id: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to activate');
    }
  };

  const release = async (id, note) => {
    if (!window.confirm('Release this kill switch?')) return;
    try {
      await releaseKillSwitch(id, note);
      toast.success('Kill switch released');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to release');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Kill Switches</h2>
          <p className="text-text-secondary">Instantly disable modules, features, or regions during incidents.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ target_type: 'module', target_id: '', reason: '', severity: 'critical', scope_type: '', scope_id: '' }); }}
          className="flex items-center gap-2 bg-error text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-error/90 transition-colors"
        >
          <AlertCircle size={16} /> Activate Kill Switch
        </button>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Active Kill Switches</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : switches.length === 0 ? (
          <p className="text-text-secondary text-sm">No active kill switches.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Target</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Reason</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Severity</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Activated</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {switches.map((s) => (
                  <tr key={s.id} className="border-b border-border/50 hover:bg-error/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono text-xs">{s.target_type} / {s.target_id}</td>
                    <td className="py-2 text-text-secondary">{s.reason}</td>
                    <td className="py-2">
                      <span className="px-2 py-1 rounded text-xs font-bold bg-error/10 text-error">{s.severity}</span>
                    </td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{s.created_at || '—'}</td>
                    <td className="py-2">
                      <button
                        onClick={() => release(s.id, window.prompt('Release note:'))}
                        className="text-brand-teal text-xs font-bold hover:underline flex items-center gap-1"
                      >
                        <Pause size={14} /> Release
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
          <div className="bg-error/95 p-6 rounded-xl w-full max-w-md text-white border border-white/20">
            <h3 className="text-lg font-bold text-white font-heading mb-4">Activate Kill Switch</h3>
            <p className="text-white/70 text-sm mb-4">This will instantly disable the target. A critical security notification will be sent.</p>
            <form onSubmit={handleSubmit(activate)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-white/90 mb-1">Target Type</label>
                <select {...register('target_type')} className="w-full px-3 py-2 border border-white/30 rounded-lg focus:ring-2 focus:ring-brand-accent bg-black/40 text-white">
                  <option value="module">Module</option>
                  <option value="feature">Feature</option>
                  <option value="region">Region</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-bold text-white/90 mb-1">Target ID</label>
                <input {...register('target_id')} className="w-full px-3 py-2 border border-white/30 rounded-lg focus:ring-2 focus:ring-brand-accent bg-black/40 text-white" placeholder="e.g. projects" />
              </div>
              <div>
                <label className="block text-sm font-bold text-white/90 mb-1">Reason</label>
                <input {...register('reason')} className="w-full px-3 py-2 border border-white/30 rounded-lg focus:ring-2 focus:ring-brand-accent bg-black/40 text-white" required />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-accent text-brand-teal py-2 font-bold rounded-lg hover:bg-white">Activate</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-white/70 hover:bg-white/20 rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
