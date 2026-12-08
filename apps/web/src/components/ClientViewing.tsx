import { useEffect, useMemo, useState } from 'react'
import { officerAuthorization } from '../officerAuth'
import { ManualReviewDecision } from './ManualReviewDecision'
import type { OfficerSession } from './OfficerLogin'

const clientColumns = [
  ['internal_client_id', 'Internal client ID'],
  ['client_name', 'Client name'],
  ['document_number', 'Identity document number'],
  ['issuing_country', 'Issuing country'],
  ['risk_tier', 'Risk tier'],
  ['final_decision', 'Final decision'],
  ['assessment_status', 'Scoring status'],
  ['officer_id', 'Officer ID'],
  ['officer_name', 'Officer name'],
  ['submission_date', 'Submission date'],
] as const

type ClientRecord = Partial<Record<(typeof clientColumns)[number][0], string>>

const searchableClientColumns = clientColumns.filter(([key]) => key !== 'risk_tier')
type ClientSearchCategory = 'all' | (typeof searchableClientColumns)[number][0]

const riskTierOrder = new Map([
  ['Low Risk', 0],
  ['Medium Risk', 1],
  ['High Risk', 2],
])

function getApiUrl() {
  return (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
}

function getStringField(record: Record<string, unknown>, key: string) {
  const value = record[key]
  return typeof value === 'string' || typeof value === 'number'
    ? String(value)
    : ''
}

function getStatusLabel(value: string) {
  const labels: Record<string, string> = {
    approved: 'Approved',
    manual_review: 'Manual review',
    pending: 'Pending',
    rejected: 'Rejected',
  }
  return labels[value] ?? value.replaceAll('_', ' ')
}

function getStatusClass(key: string, value: string) {
  if (key === 'assessment_status') {
    return value === 'Confirmed' ? 'confirmed' : 'preliminary'
  }
  if (key === 'risk_tier') {
    if (value === 'Low Risk') return 'low'
    if (value === 'Medium Risk') return 'medium'
    if (value === 'High Risk') return 'high'
  }
  if (key === 'final_decision') {
    if (value === 'approved') return 'approved'
    if (value === 'manual_review' || value === 'pending') return 'pending'
    if (value === 'rejected') return 'rejected'
  }
  return 'neutral'
}

function parseClients(payload: unknown): ClientRecord[] {
  const records =
    Array.isArray(payload)
      ? payload
      : payload !== null &&
          typeof payload === 'object' &&
          'clients' in payload &&
          Array.isArray(payload.clients)
        ? payload.clients
        : null

  if (!records || records.some((record) => record === null || typeof record !== 'object')) {
    throw new Error('The client list endpoint returned an invalid response.')
  }

  return records.map((record) => {
    const fields = record as Record<string, unknown>
    return Object.fromEntries(
      clientColumns.map(([key]) => [key, key === 'assessment_status'
        ? fields.preliminary === true ? 'Preliminary' : fields.preliminary === false ? 'Confirmed' : 'Unknown'
        : getStringField(fields, key)]),
    ) as ClientRecord
  })
}

export function ClientViewing({ session }: { session: OfficerSession }) {
  const [clients, setClients] = useState<ClientRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [searchCategory, setSearchCategory] = useState<ClientSearchCategory>('all')
  const [tierFilter, setTierFilter] = useState('')
  const [sortField, setSortField] = useState<'internal_client_id' | 'risk_tier'>(
    'internal_client_id',
  )
  const [sortOrder, setSortOrder] = useState<'ascending' | 'descending'>('ascending')
  const [retry, setRetry] = useState(0)
  const [reviewClient, setReviewClient] = useState<ClientRecord | null>(null)
  const [reviewSaved, setReviewSaved] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    async function loadClients() {
      setLoading(true)
      setError('')

      try {
        const response = await fetch(`${getApiUrl()}/v1/clients/overview`, {
          signal: controller.signal,
          method: 'GET',
          headers: { Authorization: officerAuthorization(session.officerId, session.password) },
        })
        if (response.status === 401) {
          throw new Error('Sign in again to view client records.')
        }
        if (!response.ok) {
          throw new Error(`Client list request failed (${response.status}).`)
        }

        const records = parseClients(await response.json())
        if (!controller.signal.aborted) setClients(records)
      } catch (requestError) {
        if (controller.signal.aborted) return
        setClients([])
        setError(
          requestError instanceof Error
            ? requestError.message
            : 'Could not load client records.',
        )
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void loadClients()
    return () => controller.abort()
  }, [retry, session.officerId, session.password])

  const visibleClients = useMemo(() => {
    const query = search.trim().toLocaleLowerCase()
    const searchColumns = searchCategory === 'all'
      ? searchableClientColumns
      : searchableClientColumns.filter(([key]) => key === searchCategory)
    const direction = sortOrder === 'ascending' ? 1 : -1
    return clients
      .filter((client) =>
        !query ||
        searchColumns.some(([key]) => {
          const value = client[key] ?? ''
          return value.toLocaleLowerCase().includes(query) ||
            (key === 'final_decision' && getStatusLabel(value).toLocaleLowerCase().includes(query))
        }),
      )
      .filter((client) => !tierFilter || client.risk_tier === tierFilter)
      .sort((left, right) => {
        if (sortField === 'risk_tier') {
          const leftRank = riskTierOrder.get(left.risk_tier ?? '')
          const rightRank = riskTierOrder.get(right.risk_tier ?? '')
          if (leftRank === undefined) return rightRank === undefined ? 0 : 1
          if (rightRank === undefined) return -1
          return direction * (leftRank - rightRank)
        }
        return direction * (left.internal_client_id ?? '').localeCompare(
          right.internal_client_id ?? '',
          undefined,
          { numeric: true, sensitivity: 'base' },
        )
      })
  }, [clients, search, searchCategory, tierFilter, sortField, sortOrder])

  return (
    <section className="data-view" aria-labelledby="client-view-title">
      <div className="data-view-heading">
        <div>
          <span className="data-view-eyebrow">CLIENT RECORDS</span>
          <h2 id="client-view-title">Client viewing</h2>
          <p>Review submitted onboarding records and their decisions.</p>
        </div>
        <span className="data-view-count">
          {loading ? 'Loading…' : `${clients.length} ${clients.length === 1 ? 'record' : 'records'}`}
        </span>
      </div>

      <div className="data-view-card">
        {reviewSaved && <p className="decision-success" role="status">Manual review outcome saved.</p>}
        {reviewClient?.internal_client_id && (
          <ManualReviewDecision
            key={reviewClient.internal_client_id}
            clientId={reviewClient.internal_client_id}
            clientName={reviewClient.client_name || 'Client'}
            session={session}
            onCancel={() => setReviewClient(null)}
            onSaved={() => {
              setReviewClient(null)
              setReviewSaved(true)
              setRetry((attempt) => attempt + 1)
            }}
          />
        )}
        <div className="data-view-toolbar">
          <label className="data-search">
            <span className="sr-only">Search client records</span>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="10.8" cy="10.8" r="6.3" />
              <path d="m15.5 15.5 4.2 4.2" />
            </svg>
            <input
              type="search"
              placeholder="Search client records"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>
          <label className="client-filter">
            Search category
            <select
              value={searchCategory}
              onChange={(event) => setSearchCategory(event.target.value as ClientSearchCategory)}
            >
              <option value="all">All categories</option>
              {searchableClientColumns.map(([key, label]) => (
                <option key={key} value={key}>{label}</option>
              ))}
            </select>
          </label>
          <label className="client-filter">
            Risk tier
            <select
              value={tierFilter}
              onChange={(event) => setTierFilter(event.target.value)}
            >
              <option value="">All tiers</option>
              <option value="Low Risk">Low Risk</option>
              <option value="Medium Risk">Medium Risk</option>
              <option value="High Risk">High Risk</option>
            </select>
          </label>
          <label className="client-filter">
            Sort by
            <select
              value={sortField}
              onChange={(event) =>
                setSortField(event.target.value as typeof sortField)
              }
            >
              <option value="internal_client_id">Client ID</option>
              <option value="risk_tier">Risk tier</option>
            </select>
          </label>
          <label className="client-filter">
            Order
            <select
              value={sortOrder}
              onChange={(event) =>
                setSortOrder(event.target.value as typeof sortOrder)
              }
            >
              <option value="ascending">Ascending</option>
              <option value="descending">Descending</option>
            </select>
          </label>
          <button
            type="button"
            className="retry-button"
            onClick={() => setRetry((attempt) => attempt + 1)}
            disabled={loading}
          >
            Refresh
          </button>
        </div>
        {error && (
          <div className="data-view-alert" role="alert">
            <strong>Could not load client records</strong>
            <span>{error}</span>
          </div>
        )}
        <div className="data-table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                {clientColumns.map(([, label]) => (
                  <th key={label} scope="col">{label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {!loading && !error && visibleClients.length > 0 &&
                visibleClients.map((client, index) => (
                  <tr key={client.internal_client_id || index}>
                    {clientColumns.map(([key]) => (
                      <td key={key}>
                        {key === 'risk_tier' ||
                        key === 'final_decision' ||
                        key === 'assessment_status' ? (
                          <span
                            className={`client-status-badge ${getStatusClass(key, client[key] || '')}`}
                          >
                            {client[key] ? getStatusLabel(client[key]) : '—'}
                          </span>
                        ) : (
                          client[key] || '—'
                        )}
                        {key === 'final_decision' && client.final_decision === 'manual_review' && (
                          <button type="button" className="retry-button" onClick={() => {
                            setReviewSaved(false)
                            setReviewClient(client)
                          }}>Complete review</button>
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              {!loading && !error && visibleClients.length === 0 && (
                <tr>
                  <td className="data-table-empty" colSpan={clientColumns.length}>
                    <strong>
                      {clients.length ? 'No matching client records' : 'No client records to display'}
                    </strong>
                    <span>
                      {clients.length
                        ? 'Try another search or change the filters.'
                        : 'Submitted clients will appear here when records are available.'}
                    </span>
                  </td>
                </tr>
              )}
              {loading && (
                <tr>
                  <td className="data-table-empty" colSpan={clientColumns.length}>
                    <span role="status">Loading client records…</span>
                  </td>
                </tr>
              )}
              {error && (
                <tr>
                  <td className="data-table-empty" colSpan={clientColumns.length}>
                    <strong>Client records are unavailable</strong>
                    <span>The table will populate when the API is ready.</span>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <p className="data-view-note">
          Search filters the records returned by the client-list API.
        </p>
      </div>
    </section>
  )
}
