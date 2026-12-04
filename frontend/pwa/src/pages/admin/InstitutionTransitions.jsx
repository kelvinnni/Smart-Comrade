import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listInstitutions, listMainCampuses, transitionInstitution, listInstitutionTransitions,
  listTransitionRequests, approveTransitionRequest, rejectTransitionRequest,
  withdrawTransitionRequest,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Play, RefreshCw } from 'lucide-react';

const TYPES = ['UNIVERSITY', 'UNIVERSITY_COLLEGE', 'COLLEGE', 'POLYTECHNIC', 'TVET', 'TECHNICAL_INSTITUTE', 'KMTC', 'TTC', 'OTHER'];
const ROLES = ['main', 'branch'];

export default function InstitutionTransitions() {
  const [institutions, setInstitutions] = useState([]);
  const [mainCampuses, setMainCampuses] = useState([]);
  const [selectedInst, setSelectedInst] = useState(null);
  const [transitions, setTransitions] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notes, setNotes] = useState({});

  const form = useForm({
    defaultValues: {
      new_campus_role: '', new_type: '', new_parent_institution_id: '', reason: '', reference: '',
    },
  });

  useEffect(() => {
    (async () => {
      try {
        const [iRes, mRes] = await Promise.all([listInstitutions(), listMainCampuses()]);
        setInstitutions(iRes.data || []);
        setMainCampuses(mRes.data || []);
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to load institutions');
      }
    })();
  }, []);

  const load = useCallback(async (instId) => {
    setLoading(true);
    try {
      const [tRes, rRes] = await Promise.all([
        listInstitutionTransitions(instId),
        listTransitionRequests(instId),
      ]);
      setTransitions(tRes.data || []);
      setRequests(rRes.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load transitions');
    } finally {
      setLoading(false);
    }
  }, []);

  const select = (inst) => {
    setSelectedInst(inst);
    form.reset();
    load(inst.id);
  };

  const apply = async (data) => {
    const payload = {};
    if (data.new_campus_role) payload.new_campus_role = data.new_campus_role;
    if (data.new_type) payload.new_type = data.new_type;
    if (data.new_parent_institution_id) payload.new_parent_institution_id = data.new_parent_institution_id;
    if (data.reason) payload.reason = data.reason;
    if (data.reference) payload.reference = data.reference;
    if (Object.keys(payload).length === 0) {
      toast.error('Choose at least one transition.');
      return;
    }
    setBusy(true);
    try {
      await transitionInstitution(selectedInst.id, payload);
      toast.success('Transition applied');
      form.reset();
      load(selectedInst.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Transition failed');
    } finally {
      setBusy(false);
    }
  };

  const review = async (request, action) => {
    if (!window.confirm(`${action === 'approve' ? 'Approve' : 'Reject'} this transition request?`)) return;
    setBusy(true);
    try {
      if (action === 'approve') {
        await approveTransitionRequest(request.id, notes[request.id] || '');
      } else {
        await rejectTransitionRequest(request.id, notes[request.id] || '');
      }
      toast.success(`Request ${action === 'approve' ? 'approved' : 'rejected'}`);
      setNotes({ ...notes, [request.id]: '' });
      load(selectedInst.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Review failed');
    } finally {
      setBusy(false);
    }
  };

  const withdraw = async (request) => {
    if (!window.confirm('Withdraw this transition request?')) return;
    setBusy(true);
    try {
      await withdrawTransitionRequest(request.id);
      toast.success('Request withdrawn');
      load(selectedInst.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Withdraw failed');
    } finally {
      setBusy(false);
    }
  };

  if (!selectedInst) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Institution Transitions"
          subtitle="Direct transitions by authorised administrators, plus the institution-admin request workflow."
        />
        <Card title="Select an Institution">
          <div className="sc-no-grid">
            {institutions.map((i) => (
              <button
                key={i.id}
                onClick={() => select(i)}
                className="text-left p-4 rounded-lg border border-border hover:border-brand-teal hover:bg-brand-teal/5 transition-colors"
              >
                <p className="font-bold text-text-primary">{i.name}</p>
                <p className="text-xs text-text-secondary font-mono mt-1">{i.code} · {i.type}</p>
                <div className="mt-2"><Badge tone={statusTone(i.status)}>{i.status}</Badge></div>
              </button>
            ))}
            {institutions.length === 0 && <Empty>No institutions loaded.</Empty>}
          </div>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${selectedInst.name} — Transitions`}
        subtitle={`Current role: ${selectedInst.campus_role} · type: ${selectedInst.type} · status: ${selectedInst.status}`}
        actions={
          <button onClick={() => setSelectedInst(null)} className="flex items-center gap-1 text-xs font-bold text-text-secondary hover:text-brand-teal">
            Back to institutions
          </button>
        }
      />

      <div className="sc-no-grid">
        <Card title="Apply Transition" subtitle="This is the direct Regional/Super Admin path." className="lg:col-span-1">
          <form onSubmit={form.handleSubmit(apply)} className="space-y-3">
            <Field label="New Campus Role">
              <select {...form.register('new_campus_role')} className={inputClass}>
                <option value="">Unchanged</option>
                {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </Field>
            <Field label="New Type">
              <select {...form.register('new_type')} className={inputClass}>
                <option value="">Unchanged</option>
                {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="New Parent Institution">
              <select {...form.register('new_parent_institution_id')} className={inputClass}>
                <option value="">Unchanged / none</option>
                {mainCampuses.filter((c) => c.id !== selectedInst.id).map((c) => (
                  <option key={c.id} value={c.id}>{c.code} — {c.name}</option>
                ))}
              </select>
            </Field>
            <Field label="Reason">
              <textarea {...form.register('reason')} className={inputClass} rows={3} />
            </Field>
            <Field label="Reference">
              <input {...form.register('reference')} className={inputClass} />
            </Field>
            <button disabled={busy} type="submit" className="w-full flex items-center justify-center gap-2 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
              <Play size={15} /> Apply Transition
            </button>
          </form>
        </Card>

        <Card
          title="Transition History"
          className="lg:col-span-2"
          actions={
            <button onClick={() => load(selectedInst.id)} className="flex items-center gap-1 text-xs font-bold text-brand-teal hover:underline">
              <RefreshCw size={13} /> Refresh
            </button>
          }
        >
          {loading ? (
            <Loading />
          ) : transitions.length === 0 ? (
            <Empty>No transitions recorded.</Empty>
          ) : (
            <Table head={['Type', 'From', 'To', 'Reason', 'Changed by', 'At']} colSpan={6}>
              {transitions.map((t) => (
                <tr key={t.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono text-xs">{t.transition_type}</td>
                  <td className="py-2 pr-3 text-text-secondary text-xs">
                    {[t.old_campus_role, t.old_type, t.old_parent_institution_id].filter(Boolean).join(' / ') || '—'}
                  </td>
                  <td className="py-2 pr-3 text-text-secondary text-xs">
                    {[t.new_campus_role, t.new_type, t.new_parent_institution_id].filter(Boolean).join(' / ') || '—'}
                  </td>
                  <td className="py-2 pr-3 text-text-secondary text-xs">{t.reason || '—'}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{t.changed_by || '—'}</td>
                  <td className="py-2 text-text-secondary font-mono text-xs">{t.changed_at}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      </div>

      <Card title="Pending Transition Requests" subtitle="Institution admins request; Regional/Super Admins approve or reject.">
        {requests.length === 0 ? (
          <Empty>No pending transition requests.</Empty>
        ) : (
          <Table head={['Requested', 'Desired Role', 'Desired Type', 'Desired Parent', 'Reason', 'Status', 'Actions']} colSpan={7}>
            {requests.map((r) => (
              <tr key={r.id} className="border-b border-border/50 align-top">
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">
                  {r.requested_at}
                  <br />
                  <span className="text-text-secondary/70">{r.requested_by}</span>
                </td>
                <td className="py-2 pr-3 text-text-secondary">{r.desired_campus_role || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary">{r.desired_type || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{r.desired_parent_institution_id || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs max-w-[14rem] break-words">{r.reason}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(r.status)}>{r.status}</Badge></td>
                <td className="py-2">
                  {r.status === 'pending' ? (
                    <div className="space-y-2 min-w-[12rem]">
                      <input
                        value={notes[r.id] || ''}
                        onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })}
                        placeholder="Review notes"
                        className="w-full px-2 py-1 border border-border rounded text-xs bg-background"
                      />
                      <div className="flex gap-2">
                        <button disabled={busy} onClick={() => review(r, 'approve')} className="text-success text-xs font-bold hover:underline">Approve</button>
                        <button disabled={busy} onClick={() => review(r, 'reject')} className="text-error text-xs font-bold hover:underline">Reject</button>
                        <button disabled={busy} onClick={() => withdraw(r)} className="text-text-secondary text-xs font-bold hover:underline">Withdraw</button>
                      </div>
                    </div>
                  ) : (
                    <span className="text-text-secondary text-xs">
                      {r.reviewed_at || '—'} {r.review_notes ? `· ${r.review_notes}` : ''}
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </div>
  );
}
