import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listInvitations, createInvitation, suspendUser, reactivateUser, deleteUser,
  listRegisteredExternalUsers,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty,
} from '../../components/admin/AdminUI';
import { UserPlus, ShieldAlert } from 'lucide-react';

const ACTIONS = [
  { value: 'suspend', label: 'Suspend user', scope: 'user.suspend' },
  { value: 'reactivate', label: 'Reactivate user', scope: 'user.reactivate' },
  { value: 'delete', label: 'Permanently delete user', scope: 'user.delete' },
];

export default function Users() {
  const authorize = useStepUp();
  const [invitations, setInvitations] = useState([]);
  const [externalUsers, setExternalUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [actionOpen, setActionOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const inviteForm = useForm({
    defaultValues: {
      email: '', role_code: '', jurisdiction_type: 'institution',
      jurisdiction_id: '', notes: '',
    },
  });
  const actionForm = useForm({
    defaultValues: { user_id: '', action: 'suspend', reason: '', confirm_email: '' },
  });
  const selectedAction = actionForm.watch('action');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listInvitations();
      setInvitations(res.data || []);
      const externalRes = await listRegisteredExternalUsers();
      setExternalUsers(externalRes.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load invitations');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const sendInvite = async (data) => {
    let token;
    try {
      token = await authorize('admin.invite', 'Creating an administrator invitation');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const payload = {
        email: data.email,
        role_code: data.role_code,
        jurisdiction_type: data.jurisdiction_type,
        jurisdiction_id: data.jurisdiction_id || null,
        notes: data.notes || null,
      };
      await createInvitation(payload, token);
      toast.success('Invitation sent');
      setInviteOpen(false);
      inviteForm.reset();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to send invitation');
    } finally {
      setBusy(false);
    }
  };

  const applyAction = async (data) => {
    const chosen = ACTIONS.find((a) => a.value === data.action);
    let token;
    try {
      token = await authorize(chosen.scope, chosen.label);
    } catch {
      return;
    }
    setBusy(true);
    try {
      if (data.action === 'suspend') {
        await suspendUser(data.user_id, { reason: data.reason || null }, token);
        toast.success('User suspended');
      } else if (data.action === 'reactivate') {
        await reactivateUser(data.user_id, { reason: data.reason || null }, token);
        toast.success('User reactivated');
      } else {
        await deleteUser(
          data.user_id,
          { reason: data.reason, confirm_email: data.confirm_email },
          token,
        );
        toast.success('User permanently deleted');
      }
      setActionOpen(false);
      actionForm.reset();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'User action failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Users & Invitations"
        subtitle="Administrator provisioning and user lifecycle actions. All actions are audited."
        actions={
          <>
            <button
              onClick={() => {
                actionForm.reset({ user_id: '', action: 'suspend', reason: '', confirm_email: '' });
                setActionOpen(true);
              }}
              className="flex items-center gap-2 border border-error/30 text-error px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-error/10"
            >
              <ShieldAlert size={16} /> User Lifecycle Action
            </button>
            <button
              onClick={() => { inviteForm.reset(); setInviteOpen(true); }}
              className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
            >
              <UserPlus size={16} /> Invite Administrator
            </button>
          </>
        }
      />

      <div id="external-users">
      <Card
        title="Administrator Invitations"
        subtitle="Invitations are single-use and expire automatically."
        actions={
          <button onClick={load} className="text-xs font-bold text-brand-teal hover:underline">
            Refresh
          </button>
        }
      >
        {loading ? (
          <Loading />
        ) : invitations.length === 0 ? (
          <Empty>No invitations found.</Empty>
        ) : (
          <Table head={['Email', 'Role', 'Jurisdiction', 'Expires', 'Used']} colSpan={5}>
            {invitations.map((inv) => (
              <tr key={inv.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{inv.email}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{inv.role_code}</td>
                <td className="py-2 pr-3 text-text-secondary">
                  {inv.jurisdiction_type || '—'} / {inv.jurisdiction_id || '—'}
                </td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{inv.expires_at}</td>
                <td className="py-2">
                  <Badge tone={inv.is_used ? 'success' : 'warning'}>{inv.is_used ? 'Yes' : 'No'}</Badge>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
      </div>

      <Card
        title="Mentors & External Users"
        subtitle="Registered external accounts are active immediately and have view-only access."
        actions={
          <button onClick={load} className="text-xs font-bold text-brand-teal hover:underline">
            Refresh
          </button>
        }
      >
        {loading ? (
          <Loading />
        ) : externalUsers.length === 0 ? (
          <Empty>No mentors or external users are registered.</Empty>
        ) : (
          <Table head={['Name', 'Email', 'Type', 'Status', 'Registered']} colSpan={5}>
            {externalUsers.map((account) => (
              <tr key={account.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">
                  {account.first_name} {account.last_name}
                </td>
                <td className="py-2 pr-3 text-text-secondary">{account.email}</td>
                <td className="py-2 pr-3 text-text-secondary capitalize">
                  {account.external_subtype || 'External'}
                </td>
                <td className="py-2 pr-3">
                  <Badge tone={account.account_status === 'active' ? 'success' : 'warning'}>
                    {account.account_status}
                  </Badge>
                </td>
                <td className="py-2 text-text-secondary font-mono text-xs">
                  {account.created_at ? new Date(account.created_at).toLocaleString() : '—'}
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      <Card title="User Lifecycle" subtitle="Suspension, reactivation and permanent deletion are scoped, step-up-protected actions.">
        <p className="text-sm text-text-secondary">
          The administration API addresses users by their user ID; enter the exact ID of the account
          you are acting on. Every action is written to the immutable admin audit log.
        </p>
      </Card>

      {inviteOpen && (
        <Modal
          title="Create Admin Invitation"
          subtitle="The invited administrator receives an activation link."
          onClose={() => setInviteOpen(false)}
        >
          <form onSubmit={inviteForm.handleSubmit(sendInvite)} className="space-y-3">
            <Field label="Email">
              <input type="email" {...inviteForm.register('email')} className={inputClass} required />
            </Field>
            <Field label="Role Code" hint="For example institution_admin or county_admin.">
              <input {...inviteForm.register('role_code')} className={inputClass} required />
            </Field>
            <Field label="Jurisdiction Type" hint="platform, region, county, institution or school.">
              <select {...inviteForm.register('jurisdiction_type')} className={inputClass}>
                {['platform', 'region', 'county', 'institution', 'school'].map((j) => (
                  <option key={j} value={j}>{j}</option>
                ))}
              </select>
            </Field>
            <Field label="Jurisdiction ID" hint="Required unless the jurisdiction is platform-wide.">
              <input {...inviteForm.register('jurisdiction_id')} className={inputClass} />
            </Field>
            <Field label="Notes">
              <textarea {...inviteForm.register('notes')} className={inputClass} rows={2} />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Sending…' : 'Send Invitation'}
              </button>
              <button type="button" onClick={() => setInviteOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}

      {actionOpen && (
        <Modal
          title="User Lifecycle Action"
          subtitle="The reason is recorded in the audit log."
          onClose={() => setActionOpen(false)}
        >
          <form onSubmit={actionForm.handleSubmit(applyAction)} className="space-y-3">
            <Field label="User ID">
              <input {...actionForm.register('user_id')} className={inputClass} required />
            </Field>
            <Field label="Action">
              <select {...actionForm.register('action')} className={inputClass}>
                {ACTIONS.map((a) => <option key={a.value} value={a.value}>{a.label}</option>)}
              </select>
            </Field>
            <Field label="Reason" hint={selectedAction === 'delete' ? 'At least 10 characters.' : 'Optional but audited.'}>
              <textarea
                {...actionForm.register('reason', {
                  required: selectedAction === 'delete' ? 'A deletion reason is required.' : false,
                  minLength: selectedAction === 'delete' ? { value: 10, message: 'Use at least 10 characters.' } : undefined,
                })}
                className={inputClass}
                rows={2}
                required={selectedAction === 'delete'}
              />
            </Field>
            {selectedAction === 'delete' && (
              <Field label="Confirm Email" hint="Must exactly match the target account's email.">
                <input type="email" {...actionForm.register('confirm_email', { required: true })} className={inputClass} required />
              </Field>
            )}
            {actionForm.formState.errors.reason && (
              <p className="text-xs text-error">{actionForm.formState.errors.reason.message}</p>
            )}
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60">
                {busy ? 'Applying…' : 'Authorise & Apply'}
              </button>
              <button type="button" onClick={() => setActionOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
