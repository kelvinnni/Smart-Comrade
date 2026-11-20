import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { listConfigs, getConfig, setConfig } from '../../services/adminService';
import { Settings, Clock, AlertCircle } from 'lucide-react';

export default function SystemConfig() {
  const [configs, setConfigs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [editKey, setEditKey] = useState(null);

  const { register, handleSubmit, reset } = useForm({ value: '', reason: '' });

  const load = async () => {
    setLoading(true);
    try {
      const res = await listConfigs();
      setConfigs(res.data || []);
    } catch (e) {
      toast.error('Failed to load configs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const update = async (key, data) => {
    try {
      await setConfig(key, data.value, data.reason);
      toast.success('Config updated');
      setEditKey(null);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Update failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">System Configuration</h2>
          <p className="text-text-secondary">Manage platform-wide settings stored as key-value pairs.</p>
        </div>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Configuration Settings</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : configs.length === 0 ? (
          <p className="text-text-secondary text-sm">No configuration settings found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Key</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Value</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {configs.map((c) => (
                  <tr key={c.key} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono">{c.key}</td>
                    <td className="py-2 text-text-secondary">{c.value}</td>
                    <td className="py-2">
                      {editKey === c.key ? (
                        <form onSubmit={(e) => { e.preventDefault(); update(c.key, { value: register('value').value, reason: register('reason').value }); }} className="flex gap-1">
                          <input {...register('value', { key: c.key })} className="px-2 py-1 border border-border rounded text-sm bg-background" defaultValue={c.value} />
                          <input {...register('reason', { key: c.key })} className="px-2 py-1 border border-border rounded text-sm bg-background" placeholder="Reason" required />
                          <button type="submit" className="px-2 py-1 bg-brand-teal text-white rounded text-xs hover:bg-brand-teal-dark">Save</button>
                          <button type="button" onClick={() => setEditKey(null)} className="px-2 py-1 text-text-secondary hover:bg-border rounded text-xs">Cancel</button>
                        </form>
                      ) : (
                        <button
                          onClick={() => setEditKey(c.key)}
                          className="text-brand-teal text-xs font-bold hover:underline"
                        >
                          Edit
                        </button>
                      )}
                    </td>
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
