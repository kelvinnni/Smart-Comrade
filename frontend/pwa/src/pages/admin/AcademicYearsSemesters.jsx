import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listRegions, listCounties, listInstitutions, listAcademicYears, createAcademicYear, updateAcademicYear,
  activateAcademicYear, completeAcademicYear, deactivateAcademicYear,
  listSemesters, createSemester, updateSemester, activateSemester,
  completeSemester, deactivateSemester,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Calendar, Plus, Pencil } from 'lucide-react';

const emptyYear = { name: '', start_date: '', end_date: '' };

export default function AcademicYearsSemesters() {
  const [institutions, setInstitutions] = useState([]);
  const [regions, setRegions] = useState([]);
  const [counties, setCounties] = useState([]);
  const [regionId, setRegionId] = useState('');
  const [countyId, setCountyId] = useState('');
  const [institutionType, setInstitutionType] = useState('');
  const [years, setYears] = useState([]);
  const [semesters, setSemesters] = useState([]);
  const [selectedInst, setSelectedInst] = useState('');
  const [selectedYear, setSelectedYear] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [yearModal, setYearModal] = useState(false);
  const [semesterModal, setSemesterModal] = useState(false);
  const [editYear, setEditYear] = useState(null);
  const [editSemester, setEditSemester] = useState(null);

  const yearForm = useForm({ defaultValues: emptyYear });
  const semesterForm = useForm({
    defaultValues: { number: '1', name: '', start_date: '', end_date: '' },
  });

  useEffect(() => {
    (async () => {
      try {
        const [iRes, rRes, cRes] = await Promise.all([listInstitutions(), listRegions(), listCounties()]);
        setInstitutions(iRes.data || []);
        setRegions(rRes.data || []);
        setCounties(cRes.data || []);
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to load institutions');
      }
    })();
  }, []);

  const visibleInstitutions = institutions.filter((i) => {
    const county = counties.find((c) => String(c.id) === String(i.county_id));
    return (!regionId || String(county?.region_id) === regionId) && (!countyId || String(i.county_id) === countyId) && (!institutionType || i.type === institutionType);
  });

  const loadYears = useCallback(async (instId) => {
    if (!instId) { setYears([]); return; }
    setLoading(true);
    try {
      const res = await listAcademicYears(instId);
      setYears(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load academic years');
    } finally {
      setLoading(false);
    }
  }, []);

  const loadSemesters = useCallback(async (yearId) => {
    if (!yearId) { setSemesters([]); return; }
    setLoading(true);
    try {
      const res = await listSemesters(yearId);
      setSemesters(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load semesters');
    } finally {
      setLoading(false);
    }
  }, []);

  const saveYear = async (data) => {
    setBusy(true);
    try {
      if (editYear) {
        await updateAcademicYear(editYear.id, {
          name: data.name,
          start_date: data.start_date,
          end_date: data.end_date,
        });
        toast.success('Academic year updated');
      } else {
        await createAcademicYear({
          institution_id: selectedInst,
          name: data.name,
          start_date: data.start_date,
          end_date: data.end_date,
        });
        toast.success('Academic year created');
      }
      setYearModal(false);
      setEditYear(null);
      yearForm.reset(emptyYear);
      loadYears(selectedInst);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save academic year');
    } finally {
      setBusy(false);
    }
  };

  const saveSemester = async (data) => {
    if (!selectedYear) return;
    setBusy(true);
    try {
      if (editSemester) {
        await updateSemester(editSemester.id, {
          name: data.name,
          start_date: data.start_date,
          end_date: data.end_date,
        });
        toast.success('Semester updated');
      } else {
        await createSemester({
          academic_year_id: selectedYear.id,
          number: Number(data.number),
          name: data.name,
          start_date: data.start_date,
          end_date: data.end_date,
        });
        toast.success('Semester created');
      }
      setSemesterModal(false);
      setEditSemester(null);
      semesterForm.reset({ number: '1', name: '', start_date: '', end_date: '' });
      loadSemesters(selectedYear.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to save semester');
    } finally {
      setBusy(false);
    }
  };

  const runYear = async (year, fn, label, withReason = false) => {
    let reason;
    if (withReason) {
      reason = window.prompt(`${label} reason:`);
      if (!reason) return;
    }
    if (!window.confirm(`${label} ${year.name}?`)) return;
    try {
      await fn(year.id, reason);
      toast.success(`${label} successful`);
      loadYears(selectedInst);
      if (selectedYear?.id === year.id) loadSemesters(year.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    }
  };

  const runSemester = async (semester, fn, label, withReason = false) => {
    let reason;
    if (withReason) {
      reason = window.prompt(`${label} reason:`);
      if (!reason) return;
    }
    if (!window.confirm(`${label} ${semester.name}?`)) return;
    try {
      await fn(semester.id, reason);
      toast.success(`${label} successful`);
      loadSemesters(selectedYear.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Academic Years & Semesters"
        subtitle="Per-institution calendar. Only one academic year and one semester are active at a time."
      />

      <Card>
        <div className="sc-no-grid mb-3">
          <select className={inputClass} value={regionId} onChange={(e) => { setRegionId(e.target.value); setCountyId(''); setSelectedInst(''); }}><option value="">All regions</option>{regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select>
          <select className={inputClass} value={countyId} onChange={(e) => { setCountyId(e.target.value); setSelectedInst(''); }}><option value="">All counties</option>{counties.filter((c) => !regionId || String(c.region_id) === regionId).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <select className={inputClass} value={institutionType} onChange={(e) => { setInstitutionType(e.target.value); setSelectedInst(''); }}><option value="">All institution types</option>{[...new Set(institutions.map((i) => i.type).filter(Boolean))].map((type) => <option key={type} value={type}>{type.replaceAll('_', ' ')}</option>)}</select>
        </div>
        <Field label="Institution">
          <select
            value={selectedInst}
            onChange={(e) => {
              setSelectedInst(e.target.value);
              setSelectedYear(null);
              setSemesters([]);
              loadYears(e.target.value);
            }}
            className={`${inputClass} md:w-96`}
          >
            <option value="">Select an institution</option>
            {visibleInstitutions.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
          </select>
        </Field>
      </Card>

      {selectedInst && (
        <Card
          title="Academic Years"
          actions={
            <button
              onClick={() => { setEditYear(null); yearForm.reset(emptyYear); setYearModal(true); }}
              className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
            >
              <Plus size={15} /> New Year
            </button>
          }
        >
          {loading && years.length === 0 ? (
            <Loading />
          ) : years.length === 0 ? (
            <Empty>No academic years for this institution.</Empty>
          ) : (
            <Table head={['Name', 'Start', 'End', 'Status', 'Actions']} colSpan={5}>
              {years.map((y) => (
                <tr key={y.id} className={`border-b border-border/50 ${selectedYear?.id === y.id ? 'bg-brand-teal/5' : ''}`}>
                  <td className="py-2 pr-3 text-text-primary font-mono">{y.name}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{y.start_date}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{y.end_date}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(y.status)}>{y.status}</Badge></td>
                  <td className="py-2">
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => { setSelectedYear(y); loadSemesters(y.id); }}
                        className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline"
                      >
                        <Calendar size={13} /> Semesters
                      </button>
                      <button
                        onClick={() => {
                          setEditYear(y);
                          yearForm.reset({
                            name: y.name,
                            start_date: String(y.start_date).slice(0, 10),
                            end_date: String(y.end_date).slice(0, 10),
                          });
                          setYearModal(true);
                        }}
                        className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline"
                      >
                        <Pencil size={13} /> Edit
                      </button>
                      <button onClick={() => runYear(y, activateAcademicYear, 'Activate')} className="text-success text-xs font-bold hover:underline">Activate</button>
                      <button onClick={() => runYear(y, completeAcademicYear, 'Complete')} className="text-brand-teal text-xs font-bold hover:underline">Complete</button>
                      <button onClick={() => runYear(y, deactivateAcademicYear, 'Deactivate', true)} className="text-error text-xs font-bold hover:underline">Deactivate</button>
                    </div>
                  </td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      )}

      {selectedYear && (
        <Card
          title={`Semesters — ${selectedYear.name}`}
          subtitle="Semester numbering is 1 to 3."
          actions={
            <>
              <button
                onClick={() => { setSelectedYear(null); setSemesters([]); }}
                className="flex items-center gap-1 text-xs font-bold text-text-secondary hover:text-brand-teal"
              >
                Close
              </button>
              <button
                onClick={() => {
                  setEditSemester(null);
                  semesterForm.reset({ number: '1', name: '', start_date: '', end_date: '' });
                  setSemesterModal(true);
                }}
                className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2 text-sm font-bold rounded-lg hover:bg-brand-teal-dark"
              >
                <Plus size={15} /> New Semester
              </button>
            </>
          }
        >
          {loading && semesters.length === 0 ? (
            <Loading />
          ) : semesters.length === 0 ? (
            <Empty>No semesters for this academic year.</Empty>
          ) : (
            <Table head={['#', 'Name', 'Start', 'End', 'Status', 'Actions']} colSpan={6}>
              {semesters.map((s) => (
                <tr key={s.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary font-mono">{s.number}</td>
                  <td className="py-2 pr-3 text-text-primary">{s.name}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{s.start_date}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{s.end_date}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(s.status)}>{s.status}</Badge></td>
                  <td className="py-2">
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => {
                          setEditSemester(s);
                          semesterForm.reset({
                            number: String(s.number),
                            name: s.name,
                            start_date: String(s.start_date).slice(0, 10),
                            end_date: String(s.end_date).slice(0, 10),
                          });
                          setSemesterModal(true);
                        }}
                        className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline"
                      >
                        <Pencil size={13} /> Edit
                      </button>
                      <button onClick={() => runSemester(s, activateSemester, 'Activate')} className="text-success text-xs font-bold hover:underline">Activate</button>
                      <button onClick={() => runSemester(s, completeSemester, 'Complete')} className="text-brand-teal text-xs font-bold hover:underline">Complete</button>
                      <button onClick={() => runSemester(s, deactivateSemester, 'Deactivate', true)} className="text-error text-xs font-bold hover:underline">Deactivate</button>
                    </div>
                  </td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      )}

      {yearModal && (
        <Modal title={editYear ? 'Edit Academic Year' : 'New Academic Year'} onClose={() => setYearModal(false)}>
          <form onSubmit={yearForm.handleSubmit(saveYear)} className="space-y-3">
            <Field label="Name" hint="For example 2026/2027.">
              <input {...yearForm.register('name', { required: true, minLength: 4 })} className={inputClass} required />
            </Field>
            <div className="sc-no-grid">
              <Field label="Start Date">
                <input type="date" {...yearForm.register('start_date', { required: true })} className={inputClass} required />
              </Field>
              <Field label="End Date">
                <input type="date" {...yearForm.register('end_date', { required: true })} className={inputClass} required />
              </Field>
            </div>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Save'}
              </button>
              <button type="button" onClick={() => setYearModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}

      {semesterModal && (
        <Modal title={editSemester ? 'Edit Semester' : 'New Semester'} onClose={() => setSemesterModal(false)}>
          <form onSubmit={semesterForm.handleSubmit(saveSemester)} className="space-y-3">
            {!editSemester && (
              <Field label="Semester Number">
                <select {...semesterForm.register('number')} className={inputClass}>
                  {[1, 2, 3].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </Field>
            )}
            <Field label="Name">
              <input {...semesterForm.register('name', { required: true })} className={inputClass} placeholder="e.g. Semester 1" required />
            </Field>
            <div className="sc-no-grid">
              <Field label="Start Date">
                <input type="date" {...semesterForm.register('start_date', { required: true })} className={inputClass} required />
              </Field>
              <Field label="End Date">
                <input type="date" {...semesterForm.register('end_date', { required: true })} className={inputClass} required />
              </Field>
            </div>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Save'}
              </button>
              <button type="button" onClick={() => setSemesterModal(false)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
