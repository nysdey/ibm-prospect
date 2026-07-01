import { useEffect, useState } from 'react'
import { getTerritory, importAccounts } from '../../api/client'
import type { Account, TerritoryStats } from '../../types'
import styles from './TerritoryPanel.module.css'

interface Props {
  onLaunch?: (message: string) => void
}

const BUCKET_LABELS: Record<string, string> = {
  high: 'High Priority',
  warm: 'Warm Nurture',
  long: 'Long-Range',
  hold: 'No Fit / Hold',
}
const BUCKET_CADENCE: Record<string, string> = {
  high: 'C&D FlashSystem / Fusion VMWare',
  warm: 'Client Intro / Flash Availability',
  long: 'PowerVS Prospecting Day blitz',
  hold: 'Monitor for trigger events',
}

export default function TerritoryPanel({ onLaunch }: Props) {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [stats, setStats] = useState<TerritoryStats | null>(null)
  const [search, setSearch] = useState('')
  const [bucketFilter, setBucketFilter] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const data = await getTerritory({ search: search || undefined, bucket: bucketFilter || undefined })
      setAccounts(data.accounts)
      setStats(data.stats)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [search, bucketFilter])

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const result = await importAccounts(file)
    alert(`Imported ${result.imported} accounts.`)
    load()
  }

  return (
    <div className={styles.panel}>
      <h2 className={styles.heading}>Territory Dashboard</h2>
      <p className={styles.sub}>North CA · Commercial &amp; Distribution · Last enriched 2 hours ago</p>

      {stats && (
        <div className={styles.statRow}>
          {(['high', 'warm', 'long', 'hold'] as const).map((b) => (
            <button
              key={b}
              className={`${styles.statCard} ${styles[b]} ${bucketFilter === b ? styles.statActive : ''}`}
              onClick={() => setBucketFilter(bucketFilter === b ? '' : b)}
            >
              <div className={styles.statNum}>{stats[b]}</div>
              <div className={styles.statLabel}>{BUCKET_LABELS[b]}</div>
              <div className={styles.statCadence}>→ {BUCKET_CADENCE[b]}</div>
            </button>
          ))}
        </div>
      )}

      <div className={styles.toolbar}>
        <input
          className={styles.searchBox}
          placeholder="Search accounts..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button className={styles.btnGhost} onClick={() => setBucketFilter('')}>Clear filters</button>
        <label className={styles.btnGhost} style={{ cursor: 'pointer' }}>
          Import CSV
          <input type="file" accept=".csv" style={{ display: 'none' }} onChange={handleImport} />
        </label>
        <button className={styles.btnPrimary} onClick={load}>Sync Salesforce</button>
      </div>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th>Account</th>
              <th>Industry</th>
              <th>Revenue</th>
              <th>IBM Spend</th>
              <th>Score</th>
              <th>Bucket</th>
              <th>Cadence</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={8} className={styles.loadingCell}>Loading accounts...</td></tr>
            ) : accounts.length === 0 ? (
              <tr><td colSpan={8} className={styles.loadingCell}>No accounts found. Import a CSV to get started.</td></tr>
            ) : (
              accounts.map((acc) => (
                <tr key={acc.id}>
                  <td className={styles.acctName}>{acc.account_name}</td>
                  <td className={styles.muted}>{acc.industry ?? '—'}</td>
                  <td>{formatRevenue(acc.global_annual_revenue)}</td>
                  <td>{formatSpend(acc.ibm_spend_23_26)}</td>
                  <td>
                    <div className={styles.scoreCol}>
                      <div className={styles.scoreTrack}>
                        <div className={`${styles.scoreFill} ${styles[acc.cadence_bucket]}`} style={{ width: `${acc.score}%` }} />
                      </div>
                      <span className={`${styles.scoreNum} ${styles[acc.cadence_bucket]}`}>{acc.score}</span>
                    </div>
                  </td>
                  <td>
                    <span className={`${styles.pill} ${styles[acc.cadence_bucket]}`}>
                      <span className={styles.pillDot} />
                      {BUCKET_LABELS[acc.cadence_bucket]}
                    </span>
                  </td>
                  <td>
                    {acc.cadence_name && (
                      <span className={`${styles.cadenceTag} ${styles[`ct_${acc.cadence_bucket}`]}`}>
                        {acc.cadence_bucket === 'high' ? 'A' : acc.cadence_bucket === 'warm' ? 'B' : 'C'}
                      </span>
                    )}
                  </td>
                  <td>
                    <button
                      className={styles.briefLink}
                      onClick={() => onLaunch?.(`Give me a 2-minute executive brief before I walk into ${acc.account_name}.`)}
                    >
                      Brief →
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function formatRevenue(n: number) {
  if (n >= 1e9) return `$${(n / 1e9).toFixed(1)}B`
  if (n >= 1e6) return `$${(n / 1e6).toFixed(0)}M`
  if (n > 0) return `$${(n / 1e3).toFixed(0)}K`
  return '—'
}
function formatSpend(n: number) {
  if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`
  if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`
  if (n > 0) return `$${n}`
  return '—'
}
