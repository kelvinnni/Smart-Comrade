import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
  listEnvironments, getEnvironment, setEnvironment, rotateEnvironment, reviewEnvironment,
  deleteEnvironment, runReviewCycle, checkSandboxInProduction, getDueReviewEnv,
} from '../../services/adminService';
import { Plus, History, Clock, RefreshCw, AlertTriangle, Database } from 'lucide-react';

const COLORS = { teal: '#0F766E', accent: '#2DD4BF', dark: '#115E59' };

export default function Environments() {
  const [envs, setEnvs] = useState([]);
  const [dueReview, setDueReview] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [envValue, setEnvValue] = useState({});

  const { register, handleSubmit, reset } = useForm({
    config_key: '', value: '', environment: 'production', provider: '', is_secret: true,
    scope_type: '', scope_id: '', rotation_days: 30,
  });

  const loadEnvs = async () => {
    setLoading(true);
    try {
      const res = await listEnvironments();
      setEnvs(res.data || []);
      const due = await getDueReviewEnv();
      setDueReview(due.data || []);
    } catch (e) {
      toast.error('Failed to load environments');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadEnvs(); }, []);

  const viewEnv = async (key, env = 'production') => {
    try {
      const res = await getEnvironment(key, env, true);
      setEnvValue(res.data || {});
      setSelected(key);
    } catch (e) {
      toast.error('Failed to load environment config');
    }
  };

  const onSubmit = async (data) => {
    try {
      await setEnvironment(data);
      toast.success('Environment config saved');
      loadEnvs();
      reset({ ...data, environment: 'production' });
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save config');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Environment Configuration</h2>
          <p className="text-text-secondary">Manage environment-specific credentials and settings. 30-day review cycle enforced.</p>
        </div>
        <button
          onClick={() => reset({ config_key: '', value: '', environment: 'production', provider: '', is_secret: true, scope_type: '', scope_id: '', rotation_days: 30 })}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Plus size={16} /> New Config
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-3 space-y-6">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Environment Configs</h3>
            {loading ? (
              <p className="text-text-secondary">Loading...</p>
            ) : envs.length === 0 ? (
              <p className="text-text-secondary text-sm">No environment configs found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Config Key</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Environment</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Provider</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Next Review</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {envs.map((e) => (
                      <tr key={e.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                        <td className="py-2 text-text-primary font-mono">{e.config_key}</td>
                        <td className="py-2 text-text-secondary">{e.environment}</td>
                        <td className="py-2 text-text-secondary">{e.provider || '—'}</td>
                        <td className="py-2">
                          <span className={`px-2 py-1 rounded text-xs font-bold ${
                            e.status === 'active' ? 'bg-success/10 text-success' :
                            e.status === 'pending_review' ? 'bg-warning/10 text-warning' :
                            'bg-error/10 text-error'
                          }`}>{e.status}</span>
                        </td>
                        <td className="py-2 text-text-secondary font-mono">{e.next_review_at || '—'}</td>
                        <td className="py-2">
                          <button
                            onClick={() => viewEnv(e.config_key, e.environment)}
                            className="text-brand-teal text-xs font-bold hover:underline"
                          >
                            View
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {selected && envValue && (
            <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
              <h3 className="text-lg font-bold text-text-primary font-heading mb-4">{selected}</h3>
              <div className="space-y-3">
                {Object.entries(envValue).map(([k, v]) => (
                  <div key={k} className="flex justify-between items-start border-b border-border/50 pb-3 last:border-0">
                    <span className="text-text-secondary text-sm font-bold uppercase tracking-wider">{k}</span>
                    <span className="text-text-primary text-sm font-mono bg-background px-2 py-1 rounded border border-border">{v}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="lg:col-span-1 space-y-4">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Quick Actions</h3>
            <div className="space-y-3">
              <button
                onClick={runReviewCycle}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
              >
                Run Review Cycle
              </button>
              <button
                onClick={() => checkSandboxInProduction('production')}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
              >
                Check Sandbox in Prod
              </button>
            </div>
          </div>
          {dueReview.length > 0 && (
            <div className="bg-warning/10 border border-warning/20 rounded-xl p-4">
              <h4 className="text-sm font-bold text-warning mb-2">Due for Review</h4>
              <p className="text-xs text-warning/80">{dueReview.length} config(s) need review</p>
            </div>
          )}
        </div>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Add / Update Config</h3>
        <form onSubmit={handleSubmit(onSubmit)} className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="md:col-span-2">
            <label className="block text-sm font-bold text-text-primary mb-1">Config Key</label>
            <input {...register('config_key')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal" placeholder="e.g. MPESA_CONSUMER_KEY" />
          </div>
          <div className="md:col-span-2">
            <label className="block text-sm font-bold text-text-primary mb-1">Value</label>
            <input {...register('value')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal" placeholder="Enter value" />
          </div>
          <div>
            <label className="block text-sm font-bold text-text-primary mb-1">Environment</label>
            <select {...register('environment')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background">
              <option value="production">Production</option>
              <option value="staging">Staging</option>
              <option value="sandbox">Sandbox</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-bold text-text-primary mb-1">Provider</label>
            <input {...register('provider')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="e.g. M-Pesa" />
          </div>
          <div>
            <label className="block text-sm font-bold text-text-primary mb-1">Rotation Days</label>
            <input type="number" {...register('rotation_days')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
          </div>
          <div className="md:col-span-2">
            <button type="submit" className="w-full bg-brand-teal text-white py-3 font-bold rounded-lg hover:bg-brand-teal-dark transition-colors">Save Config</button>
          </div>
        </form>
      </div>
    </div>
  );
}
