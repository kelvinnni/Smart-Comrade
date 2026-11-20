import { useState, useEffect } from 'react';
import { listAuditLogs } from '../../services/adminService';
import { Clock, AlertCircle } from 'lucide-react';

export default function Audit() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const res = await listAuditLogs(200);
      setLogs(res.data || []);
    } catch (e) {
      // Fallback: admin actions may not be available
      setLogs([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Audit Logs</h2>
          <p className="text-text-secondary">Immutable record of all administrative actions.</p>
        </div>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Admin Action Log</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : logs.length === 0 ? (
          <p className="text-text-secondary text-sm">No audit logs found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Action</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Target</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actor</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Timestamp</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Old Value</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">New Value</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id || l.action} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono text-xs">{l.action}</td>
                    <td className="py-2 text-text-secondary">{l.target_type || '—'} / {l.target_id || '—'}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{l.actor_id}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{l.created_at || l.timestamp}</td>
                    <td className="py-2 text-text-secondary text-xs">{l.old_value || '—'}</td>
                    <td className="py-2 text-text-secondary text-xs">{l.new_value || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
