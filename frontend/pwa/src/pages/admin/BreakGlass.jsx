import { useCallback, useEffect, useState } from 'react';
import { toast } from 'react-hot-toast';
import {
  getBreakGlassStatus, setupBreakGlass, regenerateBreakGlass, revokeBreakGlassSession,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import { PageHeader, Card, Badge, Loading, Empty } from '../../components/admin/AdminUI';
import { KeyRound, RefreshCw, ShieldOff, Copy, AlertTriangle } from 'lucide-react';

export default function BreakGlass() {
  const authorize = useStepUp();
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [shares, setShares] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await getBreakGlassStatus();
      setStatus(res.data || {});
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load break-glass status');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const setup = async (mode) => {
    let token;
    try {
      token = await authorize(
        'system.config',
        mode === 'regenerate' ? 'Regenerating break-glass shares' : 'Setting up break-glass access',
      );
    } catch {
      return;
    }
    setBusy(true);
    try {
      const res = mode === 'regenerate'
        ? await regenerateBreakGlass(token)
        : await setupBreakGlass(token);
      setShares(res.data || null);
      toast.success(mode === 'regenerate' ? 'Break-glass shares regenerated' : 'Break-glass configured');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Break-glass operation failed');
    } finally {
      setBusy(false);
    }
  };

  const revoke = async () => {
    if (!window.confirm('Revoke every active break-glass session?')) return;
    setBusy(true);
    try {
      const res = await revokeBreakGlassSession();
      toast.success(`Revoked ${res.data?.revoked_count ?? 0} active session(s)`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to revoke break-glass sessions');
    } finally {
      setBusy(false);
    }
  };

  const copy = async (value, label) => {
    try {
      await navigator.clipboard.writeText(value);
      toast.success(`${label} copied`);
    } catch {
      toast.error('Clipboard unavailable — copy the value manually.');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Break-Glass Access"
        subtitle="Emergency platform access using a split unlock token. The token hash is stored; two shares are required."
        actions={
          <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
        }
      />

      <div className="bg-warning/10 border border-warning/30 rounded-xl p-4 flex items-start gap-3">
        <AlertTriangle size={20} className="text-warning shrink-0 mt-0.5" />
        <div className="text-sm text-text-primary">
          <p className="font-bold text-warning">Handling the shares</p>
          <p className="text-text-secondary">
            Both shares are shown exactly once. Store them with two separate custodians and never in
            the same place. Regenerating replaces the previous shares and invalidates them.
          </p>
        </div>
      </div>

      <Card title="Current Status">
        {loading ? (
          <Loading />
        ) : !status ? (
          <Empty>Status unavailable.</Empty>
        ) : (
          <div className="sc-no-grid">
            <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
              <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Configured</p>
              <Badge tone={status.configured ? 'success' : 'error'}>
                {status.configured ? 'yes' : 'no'}
              </Badge>
            </div>
            <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
              <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Times used</p>
              <p className="text-lg font-bold text-text-primary">{status.use_count ?? 0}</p>
            </div>
            <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
              <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Last used</p>
              <p className="text-sm font-mono text-text-primary">{status.last_used_at || '—'}</p>
            </div>
            <div className="p-3 rounded-lg bg-brand-teal/5 border border-brand-teal/10">
              <p className="text-[11px] font-bold text-text-secondary uppercase tracking-wider">Created</p>
              <p className="text-sm font-mono text-text-primary">{status.created_at || '—'}</p>
            </div>
          </div>
        )}
      </Card>

      {shares && (
        <Card title="New Shares — Store Now" subtitle="These values cannot be retrieved again.">
          {['share_a', 'share_b'].map((key) => (
            <div key={key} className="mb-3 last:mb-0">
              <div className="flex items-center justify-between mb-1">
                <p className="text-xs font-bold uppercase tracking-wider text-text-secondary">
                  {key === 'share_a' ? 'Share A (custodian 1)' : 'Share B (custodian 2)'}
                </p>
                <button
                  onClick={() => copy(shares[key], key)}
                  className="flex items-center gap-1 text-xs font-bold text-brand-teal hover:underline"
                >
                  <Copy size={13} /> Copy
                </button>
              </div>
              <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto whitespace-pre-wrap break-all">
                {shares[key]}
              </pre>
            </div>
          ))}
          {shares.message && <p className="text-xs text-text-secondary mt-2">{shares.message}</p>}
        </Card>
      )}

      <div className="sc-no-grid">
        <Card title="Provision or Rotate" subtitle="Requires step-up authentication scoped to system.config.">
          <div className="space-y-3">
            <button
              disabled={busy}
              onClick={() => setup('setup')}
              className="w-full flex items-center justify-center gap-2 bg-brand-teal text-white py-2.5 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60"
            >
              <KeyRound size={16} /> {status?.configured ? 'Re-run Setup' : 'Set Up Break-Glass'}
            </button>
            <button
              disabled={busy || !status?.configured}
              onClick={() => setup('regenerate')}
              className="w-full flex items-center justify-center gap-2 border border-brand-teal text-brand-teal py-2.5 font-bold rounded-lg hover:bg-brand-teal/5 disabled:opacity-50"
            >
              <RefreshCw size={16} /> Regenerate Shares
            </button>
          </div>
        </Card>

        <Card title="Active Sessions" subtitle="Revoke emergency sessions when the incident is resolved.">
          <button
            disabled={busy}
            onClick={revoke}
            className="w-full flex items-center justify-center gap-2 bg-error text-white py-2.5 font-bold rounded-lg hover:bg-error/90 disabled:opacity-60"
          >
            <ShieldOff size={16} /> Revoke Active Break-Glass Sessions
          </button>
          <p className="text-xs text-text-secondary mt-3">
            Emergency unlock itself is performed from the public unlock endpoint with both shares; it is
            deliberately not exposed inside the authenticated console.
          </p>
        </Card>
      </div>
    </div>
  );
}
