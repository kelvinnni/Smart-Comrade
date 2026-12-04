import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { BellRing, RefreshCw } from 'lucide-react'
import { getNotificationPreferences, updateNotificationPreferences } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import {
  Card,
  PageHeader,
  Spinner,
  buttonPrimary,
  buttonSecondary,
} from '../../components/app/AppUI'

const CHANNELS = [
  { key: 'email_enabled', label: 'Email', hint: 'Messages sent to your verified email address.' },
  { key: 'sms_enabled', label: 'SMS', hint: 'Short messages sent to your phone number.' },
  { key: 'push_enabled', label: 'Push notifications', hint: 'Alerts delivered to a signed-in device.' },
  { key: 'in_app_enabled', label: 'In-app', hint: 'Shown in the notification list while you are signed in.' },
]

const TOPICS = [
  { key: 'group_activity', label: 'Group activity', hint: 'Posts, replies and membership changes in your groups.' },
  { key: 'announcements', label: 'Announcements', hint: 'Notices published by your institution or administrators.' },
  { key: 'elections', label: 'Elections', hint: 'Candidate lists, voting windows and published results.' },
  { key: 'assessments', label: 'Assessments', hint: 'New assessments, deadlines, publishing and results.' },
  { key: 'events', label: 'Events', hint: 'Event schedules, reminders and changes.' },
  { key: 'opportunities', label: 'Opportunities', hint: 'Internships, attachments, scholarships and tenders.' },
  { key: 'marketing', label: 'Product news', hint: 'Occasional news about Smart Comrade itself.' },
]

const ALL_KEYS = [...CHANNELS, ...TOPICS].map((item) => item.key)

function PreferenceRow({ item, checked, onChange }) {
  return (
    <label className="flex cursor-pointer items-start justify-between gap-4 border-b border-border py-4 last:border-b-0">
      <span>
        <span className="block text-sm font-bold text-text-primary">{item.label}</span>
        <span className="mt-0.5 block text-xs text-text-secondary">{item.hint}</span>
      </span>
      <input
        type="checkbox"
        className="mt-1 h-4 w-4 accent-brand-teal"
        checked={checked}
        onChange={(event) => onChange(item.key, event.target.checked)}
      />
    </label>
  )
}

export default function NotificationPreferencesPage() {
  const [preferences, setPreferences] = useState(null)
  const [saved, setSaved] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await getNotificationPreferences()
      setPreferences(data)
      setSaved(data)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load your notification preferences.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    getNotificationPreferences()
      .then(({ data }) => {
        if (cancelled) return
        setPreferences(data)
        setSaved(data)
      })
      .catch((error) => {
        if (!cancelled) toast.error(errorMessage(error, 'Could not load your notification preferences.'))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  const toggle = (key, value) => {
    setPreferences((current) => ({ ...current, [key]: value }))
  }

  const changed = preferences && saved
    ? ALL_KEYS.filter((key) => Boolean(preferences[key]) !== Boolean(saved[key]))
    : []

  const save = async () => {
    if (changed.length === 0) {
      toast('No changes to save.', { icon: 'ℹ️' })
      return
    }
    setBusy(true)
    try {
      const payload = Object.fromEntries(changed.map((key) => [key, Boolean(preferences[key])]))
      const { data } = await updateNotificationPreferences(payload)
      setPreferences(data)
      setSaved(data)
      toast.success('Notification preferences saved.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not save your notification preferences.'))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <Spinner label="Loading notification preferences…" />

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notification preferences"
        subtitle="Choose how Smart Comrade reaches you and which subjects you want to hear about."
        actions={(
          <button type="button" onClick={load} className={buttonSecondary} disabled={busy}>
            <RefreshCw size={16} /> Refresh
          </button>
        )}
      />

      <Card title="Delivery channels" subtitle="A notification is delivered only through the channels you allow.">
        <div>
          {CHANNELS.map((item) => (
            <PreferenceRow
              key={item.key}
              item={item}
              checked={Boolean(preferences?.[item.key])}
              onChange={toggle}
            />
          ))}
        </div>
      </Card>

      <Card title="What you receive" subtitle="Turning a subject off stops it on every channel you allow.">
        <div>
          {TOPICS.map((item) => (
            <PreferenceRow
              key={item.key}
              item={item}
              checked={Boolean(preferences?.[item.key])}
              onChange={toggle}
            />
          ))}
        </div>
      </Card>

      <div className="flex flex-wrap items-center gap-3 border-t border-border pt-5">
        <button type="button" onClick={save} disabled={busy || changed.length === 0} className={buttonPrimary}>
          <BellRing size={16} /> {busy ? 'Saving…' : 'Save preferences'}
        </button>
        <span className="text-xs text-text-secondary">
          {changed.length === 0
            ? 'All preferences are saved.'
            : `${changed.length} unsaved change${changed.length === 1 ? '' : 's'}.`}
        </span>
        {changed.length > 0 && (
          <button
            type="button"
            onClick={() => setPreferences(saved)}
            className="text-xs font-bold text-brand-teal hover:underline"
            disabled={busy}
          >
            Discard changes
          </button>
        )}
      </div>

      <p className="text-xs text-text-secondary">
        Security notices about your account are always delivered, even when other notifications are turned off.
      </p>
    </div>
  )
}
