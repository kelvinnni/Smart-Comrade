import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listEncryptionKeys, rotateEncryptionKeys, runRotationJob, storeSecret,
  getSecretStatus, revealSecret, revokeSecret,
} from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Key, RefreshCw, ShieldCheck, Eye, Ban } from 'lucide-react';

const emptySecret = { owner_type: 'payment_provider', owner_id: '', field_name: '', plaintext: '' };

export default function Encryption() {
  const authorize = useStepUp();
  const [keys, setKeys] = useState([]);
  const [rotationDue, setRotationDue] = useState([]);
  const [loading, setLoading] = useState(true);
  const [storeOpen, setStoreOpen] = useState(false);
  const [stored, setStored] = useState(null);
  const [secretId, setSecretId] = useState('');
  const [secretStatus, setSecretStatus] = useState(null);
  const [revealed, setRevealed] = useState(null);
  const [purpose, setPurpose] = useState('administrative-review');
  const [revokeReason, setRevokeReason] = useState('');
  const [busy, setBusy] = useState(false);

  const form = useForm({ defaultValues: emptySecret });

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listEncryptionKeys();
      setKeys(res.data?.keys || []);
      setRotationDue(res.data?.rotation_due || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load encryption keys');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const rotate = async () => {
    let token;
    try {
      token = await authorize('admin:encryption', 'Rotating the encryption keys');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const res = await rotateEncryptionKeys(token);
      toast.success(`Rotated to key version ${res.data?.version ?? '—'}`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Key rotation failed');
    } finally {
      setBusy(false);
    }
  };

  const runJob = async () => {
    try {
      const res = await runRotationJob();
      toast.success(`Rotation job: ${JSON.stringify(res.data)}`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Rotation job failed');
    }
  };

  const store = async (data) => {
    let token;
    try {
      token = await authorize('admin:encryption', 'Storing an encrypted secret');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const res = await storeSecret(data, token);
      setStored(res.data || null);
      toast.success('Secret stored');
      setStoreOpen(false);
      form.reset(emptySecret);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to store secret');
    } finally {
      setBusy(false);
    }
  };

  const checkStatus = async () => {
    if (!secretId) return;
    try {
      const res = await getSecretStatus(secretId);
      setSecretStatus(res.data || null);
      setRevealed(null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to read secret status');
    }
  };

  const reveal = async () => {
    if (!secretId) return;
    let token;
    try {
      token = await authorize('admin:encryption', 'Revealing an encrypted secret');
    } catch {
      return;
    }
    setBusy(true);
    try {
      const res = await revealSecret(secretId, purpose, token);
      setRevealed(res.data || null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Reveal failed');
    } finally {
      setBusy(false);
    }
  };

  const revoke = async () => {
    if (!secretId) return;
    if (revokeReason.trim().length < 5) {
      toast.error('A revocation reason of at least 5 characters is required.');
      return;
    }
    let token;
    try {
      token = await authorize('admin:encryption', 'Revoking an encrypted secret');
    } catch {
      return;
    }
    setBusy(true);
    try {
      await revokeSecret(secretId, revokeReason, token);
      toast.success('Secret revoked');
      setSecretStatus(null);
      setRevealed(null);
      setRevokeReason('');
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Revoke failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Encryption & Secrets"
        subtitle="Envelope encryption, 90-day key rotation and purpose-logged secret access."
        actions={
          <>
            <button onClick={runJob} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Rotation Job
            </button>
            <button disabled={busy} onClick={rotate} className="flex items-center gap-2 border border-brand-teal text-brand-teal px-3 py-2 rounded-lg text-sm font-bold hover:bg-brand-teal/5 disabled:opacity-60">
              <ShieldCheck size={14} /> Rotate Keys
            </button>
            <button onClick={() => { form.reset(emptySecret); setStoreOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <Key size={16} /> Store Secret
            </button>
          </>
        }
      />

      <div className="sc-no-grid">
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-4">
          <p className="text-text-secondary text-[11px] font-bold uppercase tracking-wider">Keys</p>
          <p className="text-2xl font-bold text-text-primary">{keys.length}</p>
        </div>
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-4">
          <p className="text-text-secondary text-[11px] font-bold uppercase tracking-wider">Rotation due</p>
          <p className="text-2xl font-bold text-text-primary">{rotationDue.length}</p>
        </div>
        <div className="bg-surface border border-brand-teal/10 rounded-xl p-4">
          <p className="text-text-secondary text-[11px] font-bold uppercase tracking-wider">Overdue</p>
          <p className="text-2xl font-bold text-text-primary">{rotationDue.filter((k) => k.overdue).length}</p>
        </div>
      </div>

      <Card title="Encryption Keys">
        {loading ? (
          <Loading />
        ) : keys.length === 0 ? (
          <Empty>No encryption keys found.</Empty>
        ) : (
          <Table head={['Version', 'Provider', 'KMS reference', 'Status', 'Activated', 'Retired', 'Next rotation']} colSpan={7}>
            {keys.map((k) => (
              <tr key={k.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary font-mono">v{k.version}</td>
                <td className="py-2 pr-3 text-text-secondary">{k.provider || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.reference || '—'}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(k.status)}>{k.status}</Badge></td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.activated_at || '—'}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{k.retired_at || '—'}</td>
                <td className="py-2 text-text-secondary font-mono text-xs">{k.next_rotation_at || '—'}</td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      <Card title="Stored Secret Operations" subtitle="Secrets are addressed by their EncryptedSecret ID, not by key version.">
        <div className="sc-no-grid mb-4">
          <input value={secretId} onChange={(e) => setSecretId(e.target.value)} placeholder="Secret ID" className={`${inputClass} md:col-span-2`} />
          <button onClick={checkStatus} className="border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
            Check Status
          </button>
        </div>

        {secretStatus && (
          <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto mb-4">
            {JSON.stringify(secretStatus, null, 2)}
          </pre>
        )}

        <div className="sc-no-grid">
          <Field label="Reveal Purpose" className="md:col-span-2">
            <input value={purpose} onChange={(e) => setPurpose(e.target.value)} className={inputClass} />
          </Field>
          <div className="flex items-end">
            <button disabled={busy || !secretId} onClick={reveal} className="w-full flex items-center justify-center gap-2 border border-brand-teal text-brand-teal py-2 font-bold rounded-lg hover:bg-brand-teal/5 disabled:opacity-50">
              <Eye size={15} /> Reveal
            </button>
          </div>
        </div>

        {revealed && (
          <pre className="text-xs font-mono bg-warning/10 border border-warning/30 rounded-lg p-3 overflow-x-auto mt-3 whitespace-pre-wrap break-all">
            {JSON.stringify(revealed, null, 2)}
          </pre>
        )}

        <div className="sc-no-grid mt-4">
          <Field label="Revocation Reason" className="md:col-span-2" hint="At least 5 characters.">
            <input value={revokeReason} onChange={(e) => setRevokeReason(e.target.value)} className={inputClass} />
          </Field>
          <div className="flex items-end">
            <button disabled={busy || !secretId} onClick={revoke} className="w-full flex items-center justify-center gap-2 bg-error text-white py-2 font-bold rounded-lg hover:bg-error/90 disabled:opacity-50">
              <Ban size={15} /> Revoke
            </button>
          </div>
        </div>
      </Card>

      {stored && (
        <Card title="Secret Stored">
          <pre className="text-xs font-mono bg-background border border-border rounded-lg p-3 overflow-x-auto">
            {JSON.stringify(stored, null, 2)}
          </pre>
          {stored.secret_id && (
            <button onClick={() => setSecretId(stored.secret_id)} className="mt-3 text-xs font-bold text-brand-teal hover:underline">
              Use this secret ID above
            </button>
          )}
        </Card>
      )}

      {storeOpen && (
        <Modal title="Store an Encrypted Secret" subtitle="A per-record data key is wrapped by the active KMS key." onClose={() => setStoreOpen(false)}>
          <form onSubmit={form.handleSubmit(store)} className="space-y-3">
            <Field label="Owner Type">
              <input {...form.register('owner_type', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Owner ID">
              <input {...form.register('owner_id', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Field Name">
              <input {...form.register('field_name', { required: true })} className={inputClass} required />
            </Field>
            <Field label="Plaintext Value">
              <textarea {...form.register('plaintext', { required: true })} className={`${inputClass} font-mono`} rows={3} required />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Storing…' : 'Authorise & Store'}
              </button>
              <button type="button" onClick={() => setStoreOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
