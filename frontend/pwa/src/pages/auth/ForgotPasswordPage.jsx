import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { KeyRound } from 'lucide-react'
import { forgotPassword } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary } from '../../components/app/AppUI'

export default function ForgotPasswordPage() {
  const [sent, setSent] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm()

  const submit = async ({ email }) => {
    setIsLoading(true)
    try {
      await forgotPassword(email)
      setSent(true)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not start password reset.'))
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-7 shadow-xl">
        <Link to="/login" className="mb-5 inline-flex items-center gap-2 text-sm font-bold text-brand-teal hover:underline">
          Back to sign in
        </Link>
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full bg-brand-teal/10 text-brand-teal">
            <KeyRound size={28} />
          </div>
          <h1 className="text-2xl font-bold text-text-primary font-heading">Reset your password</h1>
          <p className="mt-2 text-sm text-text-secondary">
            We will send a reset link to the email address on your account.
          </p>
        </div>

        {sent ? (
          <div className="rounded-xl bg-success/10 p-4 text-sm text-success">
            If an account exists for that address, a reset link has been sent.
          </div>
        ) : (
          <form onSubmit={handleSubmit(submit)} className="space-y-4">
            <Field label="Email" error={errors.email?.message}>
              <input type="email" className={inputClass} {...register('email', { required: 'Email is required' })} />
            </Field>
            <button type="submit" disabled={isLoading} className={`${buttonPrimary} w-full`}>
              {isLoading ? 'Sending…' : 'Send reset link'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
