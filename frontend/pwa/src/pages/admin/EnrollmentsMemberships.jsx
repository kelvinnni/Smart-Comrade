import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import {
  listInstitutions, listSchools, listCourses, listAcademicYears, listSemesters,
  listStudentEnrollments, createStudentEnrollment,
  listUnitMemberships, createUnitMembership,
} from '../../services/adminService';
import {
  PageHeader, Card, Field, inputClass, Loading, Table, Empty, Badge, statusTone,
} from '../../components/admin/AdminUI';
import { UserPlus, List, RefreshCw } from 'lucide-react';

const emptyEnrollment = {
  user_id: '', institution_id: '', course_id: '', combination_id: '',
  academic_year_id: '', semester_id: '', start_date: '', end_date: '', notes: '',
};

export default function EnrollmentsMemberships() {
  const [tab, setTab] = useState('enrollments');
  const [institutions, setInstitutions] = useState([]);
  const [courses, setCourses] = useState([]);
  const [years, setYears] = useState([]);
  const [semesters, setSemesters] = useState([]);
  const [enrollments, setEnrollments] = useState([]);
  const [memberships, setMemberships] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filters, setFilters] = useState({ user_id: '', semester_id: '', unit_id: '' });

  const enrollForm = useForm({ defaultValues: emptyEnrollment });
  const memberForm = useForm({ defaultValues: { user_id: '', unit_id: '', semester_id: '' } });

  const instId = enrollForm.watch('institution_id');
  const yearId = enrollForm.watch('academic_year_id');

  useEffect(() => {
    (async () => {
      try {
        const res = await listInstitutions();
        setInstitutions(res.data || []);
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to load institutions');
      }
    })();
  }, []);

  const loadEnrollments = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.user_id) params.user_id = filters.user_id;
      if (filters.semester_id) params.semester_id = filters.semester_id;
      const res = await listStudentEnrollments(params);
      setEnrollments(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load enrollments');
    } finally {
      setLoading(false);
    }
  }, [filters.user_id, filters.semester_id]);

  const loadMemberships = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (filters.user_id) params.user_id = filters.user_id;
      if (filters.semester_id) params.semester_id = filters.semester_id;
      if (filters.unit_id) params.unit_id = filters.unit_id;
      const res = await listUnitMemberships(params);
      setMemberships(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load memberships');
    } finally {
      setLoading(false);
    }
  }, [filters.user_id, filters.semester_id, filters.unit_id]);

  useEffect(() => {
    loadEnrollments();
    loadMemberships();
  }, [loadEnrollments, loadMemberships]);

  useEffect(() => {
    (async () => {
      if (!instId) { setCourses([]); setYears([]); setSemesters([]); return; }
      try {
        const [sRes, yRes] = await Promise.all([
          listSchools(instId),
          listAcademicYears(instId),
        ]);
        const schoolRows = sRes.data || [];
        setYears(yRes.data || []);
        const courseLists = await Promise.all(
          schoolRows.map((s) => listCourses(s.id).then((r) => r.data || []).catch(() => [])),
        );
        setCourses(courseLists.flat());
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to load institution structure');
      }
    })();
  }, [instId]);

  useEffect(() => {
    (async () => {
      if (!yearId) { setSemesters([]); return; }
      try {
        const res = await listSemesters(yearId);
        setSemesters(res.data || []);
      } catch (e) {
        toast.error(e.response?.data?.detail || 'Failed to load semesters');
      }
    })();
  }, [yearId]);

  const createEnrollment = async (data) => {
    if (!data.course_id || !data.academic_year_id || !data.semester_id) {
      toast.error('Select an institution, course, academic year and semester.');
      return;
    }
    try {
      const payload = {
        user_id: data.user_id,
        institution_id: data.institution_id,
        course_id: data.course_id,
        academic_year_id: data.academic_year_id,
        semester_id: data.semester_id,
        start_date: data.start_date,
      };
      if (data.combination_id) payload.combination_id = data.combination_id;
      if (data.end_date) payload.end_date = data.end_date;
      if (data.notes) payload.notes = data.notes;
      await createStudentEnrollment(payload);
      toast.success('Enrollment created');
      enrollForm.reset(emptyEnrollment);
      loadEnrollments();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create enrollment');
    }
  };

  const createMembership = async (data) => {
    try {
      await createUnitMembership({
        user_id: data.user_id,
        unit_id: data.unit_id,
        semester_id: data.semester_id,
      });
      toast.success('Unit membership created');
      memberForm.reset({ user_id: '', unit_id: '', semester_id: '' });
      loadMemberships();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create membership');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Enrollments & Memberships"
        subtitle="Enroll students into courses and add them to semester units."
      />

      <div className="flex gap-2">
        {[
          ['enrollments', 'Enrollments', UserPlus],
          ['memberships', 'Unit Memberships', List],
        ].map(([key, label, Icon]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`flex-1 flex items-center justify-center gap-2 px-4 py-3 rounded-lg font-bold text-sm transition-colors ${
              tab === key ? 'bg-brand-teal text-white shadow-md' : 'border border-border text-text-secondary hover:bg-brand-teal/5'
            }`}
          >
            <Icon size={16} /> {label}
          </button>
        ))}
      </div>

      <Card title="Filters">
        <div className="sc-no-grid">
          <input
            value={filters.user_id}
            onChange={(e) => setFilters({ ...filters, user_id: e.target.value })}
            placeholder="User ID"
            className={inputClass}
          />
          <input
            value={filters.semester_id}
            onChange={(e) => setFilters({ ...filters, semester_id: e.target.value })}
            placeholder="Semester ID"
            className={inputClass}
          />
          {tab === 'memberships' && (
            <input
              value={filters.unit_id}
              onChange={(e) => setFilters({ ...filters, unit_id: e.target.value })}
              placeholder="Unit ID"
              className={inputClass}
            />
          )}
          <button
            onClick={() => (tab === 'enrollments' ? loadEnrollments() : loadMemberships())}
            className="flex items-center justify-center gap-2 border border-border px-3 py-2 rounded-lg text-sm font-bold text-text-secondary hover:bg-brand-teal/5"
          >
            <RefreshCw size={14} /> Refresh
          </button>
        </div>
      </Card>

      {tab === 'enrollments' ? (
        <>
          <Card title="New Enrollment" subtitle="Courses are loaded from the schools of the selected institution.">
            <form onSubmit={enrollForm.handleSubmit(createEnrollment)} className="sc-form gap-3">
              <Field label="User ID">
                <input {...enrollForm.register('user_id', { required: true })} className={inputClass} required />
              </Field>
              <Field label="Institution">
                <select {...enrollForm.register('institution_id', { required: true })} className={inputClass} required>
                  <option value="">Select</option>
                  {institutions.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
                </select>
              </Field>
              <Field label="Course">
                <select {...enrollForm.register('course_id', { required: true })} className={inputClass} required>
                  <option value="">Select</option>
                  {courses.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </Field>
              <Field label="Academic Year">
                <select {...enrollForm.register('academic_year_id', { required: true })} className={inputClass} required>
                  <option value="">Select</option>
                  {years.map((y) => <option key={y.id} value={y.id}>{y.name}</option>)}
                </select>
              </Field>
              <Field label="Semester">
                <select {...enrollForm.register('semester_id', { required: true })} className={inputClass} required>
                  <option value="">Select</option>
                  {semesters.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
              </Field>
              <Field label="Combination ID">
                <input {...enrollForm.register('combination_id')} className={inputClass} />
              </Field>
              <Field label="Start Date">
                <input type="date" {...enrollForm.register('start_date', { required: true })} className={inputClass} required />
              </Field>
              <Field label="End Date">
                <input type="date" {...enrollForm.register('end_date')} className={inputClass} />
              </Field>
              <Field label="Notes">
                <input {...enrollForm.register('notes')} className={inputClass} />
              </Field>
              <div className="md:col-span-3">
                <button type="submit" className="w-full bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">
                  Create Enrollment
                </button>
              </div>
            </form>
          </Card>

          <Card title={`Enrollments (${enrollments.length})`}>
            {loading ? (
              <Loading />
            ) : enrollments.length === 0 ? (
              <Empty>No enrollments found.</Empty>
            ) : (
              <Table head={['User', 'Institution', 'Course', 'Year', 'Semester', 'Status', 'Start', 'End']} colSpan={8}>
                {enrollments.map((e) => (
                  <tr key={e.id} className="border-b border-border/50">
                    <td className="py-2 pr-3 text-text-primary font-mono text-xs">{e.user_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{e.institution_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{e.course_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{e.academic_year_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{e.semester_id}</td>
                    <td className="py-2 pr-3"><Badge tone={statusTone(e.status)}>{e.status}</Badge></td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{e.start_date}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{e.end_date || '—'}</td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        </>
      ) : (
        <>
          <Card title="New Unit Membership" subtitle="Unit memberships are scoped to a semester.">
            <form onSubmit={memberForm.handleSubmit(createMembership)} className="sc-form gap-3">
              <Field label="User ID">
                <input {...memberForm.register('user_id', { required: true })} className={inputClass} required />
              </Field>
              <Field label="Unit ID">
                <input {...memberForm.register('unit_id', { required: true })} className={inputClass} required />
              </Field>
              <Field label="Semester ID">
                <input {...memberForm.register('semester_id', { required: true })} className={inputClass} required />
              </Field>
              <div className="flex items-end">
                <button type="submit" className="w-full bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark">
                  Create Membership
                </button>
              </div>
            </form>
          </Card>

          <Card title={`Unit Memberships (${memberships.length})`}>
            {loading ? (
              <Loading />
            ) : memberships.length === 0 ? (
              <Empty>No unit memberships found.</Empty>
            ) : (
              <Table head={['User', 'Unit', 'Semester', 'Status', 'Confirmation', 'Confirmed', 'Declined']} colSpan={7}>
                {memberships.map((m) => (
                  <tr key={m.id} className="border-b border-border/50">
                    <td className="py-2 pr-3 text-text-primary font-mono text-xs">{m.user_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{m.unit_id}</td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{m.semester_id}</td>
                    <td className="py-2 pr-3"><Badge tone={statusTone(m.status)}>{m.status}</Badge></td>
                    <td className="py-2 pr-3"><Badge tone={statusTone(m.confirmation_status)}>{m.confirmation_status}</Badge></td>
                    <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{m.confirmed_at || '—'}</td>
                    <td className="py-2 text-text-secondary font-mono text-xs">{m.declined_at || '—'}</td>
                  </tr>
                ))}
              </Table>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
