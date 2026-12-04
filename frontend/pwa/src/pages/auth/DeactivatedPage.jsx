import { Link, useLocation } from 'react-router-dom'
import { CircleSlash } from 'lucide-react'
import { fmtDateTime } from '../../utils/format'
import { buttonSecondary } from '../../components/app/AppUI'

/**
 * Public confirmation after deactivation.
 *
 * This route sits outside the authenticated shell because the session is
 * cleared as soon as the account is deactivated.
 */
export default function DeactivatedPage() {
  const location = useLocation()
  const result = location.state?.result || null

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
      <div className="w-full max-w-md border border-border bg-surface p-7">
        <CircleSlash className="mb-4 text-warning" size={40} />
        <h1 className="font-heading text-2xl font-bold text-text-primary">Account deactivated</h1>
        <p className="mt-2 text-sm text-text-secondary">
          You have been signed out and the account can no longer sign in.
        </p>

        {result ? (
          <div className="mt-5 space-y-3 border-t border-border pt-5 text-sm">
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Deactivated</span>
              <span className="font-bold text-text-primary">{fmtDateTime(result.deactivated_at)}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Reactivate before</span>
              <span className="font-bold text-text-primary">{fmtDateTime(result.reactivation_deadline)}</span>
            </div>
            <div className="flex justify-between gap-4">
              <span className="text-text-secondary">Grace period</span>
              <span className="font-bold text-text-primary">{result.grace_period_days} days</span>
            </div>
          </div>
        ) : (
          <p className="mt-5 border-t border-border pt-5 text-sm text-text-secondary">
            Sign in again to check the reactivation deadline for this account.
          </p>
        )}

        <p className="mt-4 text-sm text-text-secondary">
          {result?.message || 'Reactivation is possible during the grace period.'} To restore access, use the
          reactivation screen with the account email and password.
        </p>

        <div className="mt-6 flex flex-wrap gap-2 border-t border-border pt-5">
          <Link to="/reactivate" className={buttonSecondary}>Reactivate an account</Link>
          <Link to="/" className="inline-flex items-center justify-center px-4 py-2 text-sm font-bold text-brand-teal hover:underline">
            Return to the public site
          </Link>
        </div>
      </div>
    </div>
  )
}
