import { useCallback, useEffect, useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listRoles, listPermissions, getUserRoles, getUserPermissions,
  assignUserRole, revokeUserRole,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { UserPlus, Trash2, Search } from 'lucide-react';

const JURISDICTIONS = ['platform', 'region', 'county', 'institution', 'school', 'group', 'self'];

export default function Roles() {
  const authorize = useStepUp();
  const [roles, setRoles] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [userId, setUserId] = useState('');
  const [inspectedId, setInspectedId] = useState('');
  const [userRoles, setUserRoles] = useState([]);
  const [effective, setEffective] = useState(null);
  const [assignOpen, setAssignOpen] = useState(false);
  const [revokeTarget, setRevokeTarget] = useState(null);
  const [revokeReason, setRevokeReason] = useState('');
  const [busy, setBusy] = useState(false);

  const assignForm = useForm({
    defaultValues: {
      user_id: '', role_code: '', jurisdiction_type: 'platform',
      jurisdiction_id: '', start_date: '', end_date: '', notes: '',
    },
  });

  const loadCatalogs = useCallback(async () => {
    setLoading(true);
    try {
      const [rRes, pRes] = await Promise.all([listRoles(), listPermissions()]);
      setRoles(rRes.data || []);
      setPermissions(pRes.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load role catalog');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadCatalogs(); }, [loadCatalogs]);

  const permissionsByCategory = useMemo(() => {
    return permissions.reduce((acc, p) => {
      const key = p.category || 'other';
      if (!acc[key]) acc[key] = [];
      acc[key].push(p);
      return acc;
    }, {});
  }, [permissions]);

  const inspect = async (id = userId) => {
    if (!id) {
      toast.error('Enter a user ID first');
      return;
    }
    setLoading(true);
    try {
      const [rRes, pRes] = await Promise.all([getUserRoles(id), getUserPermissions(id)]);
      setUserRoles(rRes.data || []);
      setEffective(pRes.data || null);
      setInspectedId(id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load user roles');
    } finally {
      setLoading(false);
    }
  };

  const assign = async (data) => {
    let token;
    try {
      token = await authorize('role.assign', 'Assigning a role');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        user_id: data.user_id,
        role_code: data.role_code,
        jurisdiction_type: data.jurisdiction_type,
      };
      if (data.jurisdiction_id) payload.jurisdiction_id = data.jurisdiction_id;
      if (data.start_date) payload.start_date = data.start_date;
      if (data.end_date) payload.end_date = data.end_date;
      if (data.notes) payload.notes = data.notes;
      await assignUserRole(payload, token);
      toast.success('Role assigned');
      setAssignOpen(false);
      assignForm.reset();
      if (inspectedId) inspect(inspectedId);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Role assignment failed');
    } finally {
      setBusy(false);
    }
  };

  const revoke = async () => {
    if (!revokeTarget) return;
    let token;
    try {
      token = await authorize('role.revoke', 'Revoking a role assignment');
    } catch {
      return;
    }
    setBusy(true);
    try {
      await revokeUserRole(revokeTarget.id, revokeReason || null, token);
      toast.success('Role assignment revoked');
      setRevokeTarget(null);
      setRevokeReason('');
      if (inspectedId) inspect(inspectedId);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Revoke failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Roles & Permissions"
        subtitle="Inspect the role catalog and manage a user's scoped assignments."
        actions={
          <button
            onClick={() => { assignForm.reset(); assignForm.setValue('user_id', inspectedId || ''); setAssignOpen(true); }}
            className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
          >
            <UserPlus size={16} /> Assign Role
          </button>
        }
      />

      <Card title="Inspect a User" subtitle="Load a user's active role assignments and effective permissions.">
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            value={userId}
            onChange={(e) => setUserId(e.target.value)}
            placeholder="User ID"
            className={inputClass}
          />
          <button
            onClick={() => inspect()}
            className="flex items-center justify-center gap-2 bg-brand-teal text-white px-4 py-2 font-bold rounded-lg hover:bg-brand-teal-dark whitespace-nowrap"
          >
            <Search size={16} /> Inspect
          </button>
        </div>

        {inspectedId && (
          <div className="mt-5 space-y-5">
            <div>
              <h4 className="text-sm font-bold text-text-secondary uppercase tracking-wider mb-2">
                Role Assignments
              </h4>
              {userRoles.length === 0 ? (
                <Empty>This user has no role assignments.</Empty>
              ) : (
                <Table head={['Role', 'Jurisdiction', 'Status', 'Window', 'Actions']} colSpan={5}>
                  {userRoles.map((r) => (
                    <tr key={r.id} className="border-b border-border/50">
                      <td className="py-2 pr-3 text-text-primary">
                        <span className="font-mono text-xs">{r.role_code}</span>
                        <span className="text-text-secondary"> — {r.role_name}</span>
                      </td>
                      <td className="py-2 pr-3 text-text-secondary text-xs">
                        {r.jurisdiction_type} / {r.jurisdiction_id || '—'}
                      </td>
                      <td className="py-2 pr-3"><Badge tone={statusTone(r.status)}>{r.status}</Badge></td>
                      <td className="py-2 pr-3 text-text-secondary font-mono text-xs">
                        {r.start_date || '—'} to {r.end_date || '—'}
                      </td>
                      <td className="py-2">
                        <button
                          onClick={() => { setRevokeTarget(r); setRevokeReason(''); }}
                          className="flex items-center gap-1 text-error text-xs font-bold hover:underline"
                        >
                          <Trash2 size={13} /> Revoke
                        </button>
                      </td>
                    </tr>
                  ))}
                </Table>
              )}
            </div>

            <div>
              <h4 className="text-sm font-bold text-text-secondary uppercase tracking-wider mb-2">
                Effective Permissions
              </h4>
              <p className="text-xs text-text-secondary mb-2">
                Roles: {effective?.roles?.join(', ') || 'none'}
              </p>
              {effective?.permissions?.length ? (
                <div className="flex flex-wrap gap-2">
                  {effective.permissions.map((p) => (
                    <span key={p} className="px-2 py-1 rounded bg-brand-teal/10 text-brand-teal text-xs font-mono">
                      {p}
                    </span>
                  ))}
                </div>
              ) : (
                <Empty>No effective permissions resolved.</Empty>
              )}
            </div>
          </div>
        )}
      </Card>

      <div className="sc-no-grid">
        <Card title="Role Catalog" subtitle="Roles available for assignment.">
          {loading ? (
            <Loading />
          ) : roles.length === 0 ? (
            <Empty>No roles found.</Empty>
          ) : (
            <Table head={['Code', 'Name', 'Level', 'System']} colSpan={4}>
              {roles.map((r) => (
                <tr key={r.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono text-xs">{r.code}</td>
                  <td className="py-2 pr-3 text-text-secondary">{r.name}</td>
                  <td className="py-2 pr-3 text-text-secondary">{r.level}</td>
                  <td className="py-2">
                    <Badge tone={r.is_system ? 'neutral' : 'teal'}>{r.is_system ? 'system' : 'custom'}</Badge>
                  </td>
                </tr>
              ))}
            </Table>
          )}
        </Card>

        <Card title="Permission Catalog" subtitle="Permissions grouped by category.">
          {Object.keys(permissionsByCategory).length === 0 ? (
            <Empty>No permissions found.</Empty>
          ) : (
            <div className="space-y-4 max-h-[28rem] overflow-y-auto pr-1">
              {Object.entries(permissionsByCategory).map(([category, items]) => (
                <div key={category}>
                  <p className="text-xs font-bold text-text-secondary uppercase tracking-wider mb-2">{category}</p>
                  <div className="flex flex-wrap gap-2">
                    {items.map((p) => (
                      <span
                        key={p.id}
                        title={p.description || p.name}
                        className="px-2 py-1 rounded bg-brand-teal/5 border border-brand-teal/10 text-text-primary text-xs font-mono"
                      >
                        {p.code}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {assignOpen && (
        <Modal title="Assign Role" subtitle="The assignment is audited and requires step-up authentication." onClose={() => setAssignOpen(false)}>
          <form onSubmit={assignForm.handleSubmit(assign)} className="space-y-3">
            <Field label="User ID">
              <input {...assignForm.register('user_id')} className={inputClass} required />
            </Field>
            <Field label="Role">
              <select {...assignForm.register('role_code')} className={inputClass} required>
                <option value="">Select a role</option>
                {roles.map((r) => <option key={r.id} value={r.code}>{r.code} — {r.name}</option>)}
              </select>
            </Field>
            <Field label="Jurisdiction Type">
              <select {...assignForm.register('jurisdiction_type')} className={inputClass}>
                {JURISDICTIONS.map((j) => <option key={j} value={j}>{j}</option>)}
              </select>
            </Field>
            <Field label="Jurisdiction ID" hint="Leave empty for platform-wide or self-scoped roles.">
              <input {...assignForm.register('jurisdiction_id')} className={inputClass} />
            </Field>
            <div className="sc-no-grid">
              <Field label="Start Date">
                <input type="datetime-local" {...assignForm.register('start_date')} className={inputClass} />
              </Field>
              <Field label="End Date">
                <input type="datetime-local" {...assignForm.register('end_date')} className={inputClass} />
              </Field>
            </div>
            <Field label="Notes">
              <textarea {...assignForm.register('notes')} className={inputClass} rows={2} />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Assigning…' : 'Authorise & Assign'}
              </button>
              <button type="button" onClick={() => setAssignOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {revokeTarget && (
        <Modal title="Revoke Role Assignment" subtitle={`${revokeTarget.role_code} on ${revokeTarget.jurisdiction_type}`} onClose={() => setRevokeTarget(null)}>
          <div className="space-y-3">
            <Field label="Reason" hint="Recorded in the audit log.">
              <textarea value={revokeReason} onChange={(e) => setRevokeReason(e.target.value)} className={inputClass} rows={2} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} onClick={revoke} className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60">
                {busy ? 'Revoking…' : 'Authorise & Revoke'}
              </button>
              <button type="button" onClick={() => setRevokeTarget(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
