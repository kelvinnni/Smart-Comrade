import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listInstitutions, getInstitution, createInstitution, updateInstitution,
  approveInstitution, rejectInstitution, suspendInstitution, reactivateInstitution,
  deactivateInstitution, listRegions, listCounties, listMainCampuses,
  transitionInstitution, listInstitutionTransitions, getAcademicRegistrationStatistics,
  uploadInstitutionLogo, removeInstitutionLogo,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, Search, Shield, RefreshCw, AlertTriangle, Clock } from 'lucide-react';

const TYPES = ['UNIVERSITY', 'UNIVERSITY_COLLEGE', 'COLLEGE', 'POLYTECHNIC', 'TVET', 'TECHNICAL_INSTITUTE', 'KMTC', 'TTC', 'OTHER'];
const ROLES = ['main', 'branch'];
const STATUSES = ['active', 'inactive', 'suspended', 'pending'];
const STUDY_LEVELS = [
  ['certificate', 'Certificate'], ['diploma', 'Diploma'], ['bachelors', 'Bachelor’s (Undergraduate) Degree'],
  ['postgraduate_certificate', 'Postgraduate Certificate'], ['postgraduate_diploma', 'Postgraduate Diploma'],
  ['masters', 'Master’s Degree'], ['doctoral', 'Doctoral Degree'],
];
const studyLevelLabel = (value) => STUDY_LEVELS.find(([key]) => key === value)?.[1] || value;

const emptyCreate = {
  name: '', short_name: '', type: 'UNIVERSITY', campus_role: 'main',
  county_id: '', parent_institution_id: '', physical_address: '', email: '', phone: '', website: '', study_levels: [],
};

const API_ORIGIN = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
const brandingSrc = (url) => {
  if (!url) return null;
  return url.startsWith('/') ? `${API_ORIGIN}${url}` : url;
};

