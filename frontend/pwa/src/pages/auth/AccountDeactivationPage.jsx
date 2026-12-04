import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { AlertTriangle } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { deactivateAccount } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import {
  Field,
  PageHeader,
  buttonDanger,
  inputClass,
} from '../../components/app/AppUI'

/**
 * Self-service deactivation.
 *
 * The account stays recoverable for the grace period returned by the backend;
 * signing in afterwards is blocked until it is reactivated.
 */
export default function AccountDeactivationPage() {
  const navigate = useNavigate()
  const { logout } = useAuth()
  const [password, setPassword] = useState('')
  const [reason, setReason] = useState('')
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    if (!confirm) {
      toast.error('Confirm that you understand what deactivation does.')
      return
    }
    setBusy(true)
    try {
      const { data } = await deactivateAccount({
        password,
        reason: reason.trim() || undefined,
        confirm: true,
      })
      // Clear the session first; this page lives under the protected shell, so
      // the confirmation is shown on its public route instead.
      await logout()
      navigate('/deactivated', { replace: true, state: { result: data } })
    } catch (error) {
      toast.error(errorMessage(error, 'Could not deactivate your account.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <PageHeader
        title="Deactivate account"
        subtitle="Deactivation blocks sign-in and hides your profile. It is not the same as deleting your data."
      />

      <div className="flex gap-3 border border-warning/40 bg-warning/10 p-4 text-sm text-text-primary">
        <AlertTriangle className="mt-0.5 shrink-0 text-warning" size={20} />
        <div className="space-y-2">
          <p className="font-bold">What happens when you deactivate</p>
          <ul className="list-disc space-y-1 pl-4 text-text-secondary">
            <li>You are signed out of every session on this device immediately.</li>
            <li>You cannot sign in until the account is reactivated.</li>
            <li>Your records are retained so the account can be restored within the grace period.</li>
            <li>After the grace period ends, recovery is handled by an administrator.</li>
          </ul>
        </div>
      </div>

      <form onSubmit={submit} className="space-y-4 border-t border-border pt-5">
        <Field label="Password" hint="Proves that you, not someone using an open session, requested this.">
          <input
            type="password"
            className={inputClass}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </Field>

        <Field label="Reason (optional)" hint="Shared with administrators to help improve the service. Maximum 500 characters.">
          <textarea
            className={`${inputClass} min-h-[96px]`}
            maxLength={500}
            value={reason}
            onChange={(event) => setReason(event.target.value)}
            placeholder="Tell us why you are leaving, if you are willing to."
          />
        </Field>

        <label className="flex items-start gap-3 border-t border-border pt-4 text-sm text-text-primary">
          <input
            type="checkbox"
            className="mt-1 h-4 w-4 accent-error"
            checked={confirm}
            onChange={(event) => setConfirm(event.target.checked)}
          />
          <span>I understand that I will be signed out and unable to sign in until the account is reactivated.</span>
        </label>

        <button type="submit" disabled={busy || !confirm} className={buttonDanger}>
          {busy ? 'Deactivating…' : 'Deactivate my account'}
        </button>
      </form>
    </div>
  )
}
