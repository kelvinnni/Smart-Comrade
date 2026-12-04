import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { CalendarDays, ClipboardList, RefreshCw } from 'lucide-react'
import { createTeachingClass, getTeachingAttendance, listTeachingClasses } from '../../services/appService'
import { errorMessage, fmtDateTime } from '../../utils/format'
import { Badge, Card, Empty, Field, PageHeader, Spinner, buttonPrimary, buttonSecondary, inputClass } from '../../components/app/AppUI'

export default function TeachingClassesPage() {
  const [classes, setClasses] = useState([])
  const [attendance, setAttendance] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ unit_id: '', title: '', starts_at: '', ends_at: '', location: '', virtual_link: '' })
  const load = useCallback(async () => {
    setLoading(true)
    try { const { data } = await listTeachingClasses(); setClasses(data || []) }
    catch (e) { toast.error(errorMessage(e, 'Could not load your classes.')) }
    finally { setLoading(false) }
  }, [])
  useEffect(() => { load() }, [load])
  const create = async (e) => {
    e.preventDefault(); setSaving(true)
    try {
      await createTeachingClass({ ...form, starts_at: new Date(form.starts_at).toISOString(), ends_at: new Date(form.ends_at).toISOString(), location: form.location || null, virtual_link: form.virtual_link || null })
      toast.success('Class scheduled'); setForm({ unit_id: '', title: '', starts_at: '', ends_at: '', location: '', virtual_link: '' }); await load()
    } catch (err) { toast.error(errorMessage(err, 'Could not schedule class.')) }
    finally { setSaving(false) }
  }
  const showAttendance = async (item) => {
    try { const { data } = await getTeachingAttendance(item.id); setAttendance({ ...data, title: item.title }) }
    catch (e) { toast.error(errorMessage(e, 'Could not load attendance.')) }
  }
  return <div className="space-y-6">
    <PageHeader title="Teaching classes" subtitle="Schedule classes, see your timetable, and review attendance with student consent controls." actions={<button onClick={load} className={buttonSecondary}><RefreshCw size={16}/> Refresh</button>} />
    <Card title="Schedule a class" subtitle="Use the unit ID assigned to your lecturer account. Scheduling rules are enforced by the server.">
      <form onSubmit={create} className="sc-form gap-4">
        <Field label="Unit ID"><input className={inputClass} required value={form.unit_id} onChange={e=>setForm({...form,unit_id:e.target.value})}/></Field>
        <Field label="Class title"><input className={inputClass} required minLength={3} value={form.title} onChange={e=>setForm({...form,title:e.target.value})}/></Field>
        <Field label="Starts"><input type="datetime-local" className={inputClass} required value={form.starts_at} onChange={e=>setForm({...form,starts_at:e.target.value})}/></Field>
        <Field label="Ends"><input type="datetime-local" className={inputClass} required value={form.ends_at} onChange={e=>setForm({...form,ends_at:e.target.value})}/></Field>
        <Field label="Location"><input className={inputClass} value={form.location} onChange={e=>setForm({...form,location:e.target.value})}/></Field>
        <Field label="Virtual meeting link"><input type="url" className={inputClass} value={form.virtual_link} onChange={e=>setForm({...form,virtual_link:e.target.value})}/></Field>
        <div className="sm:col-span-2"><button disabled={saving} className={buttonPrimary}><CalendarDays size={16}/>{saving?'Scheduling…':'Schedule class'}</button></div>
      </form>
    </Card>
    <section className="space-y-3"><h2 className="text-xl font-bold">Your classes</h2>{loading?<Spinner label="Loading classes…"/>:!classes.length?<Empty title="No classes scheduled" description="Scheduled classes will appear here." icon={CalendarDays}/>:classes.map(item=><Card key={item.id}><div className="flex flex-wrap items-start justify-between gap-3"><div><div className="flex gap-2"><Badge>{item.status}</Badge><Badge tone="neutral">{item.consent_mode}</Badge></div><h3 className="mt-2 font-bold">{item.title}</h3><p className="text-sm text-text-secondary">{fmtDateTime(item.starts_at)} – {fmtDateTime(item.ends_at)} · Unit {item.unit_id}</p>{item.location&&<p className="text-sm text-text-secondary">{item.location}</p>}</div><button className={buttonSecondary} onClick={()=>showAttendance(item)}><ClipboardList size={16}/> Attendance</button></div></Card>)}</section>
    {attendance&&<Card title={`Attendance · ${attendance.title}`} subtitle={`${attendance.total} participants · ${attendance.mode}${attendance.count_only?' · names hidden by consent mode':''}`} actions={<button className={buttonSecondary} onClick={()=>setAttendance(null)}>Close</button>}><div className="sc-no-grid">{Object.entries(attendance.classification_counts||{}).map(([name,count])=><div key={name} className="rounded-lg border border-border p-3 capitalize">{name.replaceAll('_',' ')}: <strong>{count}</strong></div>)}</div>{!attendance.count_only&&<div className="mt-4 space-y-2">{(attendance.participants||[]).map((p,i)=><div key={p.user_id||i} className="rounded border border-border p-3 text-sm">{p.name||p.full_name||p.user_id||'Participant'} · {p.classification||'attendance recorded'}</div>)}</div>}</Card>}
  </div>
}
