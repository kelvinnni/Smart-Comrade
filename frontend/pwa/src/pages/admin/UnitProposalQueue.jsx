import { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-hot-toast';
import {
  approveUnitProposal, listUnitProposals, rejectUnitProposal,
  runUnitProposalEscalationSweep, updateUnitProposalItem,
} from '../../services/adminService';
import { Badge, Card, Empty, inputClass, Loading, PageHeader } from '../../components/admin/AdminUI';
import { Check, RefreshCw, Save, X } from 'lucide-react';

const label = (value) => String(value || '').replaceAll('_', ' ');

export default function UnitProposalQueue() {
  const [proposals, setProposals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [reasons, setReasons] = useState({});
  const [edits, setEdits] = useState({});

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const response = await listUnitProposals({ status: 'pending_super_admin' });
      setProposals(response.data || []);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Could not load unit proposals.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const saveItem = async (proposal, item) => {
    const values = edits[item.id] || {};
    if (!values.proposed_name?.trim() && !item.modified_name && !item.proposed_name) return;
    setBusy(item.id);
    try {
      await updateUnitProposalItem(proposal.id, item.id, {
        modified_code: values.proposed_code ?? item.modified_code ?? item.proposed_code,
        modified_name: values.proposed_name ?? item.modified_name ?? item.proposed_name,
        modified_description: values.proposed_description ?? item.modified_description ?? item.proposed_description,
      });
      toast.success('Unit proposal updated.');
      await refresh();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Could not update the proposed unit.');
    } finally {
      setBusy('');
    }
  };

  const decide = async (proposal, approve) => {
    const reason = reasons[proposal.id]?.trim();
    if (!approve && (!reason || reason.length < 5)) {
      toast.error('Enter a rejection reason of at least five characters.');
      return;
    }
    setBusy(proposal.id);
    try {
      if (approve) await approveUnitProposal(proposal.id);
      else await rejectUnitProposal(proposal.id, reason);
      toast.success(approve ? 'Unit proposal approved.' : 'Unit proposal rejected.');
      await refresh();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Could not record the decision.');
    } finally {
      setBusy('');
    }
  };

  const sweep = async () => {
    setBusy('sweep');
    try {
      const response = await runUnitProposalEscalationSweep();
      toast.success(`${response.data?.escalated || 0} proposals moved to the next review stage.`);
      await refresh();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Could not process overdue proposals.');
    } finally {
      setBusy('');
    }
  };

  return <div className="space-y-6">
    <PageHeader
      title="Unit Approval Queue"
      subtitle="Review timetable scans and other unit proposals escalated to the super admin stage."
      actions={<><button onClick={sweep} disabled={Boolean(busy)} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm font-bold text-text-secondary"><RefreshCw size={15} />Process overdue reviews</button><button onClick={refresh} className="inline-flex items-center gap-2 rounded-lg border border-border px-3 py-2 text-sm font-bold text-text-secondary"><RefreshCw size={15} />Refresh</button></>}
    />
    <Card title={`Waiting for super admin review (${proposals.length})`} subtitle="The scan proposes units for review. Approval adds them to the selected course and semester.">
      {loading ? <Loading /> : proposals.length === 0 ? <Empty>No unit proposals are waiting at this stage.</Empty> : <div className="space-y-4">
        {proposals.map((proposal) => <article key={proposal.id} className="rounded-xl border border-border p-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div><h3 className="font-bold text-text-primary">{proposal.proposal_type === 'ocr_extraction' ? 'Timetable scan' : 'Manual unit proposal'}</h3><p className="mt-1 text-xs text-text-secondary">Course {proposal.course_id} · Academic year {proposal.academic_year_id} · Year {proposal.year_level} · Received {proposal.created_at ? new Date(proposal.created_at).toLocaleString() : ''} · Review due {new Date(proposal.escalation_deadline).toLocaleString()}</p></div>
            <Badge tone="warning">{label(proposal.status)}</Badge>
          </div>
          <div className="mt-4 space-y-3">{(proposal.items || []).map((item) => {
            const current = edits[item.id] || {};
            return <div key={item.id} className="rounded-lg bg-background p-3">
              <div className="sc-no-grid">
                <label className="text-xs font-bold text-text-secondary">Unit code<input value={current.proposed_code ?? item.modified_code ?? item.proposed_code} onChange={(event) => setEdits((all) => ({ ...all, [item.id]: { ...all[item.id], proposed_code: event.target.value } }))} className={`${inputClass} mt-1`} /></label>
                <label className="text-xs font-bold text-text-secondary">Unit name<input value={current.proposed_name ?? item.modified_name ?? item.proposed_name} onChange={(event) => setEdits((all) => ({ ...all, [item.id]: { ...all[item.id], proposed_name: event.target.value } }))} className={`${inputClass} mt-1`} /></label>
              </div>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-text-secondary">
                <span>Year {item.year_level || proposal.year_level}{item.semester_number ? ` · Semester ${item.semester_number}` : ''}{item.source_page ? ` · Scan page ${item.source_page}` : ''}{item.confidence != null ? ` · Scan confidence ${Math.round(item.confidence * 100)}%` : ''}</span>
                <button disabled={Boolean(busy)} onClick={() => saveItem(proposal, item)} className="inline-flex items-center gap-1 font-bold text-brand-teal"><Save size={14} />Save unit edits</button>
              </div>
              {item.action === 'update' && <p className="mt-2 text-xs text-warning">This scan matches an existing unit code and may update that unit.</p>}
            </div>;
          })}</div>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row">
            <input value={reasons[proposal.id] || ''} onChange={(event) => setReasons((all) => ({ ...all, [proposal.id]: event.target.value }))} placeholder="Rejection reason when rejecting" className={`${inputClass} flex-1`} />
            <div className="flex gap-2"><button disabled={Boolean(busy)} onClick={() => decide(proposal, true)} className="inline-flex items-center gap-1 rounded-lg bg-brand-teal px-3 py-2 text-sm font-bold text-white"><Check size={15} />Approve</button><button disabled={Boolean(busy)} onClick={() => decide(proposal, false)} className="inline-flex items-center gap-1 rounded-lg border border-error/30 px-3 py-2 text-sm font-bold text-error"><X size={15} />Reject</button></div>
          </div>
        </article>)}
      </div>}
    </Card>
  </div>;
}
