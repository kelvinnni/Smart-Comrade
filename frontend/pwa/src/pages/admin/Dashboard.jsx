import { useCallback, useEffect, useState } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import {
  getSystemAnalytics, listIncidents, listKillSwitches, listEncryptionKeys,
} from '../../services/adminService';
import { PageHeader, Card, Badge, Loading, Table, statusTone, Empty } from '../../components/admin/AdminUI';
import { AlertCircle, Activity, Users, Shield, RefreshCw } from 'lucide-react';
import { toast } from 'react-hot-toast';

export default function Dashboard() {
  const [analytics, setAnalytics] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [killSwitches, setKillSwitches] = useState([]);
  const [keyState, setKeyState] = useState({ keys: [], rotation_due: [] });
  const [loading, setLoading] = useState(true);
  const [lastUpdated, setLastUpdated] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [aRes, iRes, kRes, eRes] = await Promise.all([
        getSystemAnalytics(30),
        listIncidents({ limit: 5 }),
        listKillSwitches(),
        listEncryptionKeys(),
      ]);
      setAnalytics(aRes.data || null);
      setIncidents(iRes.data || []);
      setKillSwitches(kRes.data || []);
      setKeyState({
        keys: eRes.data?.keys || [],
        rotation_due: eRes.data?.rotation_due || [],
      });
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load dashboard metrics');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const users = analytics?.users || {};
  const academic = analytics?.academic || {};
  const financial = analytics?.financial || {};
  const security = analytics?.security || {};
  const operations = analytics?.operations || {};

  const registrationTrend = analytics?.trends?.registrations || [];

  const stat = (label, value, Icon, sub) => (
    <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">{label}</p>
          <p className="text-2xl font-bold text-text-primary mt-1">
            {value === null || value === undefined ? '—' : value}
          </p>
          {sub && <p className="text-text-secondary text-xs mt-1">{sub}</p>}
        </div>
        <div className="w-10 h-10 rounded-lg bg-brand-teal/10 flex items-center justify-center text-brand-teal">
          <Icon size={20} />
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Dashboard"
        subtitle="Aggregated platform health, security and configuration state."
        actions={
          <button
            onClick={load}
            className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5"
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        }
      />

      {lastUpdated && (
        <p className="text-xs text-text-secondary">
          Analytics window: last {analytics?.window_days || 30} days. Updated {lastUpdated}.
        </p>
      )}

      <div className="sc-no-grid">
        {stat('Total Users', users.total, Users, `${users.new ?? '—'} new in window`)}
        {stat('Active Users', users.active, Activity, `${users.suspended ?? '—'} suspended`)}
        {stat('Open Security Incidents', security.incidents_open, AlertCircle, `${security.failed_logins ?? '—'} failed logins`)}
        {stat('Active Kill Switches', operations.active_kill_switches, Shield, `${operations.configs_due_review ?? '—'} configs due review`)}
      </div>

      <div className="sc-no-grid">
        <Card title="Account Activity" subtitle="Daily account registrations over the last 30 days.">
          {loading ? (
            <Loading />
          ) : registrationTrend.length === 0 ? (
            <Empty>No account activity available.</Empty>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={registrationTrend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--chart-axis)" tickLine={false} axisLine={false} />
                  <YAxis stroke="var(--chart-axis)" tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" name="Registrations" stroke="var(--chart-primary)" strokeWidth={3} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card title="Engagement & Financial Signals" subtitle="Aggregated counts only — no individual student data.">
          <div className="sc-no-grid">
            {[
              ['Assessment attempts', academic.assessment_attempts],
              ['Projects created', academic.projects_created],
              ['Active groups', academic.groups],
              ['Active mentorships', academic.active_mentorships],
              ['Transactions', financial.transactions],
              ['Successful payments', financial.successful],
              ['Active subscriptions', financial.active_subscriptions],
              ['Auth events', security.auth_events],
              ['Rejected webhooks', security.rejected_webhooks],
              ['Rollout configs', operations.rollout_configs],
            ].map(([label, value]) => (
              <div key={label} className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
                <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">{label}</p>
                <p className="text-lg font-bold text-text-primary">{value ?? '—'}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="sc-no-grid">
        <Card title="Active Kill Switches" subtitle="Modules, features, regions and institutions currently disabled.">
          {killSwitches.length === 0 ? (
            <Empty>No active kill switches.</Empty>
          ) : (
            <Table head={['Target', 'Reason', 'Severity', 'Activated']} colSpan={4}>
              {killSwitches.map((s) => (
                <tr key={s.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono text-xs">{s.target_type} / {s.target_id}</td>
                  <td className="py-2 pr-3 text-text-secondary">{s.reason}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(s.severity)}>{s.severity}</Badge></td>
                  <td className="py-2 text-text-secondary font-mono text-xs">{s.activated_at}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>

        <Card title="Encryption Keys" subtitle="Rotation state of the active envelope-encryption keys.">
          {keyState.keys.length === 0 ? (
            <Empty>No encryption keys found.</Empty>
          ) : (
            <Table head={['Version', 'Provider', 'Status', 'Next rotation']} colSpan={4}>
              {keyState.keys.map((k) => (
                <tr key={k.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono">v{k.version}</td>
                  <td className="py-2 pr-3 text-text-secondary">{k.provider || '—'}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(k.status)}>{k.status}</Badge></td>
                  <td className="py-2 text-text-secondary font-mono text-xs">{k.next_rotation_at || '—'}</td>
                </tr>
              ))}
            </Table>
          )}
          {keyState.rotation_due.length > 0 && (
            <p className="mt-3 text-xs font-bold text-warning">
              {keyState.rotation_due.length} key(s) are due or approaching rotation.
            </p>
          )}
        </Card>
      </div>

      <Card title="Recent Security Incidents" subtitle="Latest incidents recorded by the administration module.">
        {incidents.length === 0 ? (
          <Empty>No incidents reported.</Empty>
        ) : (
          <Table head={['Title', 'Type', 'Severity', 'Status', 'Detected']} colSpan={5}>
            {incidents.map((inc) => (
              <tr key={inc.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{inc.title}</td>
                <td className="py-2 pr-3 text-text-secondary">{inc.type || inc.incident_type || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(inc.severity)}>{inc.severity}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary">{inc.status}</td>
                <td className="py-2 text-text-secondary font-mono text-xs">{inc.detected_at}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </div>
  );
}