export default function Institutions() {
  const [institutions, setInstitutions] = useState([]);
  const [counties, setCounties] = useState([]);
  const [regions, setRegions] = useState([]);
  const [regionFilter, setRegionFilter] = useState('');
  const [countyFilter, setCountyFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [mainCampuses, setMainCampuses] = useState([]);
  const [registrationStats, setRegistrationStats] = useState({ institutions: {}, schools: {} });
  const [selected, setSelected] = useState(null);
  const [transitions, setTransitions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [transitionOpen, setTransitionOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [logoFile, setLogoFile] = useState(null);
  const [logoPreview, setLogoPreview] = useState(null);
  const [logoBusy, setLogoBusy] = useState(false);

  const createForm = useForm({ defaultValues: emptyCreate });
  const updateForm = useForm();
  const transitionForm = useForm({
    defaultValues: {
      new_campus_role: '', new_type: '', new_parent_institution_id: '', reason: '', reference: '',
    },
  });
  const campusRole = createForm.watch('campus_role');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [iRes, cRes, mRes, rRes] = await Promise.all([
        listInstitutions(), listCounties(), listMainCampuses(), listRegions(),
      ]);
      setInstitutions(iRes.data || []);
      setCounties(cRes.data || []);
      setMainCampuses(mRes.data || []);
      setRegions(rRes.data || []);
      try {
        const sRes = await getAcademicRegistrationStatistics();
        setRegistrationStats(sRes.data || { institutions: {}, schools: {} });
      } catch {
        setRegistrationStats({ institutions: {}, schools: {} });
        toast.error('Institution registration counts could not be loaded.');
      }
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load institutions');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const openInstitution = async (id) => {
    setBusy(true);
    resetLogoPicker();
    try {
      const [iRes, tRes] = await Promise.all([
        getInstitution(id),
        listInstitutionTransitions(id),
      ]);
      const inst = iRes.data;
      setSelected(inst);
      setTransitions(tRes.data || []);
      updateForm.reset({
        name: inst.name || '',
        short_name: inst.short_name || '',
        physical_address: inst.physical_address || '',
        email: inst.email || '',
        phone: inst.phone || '',
        website: inst.website || '',
        study_levels: inst.study_levels || [],
        status: inst.status || 'active',
      });
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load institution');
    } finally {
      setBusy(false);
    }
  };

  const refreshSelected = async (id) => {
    const [iRes, tRes] = await Promise.all([
      getInstitution(id),
      listInstitutionTransitions(id),
    ]);
    setSelected(iRes.data);
    setTransitions(tRes.data || []);
  };

  const create = async (data) => {
    setBusy(true);
    try {
      const payload = {
        name: data.name,
        type: data.type,
        campus_role: data.campus_role,
        county_id: data.county_id,
        study_levels: data.study_levels || [],
      };
      if (data.short_name) payload.short_name = data.short_name;
      if (data.campus_role === 'branch' && data.parent_institution_id) {
        payload.parent_institution_id = data.parent_institution_id;
      }
      ['physical_address', 'email', 'phone', 'website'].forEach((k) => {
        if (data[k]) payload[k] = data[k];
      });
      const res = await createInstitution(payload);
      if (logoFile && res?.data?.id) {
        await uploadInstitutionLogo(res.data.id, logoFile);
      }
      toast.success('Institution created');
      setCreateOpen(false);
      createForm.reset(emptyCreate);
      resetLogoPicker();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create institution');
    } finally {
      setBusy(false);
    }
  };

  const update = async (data) => {
    if (!selected) return;
    setBusy(true);
    try {
      const payload = {};
      Object.entries(data).forEach(([k, v]) => {
        if (v !== '' && v !== null && v !== undefined) payload[k] = v;
      });
      await updateInstitution(selected.id, payload);
      toast.success('Institution updated');
      refreshSelected(selected.id);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to update institution');
    } finally {
      setBusy(false);
    }
  };

  const resetLogoPicker = () => {
    setLogoFile(null);
    if (logoPreview) URL.revokeObjectURL(logoPreview);
    setLogoPreview(null);
  };

  const pickLogo = (event) => {
    const file = event.target.files?.[0] || null;
    if (logoPreview) URL.revokeObjectURL(logoPreview);
    setLogoFile(file);
    setLogoPreview(file ? URL.createObjectURL(file) : null);
  };

  const uploadLogo = async () => {
    if (!selected || !logoFile) return;
    setLogoBusy(true);
    try {
      const res = await uploadInstitutionLogo(selected.id, logoFile);
      setSelected(res.data);
      toast.success('Institution emblem updated');
      resetLogoPicker();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to upload emblem');
    } finally {
      setLogoBusy(false);
    }
  };

  const removeLogo = async () => {
    if (!selected) return;
    if (!window.confirm('Remove this institution emblem?')) return;
    setLogoBusy(true);
    try {
      const res = await removeInstitutionLogo(selected.id);
      setSelected(res.data);
      toast.success('Institution emblem removed');
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to remove emblem');
    } finally {
      setLogoBusy(false);
    }
  };

  const lifecycle = async (fn, label, withReason = false) => {
    if (!selected) return;
    let reason;
    if (withReason) {
      reason = window.prompt(`${label} reason:`);
      if (!reason) return;
    }
    if (!window.confirm(`${label} this institution?`)) return;
    setBusy(true);
    try {
      await fn(selected.id, reason);
      toast.success(`${label} successful`);
      refreshSelected(selected.id);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    } finally {
      setBusy(false);
    }
  };

  const applyTransition = async (data) => {
    if (!selected) return;
    setBusy(true);
    try {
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
      await transitionInstitution(selected.id, payload);
      toast.success('Transition applied');
      setTransitionOpen(false);
      transitionForm.reset();
      refreshSelected(selected.id);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Transition failed');
    } finally {
      setBusy(false);
    }
  };

  const filtered = institutions.filter((i) => {
    const county = counties.find((c) => String(c.id) === String(i.county_id));
    if (regionFilter && String(county?.region_id) !== regionFilter) return false;
    if (countyFilter && String(i.county_id) !== countyFilter) return false;
    if (typeFilter && i.type !== typeFilter) return false;
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return `${i.name} ${i.code} ${i.short_name || ''}`.toLowerCase().includes(q);
  });

  if (selected) {
    return (
      <div className="space-y-6">
        <PageHeader
          title={selected.name}
          subtitle={`${selected.type} · ${selected.campus_role} campus · ${selected.code}`}
          actions={
            <button onClick={() => setSelected(null)} className="flex items-center gap-1 text-xs font-bold text-text-secondary hover:text-brand-teal">
              Back to institutions
            </button>
          }
        />

        <div className="sc-no-grid">
          <div className="lg:col-span-2 space-y-6">
            <Card title="Institution Details">
              <div className="sc-no-grid text-sm">
                {[
                  ['Name', selected.name],
                  ['Short name', selected.short_name || '—'],
                  ['Code', selected.code],
                  ['Type', selected.type],
                  ['Levels of Study', (selected.study_levels || []).map(studyLevelLabel).join(', ') || 'Not specified'],
                  ['Registered Students', (registrationStats.institutions[selected.id] || 0).toLocaleString()],
                  ['Campus role', selected.campus_role],
                  ['County', selected.county_id],
                  ['Parent institution', selected.parent_institution_id || '—'],
                  ['Status', selected.status],
                  ['Email', selected.email || '—'],
                  ['Phone', selected.phone || '—'],
                  ['Website', selected.website || '—'],
                  ['Address', selected.physical_address || '—'],
                ].map(([label, value]) => (
                  <div key={label} className="flex justify-between gap-3 border-b border-border/50 pb-2">
                    <span className="text-text-secondary">{label}</span>
                    <span className="text-text-primary font-mono text-xs text-right break-all">
                      {label === 'Status' ? <Badge tone={statusTone(selected.status)}>{value}</Badge> : value}
                    </span>
                  </div>
                ))}
              </div>
            </Card>

            <Card title="Update Institution" subtitle="Type, campus role and parent are changed through transitions, not this form.">
              <form onSubmit={updateForm.handleSubmit(update)} className="sc-form gap-3">
                <Field label="Name">
                  <input {...updateForm.register('name')} className={inputClass} />
                </Field>
                <Field label="Short Name">
                  <input {...updateForm.register('short_name')} className={inputClass} />
                </Field>
                <Field label="Email">
                  <input type="email" {...updateForm.register('email')} className={inputClass} />
                </Field>
                <Field label="Phone">
                  <input {...updateForm.register('phone')} className={inputClass} />
                </Field>
                <Field label="Website">
                  <input {...updateForm.register('website')} className={inputClass} />
                </Field>
                <Field label="Status">
                  <select {...updateForm.register('status')} className={inputClass}>
                    {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                </Field>
                <Field label="Levels of Study Offered" className="md:col-span-2">
                  <div className="sc-no-grid">
                    {STUDY_LEVELS.map(([value, label]) => <label key={value} className="flex items-center gap-2 text-sm text-text-secondary"><input type="checkbox" value={value} {...updateForm.register('study_levels')} />{label}</label>)}
                  </div>
                </Field>
                <Field label="Physical Address" className="md:col-span-2">
                  <input {...updateForm.register('physical_address')} className={inputClass} />
                </Field>
                <div className="md:col-span-2">
                  <button disabled={busy} type="submit" className="w-full bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                    {busy ? 'Saving…' : 'Save Changes'}
                  </button>
                </div>
              </form>
            </Card>

            <Card title="Transition History">
              {transitions.length === 0 ? (
                <Empty>No transition history.</Empty>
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

          <div className="space-y-4">
            <Card title="Official Emblem" subtitle="Shown on the student login screen for this institution.">
              <div className="flex items-center gap-3">
                <div className="flex h-16 w-16 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-border bg-background">
                  {(logoPreview || brandingSrc(selected.logo_url)) ? (
                    <img src={logoPreview || brandingSrc(selected.logo_url)} alt={`${selected.name} emblem`} className="h-full w-full object-contain" />
                  ) : (
                    <span className="text-xs text-text-secondary">No logo</span>
                  )}
                </div>
                <div className="min-w-0 text-xs text-text-secondary">
                  <p className="font-bold text-text-primary">{logoPreview ? 'Preview (not saved)' : selected.logo_url ? 'Current emblem' : 'Smart Comrade fallback'}</p>
                  <p>PNG, JPEG or WebP · max 2 MB.</p>
                </div>
              </div>
              <input type="file" accept="image/png,image/jpeg,image/webp" onChange={pickLogo} className="mt-3 block w-full text-xs text-text-secondary" />
              <div className="mt-2 flex gap-2">
                <button
                  type="button"
                  disabled={logoBusy || !logoFile}
                  onClick={uploadLogo}
                  className="flex-1 bg-brand-teal text-white py-2 text-sm font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60"
                >
                  {logoBusy ? 'Saving…' : selected.logo_url ? 'Replace emblem' : 'Upload emblem'}
                </button>
                {selected.logo_url && (
                  <button type="button" disabled={logoBusy} onClick={removeLogo} className="px-3 py-2 text-sm font-bold text-error hover:bg-error/10 rounded-lg disabled:opacity-60">
                    Remove
                  </button>
                )}
              </div>
            </Card>

            <Card title="Lifecycle Actions">
              <div className="space-y-2">
                {selected.status === 'pending' && (
                  <>
                    <button onClick={() => lifecycle(approveInstitution, 'Approve')} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-bold text-success hover:bg-success/10">
                      <Shield size={15} /> Approve
                    </button>
                    <button
                      onClick={() => {
                        const reason = window.prompt('Rejection reason:');
                        if (!reason) return;
                        approveOrReject(rejectInstitution, 'Reject', reason);
                      }}
                      className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-bold text-error hover:bg-error/10"
                    >
                      <AlertTriangle size={15} /> Reject
                    </button>
                  </>
                )}
                {selected.status === 'active' && (
                  <>
                    <button onClick={() => lifecycle(suspendInstitution, 'Suspend', true)} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-bold text-warning hover:bg-warning/10">
                      <Clock size={15} /> Suspend
                    </button>
                    <button onClick={() => lifecycle(deactivateInstitution, 'Deactivate', true)} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-bold text-error hover:bg-error/10">
                      <AlertTriangle size={15} /> Deactivate
                    </button>
                  </>
                )}
                {['suspended', 'inactive'].includes(selected.status) && (
                  <button onClick={() => lifecycle(reactivateInstitution, 'Reactivate')} className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-bold text-brand-teal hover:bg-brand-teal/10">
                    <RefreshCw size={15} /> Reactivate
                  </button>
                )}
                <button
                  onClick={() => { transitionForm.reset(); setTransitionOpen(true); }}
                  className="w-full mt-2 bg-brand-teal text-white py-2 rounded-lg text-sm font-bold hover:bg-brand-teal-dark"
                >
                  Apply Transition
                </button>
              </div>
            </Card>

            <Card title="Next Step">
              <p className="text-sm text-text-secondary">
                Department-level records are managed under Schools / Courses / Units, and the calendar
                under Academic Years / Semesters.
              </p>
            </Card>
          </div>
        </div>

        {transitionOpen && (
          <Modal title="Apply Institution Transition" subtitle="A direct transition is audited and applied immediately." onClose={() => setTransitionOpen(false)} wide>
            <form onSubmit={transitionForm.handleSubmit(applyTransition)} className="sc-form gap-3">
              <Field label="New Campus Role">
                <select {...transitionForm.register('new_campus_role')} className={inputClass}>
                  <option value="">Unchanged</option>
                  {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </Field>
              <Field label="New Type">
                <select {...transitionForm.register('new_type')} className={inputClass}>
                  <option value="">Unchanged</option>
                  {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </Field>
              <Field label="New Parent Institution" className="md:col-span-2">
                <select {...transitionForm.register('new_parent_institution_id')} className={inputClass}>
                  <option value="">Unchanged / none</option>
                  {mainCampuses.filter((c) => c.id !== selected.id).map((c) => (
                    <option key={c.id} value={c.id}>{c.code} — {c.name}</option>
                  ))}
                </select>
              </Field>
              <Field label="Reason" className="md:col-span-2">
                <textarea {...transitionForm.register('reason')} className={inputClass} rows={2} />
              </Field>
              <Field label="Reference" className="md:col-span-2">
                <input {...transitionForm.register('reference')} className={inputClass} placeholder="Optional reference" />
              </Field>
              <div className="md:col-span-2 flex gap-2">
                <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                  {busy ? 'Applying…' : 'Apply Transition'}
                </button>
                <button type="button" onClick={() => setTransitionOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
              </div>
            </form>
          </Modal>
        )}
      </div>
    );
  }

  async function approveOrReject(fn, label, reason) {
    if (!window.confirm(`${label} this institution?`)) return;
    setBusy(true);
    try {
      await fn(selected.id, reason);
      toast.success(`${label} successful`);
      refreshSelected(selected.id);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Institutions"
        subtitle="Universities, colleges, TVET institutions and their branches."
        actions={
          <button onClick={() => { createForm.reset(emptyCreate); resetLogoPicker(); setCreateOpen(true); }} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
            <Plus size={16} /> New Institution
          </button>
        }
      />

      <Card>
        <div className="sc-no-grid mb-3">
          <select className={inputClass} value={regionFilter} onChange={(e) => { setRegionFilter(e.target.value); setCountyFilter(''); }}><option value="">All regions</option>{regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select>
          <select className={inputClass} value={countyFilter} onChange={(e) => setCountyFilter(e.target.value)}><option value="">All counties</option>{counties.filter((c) => !regionFilter || String(c.region_id) === regionFilter).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <select className={inputClass} value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}><option value="">All institution types</option>{TYPES.map((t) => <option key={t} value={t}>{t.replaceAll('_', ' ')}</option>)}</select>
        </div>
        <div className="flex items-center gap-2">
          <Search size={16} className="text-text-secondary" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by name or code" className={inputClass} />
          <button onClick={load} className="flex items-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5 whitespace-nowrap">
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </Card>

      <Card title={`Institutions (${filtered.length})`}>
        {loading ? (
          <Loading />
        ) : filtered.length === 0 ? (
          <Empty>No institutions found.</Empty>
        ) : (
          <Table head={['Name', 'Code', 'Type', 'Levels of Study', 'Role', 'County', 'Registered Students', 'Status', 'Actions']} colSpan={9}>
            {filtered.map((inst) => (
              <tr key={inst.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{inst.name}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{inst.code}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{inst.type}</td>
                <td className="py-2 pr-3 text-text-secondary text-xs">{(inst.study_levels || []).map(studyLevelLabel).join(', ') || 'Not specified'}</td>
                <td className="py-2 pr-3 text-text-secondary">{inst.campus_role}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{inst.county_id}</td>
                <td className="py-2 pr-3 text-text-primary font-bold">{(registrationStats.institutions[inst.id] || 0).toLocaleString()}</td>
                <td className="py-2 pr-3"><Badge tone={statusTone(inst.status)}>{inst.status}</Badge></td>
                <td className="py-2">
                  <button onClick={() => openInstitution(inst.id)} className="text-brand-teal text-xs font-bold hover:underline">Open</button>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {createOpen && (
        <Modal title="Create Institution" subtitle="Branches must reference a main campus." onClose={() => { setCreateOpen(false); resetLogoPicker(); }} wide>
          <form onSubmit={createForm.handleSubmit(create)} className="sc-form gap-3">
            <Field label="Name">
              <input {...createForm.register('name', { required: true, minLength: 2 })} className={inputClass} required />
            </Field>
            <Field label="Short Name">
              <input {...createForm.register('short_name')} className={inputClass} />
            </Field>
            <Field label="Type">
              <select {...createForm.register('type')} className={inputClass}>
                {TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </Field>
            <Field label="Levels of Study Offered" className="md:col-span-2">
              <div className="sc-no-grid">
                {STUDY_LEVELS.map(([value, label]) => <label key={value} className="flex items-center gap-2 text-sm text-text-secondary"><input type="checkbox" value={value} {...createForm.register('study_levels')} />{label}</label>)}
              </div>
            </Field>
            <Field label="Campus Role">
              <select {...createForm.register('campus_role')} className={inputClass}>
                {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </Field>
            <Field label="County">
              <select {...createForm.register('county_id', { required: true })} className={inputClass} required>
                <option value="">Select county</option>
                {counties.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </Field>
            {campusRole === 'branch' && (
              <Field label="Parent Main Campus" className="md:col-span-2">
                <select {...createForm.register('parent_institution_id', { required: true })} className={inputClass} required>
                  <option value="">Select main campus</option>
                  {mainCampuses.map((c) => <option key={c.id} value={c.id}>{c.code} — {c.name}</option>)}
                </select>
              </Field>
            )}
            <Field label="Physical Address" className="md:col-span-2">
              <input {...createForm.register('physical_address')} className={inputClass} />
            </Field>
            <Field label="Email">
              <input type="email" {...createForm.register('email')} className={inputClass} />
            </Field>
            <Field label="Phone">
              <input {...createForm.register('phone')} className={inputClass} />
            </Field>
            <Field label="Website" className="md:col-span-2">
              <input {...createForm.register('website')} className={inputClass} />
            </Field>
            <Field label="Official Emblem" className="md:col-span-2">
              <div className="flex items-center gap-3">
                <div className="flex h-14 w-14 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-border bg-background">
                  {logoPreview ? (
                    <img src={logoPreview} alt="Emblem preview" className="h-full w-full object-contain" />
                  ) : (
                    <span className="text-[0.65rem] text-text-secondary">No logo</span>
                  )}
                </div>
                <div className="min-w-0 flex-1">
                  <input type="file" accept="image/png,image/jpeg,image/webp" onChange={pickLogo} className="block w-full text-xs text-text-secondary" />
                  <p className="mt-1 text-xs text-text-secondary">PNG, JPEG or WebP · max 2 MB. Optional.</p>
                </div>
              </div>
            </Field>
            <div className="md:col-span-2 flex gap-2 pt-1">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Creating…' : 'Create Institution'}
              </button>
              <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
