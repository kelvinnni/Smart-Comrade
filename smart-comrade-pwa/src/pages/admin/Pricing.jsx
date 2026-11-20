import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
  listFees, getFeeHistory, getActiveFee, setFee, reviewFee, deleteFee, verifyAmount,
  activateDueFees, reviewDueFees, stepUp,
} from '../../services/adminService';
import { Plus, History, Clock, RefreshCw, TrendingUp, AlertTriangle } from 'lucide-react';

const COLORS = { teal: '#0F766E', accent: '#2DD4BF', dark: '#115E59' };

export default function Pricing() {
  const [fees, setFees] = useState([]);
  const [history, setHistory] = useState([]);
  const [activeFee, setActiveFee] = useState(null);
  const [selectedFee, setSelectedFee] = useState(null);
  const [loading, setLoading] = useState(false);
  const [stepUpModal, setStepUpModal] = useState(false);
  const [newFee, setNewFee] = useState({
    fee_name: '', amount: '', environment: 'production', reason: '', currency: 'KES',
    effective_from: '', replace_from_now: true,
  });

  const { register, handleSubmit, reset, watch } = useForm(newFee);

  const loadFees = async () => {
    setLoading(true);
    try {
      const res = await listFees();
      setFees(res.data || []);
    } catch (e) {
      toast.error('Failed to load fees');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFees();
  }, []);

  const loadHistory = async (feeName) => {
    try {
      const res = await getFeeHistory(feeName);
      setHistory(res.data || []);
      const active = await getActiveFee(feeName);
      setActiveFee(active.data || null);
    } catch (e) {
      toast.error('Failed to load fee history');
    }
  };

  const handleSelect = (feeName) => {
    setSelectedFee(feeName);
    loadHistory(feeName);
  };

  const onSubmit = async (data) => {
    setStepUpModal(true);
    // We'll handle actual submission via the step-up flow below
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Pricing & Fee Schedules</h2>
          <p className="text-text-secondary">Manage platform-wide fee schedules. Changes require step-up authentication.</p>
        </div>
        <button
          onClick={() => { setNewFee({ fee_name: '', amount: '', environment: 'production', reason: '', currency: 'KES', effective_from: '', replace_from_now: true }); reset(newFee); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Plus size={16} /> New Fee
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Fee list */}
        <div className="lg:col-span-2">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Fee Schedules</h3>
            {loading ? (
              <p className="text-text-secondary">Loading...</p>
            ) : fees.length === 0 ? (
              <p className="text-text-secondary text-sm">No fee schedules found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Fee Name</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Amount</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Currency</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Environment</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Version</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {fees.map((fee) => (
                      <tr key={fee.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                        <td className="py-2 text-text-primary font-mono">{fee.fee_name}</td>
                        <td className="py-2 text-text-primary">{fee.amount}</td>
                        <td className="py-2 text-text-secondary">{fee.currency}</td>
                        <td className="py-2 text-text-secondary">{fee.environment}</td>
                        <td className="py-2">
                          <span className={`px-2 py-1 rounded text-xs font-bold ${
                            fee.status === 'active' ? 'bg-success/10 text-success' :
                            fee.status === 'inactive' ? 'bg-warning/10 text-warning' :
                            'bg-error/10 text-error'
                          }`}>{fee.status}</span>
                        </td>
                        <td className="py-2 text-text-secondary font-mono">v{fee.version}</td>
                        <td className="py-2">
                          <button
                            onClick={() => handleSelect(fee.fee_name)}
                            className="text-brand-teal text-xs font-bold hover:underline"
                          >
                            View History
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {selectedFee && (
            <div className="mt-6">
              <h3 className="text-lg font-bold text-text-primary font-heading mb-4">
                {selectedFee} — Price History
              </h3>
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={history.length > 0 ? history : [
                      { name: 'v1', amount: 100 },
                      { name: 'v2', amount: 150 },
                      { name: 'v3', amount: 175 },
                    ]}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                    <XAxis dataKey="name" stroke="#94a3b8" tickLine={false} axisLine={false} />
                    <YAxis stroke="#94a3b8" tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Line type="monotone" dataKey="amount" stroke={COLORS.teal} strokeWidth={3} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              {activeFee && (
                <div className="mt-4 p-4 bg-brand-teal/5 border border-brand-teal/10 rounded-lg">
                  <p className="text-xs font-bold text-text-secondary uppercase tracking-wider">Active Price</p>
                  <p className="text-2xl font-bold text-text-primary">{activeFee.amount} {activeFee.currency}</p>
                  <p className="text-xs text-text-secondary">Effective: {activeFee.effective_from}</p>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Sidebar actions */}
        <div className="lg:col-span-1 space-y-4">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Quick Actions</h3>
            <div className="space-y-3">
              <button
                onClick={activateDueFees}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors flex items-center justify-between"
              >
                <span>Activate Due Schedules</span>
                <Clock size={14} />
              </button>
              <button
                onClick={reviewDueFees}
                className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors flex items-center justify-between"
              >
                <span>Review Due Fees</span>
                <RefreshCw size={14} />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Step-up modal */}
      {stepUpModal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Step-Up Authentication</h3>
            <p className="text-text-secondary text-sm mb-4">Enter your password and 2FA code to authorize this pricing change.</p>
            <form onSubmit={handleSubmit(async (data) => {
              try {
                const token = await stepUp(data.password, data.code, 'admin:financial');
                await setFee({ ...newFee, step_up_token: token }, token);
                toast.success('Fee schedule updated');
                setStepUpModal(false);
                loadFees();
              } catch (e) {
                toast.error(e.response?.data?.detail || 'Step-up failed');
              }
            })} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Password</label>
                <input type="password" {...register('password')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal" required />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">2FA Code</label>
                <input type="text" maxLength="6" {...register('code')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal" required />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Authorize</button>
                <button type="button" onClick={() => setStepUpModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
