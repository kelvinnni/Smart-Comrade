import { Link } from 'react-router-dom'
import { Clock, FileText } from 'lucide-react'
import { Badge, Empty } from './AppUI'
import { fmtDate, fmtDateTime, humanise } from '../../utils/format'

export default function AssessmentList({ items, emptyTitle, emptyDescription }) {
  if (!items.length) {
    return <Empty title={emptyTitle} description={emptyDescription} icon={FileText} />
  }

  return (
    <div className="sc-no-grid">
      {items.map((assessment) => {
        const completed = ['submitted', 'graded'].includes(assessment.attempt_status)
        return (
          <article key={assessment.id} className="flex flex-col rounded-2xl border border-border bg-surface p-5 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="mb-2 flex flex-wrap gap-1.5">
                  <Badge>{humanise(assessment.type)}</Badge>
                  <Badge tone="neutral">{humanise(assessment.category)}</Badge>
                </div>
                <h3 className="text-lg font-bold leading-snug text-text-primary font-heading">{assessment.title}</h3>
                <p className="mt-1 text-xs text-text-secondary">
                  {assessment.unit_code ? `${assessment.unit_code} · ` : ''}
                  {assessment.creator_name || 'Smart Comrade'}
                </p>
              </div>
              <Badge tone={assessment.attempt_status === 'graded' ? 'success' : assessment.attempt_status === 'submitted' ? 'warning' : 'neutral'}>
                {humanise(assessment.attempt_status || 'not attempted')}
              </Badge>
            </div>

            <dl className="sc-no-grid mt-4 text-xs text-text-secondary">
              <div>
                <dt className="font-bold text-text-primary">Opens</dt>
                <dd>{assessment.start_at ? fmtDateTime(assessment.start_at) : 'Open'}</dd>
              </div>
              <div>
                <dt className="font-bold text-text-primary">Closes</dt>
                <dd>{assessment.end_at ? fmtDate(assessment.end_at) : 'No deadline'}</dd>
              </div>
            </dl>

            <div className="mt-4 flex items-center justify-between border-t border-border pt-4">
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-text-secondary">
                <Clock size={14} />
                {assessment.duration_minutes ? `${assessment.duration_minutes} minutes` : 'Untimed'}
              </span>
              <Link
                to={`/app/assessments/${assessment.id}`}
                className="inline-flex items-center gap-1 text-sm font-bold text-brand-teal hover:underline"
              >
                {completed ? 'View result' : assessment.attempt_status === 'in_progress' ? 'Resume' : 'Open'}
              </Link>
            </div>
          </article>
        )
      })}
    </div>
  )
}
