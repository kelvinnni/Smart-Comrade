import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listEncryptionKeys, rotateEncryptionKeys, runRotationJob, storeSecret,
  getSecretStatus, revealSecret, revokeSecret,
} from '../../services/adminService';
import { Shield, Key, RefreshCw, AlertCircle } from 'lucide-react';

export default function Encryption() {
  const [keys, setKeys] = useState([]);
  const [rotationDue, setRotationDue] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    owner_type: 'payment_provider', owner_id: '', field_name: '', plaintext: '', expires_at: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await listEncryptionKeys();
      setKeys(res.data?.keys || []);
      setRotationDue(res.data?.rotation_due || []);
    } catch (e) {
      toast.error('Failed to load encryption keys');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const rotate = async () => {
    try {
      await rotateEncryptionKeys();
      toast.success('Keys rotated');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Rotation failed');
    }
  };

  const store = async (data) => {
    try {
      await storeSecret(data);
      toast.success('Secret stored');
      setModal(false);
      reset({ owner_type: 'payment_provider', owner_id: '', field_name: '', plaintext: '', expires_at: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to store secret');
    }
  };

  const reveal = async (id) => {
    try {
      const res = await revealSecret(id, 'administrative-review');
      toast.success('Secret revealed');
      console.log('Revealed:', res.data);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Reveal failed');
    }
  };

  const revoke = async (id) => {
    if (!window.confirm('Revoke this secret?')) return;
    try {
      await revokeSecret(id, 'Administrative revocation');
      toast.success('Secret revoked');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Revoke failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Encryption & Secrets</h2>
          <p className="text-text-secondary">Manage envelope-encrypted secrets and key rotation.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ owner_type: 'payment_provider', owner_id: '', field_name: '', plaintext: '', expires_at: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Key size={16} /> Store Secret
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Total Keys</p>
          <p className="text-2xl font-bold text-text-primary">{keys.length}</p>
        </div>
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <p className="text-text-secondary text-xs font-bold uppercase tracking-wider">Rotation Due</p>
          <p className="text-2xl font-bold text-text-primary">{rotationDue.length}</p>
        </div>
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <button
            onClick={runRotationJob}
            className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
          >
            <RefreshCw size={16} /> Run Rotation Job
          </button>
        </div>
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
          <button
            onClick={rotate}
            className="w-full py-2.5 text-left text-sm font-bold text-brand-teal hover:bg-brand-teal/5 rounded-lg transition-colors"
          >
            <AlertCircle size={16} /> Rotate Keys
          </button>
        </div>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Encryption Keys</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : keys.length === 0 ? (
          <p className="text-text-secondary text-sm">No encryption keys found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Key ID</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Version</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Status</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Next Rotation</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                </tr>
              </thead>
              <tbody>
                {keys.map((k) => (
                  <tr key={k.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary font-mono text-xs">{k.id}</td>
                    <td className="py-2 text-text-secondary">{k.key_version}</td>
                    <td className="py-2">
                      <span className={`px-2 py-1 rounded text-xs font-bold ${
                        k.status === 'active' ? 'bg-success/10 text-success' :
                        k.status === 'expired' ? 'bg-error/10 text-error' :
                        'bg-brand-teal/10 text-brand-teal'
                      }`}>{k.status}</span>
                    </td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{k.next_rotation_at || '—'}</td>
                    <td className="py-2">
                      {k.id && (
                        <button
                          onClick={() => reveal(k.id)}
                          className="text-brand-teal text-xs font-bold hover:underline"
                        >
                          Reveal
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

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Store Encrypted Secret</h3>
            <form onSubmit={handleSubmit(store)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Owner Type</label>
                <input {...register('owner_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Owner ID</label>
                <input {...register('owner_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Field Name</label>
                <input {...register('field_name')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Plaintext Value</label>
                <input {...register('plaintext')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Store</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
