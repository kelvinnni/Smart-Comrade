import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Bell, Check, RefreshCw, X } from 'lucide-react'
import {
  acknowledgeNotification,
  dismissNotification,
  listNotifications,
  markNotificationsRead,
} from '../../services/appService'
import { errorMessage, fmtDateTime, humanise } from '../../utils/format'
import { Badge, Card, Empty, PageHeader, Spinner, buttonSecondary, inputClass } from '../../components/app/AppUI'

const CATEGORIES = [
  'academic', 'assessment', 'election', 'impeachment', 'event', 'administrative',
  'opportunity', 'project', 'announcement', 'emergency', 'system', 'security',
]

export default function NotificationsPage() {
  const [items, setItems] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [category, setCategory] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await listNotifications({
        unread_only: unreadOnly,
        category: category || undefined,
        limit: 100,
      })
      setItems(data.notifications || [])
      setUnreadCount(data.unread_count || 0)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load notifications.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [unreadOnly, category])

  const markAll = async () => {
    try {
      await markNotificationsRead()
      await load()
      toast.success('All notifications marked read.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not mark notifications read.'))
    }
  }

  const dismiss = async (notificationId) => {
    try {
      await dismissNotification(notificationId)
      setItems((current) => current.filter((item) => item.id !== notificationId))
    } catch (error) {
      toast.error(errorMessage(error, 'Could not dismiss the notification.'))
    }
  }

  const acknowledge = async (notificationId) => {
    try {
      await acknowledgeNotification(notificationId)
      await load()
      toast.success('Notification acknowledged.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not acknowledge the notification.'))
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        subtitle={`${unreadCount} unread notification${unreadCount === 1 ? '' : 's'}.`}
        actions={
          <>
            <button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>
            <button type="button" onClick={markAll} className={buttonSecondary}><Check size={16} /> Mark all read</button>
          </>
        }
      />

      <div className="sc-no-grid rounded-2xl border border-border bg-surface p-4">
        <label className="flex items-center gap-2 text-sm font-bold text-text-primary">
          <input type="checkbox" checked={unreadOnly} onChange={(event) => setUnreadOnly(event.target.checked)} />
          Unread only
        </label>
        <select className={inputClass} value={category} onChange={(event) => setCategory(event.target.value)}>
          <option value="">All categories</option>
          {CATEGORIES.map((item) => <option key={item} value={item}>{humanise(item)}</option>)}
        </select>
      </div>

      {loading ? (
        <Spinner label="Loading notifications…" />
      ) : !items.length ? (
        <Empty title="No notifications" description="Academic, assessment and platform notices will appear here." icon={Bell} />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id} className={item.status === 'unread' ? 'border-brand-teal/30' : ''}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="mb-1 flex flex-wrap items-center gap-1.5">
                    <Badge tone={item.priority === 'critical' ? 'error' : item.priority === 'important' ? 'warning' : 'neutral'}>
                      {humanise(item.priority)}
                    </Badge>
                    <Badge tone="info">{humanise(item.category)}</Badge>
                    {item.status === 'unread' && <Badge tone="warning">Unread</Badge>}
                    {item.requires_acknowledgment && item.status !== 'acknowledged' && <Badge tone="error">Acknowledgment required</Badge>}
                  </div>
                  <h2 className="font-bold text-text-primary font-heading">{item.title}</h2>
                  <p className="mt-1 whitespace-pre-wrap text-sm text-text-secondary">{item.body}</p>
                  <p className="mt-2 text-xs text-text-secondary">{fmtDateTime(item.created_at)}</p>
                </div>
                <div className="flex shrink-0 gap-1">
                  {item.requires_acknowledgment && (
                    <button type="button" onClick={() => acknowledge(item.id)} className="rounded-lg p-2 text-brand-teal hover:bg-brand-teal/10" aria-label="Acknowledge">
                      <Check size={16} />
                    </button>
                  )}
                  <button type="button" onClick={() => dismiss(item.id)} className="rounded-lg p-2 text-text-secondary hover:bg-background" aria-label="Dismiss">
                    <X size={16} />
                  </button>
                </div>
              </div>
              {item.link_url && (
                <a href={item.link_url} className="mt-3 inline-block text-sm font-bold text-brand-teal hover:underline">
                  Open related item
                </a>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
