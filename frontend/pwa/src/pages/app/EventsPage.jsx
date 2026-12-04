import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { CalendarDays, ExternalLink, RefreshCw } from 'lucide-react'
import { joinEvent, listEvents } from '../../services/appService'
import { errorMessage, fmtDateTime, humanise } from '../../utils/format'
import { Badge, Card, Empty, PageHeader, Spinner, buttonPrimary, buttonSecondary } from '../../components/app/AppUI'

export default function EventsPage() {
  const [events, setEvents] = useState([])
  const [includePast, setIncludePast] = useState(false)
  const [loading, setLoading] = useState(true)
  const [joinLink, setJoinLink] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listEvents({ include_past: includePast, limit: 100 })
      setEvents(data.events || [])
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load events.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [includePast])

  const join = async (eventId) => {
    try {
      const { data } = await joinEvent(eventId)
      setJoinLink(data.join_url)
      toast.success('Join link ready.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not join the event.'))
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Academic events"
        subtitle="Seminars, forums and other published events available to your account."
        actions={
          <>
            <label className="inline-flex items-center gap-2 text-sm font-bold text-text-primary">
              <input type="checkbox" checked={includePast} onChange={(event) => setIncludePast(event.target.checked)} /> Include past
            </label>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
          </>
        }
      />

      {joinLink && (
        <div className="rounded-xl border border-success/30 bg-success/10 p-4 text-sm text-success">
          Your join link is ready.{' '}
          <a href={joinLink} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 font-bold underline">
            Open meeting <ExternalLink size={14} />
          </a>
        </div>
      )}

      {loading ? (
        <Spinner label="Loading events…" />
      ) : !events.length ? (
        <Empty title="No events found" description="Published events will appear here." icon={CalendarDays} />
      ) : (
        <div className="sc-no-grid">
          {events.map((event) => (
            <Card key={event.id}>
              <div className="mb-2 flex flex-wrap items-center gap-1.5">
                <Badge>{humanise(event.event_type)}</Badge>
                <Badge tone="neutral">{humanise(event.scope_type)}</Badge>
                <Badge tone={event.status === 'published' ? 'success' : 'warning'}>{humanise(event.status)}</Badge>
              </div>
              <h2 className="text-lg font-bold text-text-primary font-heading">{event.title}</h2>
              <p className="mt-2 text-sm text-text-secondary">{fmtDateTime(event.starts_at)}</p>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                <span className="text-xs text-text-secondary">
                  {event.max_participants ? `Capacity ${event.max_participants}` : 'Open capacity'}
                </span>
                <button type="button" onClick={() => join(event.id)} disabled={event.status !== 'published'} className={buttonPrimary}>
                  Join event
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card title="About events">
        <p className="text-sm text-text-secondary">
          Events are created through the platform's event administration. This page shows published events available to you and supplies the meeting link when you join.
        </p>
      </Card>
    </div>
  )
}
