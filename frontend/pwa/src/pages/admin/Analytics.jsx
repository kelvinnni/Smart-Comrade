import { useCallback, useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { getSystemAnalytics } from '../../services/adminService';
import { PageHeader, Card, Loading, Empty } from '../../components/admin/AdminUI';
import { RefreshCw } from 'lucide-react';
import { toast } from 'react-hot-toast';

const WINDOWS = [7, 30, 90, 365];

export default function Analytics() {
  const [analytics, setAnalytics] = useState(null);
  const [days, setDays] = useState(30);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getSystemAnalytics(days);
      setAnalytics(res.data || null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load analytics');
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => { load(); }, [load]);

  const users = analytics?.users || {};
  const academic = analytics?.academic || {};
  const financial = analytics?.financial || {};
  const security = analytics?.security || {};
  const operations = analytics?.operations || {};

  const trends = analytics?.trends || {};

  const group = (title, rows, note) => (
    <Card title={title} subtitle={note}>
      <div className="sc-no-grid">
        {rows.map(([label, value]) => (
          <div key={label} className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
            <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">{label}</p>
            <p className="text-xl font-bold text-text-primary">{value === null || value === undefined ? '—' : value}</p>
          </div>
        ))}
      </div>
    </Card>
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Analytics"
        subtitle="Aggregated operational, academic, financial and security metrics."
        actions={
          <>
            <select
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="px-3 py-2 border border-border rounded-lg text-sm font-bold bg-background"
            >
              {WINDOWS.map((d) => <option key={d} value={d}>Last {d} days</option>)}
            </select>
            <button
              onClick={load}
              className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5"
            >
              <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
            </button>
          </>
        }
      />

      {loading ? (
        <Loading label="Loading analytics…" />
      ) : !analytics ? (
        <Empty>No analytics available for this window.</Empty>
      ) : (
        <>
          {group('Users', [
            ['Total', users.total],
            ['New in window', users.new],
            ['Active', users.active],
            ['Suspended', users.suspended],
          ], `Window: last ${analytics.window_days} days.`)}
          {group('Academic Engagement', [
            ['Assessment attempts', academic.assessment_attempts],
            ['Projects created', academic.projects_created],
            ['Projects completed', academic.projects_completed],
            ['Groups', academic.groups],
            ['Active mentorships', academic.active_mentorships],
            ['Events', academic.events],
          ])}
          {group('Financial', [
            ['Transactions', financial.transactions],
            ['Successful', financial.successful],
            ['Active subscriptions', financial.active_subscriptions],
          ])}
          {group('Security', [
            ['Auth events', security.auth_events],
            ['Failed logins', security.failed_logins],
            ['Open incidents', security.incidents_open],
            ['Rejected webhooks', security.rejected_webhooks],
          ])}
          {group('Operations', [
            ['Active kill switches', operations.active_kill_switches],
            ['Rollout configs', operations.rollout_configs],
            ['Active fee schedules', operations.fee_schedules_active],
            ['Configs due review', operations.configs_due_review],
          ])}

          <Card title="New Account Activity" subtitle="Daily account registrations during this period.">
            {trends.registrations?.length ? (
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trends.registrations}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                    <XAxis dataKey="date" stroke="var(--chart-axis)" tickLine={false} axisLine={false} />
                    <YAxis stroke="var(--chart-axis)" tickLine={false} axisLine={false} allowDecimals={false} />
                    <Tooltip contentStyle={{ background: 'var(--chart-surface)', borderColor: 'var(--chart-grid)' }} />
                    <Line type="monotone" dataKey="count" name="Registrations" stroke="var(--chart-primary)" strokeWidth={3} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            ) : <Empty>No daily registration activity for this period.</Empty>}
          </Card>

          <div className="sc-no-grid">
            <Card title="Payment Activity" subtitle="Daily transaction volume and successful payments.">
              {trends.payments?.length ? <div className="h-72 w-full"><ResponsiveContainer width="100%" height="100%">
                <LineChart data={trends.payments}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--chart-axis)" tickLine={false} axisLine={false} /><YAxis stroke="var(--chart-axis)" tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: 'var(--chart-surface)', borderColor: 'var(--chart-grid)' }} />
                  <Line type="monotone" dataKey="transactions" name="Transactions" stroke="var(--chart-primary)" strokeWidth={3} dot={false} />
                  <Line type="monotone" dataKey="successful" name="Successful payments" stroke="var(--chart-secondary)" strokeWidth={2} dot={false} />
                </LineChart></ResponsiveContainer></div> : <Empty>No payment activity for this period.</Empty>}
            </Card>
            <Card title="Webhook Activity" subtitle="Daily received webhook events and rejected signatures.">
              {trends.webhooks?.length ? <div className="h-72 w-full"><ResponsiveContainer width="100%" height="100%">
                <LineChart data={trends.webhooks}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} />
                  <XAxis dataKey="date" stroke="var(--chart-axis)" tickLine={false} axisLine={false} /><YAxis stroke="var(--chart-axis)" tickLine={false} axisLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={{ background: 'var(--chart-surface)', borderColor: 'var(--chart-grid)' }} />
                  <Line type="monotone" dataKey="calls" name="Webhook calls" stroke="var(--chart-primary)" strokeWidth={3} dot={false} />
                  <Line type="monotone" dataKey="rejected" name="Rejected" stroke="var(--chart-tertiary)" strokeWidth={2} dot={false} />
                </LineChart></ResponsiveContainer></div> : <Empty>No webhook activity for this period.</Empty>}
            </Card>
          </div>

          <Card title="Regional Financial Contribution" subtitle="Successful payments linked to a user institution, grouped by region and currency.">
            {trends.regional_financial?.length ? <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-text-secondary"><th className="py-2">Region</th><th>Currency</th><th>Transactions</th><th>Contribution</th></tr></thead><tbody>
              {trends.regional_financial.map((row) => <tr key={`${row.region}-${row.currency}`} className="border-t border-border"><td className="py-2 text-text-primary">{row.region}</td><td>{row.currency}</td><td>{row.transactions}</td><td>{row.contribution.toLocaleString()}</td></tr>)}
            </tbody></table></div> : <Empty>No regional payment data linked to institutions.</Empty>}
          </Card>

          <Card title="API Request Analytics" subtitle="Traffic, response codes, common routes and average response time.">
            {trends.api_calls?.available ? <>
              <p className="mb-3 text-sm text-text-secondary">Counts cover this backend worker since it started. They reset when it restarts and are not combined across workers.</p>
              <div className="sc-no-grid mb-4">
                {[['Total calls', trends.api_calls.total], ['Average latency', `${trends.api_calls.average_latency_ms} ms`], ['HTTP methods', Object.keys(trends.api_calls.by_method || {}).length], ['Routes', Object.keys(trends.api_calls.by_route || {}).length]].map(([label, value]) => <div key={label} className="rounded-lg border border-border bg-brand-teal/5 p-3"><p className="text-xs text-text-secondary">{label}</p><p className="text-lg font-bold text-text-primary">{value}</p></div>)}
              </div>
              <div className="sc-no-grid">
                <div className="h-64"><ResponsiveContainer width="100%" height="100%"><LineChart data={trends.api_calls.per_minute}><CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="date" stroke="var(--chart-axis)" tickLine={false} axisLine={false} /><YAxis stroke="var(--chart-axis)" allowDecimals={false} /><Tooltip contentStyle={{ background: 'var(--chart-surface)', borderColor: 'var(--chart-grid)' }} /><Line type="monotone" dataKey="calls" name="API calls" stroke="var(--chart-primary)" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div>
                <div className="max-h-64 overflow-auto"><table className="w-full text-sm"><thead><tr className="text-left text-text-secondary"><th className="py-2">Response code</th><th>Calls</th></tr></thead><tbody>{Object.entries(trends.api_calls.by_status || {}).sort(([a], [b]) => a.localeCompare(b)).map(([status, count]) => <tr key={status} className="border-t border-border"><td className="py-2">{status}</td><td>{count}</td></tr>)}</tbody></table></div>
              </div>
              <div className="mt-4 max-h-64 overflow-auto"><table className="w-full text-sm"><thead><tr className="text-left text-text-secondary"><th className="py-2">API route</th><th>Calls</th></tr></thead><tbody>{Object.entries(trends.api_calls.by_route || {}).sort(([, a], [, b]) => b - a).slice(0, 20).map(([route, count]) => <tr key={route} className="border-t border-border"><td className="py-2 font-mono text-xs">{route}</td><td>{count}</td></tr>)}</tbody></table></div>
            </> : <p className="text-sm text-text-secondary">API request metrics are unavailable.</p>}
          </Card>

          {analytics.privacy_note && (
            <p className="text-xs text-text-secondary">{analytics.privacy_note}</p>
          )}
        </>
      )}
    </div>
  );
}
