import { useCallback, useEffect, useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import { RefreshCw } from 'lucide-react'
import api from '../../services/api'
import { resourceBySlug } from '../../catalog/generatedResources'
import { errorMessage, fmtDateTime } from '../../utils/format'
import {
  Badge,
  Empty,
  PageHeader,
  Spinner,
  buttonSecondary,
  inputClass,
} from '../../components/app/AppUI'

const TITLE_KEYS = ['title', 'name', 'full_name', 'label', 'subject', 'topic', 'class_title', 'headline', 'code']

const humanise = (value) => {
  if (!value) return ''
  const words = String(value).replaceAll('_', ' ').replaceAll('-', ' ').trim()
  return words ? words[0].toUpperCase() + words.slice(1) : ''
}

const rowTitle = (row, index, fallback) => {
  for (const key of TITLE_KEYS) {
    const value = row?.[key]
    if (typeof value === 'string' && value.trim()) return value
  }
  return `${fallback} record ${index + 1}`
}

const rowsFrom = (data) => {
  if (Array.isArray(data)) return data
  for (const key of ['items', 'results', 'data', 'records', 'rows']) {
    if (Array.isArray(data?.[key])) return data[key]
  }
  return []
}

// One canonical record screen for a backend collection. Nested collections ask
// for their parent reference; the request path is built only from values the
// user supplies, never from a stored guess.
export default function ResourcePage() {
  const { slug } = useParams()
  const spec = resourceBySlug[slug]
  const [values, setValues] = useState({})
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [openRow, setOpenRow] = useState(null)

  const resolvedPath = useMemo(() => {
    if (!spec) return ''
    let path = spec.path
    for (const param of spec.params) {
      const value = (values[param] || '').trim()
      if (value) path = path.replace(`{${param}}`, encodeURIComponent(value))
    }
    return path
  }, [spec, values])

  const ready = spec ? spec.params.every((param) => (values[param] || '').trim()) : false

  const load = useCallback(async () => {
    if (!spec || !ready) return
    setLoading(true)
    setError('')
    try {
      const response = await api.get(resolvedPath)
      setRows(rowsFrom(response.data))
    } catch (requestError) {
      setRows([])
      setError(errorMessage(requestError))
    } finally {
      setLoading(false)
    }
  }, [spec, ready, resolvedPath])

  useEffect(() => {
    if (spec && spec.params.length === 0) load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug])

  if (!spec) {
    return <Empty title="Collection not found" description="This screen is not part of the current backend catalogue." />
  }

  return (
    <div className="space-y-6">
      <PageHeader title={spec.title} description="Records available to your account" />

      {spec.params.length > 0 && (
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault()
            load()
          }}
        >
          {spec.params.map((param) => (
            <label key={param} className="min-w-48 flex-1 text-sm">
              <span className="mb-1 block font-medium">{humanise(param)}</span>
              <input
                className={inputClass}
                value={values[param] || ''}
                onChange={(event) => setValues((current) => ({ ...current, [param]: event.target.value }))}
                placeholder={`${humanise(param)} reference`}
              />
            </label>
          ))}
          <button className={buttonSecondary} type="submit" disabled={!ready || loading}>
            {loading ? 'Loading…' : 'Load records'}
          </button>
        </form>
      )}

      <div className="flex items-center gap-3">
        <button className={buttonSecondary} type="button" onClick={load} disabled={!ready || loading}>
          <RefreshCw size={14} /> Refresh
        </button>
        {!loading && !error && <span className="text-sm text-text-secondary">{rows.length} record(s)</span>}
      </div>

      {loading && <Spinner />}

      {!loading && error && (
        <div className="space-y-2">
          <p className="text-sm text-error">{error}</p>
          <button className={buttonSecondary} type="button" onClick={load}>Try again</button>
        </div>
      )}

      {!loading && !error && rows.length === 0 && (
        <Empty
          title="Nothing here yet"
          description="The collection exists, but your account has no records in it."
        />
      )}

      {!loading && !error && rows.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border text-xs uppercase tracking-wide text-text-secondary">
              <tr>
                <th className="py-2 pr-4 font-semibold">Record</th>
                <th className="py-2 pr-4 font-semibold">Status</th>
                <th className="py-2 font-semibold">Updated</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, index) => {
                const open = openRow === index
                return (
                  <tr
                    key={row.id || index}
                    className="cursor-pointer border-b border-border/60 align-top"
                    onClick={() => setOpenRow(open ? null : index)}
                  >
                    <td className="py-3 pr-4">
                      <div className="font-medium">{rowTitle(row, index, spec.title)}</div>
                      {open && (
                        <dl className="mt-3 space-y-1 text-xs text-text-secondary">
                          {Object.entries(row)
                            .filter(([key]) => !key.endsWith('_id') && key !== 'id')
                            .filter(([, value]) => ['string', 'number', 'boolean'].includes(typeof value))
                            .map(([key, value]) => (
                              <div key={key} className="flex gap-2">
                                <dt className="min-w-36 font-medium">{humanise(key)}</dt>
                                <dd>{typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value)}</dd>
                              </div>
                            ))}
                        </dl>
                      )}
                    </td>
                    <td className="py-3 pr-4">
                      <Badge>{humanise(row.status || row.state || row.level || 'recorded')}</Badge>
                    </td>
                    <td className="py-3 text-text-secondary">
                      {fmtDateTime(row.updated_at || row.created_at || row.scheduled_at) || '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {!ready && spec.params.length > 0 && (
        <p className="text-sm text-text-secondary">
          Enter the parent reference to load this collection.
        </p>
      )}
    </div>
  )
}
