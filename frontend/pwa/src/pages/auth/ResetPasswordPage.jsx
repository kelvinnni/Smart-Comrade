import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { CheckCircle2, LockKeyhole } from 'lucide-react'
import { resetPassword } from '../../services/appService'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary } from '../../components/app/AppUI'

export default function ResetPasswordPage() {
  const [params] = useSearchParams()
  const [done, setDone] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const { register, handleSubmit, watch, formState: { errors } } = useForm({
    defaultValues: { token: params.get('token') || '' },
  })
  const newPassword = watch('new_password')

  const submit = async (data) => {
    setIsLoading(true)
    try {
      await resetPassword(data.token, data.new_password)
      setDone(true)
    } catch (error) {
      toast.error(errorMessage(error, 'Password reset failed.'))
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4 py-12 font-serif">
      <div className="w-full max-w-md rounded-2xl border border-border bg-surface p-7 shadow-xl">
        {done ? (
          <div className="text-center">
            <CheckCircle2 className="mx-auto mb-4 text-success" size={52} />
            <h1 className="text-2xl font-bold text-text-primary font-heading">Password updated</h1>
            <Link to="/login" className={`${buttonPrimary} mt-6 w-full`}>Sign in</Link>
          </div>
        ) : (
          <>
            <div className="mb-6 text-center">
              <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-full bg-brand-teal/10 text-brand-teal">
                <LockKeyhole size={28} />
              </div>
              <h1 className="text-2xl font-bold text-text-primary font-heading">Choose a new password</h1>
            </div>
            <form onSubmit={handleSubmit(submit)} className="space-y-4">
              <Field label="Reset token" hint="Paste the token from your reset link if it is not already filled in." error={errors.token?.message}>
                <input className={inputClass} {...register('token', { required: 'Reset token is required' })} />
              </Field>
              <Field label="New password" error={errors.new_password?.message}>
                <input type="password" className={inputClass} {...register('new_password', { required: 'Password is required', minLength: { value: 8, message: 'Use at least 8 characters' } })} />
              </Field>
              <Field label="Confirm new password" error={errors.confirm?.message}>
                <input
                  type="password"
                  className={inputClass}
                  {...register('confirm', {
                    required: 'Confirm your password',
                    validate: (value) => value === newPassword || 'Passwords do not match',
                  })}
                />
              </Field>
              <button type="submit" disabled={isLoading} className={`${buttonPrimary} w-full`}>
                {isLoading ? 'Updating…' : 'Update password'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  )
}
