import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { KeyRound, RefreshCw, ShieldCheck, ShieldOff } from 'lucide-react'
import {
  disableTwoFactor,
  enableEmailTwoFactor,
  enableSmsTwoFactor,
  getTwoFactorStatus,
  startTwoFactorSetup,
  verifyTwoFactorSetup,
} from '../../services/appService'
import { errorMessage, humanise } from '../../utils/format'
import {
  Badge,
  Card,
  Empty,
  Field,
  PageHeader,
  Spinner,
  buttonDanger,
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const METHOD_LABELS = {
  totp: 'Authenticator app',
  email: 'Email code',
  sms: 'SMS code',
}

const METHOD_HELP = {
  totp: 'A time-based code from an authenticator app such as Google Authenticator or Authy.',
  email: 'A one-time code sent to your verified email address at each sign-in.',
  sms: 'A one-time code sent to your verified phone number at each sign-in.',
}

export default function TwoFactorSettingsPage() {
  const [status, setStatus] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  const [method, setMethod] = useState('totp')
  const [setup, setSetup] = useState(null)
  const [setupCode, setSetupCode] = useState('')

  const [disablePassword, setDisablePassword] = useState('')
  const [disableCode, setDisableCode] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const { data } = await getTwoFactorStatus()
      setStatus(data)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load the two-factor status.'))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    getTwoFactorStatus()
      .then(({ data }) => {
        if (!cancelled) setStatus(data)
      })
      .catch((error) => {
        if (!cancelled) toast.error(errorMessage(error, 'Could not load the two-factor status.'))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  const startSetup = async () => {
    setBusy(true)
    try {
      const { data } = await startTwoFactorSetup()
      setSetup(data)
      setSetupCode('')
      toast.success('Scan the code, then confirm with a 6-digit code.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not start authenticator setup.'))
    } finally {
      setBusy(false)
    }
  }

  const confirmSetup = async (event) => {
    event.preventDefault()
    setBusy(true)
    try {
      await verifyTwoFactorSetup(setupCode.trim())
      setSetup(null)
      setSetupCode('')
      await load()
      toast.success('Authenticator app enabled.')
    } catch (error) {
      toast.error(errorMessage(error, 'That code was not accepted.'))
    } finally {
      setBusy(false)
    }
  }

  const enableSimpleMethod = async (selected) => {
    setBusy(true)
    try {
      const { data } = selected === 'email' ? await enableEmailTwoFactor() : await enableSmsTwoFactor()
      toast.success(data?.message || 'Two-factor authentication enabled.')
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not enable that method.'))
    } finally {
      setBusy(false)
    }
  }

  const disable = async (event) => {
    event.preventDefault()
    setBusy(true)
    try {
      await disableTwoFactor({ password: disablePassword, code: disableCode.trim() })
      setDisablePassword('')
      setDisableCode('')
      await load()
      toast.success('Two-factor authentication disabled.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not disable two-factor authentication.'))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <Spinner label="Loading two-factor settings…" />

  const enabled = Boolean(status?.enabled)
  const currentMethod = status?.method ? METHOD_LABELS[status.method] || humanise(status.method) : 'Not set'

  return (
    <div className="space-y-6">
      <PageHeader
        title="Two-factor authentication"
        subtitle="A second step at sign-in protects your account even when your password is known."
        actions={(
          <button type="button" onClick={load} className={buttonSecondary} disabled={busy}>
            <RefreshCw size={16} /> Refresh
          </button>
        )}
      />

      <Card title="Current protection">
        <div className="space-y-3 text-sm">
          <div className="flex items-center justify-between gap-4 border-b border-border pb-3">
            <span className="text-text-secondary">Status</span>
            <Badge tone={enabled ? 'success' : 'warning'}>{enabled ? 'Enabled' : 'Not enabled'}</Badge>
          </div>
          <div className="flex items-center justify-between gap-4 border-b border-border pb-3">
            <span className="text-text-secondary">Method</span>
            <span className="font-bold text-text-primary">{enabled ? currentMethod : 'None'}</span>
          </div>
          <div className="flex items-center justify-between gap-4">
            <span className="text-text-secondary">Backup codes remaining</span>
            <span className="font-bold text-text-primary">
              {status?.backup_codes_remaining == null ? '—' : status.backup_codes_remaining}
            </span>
          </div>
        </div>
        {enabled && status?.backup_codes_remaining === 0 && (
          <p className="mt-3 text-xs text-warning">
            You have no backup codes left. Keep access to your second factor before signing out of every device.
          </p>
        )}
      </Card>

      {!enabled && (
        <Card title="Choose a method" subtitle="One method is active at a time. You can switch later.">
          <div className="space-y-4">
            <Field label="Second factor">
              <select className={inputClass} value={method} onChange={(event) => setMethod(event.target.value)}>
                <option value="totp">Authenticator app</option>
                <option value="email">Email code</option>
                <option value="sms">SMS code</option>
              </select>
            </Field>
            <p className="text-sm text-text-secondary">{METHOD_HELP[method]}</p>

            {method === 'totp' && !setup && (
              <button type="button" onClick={startSetup} disabled={busy} className={buttonPrimary}>
                <KeyRound size={16} /> Set up authenticator
              </button>
            )}

            {method === 'totp' && setup && (
              <form onSubmit={confirmSetup} className="space-y-4 border-t border-border pt-4">
                <div className="flex flex-col gap-4 sm:flex-row">
                  {setup.qr_code_data_uri && (
                    <img
                      src={setup.qr_code_data_uri}
                      alt="Authenticator setup QR code"
                      className="h-44 w-44 border border-border bg-white p-2"
                    />
                  )}
                  <div className="space-y-2 text-sm">
                    <p className="font-bold text-text-primary">Scan this code</p>
                    <p className="text-text-secondary">
                      Open your authenticator app, add an account and scan the image. If you cannot scan it, enter
                      this key manually:
                    </p>
                    <p className="break-all border border-border bg-background px-3 py-2 font-mono text-xs text-text-primary">
                      {setup.secret}
                    </p>
                  </div>
                </div>

                <Field label="6-digit code from the app">
                  <input
                    className={inputClass}
                    inputMode="numeric"
                    maxLength={6}
                    value={setupCode}
                    onChange={(event) => setSetupCode(event.target.value)}
                    placeholder="000000"
                    required
                  />
                </Field>
                <div className="flex flex-wrap gap-2">
                  <button type="submit" disabled={busy || setupCode.length !== 6} className={buttonPrimary}>
                    Confirm and enable
                  </button>
                  <button
                    type="button"
                    onClick={() => { setSetup(null); setSetupCode('') }}
                    className={buttonSecondary}
                    disabled={busy}
                  >
                    Cancel
                  </button>
                </div>

                {Array.isArray(setup.backup_codes) && setup.backup_codes.length > 0 && (
                  <div className="border-t border-border pt-3">
                    <p className="mb-2 text-sm font-bold text-text-primary">Backup codes</p>
                    <p className="mb-2 text-xs text-text-secondary">
                      Each code works once. Store them somewhere safe; they are shown only during setup.
                    </p>
                    <ul className="space-y-1 font-mono text-xs text-text-primary">
                      {setup.backup_codes.map((code) => <li key={code}>{code}</li>)}
                    </ul>
                  </div>
                )}
              </form>
            )}

            {method === 'email' && (
              <div className="space-y-3">
                <p className="text-xs text-text-secondary">
                  Your email address on this account must be verified. Codes are sent when you sign in.
                </p>
                <button type="button" onClick={() => enableSimpleMethod('email')} disabled={busy} className={buttonPrimary}>
                  <ShieldCheck size={16} /> Enable email codes
                </button>
              </div>
            )}

            {method === 'sms' && (
              <div className="space-y-3">
                <p className="text-xs text-text-secondary">
                  Your phone number on this account must be verified. Codes are sent by SMS when you sign in.
                </p>
                <button type="button" onClick={() => enableSimpleMethod('sms')} disabled={busy} className={buttonPrimary}>
                  <ShieldCheck size={16} /> Enable SMS codes
                </button>
              </div>
            )}
          </div>
        </Card>
      )}

      {enabled && (
        <Card
          title="Turn off two-factor authentication"
          subtitle="Your password and a current second-factor code are both required."
        >
          <form onSubmit={disable} className="space-y-4">
            <Field label="Password">
              <input
                type="password"
                className={inputClass}
                value={disablePassword}
                onChange={(event) => setDisablePassword(event.target.value)}
                required
              />
            </Field>
            <Field
              label="Current second-factor code"
              hint={status?.method === 'totp' ? 'The 6-digit code from your authenticator app.' : 'The code sent to you by email or SMS.'}
            >
              <input
                className={inputClass}
                inputMode="numeric"
                maxLength={16}
                value={disableCode}
                onChange={(event) => setDisableCode(event.target.value)}
                required
              />
            </Field>
            <button type="submit" disabled={busy} className={buttonDanger}>
              <ShieldOff size={16} /> Disable two-factor authentication
            </button>
          </form>
        </Card>
      )}

      {!enabled && !setup && (
        <Empty
          icon={ShieldOff}
          title="No second factor is active"
          description="Until you enable one, a stolen password is enough to reach your account."
        />
      )}
    </div>
  )
}
