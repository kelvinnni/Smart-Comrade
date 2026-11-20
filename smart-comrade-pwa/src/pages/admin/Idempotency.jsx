import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  getIdempotencyStats, setIdempotencyTTL, expireIdempotencyKey, cleanupIdempotency,
} from '../../services/adminService';
import { Clock, AlertTriangle, Database, Trash2 } from 'lucide-react';

export default function Idempotency() {
  const [stats, setStats] = useState(null);
  const [keys, setKeys] = useState([]);
  const [loading, setLoading] = useState(false);
  const [ttlModal, setTtlModal] = useState(false);
  const [ttlHours, setTtlHours] = useState(24);

  const load = async () => {
    setLoading(true);
    try {
      const res = await getIdempotencyStats();
      setStats(res.data?.stats || {});
      setKeys(res.data?.keys || []);
    } catch (e) {
      toast.error('Failed to load idempotency stats');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const setTTL = async () => {
    try {
      await setIdempotencyTTL(ttlHours);
      toast.success(`TTL set to ${ttlHours} hours`);
      setTtlModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to set TTL');
    }
  };

  const expireKey = async (id) => {
    if (!window.confirm('Expire this idempotency key?')) return;
    try {
      await expireIdempotencyKey(id);
      toast.success('Key expired');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to expire key');
    }
  };

  const runCleanup = async () => {
    try {
      const res = await cleanupIdempotency();
      toast.success(`Cleaned up ${res.data?.keys_cleared || 0} keys, ${res.data?.webhooks_cleared || 0} webhooks`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Cleanup failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Idempotency</h2>
          <p className="text-text-secondary">Monitor and manage idempotency keys for financial transactions.</p>
        </div>
        <button
          onClick={() => { setTtlHours(24); setTtlModal(true); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Clock size={16} /> Set TTL
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[['Total Keys', stats?.total_keys ?? 0, Clock], ['Replays', stats?.replay_count ?? 0, AlertTriangle], ['Conflicts', stats?.conflict_count ?? 0, Database], ['Webhooks', stats?.webhook_count ?? 0, Database]].map(([label, val, Icon]) => (
          <div key={label} className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">{label}</p>
            <p className="text-2xl font-bold text-text-primary">{val}</p>
          </div>
        ))}
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Idempotency Keys</h3>
        <div className="flex items-center gap-2 mb-4">
          <button
            onClick={runCleanup}
            className="text-xs font-bold text-brand-teal hover:underline flex items-center gap-1"
          >
            <RefreshCw size={14} className="animate-spin" /> Cleanup Expired
          </button>
        </div>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : keys.length === 0 ? (
          <p className="text-text-secondary text-sm">No idempotency keys found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Key</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Endpoint</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">State</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Replays</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Expires At</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {keys.slice(0, 50).map((k) => (
                  <tr key={k.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono text-xs">{k.key}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{k.endpoint}</td>
                    <td className="py-2">
                      <span className={`px-2 py-1 rounded text-xs font-bold ${
                        k.state === 'used' ? 'bg-success/10 text-success' :
                        k.state === 'conflict' ? 'bg-error/10 text-error' :
                        'bg-brand-teal/10 text-brand-teal'
                      }`}>{k.state}</span>
                    </td>
                    <td className="py-2 text-text-secondary">{k.replay_count}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{k.expires_at}</td>
                    <td className="py-2">
                      <button
                        onClick={() => expireKey(k.id)}
                        className="text-error text-xs font-bold hover:underline"
                      >
                        Expire
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {ttlModal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Set Idempotency TTL</h3>
            <form onSubmit={(e) => { e.preventDefault(); setTTL(); }} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">TTL (hours)</label>
                <input type="number" min="1" max="720" value={ttlHours} onChange={(e) => setTtlHours(parseInt(e.target.value) || 1)} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal" />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Set TTL</button>
                <button type="button" onClick={() => setTtlModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
