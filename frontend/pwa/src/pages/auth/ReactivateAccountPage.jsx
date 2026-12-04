import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { RotateCcw } from 'lucide-react'
import { reactivateAccount } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary, buttonSecondary } from '../../components/app/AppUI'

/**
 * Reactivation of a self-deactivated account inside its grace period.
 *
 * The endpoint is keyed by email and returns the restored user; it does not
 * issue a session, so the user is sent to sign in afterwards.
 */
export default function ReactivateAccountPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setBusy(true)
    try {
      const { data } = await reactivateAccount(email.trim(), password)
      toast.success(`Welcome back, ${data?.first_name || 'your account is active again'}.`)
      navigate(`/login?email=${encodeURIComponent(email.trim())}`, { replace: true })
    } catch (error) {
      toast.error(errorMessage(error, 'Could not reactivate this account.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
      <div className="w-full max-w-md border border-border bg-surface p-7">
        <RotateCcw className="mb-4 text-brand-teal" size={36} />
        <h1 className="font-heading text-2xl font-bold text-text-primary">Reactivate your account</h1>
        <p className="mt-2 text-sm text-text-secondary">
          Use the email and password of the account you deactivated. Reactivation is possible only within the grace
          period.
        </p>

        <form onSubmit={submit} className="mt-6 space-y-4">
          <Field label="Email">
            <input
              type="email"
              className={inputClass}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </Field>
          <Field label="Password">
            <input
              type="password"
              className={inputClass}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </Field>
          <button type="submit" disabled={busy} className={`${buttonPrimary} w-full`}>
            {busy ? 'Reactivating…' : 'Reactivate account'}
          </button>
        </form>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-4 text-xs">
          <Link to="/login" className={buttonSecondary}>Back to sign in</Link>
          <span className="text-text-secondary">
            Grace period expired? Contact an administrator to recover the account.
          </span>
        </div>
      </div>
    </div>
  )
}
