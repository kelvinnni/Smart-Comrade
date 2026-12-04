import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { CheckCircle2, Clock3, Play, Plus, RefreshCw, Square } from 'lucide-react'
import {
  createProductivityTask,
  createTimeBlock,
  endStudySession,
  getProductivityInsights,
  listProductivityTasks,
  listStudySessions,
  listTimeBlocks,
  startStudySession,
  updateProductivityTask,
} from '../../services/appService'
import { errorMessage, fmtDateTime, humanise } from '../../utils/format'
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

const iso = (value) => (value ? new Date(value).toISOString() : undefined)

export default function ProductivityPage() {
  const [tasks, setTasks] = useState([])
  const [blocks, setBlocks] = useState([])
  const [sessions, setSessions] = useState([])
  const [insights, setInsights] = useState(null)
  const [activeSession, setActiveSession] = useState(null)
  const [loading, setLoading] = useState(true)
  const [taskOpen, setTaskOpen] = useState(false)
  const [blockOpen, setBlockOpen] = useState(false)
  const [working, setWorking] = useState(false)

  const taskForm = useForm({ defaultValues: { priority: 'medium' } })
  const blockForm = useForm({ defaultValues: { block_type: 'study' } })

  const load = async () => {
    setLoading(true)
    const settled = await Promise.allSettled([
      listProductivityTasks({ include_closed: false }),
      listTimeBlocks(),
      listStudySessions(),
      getProductivityInsights(30),
    ])
    if (settled[0].status === 'fulfilled') setTasks(settled[0].value.data || [])
    if (settled[1].status === 'fulfilled') setBlocks(settled[1].value.data || [])
    if (settled[2].status === 'fulfilled') setSessions(settled[2].value.data || [])
    if (settled[3].status === 'fulfilled') setInsights(settled[3].value.data || null)
    if (settled[0].status === 'rejected') toast.error(errorMessage(settled[0].reason, 'Could not load tasks.'))
    setLoading(false)
  }

  useEffect(() => {
    load()
  }, [])

  const addTask = async (data) => {
    setWorking(true)
    try {
      await createProductivityTask({
        title: data.title,
        description: data.description || undefined,
        category: data.category || undefined,
        priority: data.priority,
        due_date: iso(data.due_date),
      })
      setTaskOpen(false)
      taskForm.reset({ priority: 'medium' })
      await load()
      toast.success('Task added.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not add the task.'))
    } finally {
      setWorking(false)
    }
  }

  const toggleTask = async (task) => {
    try {
      await updateProductivityTask(task.id, {
        status: task.status === 'completed' ? 'pending' : 'completed',
      })
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not update the task.'))
    }
  }

  const addBlock = async (data) => {
    setWorking(true)
    try {
      await createTimeBlock({
        title: data.title,
        start_at: iso(data.start_at),
        end_at: iso(data.end_at),
        block_type: data.block_type,
        notes: data.notes || undefined,
        is_flexible: Boolean(data.is_flexible),
      })
      setBlockOpen(false)
      blockForm.reset({ block_type: 'study' })
      await load()
      toast.success('Time block added.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not add the time block.'))
    } finally {
      setWorking(false)
    }
  }

  const start = async () => {
    setWorking(true)
    try {
      const { data } = await startStudySession({})
      setActiveSession(data)
      toast.success('Study session started.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not start a study session.'))
    } finally {
      setWorking(false)
    }
  }

  const stop = async () => {
    if (!activeSession) return
    setWorking(true)
    try {
      const { data } = await endStudySession(activeSession.id, {})
      setActiveSession(null)
      await load()
      toast.success(`Session ended after ${data.duration_minutes || 0} minutes.`)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not end the session.'))
    } finally {
      setWorking(false)
    }
  }

  const study = insights?.study
  const taskStats = insights?.tasks

  return (
    <div className="space-y-6">
      <PageHeader
        title="Productivity"
        subtitle="Tasks, personal time blocks and study sessions from the productivity module. All records are scoped to your account."
        actions={
          <>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
            <button type="button" onClick={() => setTaskOpen(true)} className={buttonPrimary}><Plus size={16} /> New task</button>
          </>
        }
      />

      <div className="sc-no-grid">
        {[
          ['Open tasks', tasks.length, Clock3],
          ['Completed', taskStats?.completed ?? 0, CheckCircle2],
          ['Study hours (30d)', study?.total_hours ?? 0, Clock3],
          ['Sessions (30d)', study?.sessions ?? 0, Play],
        ].map(([label, value, Icon]) => (
          <div key={label} className="rounded-2xl border border-border bg-surface p-5">
            <div className="flex items-center justify-between">
              <p className="text-xs font-bold uppercase tracking-wide text-text-secondary">{label}</p>
              <Icon size={18} className="text-brand-teal" />
            </div>
            <p className="mt-2 text-2xl font-bold text-text-primary">{value}</p>
          </div>
        ))}
      </div>

      <div className="sc-no-grid">
        <Card
          title="Tasks"
          actions={<button type="button" onClick={() => setTaskOpen(true)} className="text-sm font-bold text-brand-teal hover:underline">Add task</button>}
        >
          {loading ? <Spinner /> : !tasks.length ? <Empty title="No open tasks" description="Plan your next piece of academic work." icon={CheckCircle2} /> : (
            <div className="divide-y divide-border">
              {tasks.map((task) => (
                <div key={task.id} className="flex items-start gap-3 py-3">
                  <button type="button" onClick={() => toggleTask(task)} className={`mt-0.5 rounded-full border p-1 ${task.status === 'completed' ? 'border-success text-success' : 'border-border text-text-secondary'}`} aria-label="Toggle task">
                    <CheckCircle2 size={16} />
                  </button>
                  <div className="min-w-0 flex-1">
                    <p className={`font-bold ${task.status === 'completed' ? 'text-text-secondary line-through' : 'text-text-primary'}`}>{task.title}</p>
                    <p className="mt-0.5 text-xs text-text-secondary">
                      {humanise(task.priority)} · {task.due_date ? `due ${fmtDateTime(task.due_date)}` : 'no due date'}
                    </p>
                  </div>
                  <Badge tone={task.priority === 'high' ? 'error' : task.priority === 'low' ? 'neutral' : 'warning'}>{humanise(task.priority)}</Badge>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card
          title="Study session"
          actions={<button type="button" onClick={() => setBlockOpen(true)} className="text-sm font-bold text-brand-teal hover:underline">Add time block</button>}
        >
          <div className="rounded-xl bg-background p-4">
            <p className="text-sm text-text-secondary">
              {activeSession ? `Running since ${fmtDateTime(activeSession.started_at)}.` : 'Start a session when you begin focused study.'}
            </p>
            {activeSession ? (
              <button type="button" onClick={stop} disabled={working} className={`${buttonPrimary} mt-3 bg-error hover:bg-error/90`}><Square size={15} /> End session</button>
            ) : (
              <button type="button" onClick={start} disabled={working} className={`${buttonPrimary} mt-3`}><Play size={15} /> Start session</button>
            )}
          </div>
          <div className="mt-4">
            <p className="mb-2 text-xs font-bold uppercase tracking-wide text-text-secondary">Recent sessions</p>
            {!sessions.length ? <p className="text-sm text-text-secondary">No sessions recorded.</p> : sessions.slice(0, 5).map((session) => (
              <div key={session.id} className="flex items-center justify-between border-b border-border py-2 text-sm">
                <span className="text-text-primary">{session.topic || 'Study session'}</span>
                <span className="text-xs text-text-secondary">{session.duration_minutes ? `${session.duration_minutes} min` : 'open'}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <Card title="Personal time blocks" subtitle="Blocks are private to your productivity calendar.">
        {!blocks.length ? <p className="text-sm text-text-secondary">No time blocks yet.</p> : (
          <div className="sc-no-grid">
            {blocks.map((block) => (
              <div key={block.id} className="rounded-xl border border-border p-4">
                <div className="flex items-center justify-between gap-2">
                  <p className="font-bold text-text-primary">{block.title}</p>
                  <Badge tone="neutral">{humanise(block.block_type)}</Badge>
                </div>
                <p className="mt-1 text-xs text-text-secondary">{fmtDateTime(block.start_at)} to {fmtDateTime(block.end_at)}</p>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={taskOpen} title="New task" onClose={() => setTaskOpen(false)}>
        <form onSubmit={taskForm.handleSubmit(addTask)} className="space-y-4">
          <Field label="Title" error={taskForm.formState.errors.title?.message}>
            <input className={inputClass} {...taskForm.register('title', { required: 'Title is required' })} />
          </Field>
          <Field label="Description"><textarea rows={3} className={inputClass} {...taskForm.register('description')} /></Field>
          <div className="sc-no-grid">
            <Field label="Priority">
              <select className={inputClass} {...taskForm.register('priority')}>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
            </Field>
            <Field label="Due date"><input type="datetime-local" className={inputClass} {...taskForm.register('due_date')} /></Field>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setTaskOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={working} className={buttonPrimary}>{working ? 'Saving…' : 'Add task'}</button>
          </div>
        </form>
      </Modal>

      <Modal open={blockOpen} title="New time block" onClose={() => setBlockOpen(false)}>
        <form onSubmit={blockForm.handleSubmit(addBlock)} className="space-y-4">
          <Field label="Title" error={blockForm.formState.errors.title?.message}>
            <input className={inputClass} {...blockForm.register('title', { required: 'Title is required' })} />
          </Field>
          <div className="sc-no-grid">
            <Field label="Starts"><input type="datetime-local" className={inputClass} {...blockForm.register('start_at', { required: true })} /></Field>
            <Field label="Ends"><input type="datetime-local" className={inputClass} {...blockForm.register('end_at', { required: true })} /></Field>
          </div>
          <Field label="Block type">
            <select className={inputClass} {...blockForm.register('block_type')}>
              <option value="study">Study</option>
              <option value="revision">Revision</option>
              <option value="project">Project</option>
              <option value="personal">Personal</option>
            </select>
          </Field>
          <Field label="Notes"><textarea rows={2} className={inputClass} {...blockForm.register('notes')} /></Field>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setBlockOpen(false)} className={buttonSecondary}>Cancel</button>
            <button type="submit" disabled={working} className={buttonPrimary}>{working ? 'Saving…' : 'Add block'}</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
