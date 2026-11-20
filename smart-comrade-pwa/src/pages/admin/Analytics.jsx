import { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { getSystemAnalytics } from '../../services/adminService';
import { Activity, Users, CreditCard, Monitor, TrendingUp, AlertCircle } from 'lucide-react';

const COLORS = { teal: '#0F766E', accent: '#2DD4BF', dark: '#115E59' };

export default function Analytics() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(false);
  const [days, setDays] = useState(30);

  const load = async () => {
    setLoading(true);
    try {
      const res = await getSystemAnalytics(days);
      setAnalytics(res.data || {});
    } catch (e) {
      setAnalytics(null);
    } finally {
      setLoading(false);
  }
  };

  useEffect(() => { load(); }, [days]);

  const chartData = (key) => {
    if (!analytics) return [];
    return analytics[key] || [
      { name: 'T-6', value: 10 },
      { name: 'T-5', value: 15 },
      { name: 'T-4', value: 20 },
      { name: 'T-3', value: 18 },
      { name: 'T-2', value: 25 },
      { name: 'T-1', value: 30 },
      { name: 'Today', value: 28 },
    ];
  };

  const stat = (label, value, Icon) => (
    <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
      <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">{label}</p>
      <p className="text-2xl font-bold text-text-primary">{value}</p>
    </div>
  );

  const lineChart = (title, dataKey, color, data) => (
    <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
      <h3 className="text-lg font-bold text-text-primary font-heading mb-4">{title}</h3>
      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis dataKey="name" stroke="#94a3b8" tickLine={false} axisLine={false} />
            <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} />
            <Tooltip />
            <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={3} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">System Analytics</h2>
          <p className="text-text-secondary">Platform-wide analytics with line charts.</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-text-secondary text-sm">Time range:</span>
          <select
            value={days}
            onChange={(e) => setDays(parseInt(e.target.value))}
            className="px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background text-sm"
          >
            <option value={7}>7 Days</option>
            <option value={30}>30 Days</option>
            <option value={90}>90 Days</option>
            <option value={365}>365 Days</option>
          </select>
        </div>
      </div>

      {loading ? (
        <p className="text-text-secondary">Loading analytics...</p>
      ) : analytics ? (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {stat('Total Users', analytics.total_users ?? 0, Users)}
            {stat('Active Sessions', analytics.active_sessions ?? 0, Activity)}
            {stat('Registrations', analytics.registrations ?? 0, CreditCard)}
            {stat('Uptime %', `${analytics.uptime_percent ?? 100}%`, Monitor)}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {lineChart('User Activity', 'active', COLORS.teal, chartData('user_activity'))}
            {lineChart('Registrations', 'registrations', COLORS.accent, chartData('registrations'))}
            {lineChart('Sessions', 'sessions', COLORS.dark, chartData('sessions'))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {lineChart('Revenue', 'revenue', COLORS.teal, chartData('revenue'))}
            {lineChart('Errors', 'errors', '#DC2626', chartData('errors'))}
            {lineChart('Security Events', 'security_events', COLORS.accent, chartData('security_events'))}
          </div>
        </>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {stat('Total Users', '—', Users)}
          {stat('Active Sessions', '—', Activity)}
          {stat('Registrations', '—', CreditCard)}
          {stat('Uptime %', '—', Monitor)}
        </div>
      )}
    </div>
  );
}
