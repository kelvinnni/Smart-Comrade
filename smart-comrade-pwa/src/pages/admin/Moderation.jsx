import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  getModerationQueue, openModerationCase, decideModerationCase, appealModerationCase, decideModerationAppeal,
} from '../../services/adminService';
import { Mail, AlertCircle, Shield, Clock } from 'lucide-react';

export default function Moderation() {
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);
  const [caseModal, setCaseModal] = useState(false);
  const [selectedCase, setSelectedCase] = useState(null);

  const { register, handleSubmit, reset } = useForm({
    content_type: '', content_id: '', reason: '', evidence: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await getModerationQueue({ status: 'open' });
      setQueue(res.data || []);
    } catch (e) {
      toast.error('Failed to load moderation queue');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const openCase = async (data) => {
    try {
      const res = await openModerationCase(data);
      toast.success('Moderation case opened');
      setModal(false);
      reset({ content_type: '', content_id: '', reason: '', evidence: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to open case');
    }
  };

  const decide = async (caseId, action, reason) => {
    try {
      await decideModerationCase(caseId, { action, action_reason: reason });
      toast.success('Case decided');
      setCaseModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to decide');
    }
  };

  const appeal = async (caseId, reason) => {
    try {
      await appealModerationCase(caseId, { reason });
      toast.success('Appeal submitted');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Appeal failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Content Moderation</h2>
          <p className="text-text-secondary">Review reported content and moderate platform-wide.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ content_type: '', content_id: '', reason: '', evidence: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Mail size={16} /> Open Case
        </button>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Moderation Queue</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : queue.length === 0 ? (
          <p className="text-text-secondary text-sm">No open moderation cases.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Content Type</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Content ID</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Reason</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Created</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {queue.map((c) => (
                  <tr key={c.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary">{c.content_type}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{c.content_id}</td>
                    <td className="py-2 text-text-secondary">{c.reason}</td>
                    <td className="py-2">
                      <span className="px-2 py-1 rounded text-xs font-bold bg-brand-teal/10 text-brand-teal">{c.status}</span>
                    </td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{c.created_at}</td>
                    <td className="py-2">
                      <button
                        onClick={() => { setSelectedCase(c); setCaseModal(true); }}
                        className="text-brand-teal text-xs font-bold hover:underline"
                      >
                        Decide
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Open Moderation Case</h3>
            <form onSubmit={handleSubmit(openCase)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Content Type</label>
                <input {...register('content_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="e.g. message" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Content ID</label>
                <input {...register('content_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Reason</label>
                <input {...register('reason')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Open Case</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {caseModal && selectedCase && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Decide Case #{selectedCase.id}</h3>
            <p className="text-text-secondary text-sm mb-4">{selectedCase.reason}</p>
            <div className="space-y-3">
              <button
                onClick={() => decide(selectedCase.id, 'remove', window.prompt('Action reason:'))}
                className="w-full py-2.5 text-left text-error font-bold hover:bg-error/10 rounded-lg transition-colors"
              >
                <AlertCircle size={16} /> Remove Content
              </button>
              <button
                onClick={() => decide(selectedCase.id, 'warn', window.prompt('Action reason:'))}
                className="w-full py-2.5 text-left text-warning font-bold hover:bg-warning/10 rounded-lg transition-colors"
              >
                <Clock size={16} /> Warn User
              </button>
              <button
                onClick={() => decide(selectedCase.id, 'restrict', window.prompt('Action reason:'))}
                className="w-full py-2.5 text-left text-brand-teal font-bold hover:bg-brand-teal/10 rounded-lg transition-colors"
              >
                <Shield size={16} /> Restrict User
              </button>
              <button
                onClick={() => { setCaseModal(false); appeal(selectedCase.id, window.prompt('Appeal reason:')); }}
                className="w-full py-2.5 text-left text-text-secondary hover:bg-border rounded-lg transition-colors"
              >
                <Mail size={16} /> Submit Appeal
              </button>
              <button type="button" onClick={() => setCaseModal(false)} className="w-full py-2.5 text-left text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
