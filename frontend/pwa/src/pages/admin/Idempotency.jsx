import { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-hot-toast';
import {
  getIdempotencyStats, setIdempotencyTTL, expireIdempotencyKey, cleanupIdempotency,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Clock, RefreshCw, Trash2, Eraser } from 'lucide-react';

const STATES = ['in_progress', 'completed', 'conflict'];

export default function Idempotency() {
  const authorize = useStepUp();
  const [stats, setStats] = useState(null);
  const [keys, setKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ user_id: '', state: '' });
  const [ttlOpen, setTtlOpen] = useState(false);
  const [ttlHours, setTtlHours] = useState(24);
  const [olderThanDays, setOlderThanDays] = useState(90);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.user_id) params.user_id = filters.user_id;
      if (filters.state) params.state = filters.state;
      const res = await getIdempotencyStats(params);
      setStats(res.data?.stats || null);
      setKeys(res.data?.keys || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load idempotency data');
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { load(); }, [load]);

  const saveTTL = async () => {
    let token;
    try {
      token = await authorize('admin:financial', 'Changing the idempotency TTL');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const res = await setIdempotencyTTL(Number(ttlHours), token);
      toast.success(`TTL set to ${res.data?.ttl_hours ?? ttlHours} hours`);
      setTtlOpen(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to set TTL');
    } finally {
      setBusy(false);
    }
  };

  const expire = async (id) => {
    if (!window.confirm('Expire this idempotency key?')) return;
    try {
      const res = await expireIdempotencyKey(id);
      toast.success(`Removed ${res.data?.removed ?? 0} key(s)`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to expire key');
    }
  };

  const cleanup = async () => {
    try {
      const res = await cleanupIdempotency(Number(olderThanDays));
      toast.success(
        `Cleared ${res.data?.keys_cleared ?? 0} keys and ${res.data?.webhooks_cleared ?? 0} webhooks`,
      );
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Cleanup failed');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Idempotency"
        subtitle="Key store for financial mutations and duplicate-webhook protection."
        actions={
          <>
            <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
            <button onClick={() => { setTtlHours(stats?.ttl_hours ?? 24); setTtlOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <Clock size={16} /> Set TTL
            </button>
          </>
        }
      />

      <div className="sc-no-grid">
        {[
          ['TTL', stats?.ttl_hours ? `${stats.ttl_hours} h` : '—'],
          ['Keys', stats?.keys?.total ?? 0],
          ['Completed', stats?.keys?.completed ?? 0],
          ['Conflicts', stats?.keys?.conflicts ?? 0],
          ['Replays', stats?.keys?.replays ?? 0],
        ].map(([label, value]) => (
          <div key={label} className="bg-surface border border-brand-teal/10 rounded-xl p-4">
            <p className="text-text-secondary text-[11px] font-bold uppercase tracking-wider">{label}</p>
            <p className="text-2xl font-bold text-text-primary">{value}</p>
          </div>
        ))}
      </div>

      <Card title="Webhook Ledger" subtitle="Processed provider events and signatures rejected.">
        <div className="sc-no-grid max-w-md">
          <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
            <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Processed</p>
            <p className="text-lg font-bold text-text-primary">{stats?.webhooks?.total ?? 0}</p>
          </div>
          <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
            <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Rejected signature</p>
            <p className="text-lg font-bold text-text-primary">{stats?.webhooks?.rejected_signature ?? 0}</p>
          </div>
        </div>
      </Card>

      <Card title="Filter Keys">
        <div className="sc-no-grid">
          <input value={filters.user_id} onChange={(e) => setFilters({ ...filters, user_id: e.target.value })} placeholder="User ID" className={inputClass} />
          <select value={filters.state} onChange={(e) => setFilters({ ...filters, state: e.target.value })} className={inputClass}>
            <option value="">All states</option>
            {STATES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <button onClick={load} className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} /> Apply
          </button>
        </div>
      </Card>

      <Card
        title={`Idempotency Keys (${keys.length})`}
        actions={
          <div className="flex items-center gap-2">
            <input
              type="number"
              min="1"
              value={olderThanDays}
              onChange={(e) => setOlderThanDays(e.target.value)}
              className="w-24 px-2 py-1 border border-border rounded text-sm bg-background"
              title="Webhook age in days"
            />
            <button onClick={cleanup} className="flex items-center gap-1 text-xs font-bold text-error hover:underline">
              <Eraser size={14} /> Cleanup expired
            </button>
          </div>
        }
      >
        {loading ? (
          <Loading />
        ) : keys.length === 0 ? (
          <Empty>No idempotency keys found.</Empty>
        ) : (
          <Table head={['Key', 'Endpoint', 'User', 'State', 'Replays', 'Resource', 'Expires', 'Actions']} colSpan={8}>
            {keys.map((k) => (
              <tr key={k.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono text-xs max-w-[16rem] truncate" title={k.key}>{k.key}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.endpoint}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.user_id || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(k.state)}>{k.state}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary">{k.replay_count}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.resource_id || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.expires_at || '—'}</td>
                <td className="py-2">
                  <button onClick={() => expire(k.id)} className="flex items-center gap-1 text-error text-xs font-bold hover:underline">
                    <Trash2 size={13} /> Expire
                  </button>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {ttlOpen && (
        <Modal title="Set Idempotency TTL" subtitle="Applies to new keys. Range: 1–720 hours." onClose={() => setTtlOpen(false)}>
          <div className="space-y-3">
            <Field label="TTL (hours)">
              <input type="number" min="1" max="720" value={ttlHours} onChange={(e) => setTtlHours(e.target.value)} className={inputClass} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} onClick={saveTTL} className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Authorise & Save'}
              </button>
              <button onClick={() => setTtlOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
