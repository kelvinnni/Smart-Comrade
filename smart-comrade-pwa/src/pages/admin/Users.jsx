import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listInvitations, createInvitation, suspendUser, reactivateUser, deleteUser,
} from '../../services/adminService';
import { Mail, Clock, AlertCircle, Shield, UserPlus } from 'lucide-react';

export default function UserManagement() {
  const [invitations, setInvitations] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);
  const [actionModal, setActionModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [actionType, setActionType] = useState('');

  const { register, handleSubmit, reset } = useForm({
    email: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '', notes: '',
    reason: '', confirm_email: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await listInvitations();
      setInvitations(res.data || []);
    } catch (e) {
      toast.error('Failed to load invitations');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const createInvite = async (data) => {
    try {
      await createInvitation(data);
      toast.success('Invitation sent');
      setModal(false);
      reset({ email: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '', notes: '', reason: '', confirm_email: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to send invitation');
    }
  };

  const suspend = async (id, reason) => {
    try {
      await suspendUser(id, { reason });
      toast.success('User suspended');
      setActionModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Suspend failed');
    }
  };

  const reactivate = async (id, reason) => {
    try {
      await reactivateUser(id, { reason });
      toast.success('User reactivated');
      setActionModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Reactivate failed');
    }
  };

  const delUser = async (id, reason, confirm) => {
    try {
      await deleteUser(id, { reason, confirm_email: confirm });
      toast.success('User deleted');
      setActionModal(false);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Delete failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">User Management</h2>
          <p className="text-text-secondary">Manage administrator invitations and user lifecycle.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ email: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '', notes: '', reason: '', confirm_email: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <UserPlus size={16} /> Invite Admin
        </button>
      </div>

      <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
        <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Admin Invitations</h3>
        {loading ? (
          <p className="text-text-secondary">Loading...</p>
        ) : invitations.length === 0 ? (
          <p className="text-text-secondary text-sm">No invitations found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Email</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Role</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Jurisdiction</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Expires</th>
                  <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Used</th>
                </tr>
              </thead>
              <tbody>
                {invitations.map((inv) => (
                  <tr key={inv.id} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                    <td className="py-2 text-text-primary">{inv.email}</td>
                    <td className="py-2 text-text-secondary">{inv.role_code}</td>
                    <td className="py-2 text-text-secondary">{inv.jurisdiction_type || '—'} / {inv.jurisdiction_id || '—'}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{inv.expires_at}</td>
                    <td className="py-2">{inv.is_used ? 'Yes' : 'No'}</td>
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
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Create Admin Invitation</h3>
            <form onSubmit={handleSubmit(createInvite)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Email</label>
                <input {...register('email')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Role Code</label>
                <input {...register('role_code')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="e.g. institution_admin" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Jurisdiction Type</label>
                <input {...register('jurisdiction_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" placeholder="e.g. institution" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Jurisdiction ID</label>
                <input {...register('jurisdiction_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Send Invitation</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {actionModal && selectedUser && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">{actionType === 'suspend' ? 'Suspend' : actionType === 'reactivate' ? 'Reactivate' : 'Delete'} User</h3>
            <p className="text-text-secondary text-sm mb-4">{selectedUser.email}</p>
            <form className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Reason</label>
                <input {...register('reason')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              {actionType === 'delete' && (
                <div>
                  <label className="block text-sm font-bold text-text-primary mb-1">Confirm Email</label>
                  <input {...register('confirm_email')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
                </div>
              )}
              <div className="flex gap-2">
                <button
                  onClick={() => {
                    if (actionType === 'suspend') suspend(selectedUser.id, register('reason').value);
                    else if (actionType === 'reactivate') reactivate(selectedUser.id, register('reason').value);
                    else delUser(selectedUser.id, register('reason').value, register('confirm_email').value);
                  }}
                  className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 transition-colors"
                >
                  {actionType === 'delete' ? 'Delete User' : actionType === 'suspend' ? 'Suspend' : 'Reactivate'}
                </button>
                <button type="button" onClick={() => setActionModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
