import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { CheckCircle2, MailCheck } from 'lucide-react'
import { resendRegistrationOtp, verifyEmail } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary, buttonSecondary } from '../../components/app/AppUI'

export default function VerifyEmailPage() {
  const [params] = useSearchParams()
  const initialEmail = params.get('email') || ''
  const [email, setEmail] = useState(initialEmail)
  const [verified, setVerified] = useState(false)
  const [isResending, setIsResending] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const { register, handleSubmit, getValues, formState: { errors } } = useForm({
    defaultValues: { email: initialEmail, otp: '' },
  })

  const submit = async (data) => {
    setIsLoading(true)
    try {
      await verifyEmail(data.email || email, data.otp)
      setVerified(true)
      toast.success('Email verified. You can now sign in.')
    } catch (error) {
      toast.error(errorMessage(error, 'Verification failed.'))
    } finally {
      setIsLoading(false)
    }
  }

  const resend = async () => {
    const address = getValues('email') || email
    if (!address) {
      toast.error('Enter your email address first.')
      return
    }
    setIsResending(true)
    try {
      await resendRegistrationOtp(address)
      toast.success('A new verification code has been sent.')
    } catch (error) {
      toast.error(errorMessage(error, 'Could not resend the code.'))
    } finally {
      setIsResending(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-7 shadow-xl">
        {verified ? (
          <div className="text-center">
            <CheckCircle2 className="mx-auto mb-4 text-success" size={52} />
            <h1 className="text-2xl font-bold text-text-primary font-heading">Email verified</h1>
            <p className="mt-2 text-sm text-text-secondary">
              Your account is active. Sign in to continue to your role-aware workspace.
            </p>
            <Link to="/login" className={`${buttonPrimary} mt-6 w-full`}>Sign in</Link>
          </div>
        ) : (
          <>
            <div className="mb-6 text-center">
              <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full bg-brand-teal/10 text-brand-teal">
                <MailCheck size={30} />
              </div>
              <h1 className="text-2xl font-bold text-text-primary font-heading">Verify your email</h1>
              <p className="mt-2 text-sm text-text-secondary">
                Enter the 6-digit code sent to your email. Codes expire after 15 minutes.
              </p>
            </div>

            <form onSubmit={handleSubmit(submit)} className="space-y-4">
              <Field label="Email" error={errors.email?.message}>
                <input type="email" className={inputClass} value={email} onChange={(event) => setEmail(event.target.value)} {...register('email', { onChange: (event) => setEmail(event.target.value) })} />
              </Field>
              <Field label="Verification code" error={errors.otp?.message}>
                <input
                  inputMode="numeric"
                  maxLength={6}
                  placeholder="000000"
                  className={`${inputClass} text-center text-xl tracking-[0.35em]`}
                  {...register('otp', {
                    required: 'Enter the code',
                    minLength: { value: 6, message: 'The code is 6 digits' },
                    maxLength: { value: 6, message: 'The code is 6 digits' },
                  })}
                />
              </Field>
              <button type="submit" disabled={isLoading} className={`${buttonPrimary} w-full`}>
                {isLoading ? 'Verifying…' : 'Verify email'}
              </button>
            </form>

            <button type="button" onClick={resend} disabled={isResending} className={`${buttonSecondary} mt-3 w-full`}>
              {isResending ? 'Sending…' : 'Resend code'}
            </button>
            <p className="mt-4 text-center text-xs text-text-secondary">
              Wrong email? <Link to="/register" className="font-bold text-brand-teal hover:underline">Start registration again</Link>
            </p>
          </>
        )}
      </div>
    </div>
  )
}
