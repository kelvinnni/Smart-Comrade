import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import {
  BadgeCheck,
  KeyRound,
  Laptop,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Trash2,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import {
  changePassword,
  getExternalProfile,
  getLecturerAffiliations,
  getTwoFactorStatus,
  listSessions,
  revokeOtherSessions,
  revokeSession,
  sendPhoneOtp,
  startTwoFactorSetup,
  submitExternalVerification,
  updateExternalProfile,
  verifyPhone,
  verifyTwoFactorSetup,
} from '../../services/appService'
import { errorMessage, fmtDateTime, humanise } from '../../utils/format'
import {
  Badge,
  Card,
  Field,
  PageHeader,
  Spinner,
  buttonPrimary,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const EXTERNAL_TYPES = ['external', 'investor', 'organization', 'alumni', 'mentor', 'specialist']
const emptyPassword = { current: '', next: '', confirm: '' }

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const [loading, setLoading] = useState(true)
  const [twoFactor, setTwoFactor] = useState(null)
  const [sessions, setSessions] = useState([])
  const [external, setExternal] = useState(null)
  const [affiliations, setAffiliations] = useState([])

  const [phone, setPhone] = useState(user?.phone || '')
  const [phoneOtp, setPhoneOtp] = useState('')
  const [phoneBusy, setPhoneBusy] = useState(false)

  const [twoFactorSetup, setTwoFactorSetup] = useState(null)
  const [twoFactorCode, setTwoFactorCode] = useState('')

  const [passwordForm, setPasswordForm] = useState(emptyPassword)
  const [passwordBusy, setPasswordBusy] = useState(false)

  const [externalForm, setExternalForm] = useState({
    full_name: '',
    organization_name: '',
    role_in_organization: '',
    expertise_areas: '',
    bio: '',
    phone: '',
    website: '',
    location: '',
  })
  const [externalBusy, setExternalBusy] = useState(false)
  const [verificationDoc, setVerificationDoc] = useState({
    doc_type: '',
    file_url: '',
    reference_value: '',
  })

  const isExternal = EXTERNAL_TYPES.includes(user?.user_type)
  const isLecturer = user?.user_type === 'lecturer'

  const load = async () => {
    setLoading(true)
    const calls = [getTwoFactorStatus(), listSessions()]
    const externalIndex = isExternal ? calls.push(getExternalProfile()) - 1 : -1
    const lecturerIndex = isLecturer ? calls.push(getLecturerAffiliations()) - 1 : -1
    const settled = await Promise.allSettled(calls)

    if (settled[0].status === 'fulfilled') setTwoFactor(settled[0].value.data)
    if (settled[1].status === 'fulfilled') setSessions(settled[1].value.data || [])
    if (externalIndex >= 0 && settled[externalIndex]?.status === 'fulfilled') {
      const profile = settled[externalIndex].value.data
      setExternal(profile)
      setExternalForm({
        full_name: profile.full_name || '',
        organization_name: profile.organization_name || '',
        role_in_organization: profile.role_in_organization || '',
        expertise_areas: (profile.expertise_areas || []).join(', '),
        bio: profile.bio || '',
        phone: profile.phone || '',
        website: profile.website || '',
        location: profile.location || '',
      })
      setVerificationDoc((current) => ({
        ...current,
        doc_type: current.doc_type || profile.required_documents?.[0] || '',
      }))
    }
    if (lecturerIndex >= 0 && settled[lecturerIndex]?.status === 'fulfilled') {
      setAffiliations(settled[lecturerIndex].value.data?.affiliations || [])
    }
    setLoading(false)
  }

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isExternal, isLecturer])

  const requestPhoneOtp = async () => {
    setPhoneBusy(true)
    try {
      await sendPhoneOtp(phone || undefined)
      toast.success('Verification code sent by SMS.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not send the SMS code.'))
    } finally {
      setPhoneBusy(false)
    }
  }

  const confirmPhone = async () => {
    setPhoneBusy(true)
    try {
      await verifyPhone(phoneOtp)
      await refreshUser()
      setPhoneOtp('')
      toast.success('Phone verified.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not verify the phone.'))
    } finally {
      setPhoneBusy(false)
    }
  }

  const beginTwoFactor = async () => {
    setPhoneBusy(true)
    try {
      const { data } = await startTwoFactorSetup()
      setTwoFactorSetup(data)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not start 2FA setup.'))
    } finally {
      setPhoneBusy(false)
    }
  }

  const confirmTwoFactor = async () => {
    setPhoneBusy(true)
    try {
      await verifyTwoFactorSetup(twoFactorCode)
      setTwoFactorSetup(null)
      setTwoFactorCode('')
      await Promise.all([load(), refreshUser()])
      toast.success('Two-factor authentication enabled.')
    } catch (error) {
      toast.error(errorMessage(error, 'Invalid authenticator code.'))
    } finally {
      setPhoneBusy(false)
    }
  }

  const switchPassword = async () => {
    if (passwordForm.next.length < 8) {
      toast.error('The new password must be at least 8 characters.')
      return
    }
    if (passwordForm.next !== passwordForm.confirm) {
      toast.error('The new passwords do not match.')
      return
    }
    setPasswordBusy(true)
    try {
      await changePassword(passwordForm.current, passwordForm.next)
      setPasswordForm(emptyPassword)
      toast.success('Password changed.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not change the password.'))
    } finally {
      setPasswordBusy(false)
    }
  }

  const saveExternal = async () => {
    setExternalBusy(true)
    try {
      await updateExternalProfile({
        full_name: externalForm.full_name || undefined,
        organization_name: externalForm.organization_name || undefined,
        role_in_organization: externalForm.role_in_organization || undefined,
        expertise_areas: externalForm.expertise_areas
          ? externalForm.expertise_areas.split(',').map((item) => item.trim()).filter(Boolean)
          : undefined,
        bio: externalForm.bio || undefined,
        phone: externalForm.phone || undefined,
        website: externalForm.website || undefined,
        location: externalForm.location || undefined,
      })
      await load()
      toast.success('Profile updated.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not update the profile.'))
    } finally {
      setExternalBusy(false)
    }
  }

  const submitVerification = async () => {
    if (!verificationDoc.doc_type) {
      toast.error('Select the document type you are submitting.')
      return
    }
    setExternalBusy(true)
    try {
      await submitExternalVerification([{
        doc_type: verificationDoc.doc_type,
        file_url: verificationDoc.file_url || undefined,
        reference_value: verificationDoc.reference_value || undefined,
      }])
      await load()
      setVerificationDoc({ doc_type: '', file_url: '', reference_value: '' })
      toast.success('Verification submitted for review.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not submit verification.'))
    } finally {
      setExternalBusy(false)
    }
  }

  const removeSession = async (sessionId) => {
    try {
      await revokeSession(sessionId)
      setSessions((current) => current.filter((session) => session.id !== sessionId))
      toast.success('Session revoked.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not revoke the session.'))
    }
  }

  const removeOtherSessions = async () => {
    try {
      await revokeOtherSessions()
      await load()
      toast.success('Other sessions revoked.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not revoke the other sessions.'))
    }
  }

  if (loading) return <Spinner label="Loading account…" />

  return (
    <div className="space-y-6">
      <PageHeader
        title="Profile & security"
        subtitle="Account verification, contact details, sessions, password and external verification live here."
        actions={<button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>}
      />

      <div className="sc-no-grid">
        <Card title="Account">
          <div className="space-y-3 text-sm">
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Name</span><span className="font-bold text-text-primary">{user?.first_name} {user?.last_name}</span></div>
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Email</span><span className="font-bold text-text-primary">{user?.email}</span></div>
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Account type</span><span className="font-bold capitalize text-text-primary">{humanise(user?.user_type)}</span></div>
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Status</span><Badge>{humanise(user?.account_status)}</Badge></div>
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Email verified</span><Badge tone={user?.email_verified ? 'success' : 'warning'}>{user?.email_verified ? 'Verified' : 'Pending'}</Badge></div>
            <div className="flex justify-between gap-4"><span className="text-text-secondary">Phone verified</span><Badge tone={user?.phone_verified ? 'success' : 'warning'}>{user?.phone_verified ? 'Verified' : 'Pending'}</Badge></div>
          </div>
        </Card>

        <Card title="Account settings" subtitle="Dedicated screens for the controls that affect every session.">
          <ul className="divide-y divide-border text-sm">
            <li>
              <Link to="/app/settings/two-factor" className="flex items-center justify-between gap-4 py-3 text-text-primary hover:text-brand-teal">
                <span>Two-factor authentication</span>
                <span className="text-xs font-bold text-brand-teal">Open</span>
              </Link>
            </li>
            <li>
              <Link to="/app/settings/notifications" className="flex items-center justify-between gap-4 py-3 text-text-primary hover:text-brand-teal">
                <span>Notification preferences</span>
                <span className="text-xs font-bold text-brand-teal">Open</span>
              </Link>
            </li>
            <li>
              <Link to="/app/settings/deactivate" className="flex items-center justify-between gap-4 py-3 text-text-primary hover:text-brand-teal">
                <span>Deactivate account</span>
                <span className="text-xs font-bold text-brand-teal">Open</span>
              </Link>
            </li>
          </ul>
        </Card>

        <Card title="Phone verification" subtitle="Phone verification uses an SMS OTP tied to your signed-in account.">
          <div className="space-y-3">
            <Field label="Phone number">
              <input className={inputClass} value={phone} onChange={(event) => setPhone(event.target.value)} placeholder="+254…" />
            </Field>
            <button type="button" onClick={requestPhoneOtp} disabled={phoneBusy} className={buttonSecondary}>
              <Smartphone size={16} /> Send SMS code
            </button>
            <Field label="SMS code">
              <input className={inputClass} inputMode="numeric" maxLength={6} value={phoneOtp} onChange={(event) => setPhoneOtp(event.target.value)} placeholder="000000" />
            </Field>
            <button type="button" onClick={confirmPhone} disabled={phoneBusy || phoneOtp.length !== 6} className={buttonPrimary}>
              Verify phone
            </button>
          </div>
        </Card>

        <Card title="Two-factor authentication">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={twoFactor?.enabled ? 'success' : 'warning'}>{twoFactor?.enabled ? 'Enabled' : 'Not enabled'}</Badge>
            {twoFactor?.method && <span className="text-sm text-text-secondary">{humanise(twoFactor.method)}</span>}
            {twoFactor?.enabled && <span className="text-xs text-text-secondary">{twoFactor.backup_codes_remaining} backup codes remaining</span>}
          </div>

          {!twoFactor?.enabled && !twoFactorSetup && (
            <button type="button" onClick={beginTwoFactor} disabled={phoneBusy} className={`${buttonPrimary} mt-4`}>
              <ShieldCheck size={16} /> Set up authenticator app
            </button>
          )}

          {twoFactorSetup && (
            <div className="mt-4 space-y-3">
              <p className="text-sm text-text-secondary">Scan the QR code with an authenticator app, then enter the current code.</p>
              {twoFactorSetup.qr_code_data_uri && <img src={twoFactorSetup.qr_code_data_uri} alt="2FA QR code" className="h-40 w-40 rounded-lg border border-border bg-white p-2" />}
              <p className="break-all text-xs text-text-secondary">Manual key: <span className="font-mono text-text-primary">{twoFactorSetup.secret}</span></p>
              <Field label="Authenticator code">
                <input className={inputClass} inputMode="numeric" maxLength={6} value={twoFactorCode} onChange={(event) => setTwoFactorCode(event.target.value)} />
              </Field>
              <button type="button" onClick={confirmTwoFactor} disabled={phoneBusy || twoFactorCode.length !== 6} className={buttonPrimary}>Enable 2FA</button>
              {twoFactorSetup.backup_codes?.length > 0 && (
                <details className="text-xs text-text-secondary">
                  <summary className="cursor-pointer font-bold text-text-primary">Backup codes (store securely)</summary>
                  <div className="sc-no-grid mt-2 font-mono">{twoFactorSetup.backup_codes.map((code) => <span key={code}>{code}</span>)}</div>
                </details>
              )}
            </div>
          )}
        </Card>

        <Card title="Change password">
          <div className="space-y-3">
            <Field label="Current password">
              <input type="password" className={inputClass} value={passwordForm.current} onChange={(event) => setPasswordForm((current) => ({ ...current, current: event.target.value }))} />
            </Field>
            <Field label="New password">
              <input type="password" className={inputClass} value={passwordForm.next} onChange={(event) => setPasswordForm((current) => ({ ...current, next: event.target.value }))} />
            </Field>
            <Field label="Confirm new password">
              <input type="password" className={inputClass} value={passwordForm.confirm} onChange={(event) => setPasswordForm((current) => ({ ...current, confirm: event.target.value }))} />
            </Field>
            <button type="button" onClick={switchPassword} disabled={passwordBusy} className={buttonPrimary}>
              <KeyRound size={16} /> {passwordBusy ? 'Updating…' : 'Update password'}
            </button>
          </div>
        </Card>
      </div>

      <Card
        title="Active sessions"
        subtitle="Sessions identify where your account is currently signed in."
        actions={<button type="button" onClick={removeOtherSessions} className={buttonSecondary}>Revoke all other sessions</button>}
      >
        {!sessions.length ? (
          <p className="text-sm text-text-secondary">No active sessions were returned.</p>
        ) : (
          <div className="space-y-3">
            {sessions.map((session) => (
              <div key={session.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border p-3">
                <div className="flex items-start gap-3">
                  <Laptop size={18} className="mt-0.5 text-text-secondary" />
                  <div>
                    <p className="text-sm font-bold text-text-primary">
                      {session.device_label || [session.device_browser, session.device_os].filter(Boolean).join(' · ') || 'Unknown device'}
                    </p>
                    <p className="text-xs text-text-secondary">
                      {session.ip_address || 'IP unavailable'} · last seen {fmtDateTime(session.last_seen_at || session.created_at)}
                    </p>
                  </div>
                </div>
                {!session.is_revoked && (
                  <button type="button" onClick={() => removeSession(session.id)} className="rounded-lg p-2 text-error hover:bg-error/10" aria-label="Revoke session">
                    <Trash2 size={16} />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      {isLecturer && (
        <Card title="Lecturer affiliations" subtitle="Institutional affiliations linked to your lecturer account.">
          {!affiliations.length ? (
            <p className="text-sm text-text-secondary">No affiliations returned.</p>
          ) : (
            <div className="space-y-2">
              {affiliations.map((affiliation) => (
                <div key={affiliation.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-3 text-sm">
                  <span className="font-mono text-xs text-text-secondary">{affiliation.institution_id}</span>
                  <div className="flex gap-2">
                    <Badge>{humanise(affiliation.verification_status)}</Badge>
                    <Badge tone="neutral">{humanise(affiliation.status)}</Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {isExternal && (
        <>
          <Card
            title="External profile"
            subtitle="Preview-mode users may edit their profile before verification is approved."
            actions={<Badge tone={external?.verification_status === 'approved' ? 'success' : 'warning'}>{humanise(external?.verification_status || 'unverified')}</Badge>}
          >
            {!external ? (
              <p className="text-sm text-text-secondary">No external profile record is linked to this account.</p>
            ) : (
              <div className="sc-no-grid">
                <Field label="Full name"><input className={inputClass} value={externalForm.full_name} onChange={(event) => setExternalForm((current) => ({ ...current, full_name: event.target.value }))} /></Field>
                <Field label="Organization"><input className={inputClass} value={externalForm.organization_name} onChange={(event) => setExternalForm((current) => ({ ...current, organization_name: event.target.value }))} /></Field>
                <Field label="Role in organization"><input className={inputClass} value={externalForm.role_in_organization} onChange={(event) => setExternalForm((current) => ({ ...current, role_in_organization: event.target.value }))} /></Field>
                <Field label="Phone"><input className={inputClass} value={externalForm.phone} onChange={(event) => setExternalForm((current) => ({ ...current, phone: event.target.value }))} /></Field>
                <Field label="Expertise areas" hint="Separate with commas"><input className={inputClass} value={externalForm.expertise_areas} onChange={(event) => setExternalForm((current) => ({ ...current, expertise_areas: event.target.value }))} /></Field>
                <Field label="Website"><input className={inputClass} value={externalForm.website} onChange={(event) => setExternalForm((current) => ({ ...current, website: event.target.value }))} /></Field>
                <Field label="Location"><input className={inputClass} value={externalForm.location} onChange={(event) => setExternalForm((current) => ({ ...current, location: event.target.value }))} /></Field>
                <div className="sm:col-span-2">
                  <Field label="Bio"><textarea rows={4} className={inputClass} value={externalForm.bio} onChange={(event) => setExternalForm((current) => ({ ...current, bio: event.target.value }))} /></Field>
                </div>
                <div className="sm:col-span-2">
                  <button type="button" onClick={saveExternal} disabled={externalBusy} className={buttonPrimary}>{externalBusy ? 'Saving…' : 'Save profile'}</button>
                </div>
              </div>
            )}
          </Card>

          {external && (
            <Card title="Submit verification" subtitle="Documents and references are reviewed by the authority assigned to your external user type.">
              <div className="mb-3 flex flex-wrap gap-2">
                {(external.required_documents || []).map((document) => <Badge key={document} tone="neutral">{humanise(document)}</Badge>)}
                {(external.approval_authority || []).map((authority) => <Badge key={authority} tone="info">{humanise(authority)}</Badge>)}
              </div>
              <div className="sc-no-grid">
                <Field label="Document type">
                  <select className={inputClass} value={verificationDoc.doc_type} onChange={(event) => setVerificationDoc((current) => ({ ...current, doc_type: event.target.value }))}>
                    <option value="">Select document</option>
                    {(external.required_documents || []).map((document) => <option key={document} value={document}>{humanise(document)}</option>)}
                    <option value="other">Other supporting document</option>
                  </select>
                </Field>
                <Field label="File URL"><input className={inputClass} value={verificationDoc.file_url} onChange={(event) => setVerificationDoc((current) => ({ ...current, file_url: event.target.value }))} placeholder="https://…" /></Field>
                <Field label="Reference value"><input className={inputClass} value={verificationDoc.reference_value} onChange={(event) => setVerificationDoc((current) => ({ ...current, reference_value: event.target.value }))} placeholder="Registration or membership number" /></Field>
              </div>
              <button type="button" onClick={submitVerification} disabled={externalBusy} className={`${buttonPrimary} mt-4`}>
                <BadgeCheck size={16} /> {externalBusy ? 'Submitting…' : 'Submit for review'}
              </button>
            </Card>
          )}
        </>
      )}
    </div>
  )
}
