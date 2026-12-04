import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { BadgeCheck, MailWarning } from 'lucide-react'
import { acceptInvitation } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary, buttonSecondary } from '../../components/app/AppUI'

/**
 * Administrative invitation acceptance.
 *
 * The invite is issued by an administrator and carries a single-use token in
 * the emailed link. The invited email address is fixed by the invitation, so
 * this screen never asks for it; it collects only the identity details and
 * password that the backend requires to create the account.
 */
export default function AcceptInvitationPage() {
  const [params] = useSearchParams()
  const token = params.get('token') || ''
  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    phone: '',
    password: '',
    confirm: '',
  })
  const [busy, setBusy] = useState(false)
  const [accepted, setAccepted] = useState(null)

  const update = (field) => (event) => setForm((current) => ({ ...current, [field]: event.target.value }))

  const submit = async (event) => {
    event.preventDefault()
    if (!token) {
      toast.error('This invitation link is missing its token.')
      return
    }
    if (form.password !== form.confirm) {
      toast.error('The two passwords do not match.')
      return
    }
    setBusy(true)
    try {
      const { data } = await acceptInvitation({
        token,
        first_name: form.first_name.trim(),
        last_name: form.last_name.trim(),
        phone: form.phone.trim() || undefined,
        password: form.password,
      })
      setAccepted(data)
      toast.success('Invitation accepted. You can now sign in.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not accept this invitation.'))
    } finally {
      setBusy(false)
    }
  }

  if (!token) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
        <div className="w-full max-w-md border border-border bg-surface p-7">
          <MailWarning className="mb-4 text-warning" size={36} />
          <h1 className="font-heading text-2xl font-bold text-text-primary">Invitation link incomplete</h1>
          <p className="mt-2 text-sm text-text-secondary">
            Open the invitation link from your email again, or ask the administrator who invited you for a new one.
          </p>
          <Link to="/login" className={`${buttonSecondary} mt-6`}>Back to sign in</Link>
        </div>
      </div>
    )
  }

  if (accepted) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
        <div className="w-full max-w-md border border-border bg-surface p-7">
          <BadgeCheck className="mb-4 text-success" size={40} />
          <h1 className="font-heading text-2xl font-bold text-text-primary">Access granted</h1>
          <p className="mt-2 text-sm text-text-secondary">
            Your administrator account for {accepted.email} is active. Sign in with the password you just set.
          </p>
          <div className="mt-4 space-y-2 border-t border-border pt-4 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Name</span>
              <span className="font-bold text-text-primary">{accepted.first_name} {accepted.last_name}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Account status</span>
              <span className="font-bold capitalize text-text-primary">Active</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Email</span>
              <span className="font-bold text-text-primary">{accepted.email_verified ? 'Verified' : 'Pending verification'}</span>
            </div>
          </div>
          <Link to={`/login?email=${encodeURIComponent(accepted.email)}`} className={`${buttonPrimary} mt-6 w-full`}>
            Sign in
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background px-4 py-10 font-serif">
      <div className="mx-auto w-full max-w-lg">
        <Link to="/login" className="mb-6 inline-block text-sm font-bold text-brand-teal hover:underline">
          Back to sign in
        </Link>

        <header className="mb-6 border-b border-border pb-5">
          <p className="sc-eyebrow mb-2">Administrative invitation</p>
          <h1 className="font-heading text-3xl font-bold text-text-primary">Accept your invitation</h1>
          <p className="mt-2 text-sm text-text-secondary">
            Your email address and role were fixed when the invitation was issued. Set your name and password to
            activate the account.
          </p>
        </header>

        <form onSubmit={submit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="First name">
              <input className={inputClass} value={form.first_name} onChange={update('first_name')} required />
            </Field>
            <Field label="Last name">
              <input className={inputClass} value={form.last_name} onChange={update('last_name')} required />
            </Field>
          </div>

          <Field label="Phone (optional)" hint="Used for account recovery and SMS codes.">
            <input className={inputClass} value={form.phone} onChange={update('phone')} placeholder="+254…" />
          </Field>

          <Field label="Password" hint="At least 8 characters.">
            <input
              type="password"
              className={inputClass}
              value={form.password}
              onChange={update('password')}
              minLength={8}
              maxLength={72}
              required
            />
          </Field>

          <Field label="Confirm password">
            <input
              type="password"
              className={inputClass}
              value={form.confirm}
              onChange={update('confirm')}
              minLength={8}
              maxLength={72}
              required
            />
          </Field>

          <button type="submit" disabled={busy} className={`${buttonPrimary} w-full`}>
            {busy ? 'Activating account…' : 'Accept invitation'}
          </button>

          <p className="text-center text-xs text-text-secondary">
            Invitations expire and can be used once. If the link has expired, contact the administrator who invited
            you.
          </p>
        </form>
      </div>
    </div>
  )
}
