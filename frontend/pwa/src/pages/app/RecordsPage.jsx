import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import { resourceCatalog } from '../../catalog/generatedResources'
import { Empty, PageHeader, inputClass } from '../../components/app/AppUI'

// Index of every collection the backend exposes to the signed-in role. Each
// entry resolves to a real GET collection route; permission is enforced by the
// backend when the record screen loads.
export default function RecordsPage() {
  const [query, setQuery] = useState('')
  const rows = useMemo(() => {
    const needle = query.trim().toLowerCase()
    if (!needle) return resourceCatalog
    return resourceCatalog.filter(
      (entry) =>
        entry.title.toLowerCase().includes(needle) ||
        entry.group.toLowerCase().includes(needle),
    )
  }, [query])

  return (
    <div className="space-y-6">
      <PageHeader
        title="All records"
        description="Every collection available to your account. Each screen reads the real backend contract."
      />

      <label className="relative block max-w-xl">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary" />
        <input
          className={`${inputClass} pl-9`}
          placeholder="Search collections"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          aria-label="Search collections"
        />
      </label>

      {rows.length === 0 ? (
        <Empty title="No matching collection" description="Try the name of the records you need." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border text-xs uppercase tracking-wide text-text-secondary">
              <tr>
                <th className="py-2 pr-4 font-semibold">Collection</th>
                <th className="py-2 pr-4 font-semibold">Module</th>
                <th className="py-2 font-semibold">Needs</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((entry) => (
                <tr key={entry.slug} className="border-b border-border/60">
                  <td className="py-3 pr-4">
                    <Link className="font-medium text-brand-teal hover:underline" to={`/app/records/${entry.slug}`}>
                      {entry.title}
                    </Link>
                    <div className="text-xs text-text-secondary">{entry.path}</div>
                  </td>
                  <td className="py-3 pr-4 text-text-secondary">{entry.group}</td>
                  <td className="py-3 text-text-secondary">
                    {entry.params.length
                      ? entry.params.map((param) => param.replaceAll('_', ' ')).join(', ')
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
