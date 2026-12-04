import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { BarChart3, RefreshCw } from 'lucide-react'
import {
  getResult,
  listMyAppeals,
  listMyResults,
  submitResultAppeal,
} from '../../services/appService'
import { errorMessage, fmtDateTime, humanise } from '../../utils/format'
import { Badge, Card, Empty, Modal, PageHeader, Spinner, buttonPrimary, buttonSecondary, inputClass } from '../../components/app/AppUI'

export default function ResultsPage() {
  const [results, setResults] = useState([])
  const [appeals, setAppeals] = useState([])
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [appealFor, setAppealFor] = useState(null)
  const [grounds, setGrounds] = useState('')
  const [submittingAppeal, setSubmittingAppeal] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [resultResponse, appealResponse] = await Promise.all([
        listMyResults(),
        listMyAppeals(),
      ])
      setResults(resultResponse.data || [])
      setAppeals(appealResponse.data || [])
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load results.'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openResult = async (resultId) => {
    setDetailLoading(true)
    try {
      const { data } = await getResult(resultId)
      setSelected(data)
    } catch (error) {
      toast.error(errorMessage(error, 'Could not load the full result.'))
    } finally {
      setDetailLoading(false)
    }
  }

  const submitAppeal = async () => {
    if (!appealFor || grounds.trim().length < 10) {
      toast.error('State the grounds for appeal in at least 10 characters.')
      return
    }
    setSubmittingAppeal(true)
    try {
      await submitResultAppeal(appealFor.id, { grounds: grounds.trim() })
      toast.success('Appeal submitted.')
      setAppealFor(null)
      setGrounds('')
      await load()
    } catch (error) {
      toast.error(errorMessage(error, 'Could not submit the appeal.'))
    } finally {
      setSubmittingAppeal(false)
    }
  }

  const appealForResult = (resultId) => appeals.find((appeal) => appeal.result_id === resultId)

  return (
    <div className="space-y-6">
      <PageHeader
        title="Results & appeals"
        subtitle="Full result records, per-question feedback and formal appeals remain in this PWA."
        actions={<button type="button" onClick={load} className={buttonSecondary}><RefreshCw size={16} /> Refresh</button>}
      />

      {loading ? (
        <Spinner label="Loading results…" />
      ) : !results.length ? (
        <Empty title="No results yet" description="A result appears after an attempt has been evaluated and finalised." icon={BarChart3} />
      ) : (
        <div className="space-y-4">
          {results.map((result) => {
            const appeal = appealForResult(result.id)
            return (
              <Card key={result.id}>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <div className="mb-1 flex flex-wrap items-center gap-2">
                      <Badge tone={result.passed ? 'success' : 'error'}>{result.passed ? 'Passed' : 'Not passed'}</Badge>
                      <Badge tone={result.is_official ? 'success' : 'warning'}>{result.is_official ? 'Official' : 'Provisional'}</Badge>
                      {result.competence_level && <Badge tone="neutral">{humanise(result.competence_level)}</Badge>}
                      {appeal && <Badge tone="warning">Appeal {humanise(appeal.status)}</Badge>}
                    </div>
                    <h2 className="text-lg font-bold text-text-primary font-heading">{result.assessment_title || 'Assessment result'}</h2>
                    <p className="mt-1 text-xs text-text-secondary">
                      Finalised {result.finalised_at ? fmtDateTime(result.finalised_at) : 'not yet'}
                    </p>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-right">
                      <p className="text-2xl font-bold text-text-primary">{Number(result.percentage).toFixed(1)}%</p>
                      <p className="text-xs text-text-secondary">Final score</p>
                    </div>
                    <button type="button" onClick={() => openResult(result.id)} disabled={detailLoading} className={buttonSecondary}>
                      View breakdown
                    </button>
                  </div>
                </div>
                {!appeal && (
                  <button
                    type="button"
                    onClick={() => { setAppealFor(result); setGrounds('') }}
                    className="mt-3 text-sm font-bold text-brand-teal hover:underline"
                  >
                    Appeal this result
                  </button>
                )}
              </Card>
            )
          })}
        </div>
      )}

      {appeals.length > 0 && (
        <Card title="Appeal history">
          <div className="divide-y divide-border">
            {appeals.map((appeal) => (
              <div key={appeal.id} className="py-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="warning">{humanise(appeal.status)}</Badge>
                  <span className="text-xs text-text-secondary">{fmtDateTime(appeal.created_at)}</span>
                </div>
                <p className="mt-1 text-sm text-text-secondary">{appeal.grounds}</p>
                {appeal.review_notes && <p className="mt-1 text-xs font-bold text-text-primary">Review: {appeal.review_notes}</p>}
              </div>
            ))}
          </div>
        </Card>
      )}

      <Modal open={Boolean(selected)} title="Assessment result breakdown" onClose={() => setSelected(null)} wide>
        {selected && (
          <div className="space-y-5">
            <div className="sc-no-grid">
              <div className="rounded-lg bg-background p-3"><p className="text-xs text-text-secondary">Score</p><p className="text-xl font-bold">{Number(selected.result.percentage).toFixed(1)}%</p></div>
              <div className="rounded-lg bg-background p-3"><p className="text-xs text-text-secondary">Final score</p><p className="text-xl font-bold">{selected.result.final_score}</p></div>
              <div className="rounded-lg bg-background p-3"><p className="text-xs text-text-secondary">Passed</p><p className="text-xl font-bold">{selected.result.passed ? 'Yes' : 'No'}</p></div>
              <div className="rounded-lg bg-background p-3"><p className="text-xs text-text-secondary">Competence</p><p className="text-xl font-bold">{humanise(selected.result.competence_level || '—')}</p></div>
            </div>

            <div className="space-y-3">
              {selected.responses?.length ? selected.responses.map((response) => (
                <div key={response.id} className="rounded-xl border border-border p-4">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-bold text-text-secondary">Question {response.question_id.slice(0, 8)}…</p>
                    <Badge tone={response.is_correct ? 'success' : response.score_earned ? 'warning' : 'neutral'}>
                      {response.score_earned != null ? `${response.score_earned} marks` : 'Ungraded'}
                    </Badge>
                  </div>
                  <p className="mt-2 whitespace-pre-wrap text-sm text-text-primary">{response.response_text || response.response_file_url || 'No answer.'}</p>
                  {response.feedback && <p className="mt-2 rounded-lg bg-background p-2 text-xs text-text-secondary">{response.feedback}</p>}
                </div>
              )) : <p className="text-sm text-text-secondary">No per-question responses were returned for this result.</p>}
            </div>
          </div>
        )}
      </Modal>

      <Modal open={Boolean(appealFor)} title="Submit an appeal" onClose={() => setAppealFor(null)}>
        <p className="mb-3 text-sm text-text-secondary">
          State the specific grounds for appealing <strong>{appealFor?.assessment_title}</strong>. Reviews are recorded against the result.
        </p>
        <textarea
          rows={6}
          className={inputClass}
          value={grounds}
          onChange={(event) => setGrounds(event.target.value)}
          placeholder="Explain what should be reviewed and why."
        />
        <div className="mt-4 flex justify-end gap-2">
          <button type="button" onClick={() => setAppealFor(null)} className={buttonSecondary}>Cancel</button>
          <button type="button" onClick={submitAppeal} disabled={submittingAppeal} className={buttonPrimary}>
            {submittingAppeal ? 'Submitting…' : 'Submit appeal'}
          </button>
        </div>
      </Modal>
    </div>
  )
}
