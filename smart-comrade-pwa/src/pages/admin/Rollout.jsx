import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
  listRollouts, upsertRollout, reviewRollout, deleteRollout, runRolloutReviewCycle, getEffectiveRollout,
} from '../../services/adminService';
import { Plus, History, Clock, RefreshCw, Rocket } from 'lucide-react';

const COLORS = { teal: '#0F766E', accent: '#2DD4BF', dark: '#115E59' };

const STATES = ['disabled', 'internal', 'pilot', 'waitlist', 'general', 'paused'];
const SCOPES = ['global', 'region', 'county', 'institution', 'user'];

export default function Rollout() {
  const [rollouts, setRollouts] = useState([]);
  const [effective, setEffective] = useState(null);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    state: 'general', scope_type: 'global', scope_id: '', enabled_modules: '',
    enabled_features: '', disabled_features: '', pricing_environment: 'production',
    payment_environment: 'production', effective_from: '', reason: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [rRes, eRes] = await Promise.all([listRollouts(), getEffectiveRollout()]);
      setRollouts(rRes.data || []);
      setEffective(eRes.data || null);
    } catch (e) {
      toast.error('Failed to load rollouts');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const onSubmit = async (data) => {
    try {
      const modules = data.enabled_modules.split(',').map(s => s.trim()).filter(Boolean);
      const features = data.enabled_features.split(',').map(s => s.trim()).filter(Boolean);
      const disabled = data.disabled_features.split(',').map(s => s.trim()).filter(Boolean);
      await upsertRollout({ ...data, enabled_modules: modules, enabled_features: features, disabled_features: disabled });
      toast.success('Rollout config saved');
      setModal(false);
      reset({ state: 'general', scope_type: 'global', scope_id: '', enabled_modules: '', enabled_features: '', disabled_features: '', pricing_environment: 'production', payment_environment: 'production', effective_from: '', reason: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save rollout');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Controlled Rollout</h2>
          <p className="text-text-secondary">Manage module/feature rollout across regions, counties, and institutions.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ state: 'general', scope_type: 'global', scope_id: '', enabled_modules: '', enabled_features: '', disabled_features: '', pricing_environment: 'production', payment_environment: 'production', effective_from: '', reason: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Plus size={16} /> New Rollout
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="lg:col-span-2">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Rollout Configs</h3>
            {loading ? (
              <p className="text-text-secondary">Loading...</p>
            ) : rollouts.length === 0 ? (
              <p className="text-text-secondary text-sm">No rollout configs found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Scope</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">State</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Modules</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Pricing Env</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Next Review</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rollouts.map((r) => (
                      <tr key={r.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                        <td className="py-2 text-text-primary font-mono text-xs">{r.scope_type} / {r.scope_id || 'global'}</td>
                        <td className="py-2">
                          <span className={`px-2 py-1 rounded text-xs font-bold ${
                            r.state === 'general' ? 'bg-success/10 text-success' :
                            r.state === 'paused' || r.state === 'disabled' ? 'bg-error/10 text-error' :
                            'bg-brand-teal/10 text-brand-teal'
                          }`}>{r.state}</span>
                        </td>
                        <td className="py-2 text-text-secondary text-xs">{r.enabled_modules?.join(', ') || '—'}</td>
                        <td className="py-2 text-text-secondary">{r.pricing_environment}</td>
                        <td className="py-2 text-text-secondary font-mono text-xs">{r.next_review_at || '—'}</td>
                        <td className="py-2">
                          <button
                            onClick={() => { reviewRollout(r.id); toast.success('Reviewed'); }}
                            className="text-brand-teal text-xs font-bold hover:underline"
                          >
                            Review
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-1">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Effective Rollout</h3>
            {effective ? (
              <div className="space-y-3">
                <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">State</p>
                <p className="text-xl font-bold text-text-primary">{effective.state}</p>
                <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Enabled Modules</p>
                <p className="text-text-secondary text-sm">{effective.enabled_modules?.join(', ') || 'None'}</p>
              </div>
            ) : (
              <p className="text-text-secondary text-sm">Loading effective rollout...</p>
            )}
          </div>
          <div className="mt-4 bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Quick Actions</h3>
            <button
              onClick={runRolloutReviewCycle}
              className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
            >
              Run Review Cycle
            </button>
          </div>
        </div>
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-2xl border border-brand-teal/20 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Create Rollout Config</h3>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-bold text-text-primary mb-1">State</label>
                  <select {...register('state')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                    {STATES.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-bold text-text-primary mb-1">Scope Type</label>
                  <select {...register('scope_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                    {SCOPES.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-bold text-text-primary mb-1">Scope ID</label>
                  <input {...register('scope_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="Optional" />
                </div>
                <div>
                  <label className="block text-sm font-bold text-text-primary mb-1">Pricing Env</label>
                  <select {...register('pricing_environment')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
                    <option value="production">Production</option>
                    <option value="staging">Staging</option>
                    <option value="sandbox">Sandbox</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Enabled Modules (comma-separated)</label>
                <input {...register('enabled_modules')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="projects, mentorship, productivity" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Reason</label>
                <input {...register('reason')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Save</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
