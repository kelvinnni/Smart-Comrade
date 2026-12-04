import { useCallback, useEffect, useMemo, useState } from 'react';
import { listAuditLogs } from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Loading, Table, Empty, inputClass,
} from '../../components/admin/AdminUI';
import { KeyRound, Lock, Download, RefreshCw } from 'lucide-react';
import { toast } from 'react-hot-toast';

export default function Audit() {
  const authorize = useStepUp();
  const [logs, setLogs] = useState([]);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(false);
  const [limit, setLimit] = useState(200);
  const [filters, setFilters] = useState({ action: '', actor: '', target: '' });

  const load = useCallback(async (stepUpToken, requestedLimit = limit) => {
    setLoading(true);
    try {
      const res = await listAuditLogs(requestedLimit, stepUpToken);
      setLogs(res.data || []);
    } catch (e) {
      if (e.response?.status === 401) {
        setToken(null);
        toast.error('Step-up session expired. Authorise again.');
      } else {
        toast.error(e.response?.data?.detail || 'Failed to load audit logs');
      }
    } finally {
      setLoading(false);
    }
  }, [limit]);

  useEffect(() => {
    if (token) load(token);
  }, [limit, token, load]);

  const unlock = async () => {
    try {
      const stepUpToken = await authorize('audit.view', 'Viewing the immutable audit log');
      setToken(stepUpToken);
    } catch {
      /* cancelled */
    }
  };

  const filtered = useMemo(() => {
    const action = filters.action.trim().toLowerCase();
    const actor = filters.actor.trim().toLowerCase();
    const target = filters.target.trim().toLowerCase();
    return logs.filter((l) => {
      if (action && !String(l.action || '').toLowerCase().includes(action)) return false;
      if (actor && !String(l.actor_id || '').toLowerCase().includes(actor)) return false;
      if (target && !String(`${l.target_type || ''} ${l.target_id || ''}`).toLowerCase().includes(target)) return false;
      return true;
    });
  }, [logs, filters]);

  const exportCsv = () => {
    const headers = ['created_at', 'actor_id', 'actor_role', 'action', 'target_type', 'target_id', 'old_value', 'new_value', 'reason', 'ip_address'];
    const escape = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const csv = [
      headers.join(','),
      ...filtered.map((l) => headers.map((h) => escape(l[h])).join(',')),
    ].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `admin-audit-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success('Audit log exported');
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Audit Logs"
        subtitle="Immutable record of administrative actions. Reading the log itself requires step-up authentication."
        actions={
          token ? (
            <>
              <select
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="px-3 py-2 border border-border rounded-lg text-sm bg-background"
              >
                {[50, 100, 200, 500].map((n) => <option key={n} value={n}>Last {n}</option>)}
              </select>
              <button onClick={() => load(token)} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
                <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
              </button>
              <button onClick={exportCsv} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
                <Download size={14} /> Export CSV
              </button>
              <button onClick={() => { setToken(null); setLogs([]); }} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
                <Lock size={14} /> Lock
              </button>
            </>
          ) : null
        }
      />

      {!token ? (
        <Card title="Protected Log" subtitle="The backend requires a fresh step-up token scoped to audit.view.">
          <button
            onClick={unlock}
            className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
          >
            <KeyRound size={16} /> Authorise & Load Audit Log
          </button>
        </Card>
      ) : (
        <>
          <Card title="Filter" subtitle="Client-side filtering over the loaded page.">
            <div className="sc-no-grid">
              <input
                value={filters.action}
                onChange={(e) => setFilters({ ...filters, action: e.target.value })}
                placeholder="Action, e.g. config.update"
                className={inputClass}
              />
              <input
                value={filters.actor}
                onChange={(e) => setFilters({ ...filters, actor: e.target.value })}
                placeholder="Actor user ID"
                className={inputClass}
              />
              <input
                value={filters.target}
                onChange={(e) => setFilters({ ...filters, target: e.target.value })}
                placeholder="Target type or ID"
                className={inputClass}
              />
            </div>
          </Card>

          <Card title={`Admin Action Log (${filtered.length})`}>
            {loading ? (
              <Loading />
            ) : filtered.length === 0 ? (
              <Empty>No audit entries match the current filters.</Empty>
            ) : (
              <Table head={['Action', 'Actor', 'Target', 'Previous Value', 'Reason', 'IP', 'Timestamp']} colSpan={7}>
                {filtered.map((l) => (
                  <tr key={l.id} className="border-b border-border/50 align-top">
                    <td className="py-2 pr-3 text-text-primary font-mono text-xs">{l.action}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">
                      {l.actor_id || '—'}
                      <br />
                      <span className="text-text-secondary/70">{l.actor_role || '—'}</span>
                    </td>
                    <td className="py-2 pr-3 text-text-secondary text-xs">
                      {l.target_type || '—'}
                      <br />
                      <span className="font-mono">{l.target_id || '—'}</span>
                    </td>
                    <td className="py-2 pr-3 text-text-secondary text-xs max-w-[16rem] break-words">
                      {l.old_value || '—'} / {l.new_value || '—'}
                    </td>
                    <td className="py-2 pr-3 text-text-secondary text-xs max-w-[14rem] break-words">{l.reason || '—'}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{l.ip_address || '—'}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs whitespace-nowrap">{l.created_at}</td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
