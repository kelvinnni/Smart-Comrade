import { X } from 'lucide-react'

const TONES = {
  success: 'bg-success/10 text-success',
  warning: 'bg-warning/10 text-warning',
  error: 'bg-error/10 text-error',
  info: 'bg-brand-teal/10 text-brand-teal',
  neutral: 'bg-background text-text-secondary',
}

export function statusTone(value) {
  const state = String(value || '').toLowerCase()
  if (['active', 'published', 'graded', 'passed', 'approved', 'verified', 'completed', 'resolved', 'accepted', 'official'].includes(state)) return 'success'
  if (['draft', 'scheduled', 'pending', 'in_progress', 'submitted', 'under_review', 'delivered', 'timed_out', 'warning', 'expiring', 'grace'].includes(state)) return 'warning'
  if (['failed', 'rejected', 'declined', 'revoked', 'suspended', 'closed', 'archived', 'expired', 'abandoned'].includes(state)) return 'error'
  if (['published', 'live', 'general'].includes(state)) return 'info'
  return 'neutral'
}

export function Badge({ children, tone }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold ${TONES[tone || statusTone(children)] || TONES.neutral}`}>
      {typeof children === 'string' ? children.replace(/_/g, ' ') : children}
    </span>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <header className="flex flex-col gap-3 border-b border-border pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-2xl font-bold text-text-primary font-heading md:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-text-secondary">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  )
}

/**
 * Editorial section — a rule and a heading, never a boxed card.
 */
export function Card({ title, subtitle, actions, children, className = '' }) {
  return (
    <section className={`border-t border-border pt-5 ${className}`}>
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
          <div>
            {title && <h2 className="text-lg font-bold text-text-primary font-heading">{title}</h2>}
            {subtitle && <p className="mt-1 text-sm text-text-secondary">{subtitle}</p>}
          </div>
          {actions}
        </div>
      )}
      {children}
    </section>
  )
}

/**
 * A single list row. Values are right-aligned; no tile, no shadow.
 */
export function Stat({ label, value, hint, icon: Icon }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-border py-4 last:border-b-0">
      <div className="flex items-center gap-3">
        {Icon && <Icon size={18} className="text-brand-teal" />}
        <div>
          <p className="text-sm font-bold text-text-primary">{label}</p>
          {hint && <p className="text-xs text-text-secondary">{hint}</p>}
        </div>
      </div>
      <p className="text-2xl font-bold text-text-primary font-heading">{value}</p>
    </div>
  )
}

export function Empty({ title, description, action, icon: Icon }) {
  return (
    <div className="border-t border-border px-2 py-12 text-center">
      {Icon && <Icon size={32} className="mx-auto mb-3 text-text-secondary/50" />}
      <h3 className="font-bold text-text-primary font-heading">{title}</h3>
      {description && <p className="mx-auto mt-1 max-w-md text-sm text-text-secondary">{description}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  )
}

export function Spinner({ label = 'Loading…' }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-text-secondary">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-teal border-t-transparent" />
      {label}
    </div>
  )
}

export function Field({ label, error, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-bold uppercase tracking-wide text-text-secondary">{label}</span>
      {children}
      {hint && !error && <span className="mt-1 block text-xs text-text-secondary">{hint}</span>}
      {error && <span className="mt-1 block text-xs text-error">{error}</span>}
    </label>
  )
}

export function Modal({ open, title, onClose, children, wide = false }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-slate-950/50 p-4 py-10">
      <div className={`w-full border border-border bg-surface shadow-xl ${wide ? 'max-w-3xl' : 'max-w-lg'}`}>
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <h2 className="text-lg font-bold text-text-primary font-heading">{title}</h2>
          <button type="button" onClick={onClose} className="rounded p-1 text-text-secondary hover:bg-background" aria-label="Close">
            <X size={20} />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}

export const inputClass =
  'w-full border border-border bg-surface px-3 py-2 text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-brand-teal'

export const buttonPrimary =
  'inline-flex items-center justify-center gap-2 bg-brand-teal px-4 py-2 text-sm font-bold text-white transition-colors hover:bg-brand-teal-dark disabled:cursor-not-allowed disabled:opacity-60'

export const buttonSecondary =
  'inline-flex items-center justify-center gap-2 border border-border bg-surface px-4 py-2 text-sm font-bold text-text-primary transition-colors hover:bg-background disabled:cursor-not-allowed disabled:opacity-60'

export const buttonDanger =
  'inline-flex items-center justify-center gap-2 bg-error px-4 py-2 text-sm font-bold text-white transition-colors hover:bg-error/90 disabled:cursor-not-allowed disabled:opacity-60'
