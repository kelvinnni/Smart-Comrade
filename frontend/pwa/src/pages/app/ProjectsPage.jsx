import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { FolderKanban, Plus, RefreshCw } from 'lucide-react'
import { createProject, getProject, listProjects } from '../../services/appService'
import { errorMessage, humanise } from '../../utils/format'
import {
  Badge,
  Card,
  Empty,
  Field,
  Modal,
  PageHeader,
  Spinner,
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const PROJECT_TYPES = ['academic', 'innovation', 'research', 'community']
const VISIBILITIES = ['private', 'group', 'institution', 'cross_institution', 'public']

export default function ProjectsPage() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [createOpen, setCreateOpen] = useState(false)
  const [detail, setDetail] = useState(null)
  const [detailOpen, setDetailOpen] = useState(false)
  const [saving, setSaving] = useState(false)

  const { register, handleSubmit, reset, formState: { errors } } = useForm({
    defaultValues: { project_type: 'academic', visibility: 'private', origin: 'student_initiated' },
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listProjects({ limit: 100 })
      setProjects(data || [])
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load projects.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openCreate = () => {
    reset({ project_type: 'academic', visibility: 'private', origin: 'student_initiated' })
    setCreateOpen(true)
  }

  const submit = async (data) => {
    setSaving(true)
    try {
      await createProject({
        title: data.title,
        description: data.description || undefined,
        project_type: data.project_type,
        visibility: data.visibility,
        category: data.category || undefined,
        domain: data.domain || undefined,
        tags: data.tags ? data.tags.split(',').map((tag) => tag.trim()).filter(Boolean) : [],
        skill_needs: data.skill_needs ? data.skill_needs.split(',').map((skill) => skill.trim()).filter(Boolean) : [],
        recruitment_modes: data.recruitment_modes ? data.recruitment_modes.split(',').map((mode) => mode.trim()).filter(Boolean) : [],
        origin: data.origin,
      })
      toast.success('Project created.')
      setCreateOpen(false)
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not create the project.'))
    } finally {
      setSaving(false)
    }
  }

  const openDetail = async (projectId) => {
    setDetailOpen(true)
    setDetail(null)
    try {
      const { data } = await getProject(projectId)
      setDetail(data)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not open the project.'))
      setDetailOpen(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Projects"
        subtitle="Core project workspaces visible to your account. Private projects remain owner-and-member only."
        actions={
          <>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
            <button type="button" onClick={openCreate} className={buttonPrimary}><Plus size={16} /> New project</button>
          </>
        }
      />

      {loading ? (
        <Spinner label="Loading projects…" />
      ) : !projects.length ? (
        <Empty title="No projects visible" description="Create a project or join one through its recruitment flow." icon={FolderKanban} action={<button type="button" onClick={openCreate} className={buttonPrimary}><Plus size={16} /> New project</button>} />
      ) : (
        <div className="sc-no-grid">
          {projects.map((project) => (
            <Card key={project.id}>
              <div className="mb-2 flex flex-wrap gap-1.5">
                <Badge tone="info">{humanise(project.project_type)}</Badge>
                <Badge tone={project.visibility === 'private' ? 'neutral' : 'success'}>{humanise(project.visibility)}</Badge>
                <Badge>{humanise(project.status)}</Badge>
              </div>
              <h2 className="text-lg font-bold text-text-primary font-heading">{project.title}</h2>
              <p className="mt-1 text-xs text-text-secondary">{humanise(project.team_status || 'team status unavailable')} · {humanise(project.domain || 'general domain')}</p>
              <button type="button" onClick={() => openDetail(project.id)} className="mt-4 text-sm font-bold text-brand-teal hover:underline">Open workspace</button>
            </Card>
          ))}
        </div>
      )}

      <Modal open={createOpen} title="Create project" onClose={() => setCreateOpen(false)} wide>
        <form onSubmit={handleSubmit(submit)} className="sc-form gap-4">
          <div className="sm:col-span-2">
            <Field label="Title" error={errors.title?.message}>
              <input className={inputClass} {...register('title', { required: 'Title is required', minLength: { value: 3, message: 'Use at least 3 characters' } })} />
            </Field>
          </div>
          <div className="sm:col-span-2">
            <Field label="Description"><textarea rows={4} className={inputClass} {...register('description')} /></Field>
          </div>
          <Field label="Project type">
            <select className={inputClass} {...register('project_type')}>
              {PROJECT_TYPES.map((type) => <option key={type} value={type}>{humanise(type)}</option>)}
            </select>
          </Field>
          <Field label="Visibility">
            <select className={inputClass} {...register('visibility')}>
              {VISIBILITIES.map((visibility) => <option key={visibility} value={visibility}>{humanise(visibility)}</option>)}
            </select>
          </Field>
          <Field label="Category"><input className={inputClass} {...register('category')} /></Field>
          <Field label="Domain"><input className={inputClass} {...register('domain')} /></Field>
          <Field label="Tags" hint="Comma separated"><input className={inputClass} {...register('tags')} /></Field>
          <Field label="Skill needs" hint="Comma separated"><input className={inputClass} {...register('skill_needs')} /></Field>
          <Field label="Recruitment modes" hint="Comma separated"><input className={inputClass} {...register('recruitment_modes')} /></Field>
          <div className="flex justify-end gap-2 sm:col-span-2">
            <button type="button" onClick={() => setCreateOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={saving} className={buttonPrimary}>{saving ? 'Creating…' : 'Create project'}</button>
          </div>
        </form>
      </Modal>

      <Modal open={detailOpen} title={detail?.title || 'Project workspace'} onClose={() => setDetailOpen(false)} wide>
        {!detail ? <Spinner label="Loading project…" /> : (
          <div className="space-y-4">
            <div className="flex flex-wrap gap-1.5">
              <Badge tone="info">{humanise(detail.project_type)}</Badge>
              <Badge>{humanise(detail.status)}</Badge>
              <Badge tone="neutral">{humanise(detail.visibility)}</Badge>
            </div>
            <p className="whitespace-pre-wrap text-sm text-text-secondary">{detail.description || 'No description.'}</p>
            <div>
              <p className="mb-2 text-xs font-bold uppercase tracking-wide text-text-secondary">Members</p>
              {!detail.members?.length ? <p className="text-sm text-text-secondary">No active members returned.</p> : (
                <div className="space-y-2">
                  {detail.members.map((member) => (
                    <div key={member.user_id} className="flex items-center justify-between rounded-lg bg-background px-3 py-2 text-xs">
                      <span className="font-mono text-text-secondary">{member.user_id}</span>
                      <span className="font-bold text-text-primary">{(member.roles || []).join(', ') || 'member'}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
            {detail.tags?.length > 0 && <div className="flex flex-wrap gap-1.5">{detail.tags.map((tag) => <Badge key={tag} tone="neutral">{tag}</Badge>)}</div>}
          </div>
        )}
      </Modal>
    </div>
  )
}
