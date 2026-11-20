import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listRoles, listPermissions, getUserRoles, getUserPermissions, assignUserRole, revokeUserRole,
} from '../../services/adminService';
import { PieChart, Shield, Users, Key } from 'lucide-react';

export default function Roles() {
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modal, setModal] = useState(false);

  const { register, handleSubmit, reset } = useForm({
    user_id: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '',
    start_date: '', end_date: '', notes: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [rRes, pRes] = await Promise.all([listRoles(), listPermissions()]);
      setRoles(rRes.data || []);
      setPermissions(pRes.data || []);
    } catch (e) {
      toast.error('Failed to load roles/permissions');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const assign = async (data) => {
    try {
      await assignUserRole(data);
      toast.success('Role assigned');
      setModal(false);
      reset({ user_id: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '', start_date: '', end_date: '', notes: '' });
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Assignment failed');
    }
  };

  const viewUserRoles = async (userId) => {
    try {
      const [rRes, pRes] = await Promise.all([getUserRoles(userId), getUserPermissions(userId)]);
      toast.success(`Roles: ${rRes.data?.length || 0}, Permissions: ${pRes.data?.permissions?.length || 0}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load user roles');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-text-primary font-heading">Roles & Permissions</h2>
          <p className="text-text-secondary">Define roles, assign permissions, and manage role assignments.</p>
        </div>
        <button
          onClick={() => { setModal(true); reset({ user_id: '', role_code: '', jurisdiction_type: '', jurisdiction_id: '', start_date: '', end_date: '', notes: '' }); }}
          className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark transition-colors"
        >
          <Users size={16} /> Assign Role
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="lg:col-span-2">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Available Roles</h3>
            {loading ? (
              <p className="text-text-secondary">Loading...</p>
            ) : roles.length === 0 ? (
              <p className="text-text-secondary text-sm">No roles found.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm border-collapse">
                  <thead>
                    <tr className="border-b border-border">
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Role Code</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Name</th>
                      <th className="pb-2 text-text-secondary font-bold text-xs uppercase">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roles.map((r) => (
                      <tr key={r.id || r.role_code} className="border-b border-border/50 hover:bg-brand-teal/5 transition-colors">
                        <td className="py-2 text-text-primary font-mono">{r.role_code}</td>
                        <td className="py-2 text-text-secondary">{r.name}</td>
                        <td className="py-2">
                          <button
                            onClick={() => viewUserRoles(r.id || r.role_code)}
                            className="text-brand-teal text-xs font-bold hover:underline"
                          >
                            View Users
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-1">
          <div className="bg-surface border border-brand-teal/10 rounded-xl p-5">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Permissions</h3>
            {permissions.length > 0 ? (
              <div className="space-y-2">
                {permissions.map((p) => (
                  <div key={p.id || p.code} className="px-3 py-2 bg-brand-teal/5 border border-brand-teal/10 rounded text-sm">
                    <span className="font-bold text-text-primary">{p.code || p.name}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-text-secondary text-sm">No permissions found.</p>
            )}
          </div>
        </div>
      </div>

      {modal && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center">
          <div className="bg-surface p-6 rounded-xl w-full max-w-md border border-brand-teal/20">
            <h3 className="text-lg font-bold text-text-primary font-heading mb-4">Assign Role to User</h3>
            <form onSubmit={handleSubmit(assign)} className="space-y-3">
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">User ID</label>
                <input {...register('user_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Role Code</label>
                <input {...register('role_code')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" required />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Jurisdiction Type</label>
                <input {...register('jurisdiction_type')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div>
                <label className="block text-sm font-bold text-text-primary mb-1">Jurisdiction ID</label>
                <input {...register('jurisdiction_id')} className="w-full px-3 py-2 border border-border rounded-lg focus:ring-2 focus:ring-brand-teal bg-background" />
              </div>
              <div className="flex gap-2">
                <button type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">Assign</button>
                <button type="button" onClick={() => setModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
