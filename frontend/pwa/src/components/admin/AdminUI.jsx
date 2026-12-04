import { useState } from 'react';
import { X } from 'lucide-react';

export const inputClass =
  'w-full border border-border bg-surface px-3 py-2 text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-brand-teal';

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-col justify-between gap-3 border-b border-border pb-5 md:flex-row md:items-end">
      <div>
        <h2 className="text-2xl font-bold text-text-primary font-heading">{title}</h2>
        {subtitle && <p className="mt-1 text-sm text-text-secondary">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

/** Editorial section: a rule, a heading, no box. */
export function Card({ title, subtitle, actions, children, className = '' }) {
  return (
    <section className={`border-t border-border pt-5 ${className}`}>
      {(title || actions) && (
        <div className="mb-3 flex flex-col justify-between gap-2 md:flex-row md:items-start">
          <div>
            {title && <h3 className="text-lg font-bold text-text-primary font-heading">{title}</h3>}
            {subtitle && <p className="mt-1 text-sm text-text-secondary">{subtitle}</p>}
          </div>
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

const TONES = {
  success: 'text-success',
  error: 'text-error',
  warning: 'text-warning',
  teal: 'text-brand-teal',
  neutral: 'text-text-secondary',
};

export function Badge({ tone = 'teal', children }) {
  return (
    <span className={`text-xs font-bold uppercase tracking-wide ${TONES[tone] || TONES.teal}`}>
      {children ?? '—'}
    </span>
  );
}

export function statusTone(value) {
  const v = String(value || '').toLowerCase();
  if (['active', 'completed', 'general', 'resolved', 'confirmed', 'valid', 'low'].includes(v)) return 'success';
  if (['critical', 'failed', 'expired', 'revoked', 'conflict', 'suspended', 'disabled', 'rejected', 'deactivated', 'retired', 'closed'].includes(v)) return 'error';
  if (['high', 'pending', 'scheduled', 'paused', 'waitlist', 'rotation', 'rotating', 'generating', 'queued', 'contained', 'pending_review', 'submitted', 'internal', 'expiring', 'grace'].includes(v)) return 'warning';
  if (['pilot', 'in_progress', 'investigating', 'open'].includes(v)) return 'teal';
  return 'neutral';
}

export function Modal({ title, subtitle, onClose, children, wide = false }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <div className={`max-h-[90vh] w-full overflow-y-auto border border-border bg-surface p-6 ${wide ? 'max-w-3xl' : 'max-w-md'}`}>
        <div className="mb-4 flex items-start justify-between gap-3 border-b border-border pb-3">
          <div>
            <h3 className="text-lg font-bold text-text-primary font-heading">{title}</h3>
            {subtitle && <p className="text-sm text-text-secondary">{subtitle}</p>}
          </div>
          <button type="button" onClick={onClose} className="rounded p-1 text-text-secondary hover:bg-background">
            <X size={18} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, hint, children, className = '' }) {
  return (
    <div className={className}>
      {label && <label className="mb-1 block text-xs font-bold uppercase tracking-wide text-text-secondary">{label}</label>}
      {children}
      {hint && <p className="mt-1 text-xs text-text-secondary">{hint}</p>}
    </div>
  );
}

export function Empty({ children }) {
  return <p className="py-4 text-sm text-text-secondary">{children}</p>;
}

export function Loading({ label = 'Loading…' }) {
  return (
    <div className="flex items-center gap-2 py-4 text-sm text-text-secondary">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-teal border-t-transparent" />
      {label}
    </div>
  );
}

export function Table({ head, children, colSpan = 6, empty = 'Nothing found.' }) {
  const rows = Array.isArray(children) ? children : [children];
  const hasRows = rows.flat().filter(Boolean).length > 0;
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-border">
            {head.map((h) => (
              <th key={h} className="whitespace-nowrap pb-2 pr-3 text-xs font-bold uppercase text-text-secondary">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {!hasRows ? (
            <tr>
              <td colSpan={colSpan} className="py-4 text-center text-sm text-text-secondary">
                {empty}
              </td>
            </tr>
          ) : (
            children
          )}
        </tbody>
      </table>
    </div>
  );
}

export function useDisclosure(initial = false) {
  const [open, setOpen] = useState(initial);
  return { open, show: () => setOpen(true), hide: () => setOpen(false), toggle: () => setOpen((v) => !v) };
}
