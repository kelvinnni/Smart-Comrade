import { useCallback, useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { toast } from 'react-hot-toast';
import { listRegions, createRegion, listCounties, createCounty } from '../../services/adminService';
import {
  PageHeader, Card, Field, inputClass, Loading, Table, Empty,
} from '../../components/admin/AdminUI';
import { MapPin, Plus } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function AcademicStructure() {
  const [regions, setRegions] = useState([]);
  const [counties, setCounties] = useState([]);
  const [selectedRegion, setSelectedRegion] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);

  const regionForm = useForm({ defaultValues: { name: '', code: '' } });
  const countyForm = useForm({ defaultValues: { name: '', code: '' } });

  const loadRegions = useCallback(async () => {
    setLoading(true);
    try {
      const res = await listRegions();
      setRegions(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load regions');
    } finally {
      setLoading(false);
    }
  }, []);

  const loadCounties = useCallback(async (regionId) => {
    try {
      const res = await listCounties(regionId);
      setCounties(res.data || []);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to load counties');
    }
  }, []);

  useEffect(() => { loadRegions(); }, [loadRegions]);

  const selectRegion = (region) => {
    setSelectedRegion(region);
    setCounties([]);
    loadCounties(region.id);
  };

  const submitRegion = async (data) => {
    setBusy(true);
    try {
      await createRegion(data);
      toast.success('Region created');
      regionForm.reset();
      loadRegions();
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create region');
    } finally {
      setBusy(false);
    }
  };

  const submitCounty = async (data) => {
    if (!selectedRegion) return;
    setBusy(true);
    try {
      await createCounty({ region_id: selectedRegion.id, name: data.name, code: data.code });
      toast.success('County created');
      countyForm.reset();
      loadCounties(selectedRegion.id);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to create county');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Academic Structure"
        subtitle="Manage regions, counties, institutions, courses and academic years."
      />

      <div className="sc-no-grid">
        {[
          ['Institutions', '/admin/institutions', 'Group institutions by region, county and type.'],
          ['Schools and Courses', '/admin/schools-courses-units', 'Manage schools, courses, units and year levels.'],
          ['Academic Years', '/admin/academic-years-semesters', 'Manage academic years and semesters.'],
          ['Enrollments and Memberships', '/admin/enrollments', 'Review learner and group enrollment records.'],
          ['Institution Transitions', '/admin/institution-transitions', 'Review institution changes.'],
          ['Unit Approval Queue', '/admin/unit-approvals', 'Review scanned course units and process overdue proposals.'],
        ].map(([label, href, description]) => (
          <Link key={href} to={href} className="rounded-xl border border-border bg-surface p-4 hover:border-brand-teal">
            <span className="font-bold text-text-primary">{label}</span>
            <p className="mt-1 text-sm text-text-secondary">{description}</p>
          </Link>
        ))}
      </div>

      <Card title="Regions" subtitle="Create a region, then open it to manage its counties.">
        <form onSubmit={regionForm.handleSubmit(submitRegion)} className="sc-form gap-3 mb-5">
          <Field label="Region Name">
            <input {...regionForm.register('name', { required: true })} className={inputClass} required />
          </Field>
          <Field label="Region Code">
            <input {...regionForm.register('code', { required: true })} className={inputClass} placeholder="e.g. COAST" required />
          </Field>
          <div className="flex items-end">
            <button disabled={busy} type="submit" className="w-full flex items-center justify-center gap-2 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
              <Plus size={15} /> Create Region
            </button>
          </div>
        </form>

        {loading ? (
          <Loading />
        ) : regions.length === 0 ? (
          <Empty>No regions found. Create one above.</Empty>
        ) : (
          <Table head={['Name', 'Code', 'Created', 'Actions']} colSpan={4}>
            {regions.map((r) => (
              <tr key={r.id} className="border-b border-border/50">
                <td className="py-2 pr-3 text-text-primary">{r.name}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{r.code}</td>
                <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{r.created_at}</td>
                <td className="py-2">
                  <button onClick={() => selectRegion(r)} className="flex items-center gap-1 text-brand-teal text-xs font-bold hover:underline">
                    <MapPin size={13} /> Counties
                  </button>
                </td>
              </tr>
            ))}
          </Table>
        )}
      </Card>

      {selectedRegion && (
        <Card
          title={`Counties in ${selectedRegion.name}`}
          subtitle={`Region code: ${selectedRegion.code}`}
          actions={
            <button onClick={() => setSelectedRegion(null)} className="flex items-center gap-1 text-xs font-bold text-text-secondary hover:text-brand-teal">
              Back to regions
            </button>
          }
        >
          <form onSubmit={countyForm.handleSubmit(submitCounty)} className="sc-form gap-3 mb-5">
            <Field label="County Name">
              <input {...countyForm.register('name', { required: true })} className={inputClass} required />
            </Field>
            <Field label="County Code">
              <input {...countyForm.register('code', { required: true })} className={inputClass} placeholder="e.g. MSA" required />
            </Field>
            <div className="flex items-end">
              <button disabled={busy} type="submit" className="w-full flex items-center justify-center gap-2 bg-brand-teal text-white py-2 font-bold rounded-lg hover:bg-brand-teal-dark disabled:opacity-60">
                <Plus size={15} /> Create County
              </button>
            </div>
          </form>

          {counties.length === 0 ? (
            <Empty>No counties in this region yet.</Empty>
          ) : (
            <Table head={['Name', 'Code', 'Region ID', 'Created']} colSpan={4}>
              {counties.map((c) => (
                <tr key={c.id} className="border-b border-border/50">
                  <td className="py-2 pr-3 text-text-primary">{c.name}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{c.code}</td>
                  <td className="py-2 pr-3 text-text-secondary font-mono text-xs">{c.region_id}</td>
                  <td className="py-2 text-text-secondary font-mono text-xs">{c.created_at}</td>
                </tr>
              ))}
            </Table>
          )}
        </Card>
      )}
    </div>
  );
}
