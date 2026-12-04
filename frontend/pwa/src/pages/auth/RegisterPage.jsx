import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import toast from 'react-hot-toast'
import { registerAccount } from '../../services/appService'
import api from '../../services/api'
import { errorMessage } from '../../utils/format'
import { Field, inputClass, buttonPrimary } from '../../components/app/AppUI'

/**
 * External participant registration only.
 *
 * Student accounts are created in the Smart Comrade mobile application; this
 * PWA is the external, evaluation and administration environment. Every
 * choice is a dropdown — no tiled or grid selectors.
 */
const ACCOUNT_TYPES = [
  { value: 'lecturer', label: 'Lecturer' },
  { value: 'mentor', label: 'Mentor' },
  { value: 'alumni', label: 'Alumni' },
  { value: 'specialist', label: 'Specialist' },
  { value: 'investor', label: 'Investor' },
  { value: 'organization', label: 'Organization' },
]

const LECTURER_TITLES = ['Lecturer', 'Senior Lecturer', 'Professor', 'Assistant Lecturer']
const AVAILABILITY = ['Weekdays', 'Weekends', 'Evenings', 'Flexible']
const ORGANIZATION_TYPES = ['Company', 'NGO', 'Government', 'Institution']

export default function RegisterPage() {
  const navigate = useNavigate()
  const [isLoading, setIsLoading] = useState(false)
  const [institutions, setInstitutions] = useState([])
  const { register, handleSubmit, watch, formState: { errors } } = useForm({
    defaultValues: {
      account_type: 'lecturer',
      tos_accepted: false,
      privacy_accepted: false,
    },
  })
  const accountType = watch('account_type')
  const needsPhone = accountType !== 'alumni'

  useEffect(() => {
    let cancelled = false
    api
      .get('/academic/institutions', { params: { limit: 500 } })
      .then(({ data }) => {
        if (cancelled) return
        const rows = Array.isArray(data) ? data : data?.items || []
        setInstitutions(rows)
      })
      .catch(() => {
        // Public registration may not be allowed to list institutions yet;
        // the lecturer can enter the identifier supplied by the institution.
      })
    return () => { cancelled = true }
  }, [])

  const submit = async (data) => {
    setIsLoading(true)
    try {
      const common = {
        first_name: data.first_name,
        last_name: data.last_name,
        email: data.email,
        password: data.password,
        tos_accepted: data.tos_accepted,
        privacy_accepted: data.privacy_accepted,
      }
      let payload

      if (accountType === 'lecturer') {
        payload = {
          ...common,
          phone: data.phone,
          institutional_email: data.institutional_email,
          institution_id: data.institution_id,
          department: data.department || undefined,
          title: data.lecturer_title,
          referee_name: data.referee_name,
          referee_phone: data.referee_phone,
          referee_relationship: data.referee_relationship,
        }
      } else if (accountType === 'investor') {
        payload = {
          ...common,
          phone: data.phone,
          organization_name: data.organization_name,
          role_in_organization: data.role_in_organization || undefined,
          investment_focus: data.investment_focus || undefined,
        }
      } else if (accountType === 'organization') {
        payload = {
          ...common,
          phone: data.phone,
          organization_name: data.organization_name,
          organization_type: data.organization_type,
          industry: data.industry,
          registration_number: data.registration_number || undefined,
          contact_name: data.contact_name || undefined,
          contact_email: data.contact_email || undefined,
          contact_phone: data.contact_phone || undefined,
        }
      } else if (accountType === 'alumni') {
        payload = {
          ...common,
          phone: data.phone || undefined,
          former_institution: data.former_institution,
          graduation_year: Number(data.graduation_year),
          current_profession: data.current_profession || undefined,
          expertise: data.expertise || undefined,
        }
      } else if (accountType === 'mentor') {
        payload = {
          ...common,
          phone: data.phone,
          profession: data.profession,
          areas_of_expertise: String(data.areas_of_expertise || '')
            .split(',')
            .map((item) => item.trim())
            .filter(Boolean),
          experience_summary: data.experience_summary,
          availability: data.availability,
        }
      } else {
        payload = {
          ...common,
          phone: data.phone,
          field_of_expertise: data.field_of_expertise,
          affiliated_organization: data.affiliated_organization || undefined,
        }
      }

      await registerAccount(accountType, payload)
      toast.success('Account staged. Check your email for the verification code.')
      navigate(`/verify-email?email=${encodeURIComponent(data.email)}`)
    } catch (error) {
      toast.error(errorMessage(error, 'Registration failed.'))
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-background px-4 py-10 font-serif">
      <div className="mx-auto w-full max-w-2xl">
        <Link to="/login" className="mb-6 inline-block text-sm font-bold text-brand-teal hover:underline">
          Back to sign in
        </Link>

        <header className="mb-8 border-b border-border pb-5">
          <p className="sc-eyebrow mb-2">External participants</p>
          <h1 className="font-heading text-3xl font-bold text-text-primary">Apply for Smart Comrade access</h1>
          <p className="mt-2 text-sm text-text-secondary">
            This environment registers lecturers, mentors, alumni, specialists, investors and organizations. Student
            accounts are created in the Smart Comrade mobile application and are not registered here.
          </p>
        </header>

        <form onSubmit={handleSubmit(submit)} className="space-y-6">
          <section>
            <h2 className="mb-3 font-heading text-lg font-bold text-text-primary">1. Account category</h2>
            <Field label="I am registering as">
              <select className={inputClass} {...register('account_type')}>
                {ACCOUNT_TYPES.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            </Field>
          </section>

          <section className="border-t border-border pt-5">
            <h2 className="mb-3 font-heading text-lg font-bold text-text-primary">2. Personal details</h2>
            <div className="space-y-4">
              <Field label="First name" error={errors.first_name?.message}>
                <input className={inputClass} {...register('first_name', { required: 'First name is required' })} />
              </Field>
              <Field label="Last name" error={errors.last_name?.message}>
                <input className={inputClass} {...register('last_name', { required: 'Last name is required' })} />
              </Field>
              <Field label="Email" error={errors.email?.message}>
                <input type="email" className={inputClass} {...register('email', { required: 'Email is required' })} />
              </Field>
              <Field label={needsPhone ? 'Phone' : 'Phone (optional)'} error={errors.phone?.message}>
                <input className={inputClass} {...register('phone', { required: needsPhone ? 'Phone is required' : false })} />
              </Field>
              <Field label="Password" hint="At least 8 characters" error={errors.password?.message}>
                <input
                  type="password"
                  className={inputClass}
                  {...register('password', {
                    required: 'Password is required',
                    minLength: { value: 8, message: 'Use at least 8 characters' },
                  })}
                />
              </Field>
            </div>
          </section>

          <section className="border-t border-border pt-5">
            <h2 className="mb-3 font-heading text-lg font-bold text-text-primary">3. Role details</h2>

            {accountType === 'lecturer' && (
              <div className="space-y-4">
                <Field label="Institution" hint="Select your institution, or enter its identifier if it is not listed.">
                  <select className={inputClass} {...register('institution_id', { required: 'Institution is required' })}>
                    <option value="">Select institution</option>
                    {institutions.map((institution) => (
                      <option key={institution.id} value={institution.id}>
                        {institution.name} ({institution.code})
                      </option>
                    ))}
                  </select>
                </Field>
                {!institutions.length && (
                  <Field label="Institution identifier">
                    <input className={inputClass} {...register('institution_id')} />
                  </Field>
                )}
                <Field label="Institutional email">
                  <input type="email" className={inputClass} {...register('institutional_email', { required: true })} />
                </Field>
                <Field label="Title">
                  <select className={inputClass} {...register('lecturer_title', { required: true })}>
                    <option value="">Select title</option>
                    {LECTURER_TITLES.map((title) => <option key={title}>{title}</option>)}
                  </select>
                </Field>
                <Field label="Department">
                  <input className={inputClass} {...register('department')} />
                </Field>
                <Field label="Referee name">
                  <input className={inputClass} {...register('referee_name', { required: true })} />
                </Field>
                <Field label="Referee phone">
                  <input className={inputClass} {...register('referee_phone', { required: true })} />
                </Field>
                <Field label="Relationship to referee">
                  <input className={inputClass} {...register('referee_relationship', { required: true })} />
                </Field>
              </div>
            )}

            {accountType === 'investor' && (
              <div className="space-y-4">
                <Field label="Organization name" error={errors.organization_name?.message}>
                  <input className={inputClass} {...register('organization_name', { required: 'Organization name is required' })} />
                </Field>
                <Field label="Role in organization (optional)">
                  <input className={inputClass} {...register('role_in_organization')} />
                </Field>
                <Field label="Investment focus (optional)">
                  <textarea rows={4} className={inputClass} {...register('investment_focus')} />
                </Field>
              </div>
            )}

            {accountType === 'organization' && (
              <div className="space-y-4">
                <Field label="Organization name" error={errors.organization_name?.message}>
                  <input className={inputClass} {...register('organization_name', { required: 'Organization name is required' })} />
                </Field>
                <Field label="Organization type">
                  <select className={inputClass} {...register('organization_type', { required: 'Organization type is required' })}>
                    <option value="">Select type</option>
                    {ORGANIZATION_TYPES.map((type) => <option key={type}>{type}</option>)}
                  </select>
                </Field>
                <Field label="Industry" error={errors.industry?.message}>
                  <input className={inputClass} {...register('industry', { required: 'Industry is required' })} />
                </Field>
                <Field label="Registration number (optional)">
                  <input className={inputClass} {...register('registration_number')} />
                </Field>
                <Field label="Contact name (optional)">
                  <input className={inputClass} {...register('contact_name')} />
                </Field>
                <Field label="Contact email (optional)">
                  <input type="email" className={inputClass} {...register('contact_email')} />
                </Field>
                <Field label="Contact phone (optional)">
                  <input className={inputClass} {...register('contact_phone')} />
                </Field>
              </div>
            )}

            {accountType === 'alumni' && (
              <div className="space-y-4">
                <Field label="Former institution" error={errors.former_institution?.message}>
                  <input className={inputClass} {...register('former_institution', { required: 'Former institution is required' })} />
                </Field>
                <Field label="Graduation year" error={errors.graduation_year?.message}>
                  <input type="number" min="1950" max="2100" className={inputClass} {...register('graduation_year', { required: 'Graduation year is required' })} />
                </Field>
                <Field label="Current profession (optional)">
                  <input className={inputClass} {...register('current_profession')} />
                </Field>
                <Field label="Expertise (optional)">
                  <textarea rows={3} className={inputClass} {...register('expertise')} />
                </Field>
              </div>
            )}

            {accountType === 'mentor' && (
              <div className="space-y-4">
                <Field label="Profession" error={errors.profession?.message}>
                  <input className={inputClass} {...register('profession', { required: 'Profession is required' })} />
                </Field>
                <Field label="Areas of expertise" hint="Separate with commas">
                  <input className={inputClass} {...register('areas_of_expertise', { required: 'At least one area is required' })} />
                </Field>
                <Field label="Experience summary">
                  <textarea rows={4} className={inputClass} {...register('experience_summary', { required: 'Experience summary is required', minLength: { value: 10, message: 'Write at least 10 characters' } })} />
                </Field>
                <Field label="Availability">
                  <select className={inputClass} {...register('availability', { required: 'Availability is required' })}>
                    <option value="">Select availability</option>
                    {AVAILABILITY.map((option) => <option key={option}>{option}</option>)}
                  </select>
                </Field>
              </div>
            )}

            {accountType === 'specialist' && (
              <div className="space-y-4">
                <Field label="Field of expertise" error={errors.field_of_expertise?.message}>
                  <input className={inputClass} {...register('field_of_expertise', { required: 'Field of expertise is required' })} />
                </Field>
                <Field label="Affiliated organization (optional)">
                  <input className={inputClass} {...register('affiliated_organization')} />
                </Field>
              </div>
            )}
          </section>

          <section className="border-t border-border pt-5">
            <div className="space-y-3">
              <label className="flex items-start gap-2 text-xs text-text-secondary">
                <input type="checkbox" className="mt-0.5" {...register('tos_accepted', { required: 'Accept the Terms of Service' })} />
                <span>I accept the <Link to="/terms" className="font-bold text-brand-teal hover:underline">Terms of Service</Link>.</span>
              </label>
              {errors.tos_accepted && <span className="block text-xs text-error">{errors.tos_accepted.message}</span>}
              <label className="flex items-start gap-2 text-xs text-text-secondary">
                <input type="checkbox" className="mt-0.5" {...register('privacy_accepted', { required: 'Accept the Privacy Policy' })} />
                <span>I accept the <Link to="/privacy" className="font-bold text-brand-teal hover:underline">Privacy Policy</Link>.</span>
              </label>
              {errors.privacy_accepted && <span className="block text-xs text-error">{errors.privacy_accepted.message}</span>}
            </div>

            <button type="submit" disabled={isLoading} className={`${buttonPrimary} mt-6 w-full`}>
              {isLoading ? 'Creating account…' : 'Create account'}
            </button>
            <p className="mt-3 text-center text-xs text-text-secondary">
              Already registered? <Link to="/login" className="font-bold text-brand-teal hover:underline">Sign in</Link>
            </p>
          </section>
        </form>
      </div>
    </div>
  )
}
