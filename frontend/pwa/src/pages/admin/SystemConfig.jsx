import { useCallback, useEffect, useMemo, useState } from 'react';
import { toast } from 'react-hot-toast';
import { listConfigs, setConfig } from '../../services/adminService';
import { useStepUp } from '../../context/StepUpContext';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, Pencil, RefreshCw } from 'lucide-react';

const KNOWN_KEYS = [
  'emergency_mode', 'registration_enabled', 'elections_enabled',
  'events_enabled', 'admin_2fa_required',
];

const emptyForm = { key: '', value: '{\n  "enabled": true\n}', reason: '' };

export default function SystemConfig() {
  const authorize = useStepUp();
  const [configs, setConfigs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editOpen, setEditOpen] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listConfigs();
      setConfigs(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load system configuration');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const byKey = useMemo(() => {
    const map = {};
    configs.forEach((c) => { map[c.key] = c; });
    return map;
  }, [configs]);

  const featureFlags = configs.filter((c) => c.key.startsWith('flag_'));

  const openEdit = (key) => {
    const current = byKey[key];
    setForm({
      key,
      value: JSON.stringify(current?.value ?? {}, null, 2),
      reason: '',
    });
    setEditOpen(true);
  };

  const openNewFlag = () => {
    setForm({ key: 'flag_', value: '{\n  "enabled": false\n}', reason: '' });
    setEditOpen(true);
  };

  const save = async (event) => {
    event.preventDefault();
    if (!form.key.startsWith('flag_') && !KNOWN_KEYS.includes(form.key)) {
      toast.error('Use a known configuration key or a key beginning with flag_');
      return;
    }
    let parsed;
    try {
      parsed = JSON.parse(form.value);
    } catch {
      toast.error('Value must be valid JSON.');
      return;
    }
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      toast.error('Configuration values must be a JSON object.');
      return;
    }
    let token;
    try {
      token = await authorize('system.config', `Updating configuration “${form.key}”`);
    } catch {
      return;
    }
    setBusy(true);
    try {
      await setConfig(form.key, parsed, form.reason || null, token);
      toast.success('Configuration updated');
      setEditOpen(false);
      setForm(emptyForm);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Config update failed');
    } finally {
      setBusy(false);
    }
  };

  const renderValue = (value) => JSON.stringify(value ?? {});

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Configuration"
        subtitle="Versioned platform-wide settings and feature flags. Every change is audited and step-up protected."
        actions={
          <>
            <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5">
              <RefreshCw size={14} /> Refresh
            </button>
            <button onClick={openNewFlag} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
              <Plus size={16} /> New Feature Flag
            </button>
          </>
        }
      />

      <Card title="Core Settings" subtitle="Platform switches read directly by the backend.">
        {loading ? (
          <Loading />
        ) : (
          <Table head={['Key', 'Value', 'State', 'Actions']} colSpan={4} empty="No configuration loaded.">
            {KNOWN_KEYS.map((key) => {
              const row = byKey[key];
              if (!row) return null;
              const enabled = row.value?.enabled;
              return (
                <tr key={key} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono text-xs">{key}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs break-all max-w-[28rem]">{renderValue(row.value)}</td>
                  <td className="py-2 pr-3">
                    {typeof enabled === 'boolean' ? (
                      <Badge tone={enabled ? 'success' : 'error'}>{enabled ? 'enabled' : 'disabled'}</Badge>
                    ) : (
                      <Badge tone="neutral">—</Badge>
                    )}
                  </td>
                  <td className="py-2">
                    <button onClick={() => openEdit(key)} className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline">
                      <Pencil size={13} /> Edit
                    </button>
                  </td>
                </tr>
              );
            })}
          </Table>
        )}
      </Card>

      <Card title="Feature Flags" subtitle="Any key beginning with flag_ is available as a controlled feature toggle.">
        {featureFlags.length === 0 ? (
          <Empty>No custom feature flags defined.</Empty>
        ) : (
          <Table head={['Flag', 'Value', 'State', 'Actions']} colSpan={4}>
            {featureFlags.map((row) => {
              const enabled = row.value?.enabled;
              return (
                <tr key={row.key} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono text-xs">{row.key}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs break-all max-w-[28rem]">{renderValue(row.value)}</td>
                  <td className="py-2 pr-3">
                    <Badge tone={statusTone(enabled ? 'active' : 'inactive')}>
                      {typeof enabled === 'boolean' ? (enabled ? 'enabled' : 'disabled') : '—'}
                    </Badge>
                  </td>
                  <td className="py-2">
                    <button onClick={() => openEdit(row.key)} className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline">
                      <Pencil size={13} /> Edit
                    </button>
                  </td>
                </tr>
              );
            })}
          </Table>
        )}
      </Card>

      {editOpen && (
        <Modal
          title={byKey[form.key] ? `Edit ${form.key}` : 'New Feature Flag'}
          subtitle="Values are stored as a JSON object. A reason is recorded with the change."
          onClose={() => setEditOpen(false)}
          wide
        >
          <form onSubmit={save} className="space-y-3">
            <Field label="Configuration Key" hint="Known keys, or any key beginning with flag_.">
              <input
                value={form.key}
                onChange={(e) => setForm({ ...form, key: e.target.value })}
                className={inputClass}
                required
                readOnly={Boolean(byKey[form.key])}
              />
            </Field>
            <Field label="Value (JSON object)">
              <textarea
                value={form.value}
                onChange={(e) => setForm({ ...form, value: e.target.value })}
                className={`${inputClass} font-mono`}
                rows={10}
                required
              />
            </Field>
            <Field label="Reason">
              <input
                value={form.reason}
                onChange={(e) => setForm({ ...form, reason: e.target.value })}
                className={inputClass}
                placeholder="Why is this configuration changing?"
              />
            </Field>
            <div className="flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Authorise & Save'}
              </button>
              <button type="button" onClick={() => setEditOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">
                Cancel
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
