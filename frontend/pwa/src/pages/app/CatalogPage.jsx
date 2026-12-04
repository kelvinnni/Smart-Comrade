import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import { BookOpenCheck, Search, Star } from 'lucide-react'
import { listAssessmentCatalog } from '../../services/appService'
import { errorMessage, humanise } from '../../utils/format'
import { Badge, Empty, PageHeader, Spinner, inputClass } from '../../components/app/AppUI'

export default function CatalogPage() {
  const [items, setItems] = useState([])
  const [filters, setFilters] = useState({ search: '', difficulty: '', category: '' })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    const load = async () => {
      setLoading(true)
      try {
        const { data } = await listAssessmentCatalog()
        if (active) setItems(data || [])
      } catch (error) {
        toast.error(errorMessage(error, 'Could not load the practice catalog.'))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [])

  const filtered = items.filter((item) => {
    const text = `${item.title} ${item.description || ''} ${(item.specialty_tags || []).join(' ')}`.toLowerCase()
    return (
      text.includes(filters.search.toLowerCase()) &&
      (!filters.difficulty || item.difficulty === filters.difficulty) &&
      (!filters.category || item.category === filters.category)
    )
  })

  return (
    <div className="space-y-6">
      <PageHeader
        title="Practice catalog"
        subtitle="System-wide, voluntary assessments published for discovery. These sit outside a directed audience and are started explicitly by you."
      />

      <div className="sc-no-grid rounded-2xl border border-border bg-surface p-4">
        <div className="relative">
          <Search size={16} className="absolute left-3 top-3 text-text-secondary" />
          <input
            className={`${inputClass} pl-9`}
            placeholder="Search titles, descriptions or tags"
            value={filters.search}
            onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))}
          />
        </div>
        <select className={inputClass} value={filters.difficulty} onChange={(event) => setFilters((current) => ({ ...current, difficulty: event.target.value }))}>
          <option value="">All difficulties</option>
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <select className={inputClass} value={filters.category} onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value }))}>
          <option value="">All categories</option>
          {[...new Set(items.map((item) => item.category).filter(Boolean))].map((category) => (
            <option key={category} value={category}>{humanise(category)}</option>
          ))}
        </select>
      </div>

      {loading ? (
        <Spinner label="Loading catalog…" />
      ) : !filtered.length ? (
        <Empty title="No catalog entries match" description="Try a different search or filter." icon={BookOpenCheck} />
      ) : (
        <div className="sc-no-grid">
          {filtered.map((item) => (
            <article key={item.assessment_id} className="flex flex-col rounded-2xl border border-border bg-surface p-5 shadow-sm">
              <div className="mb-2 flex flex-wrap items-center gap-2">
                <Badge>{humanise(item.difficulty)}</Badge>
                <Badge tone="neutral">{humanise(item.category)}</Badge>
                {item.is_featured && <Badge tone="info">Featured</Badge>}
              </div>
              <h2 className="text-lg font-bold text-text-primary font-heading">{item.title}</h2>
              <p className="mt-1 line-clamp-3 flex-1 text-sm text-text-secondary">{item.description || 'No description provided.'}</p>
              <div className="mt-4 flex flex-wrap items-center gap-4 border-t border-border pt-3 text-xs text-text-secondary">
                <span className="inline-flex items-center gap-1">
                  <Star size={14} className="text-warning" />
                  {item.average_rating ? Number(item.average_rating).toFixed(1) : 'Unrated'} ({item.rating_count})
                </span>
                <span>{item.take_count || 0} takes</span>
                <span>{item.estimated_duration_minutes ? `${item.estimated_duration_minutes} min` : 'Self-paced'}</span>
              </div>
              <Link to={`/app/assessments/${item.assessment_id}?catalog=1`} className="mt-3 text-sm font-bold text-brand-teal hover:underline">
                Open practice assessment
              </Link>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
