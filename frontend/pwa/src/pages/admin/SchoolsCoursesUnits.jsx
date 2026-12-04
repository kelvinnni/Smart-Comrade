import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listRegions, listCounties, listInstitutions, getAcademicRegistrationStatistics, listSchools, createSchool, updateSchool, deactivateSchool, reactivateSchool,
  listCourses, createCourse, updateCourse, deactivateCourse, reactivateCourse,
  listUnits, createUnit, updateUnit, deactivateUnit, reactivateUnit,
} from '../../services/adminService';
import {
  PageHeader, Card, Badge, Modal, Field, inputClass, Loading, Table, Empty, statusTone,
} from '../../components/admin/AdminUI';
import { Plus, Pencil } from 'lucide-react';

export default function SchoolsCoursesUnits() {
  const [level, setLevel] = useState('institutions');
  const [institutions, setInstitutions] = useState([]);
  const [regions, setRegions] = useState([]);
  const [counties, setCounties] = useState([]);
  const [regionId, setRegionId] = useState('');
  const [countyId, setCountyId] = useState('');
  const [institutionType, setInstitutionType] = useState('');
  const [registrationStats, setRegistrationStats] = useState({ institutions: {}, schools: {} });
  const [schools, setSchools] = useState([]);
  const [courses, setCourses] = useState([]);
  const [units, setUnits] = useState([]);
  const [institution, setInstitution] = useState(null);
  const [school, setSchool] = useState(null);
  const [course, setCourse] = useState(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [modal, setModal] = useState(null); // { type: 'create'|'edit', item }
  const [editItem, setEditItem] = useState(null);

  const form = useForm({
    defaultValues: {
      name: '', code: '', description: '', duration_years: '', year_level: '', semester_number: '',
    },
  });

  const loadInstitutions = useCallback(async () => {
    setLoading(true);
    try {
      const [iRes, rRes, cRes] = await Promise.all([listInstitutions(), listRegions(), listCounties()]);
      setInstitutions(iRes.data || []);
      setRegions(rRes.data || []);
      setCounties(cRes.data || []);
      try {
        const statsRes = await getAcademicRegistrationStatistics();
        setRegistrationStats(statsRes.data || { institutions: {}, schools: {} });
      } catch {
        setRegistrationStats({ institutions: {}, schools: {} });
        toast.error('Student registration counts could not be loaded.');
      }
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load institutions');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadInstitutions(); }, [loadInstitutions]);

  const openInstitution = async (inst) => {
    setInstitution(inst);
    setSchool(null);
    setCourse(null);
    setLevel('schools');
    setLoading(true);
    try {
      const res = await listSchools(inst.id);
      setSchools(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load schools');
    } finally {
      setLoading(false);
    }
  };

  const openSchool = async (s) => {
    setSchool(s);
    setCourse(null);
    setLevel('courses');
    setLoading(true);
    try {
      const res = await listCourses(s.id);
      setCourses(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load courses');
    } finally {
      setLoading(false);
    }
  };

  const openCourse = async (c) => {
    setCourse(c);
    setLevel('units');
    setLoading(true);
    try {
      const res = await listUnits({ course_id: c.id });
      setUnits(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load units');
    } finally {
      setLoading(false);
    }
  };

  const reload = async () => {
    if (level === 'schools' && institution) {
      const res = await listSchools(institution.id);
      setSchools(res.data || []);
    } else if (level === 'courses' && school) {
      const res = await listCourses(school.id);
      setCourses(res.data || []);
    } else if (level === 'units' && course) {
      const res = await listUnits({ course_id: course.id });
      setUnits(res.data || []);
    }
  };

  const openCreate = () => {
    form.reset({
      name: '', code: '', description: '', duration_years: '', year_level: '', semester_number: '',
    });
    setEditItem(null);
    setModal({ type: 'create' });
  };

  const openEdit = (item) => {
    form.reset({
      name: item.name || '',
      code: item.code || '',
      description: item.description || '',
      duration_years: item.duration_years ?? '',
      year_level: item.year_level ?? '',
      semester_number: item.semester_number ?? '',
    });
    setEditItem(item);
    setModal({ type: 'edit' });
  };

  const save = async (data) => {
    setBusy(true);
    try {
      if (level === 'schools') {
        if (modal.type === 'create') {
          await createSchool({
            institution_id: institution.id,
            name: data.name,
            description: data.description || null,
          });
        } else {
          await updateSchool(editItem.id, {
            name: data.name,
            description: data.description || null,
          });
        }
      } else if (level === 'courses') {
        const payload = {
          name: data.name,
          code: data.code,
          description: data.description || null,
        };
        if (data.duration_years) payload.duration_years = Number(data.duration_years);
        if (modal.type === 'create') {
          await createCourse({ school_id: school.id, ...payload });
        } else {
          await updateCourse(editItem.id, payload);
        }
      } else if (level === 'units') {
        const payload = {
          name: data.name,
          code: data.code,
          description: data.description || null,
        };
        if (data.year_level) payload.year_level = Number(data.year_level);
        if (data.semester_number) payload.semester_number = Number(data.semester_number);
        if (modal.type === 'create') {
          await createUnit({ course_id: course.id, ...payload });
        } else {
          await updateUnit(editItem.id, payload);
        }
      }
      toast.success(modal.type === 'create' ? 'Created' : 'Updated');
      setModal(null);
      setEditItem(null);
      reload();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Save failed');
    } finally {
      setBusy(false);
    }
  };

  const toggle = async (item) => {
    const isActive = item.status === 'active';
    const label = isActive ? 'Deactivate' : 'Reactivate';
    let reason;
    if (isActive) {
      reason = window.prompt('Deactivation reason:');
      if (!reason) return;
    }
    if (!window.confirm(`${label} ${item.name}?`)) return;
    try {
      if (level === 'schools') {
        await (isActive ? deactivateSchool(item.id, reason) : reactivateSchool(item.id));
      } else if (level === 'courses') {
        await (isActive ? deactivateCourse(item.id, reason) : reactivateCourse(item.id));
      } else {
        await (isActive ? deactivateUnit(item.id, reason) : reactivateUnit(item.id));
      }
      toast.success(`${label} successful`);
      reload();
    } catch (e) {
      toast.error(e.response?.data?.detail || `${label} failed`);
    }
  };

  const back = () => {
    if (level === 'units') { setLevel('courses'); setCourse(null); }
    else if (level === 'courses') { setLevel('schools'); setSchool(null); }
    else if (level === 'schools') { setLevel('institutions'); setInstitution(null); }
  };

  const title = level === 'schools'
    ? `Schools at ${institution?.name}`
    : level === 'courses'
      ? `Courses at ${school?.name}`
      : level === 'units'
        ? `Units in ${course?.name}`
        : 'Academic Hierarchy';

  const items = level === 'schools' ? schools : level === 'courses' ? courses : units;
  const visibleInstitutions = institutions.filter((i) => {
    const county = counties.find((c) => String(c.id) === String(i.county_id));
    return (!regionId || String(county?.region_id) === regionId) && (!countyId || String(i.county_id) === countyId) && (!institutionType || i.type === institutionType);
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        subtitle={
          level === 'institutions'
            ? 'Select an institution to manage its academic hierarchy.'
            : 'Create, edit and retire records without deleting history.'
        }
        actions={
          level !== 'institutions' ? (
            <>
              <button onClick={back} className="flex items-center gap-1 text-xs font-bold text-text-secondary hover:text-brand-teal">
                Back
              </button>
              <button onClick={openCreate} className="flex items-center gap-2 bg-brand-teal text-white px-4 py-2.5 text-sm font-bold rounded-lg hover:bg-brand-teal-dark">
                <Plus size={16} /> New {level === 'schools' ? 'School' : level === 'courses' ? 'Course' : 'Unit'}
              </button>
            </>
          ) : null
        }
      />

      <Card>
        {level === 'institutions' ? (
          <>
          <div className="sc-no-grid mb-4">
            <select className={inputClass} value={regionId} onChange={(e) => { setRegionId(e.target.value); setCountyId(''); }}><option value="">All regions</option>{regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select>
            <select className={inputClass} value={countyId} onChange={(e) => setCountyId(e.target.value)}><option value="">All counties</option>{counties.filter((c) => !regionId || String(c.region_id) === regionId).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
            <select className={inputClass} value={institutionType} onChange={(e) => setInstitutionType(e.target.value)}><option value="">All institution types</option>{[...new Set(institutions.map((i) => i.type).filter(Boolean))].map((type) => <option key={type} value={type}>{type.replaceAll('_', ' ')}</option>)}</select>
          </div>
          {loading ? (
            <Loading />
          ) : visibleInstitutions.length === 0 ? (
            <Empty>No institutions found. Create one under Institutions first.</Empty>
          ) : (
            <Table head={['Name', 'Code', 'Type', 'Registered Students', 'Status', 'Actions']} colSpan={6}>
              {visibleInstitutions.map((i) => (
                <tr key={i.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary">{i.name}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{i.code}</td>
                  <td className="py-2 pr-3 text-text-secondary text-xs">{i.type}</td>
                  <td className="py-2 pr-3 text-text-primary font-bold">{(registrationStats.institutions[i.id] || 0).toLocaleString()}</td>
                  <td className="py-2 pr-3"><Badge tone={statusTone(i.status)}>{i.status}</Badge></td>
                  <td className="py-2">
                    <button onClick={() => openInstitution(i)} className="text-brand-teal text-xs font-bold hover:underline">
                      Open schools
                    </button>
                  </td>
                </tr>
              ))}
            </Table>
          )}</>
        ) : (
          <>
            <div className="text-xs text-text-secondary mb-3">
              {institution?.name}{school ? ` / ${school.name}` : ''}{course ? ` / ${course.name}` : ''}
            </div>
            {loading ? (
              <Loading />
            ) : items.length === 0 ? (
              <Empty>No records at this level.</Empty>
            ) : (
              <Table
                head={
                  level === 'schools'
                    ? ['Name', 'Code', 'Registered Students', 'Description', 'Status', 'Actions']
                    : level === 'courses'
                      ? ['Name', 'Code', 'Duration', 'Description', 'Status', 'Actions']
                      : ['Name', 'Code', 'Year', 'Semester', 'Description', 'Status', 'Actions']
                }
                colSpan={level === 'units' ? 7 : 6}
              >
                {items.map((item) => (
                  <tr key={item.id} className="border-b border-border/50">
                    <td className="py-2 pr-3 text-text-primary">{item.name}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{item.code}</td>
                    {level === 'schools' && <td className="py-2 pr-3 text-text-primary font-bold">{(registrationStats.schools[item.id] || 0).toLocaleString()}</td>}
                    {level === 'courses' && <td className="py-2 pr-3 text-text-secondary">{item.duration_years ?? '—'}</td>}
                    {level === 'units' && (
                      <>
                        <td className="py-2 pr-3 text-text-secondary">{item.year_level ?? '—'}</td>
                        <td className="py-2 pr-3 text-text-secondary">{item.semester_number ?? '—'}</td>
                      </>
                    )}
                    <td className="py-2 pr-3 text-text-secondary text-xs max-w-[14rem] truncate" title={item.description || ''}>
                      {item.description || '—'}
                    </td>
                    <td className="py-2 pr-3"><Badge tone={statusTone(item.status)}>{item.status}</Badge></td>
                    <td className="py-2">
                      <div className="flex flex-wrap gap-2">
                        {level === 'schools' && (
                          <button onClick={() => openSchool(item)} className="text-brand-teal text-xs font-bold hover:underline">Open courses</button>
                        )}
                        {level === 'courses' && (
                          <button onClick={() => openCourse(item)} className="text-brand-teal text-xs font-bold hover:underline">Open units</button>
                        )}
                        <button onClick={() => openEdit(item)} className="flex items-center gap-1 text-text-secondary text-xs font-bold hover:underline">
                          <Pencil size={13} /> Edit
                        </button>
                        <button
                          onClick={() => toggle(item)}
                          className={`text-xs font-bold hover:underline ${item.status === 'active' ? 'text-error' : 'text-success'}`}
                        >
                          {item.status === 'active' ? 'Deactivate' : 'Reactivate'}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </Table>
            )}
          </>
        )}
      </Card>

      {modal && (
        <Modal
          title={`${modal.type === 'create' ? 'New' : 'Edit'} ${level === 'schools' ? 'School' : level === 'courses' ? 'Course' : 'Unit'}`}
          onClose={() => setModal(null)}
        >
          <form onSubmit={form.handleSubmit(save)} className="space-y-3">
            <Field label="Name">
              <input {...form.register('name', { required: true, minLength: 2 })} className={inputClass} required />
            </Field>
            {level !== 'schools' && <Field label="Code">
              <input {...form.register('code', { required: true })} className={inputClass} required />
            </Field>}
            {level === 'courses' && (
              <Field label="Duration (years)">
                <input type="number" min="1" max="10" {...form.register('duration_years')} className={inputClass} />
              </Field>
            )}
            {level === 'units' && (
              <div className="sc-no-grid">
                <Field label="Year Level">
                  <input type="number" min="1" max="10" {...form.register('year_level')} className={inputClass} />
                </Field>
                <Field label="Semester Number">
                  <input type="number" min="1" max="3" {...form.register('semester_number')} className={inputClass} />
                </Field>
              </div>
            )}
            <Field label="Description">
              <textarea {...form.register('description')} className={inputClass} rows={3} />
            </Field>
            <div className="flex gap-2">
              <button disabled={busy} type="submit" className="flex-1 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                {busy ? 'Saving…' : 'Save'}
              </button>
              <button type="button" onClick={() => setModal(null)} className="px-4 py-2 text-text-secondary hover:bg-border rounded-lg">Cancel</button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
