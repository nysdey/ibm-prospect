import { useState } from 'react'
import type { ActiveTab } from '../../App'
import styles from './Sidebar.module.css'

interface Props {
  activeTab: ActiveTab
  onTabChange: (tab: ActiveTab) => void
}

const SESSIONS = [
  { id: 's1', label: 'Meet prep — Campbell Soup', active: true },
  { id: 's2', label: 'Account research — Wawa Inc.', active: false },
  { id: 's3', label: 'Draft email — Church & Dwight VP IT', active: false },
  { id: 's4', label: 'Cold call prep — Five Below', active: false },
  { id: 's5', label: 'Territory review — this week', active: false },
]

const NAV_ITEMS: { id: ActiveTab; label: string; icon: React.ReactNode }[] = [
  {
    id: 'agent',
    label: 'Agent',
    icon: (
      <svg viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" width="16" height="16">
        <circle cx="8" cy="8" r="6.5" stroke="currentColor" strokeWidth="1.2" />
        <path d="M5.5 6.5C5.5 5.12 6.62 4 8 4s2.5 1.12 2.5 2.5c0 1.1-.72 2.04-1.72 2.36L8.5 12h-1l-.28-3.14A2.502 2.502 0 0 1 5.5 6.5z" fill="currentColor" />
      </svg>
    ),
  },
  {
    id: 'territory',
    label: 'Territory',
    icon: (
      <svg viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" width="16" height="16">
        <rect x="1" y="1" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.2" />
        <rect x="9" y="1" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.2" />
        <rect x="1" y="9" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.2" />
        <rect x="9" y="9" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.2" />
      </svg>
    ),
  },
  {
    id: 'catalog',
    label: 'Workflows',
    icon: (
      <svg viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" width="16" height="16">
        <path d="M2 4h12M2 8h8M2 12h10" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
]

export default function Sidebar({ activeTab, onTabChange }: Props) {
  const [collapsed, setCollapsed] = useState(false)

  return (
    <aside className={`${styles.sidebar} ${collapsed ? styles.collapsed : ''}`}>
      {/* Header with product name + hamburger */}
      <div className={styles.header}>
        {!collapsed && <span className={styles.sectionLabel}>IBM Prospect</span>}
        <button
          className={styles.hamburger}
          onClick={() => setCollapsed((c) => !c)}
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          aria-label="Toggle sidebar"
        >
          <span />
          <span />
          <span />
        </button>
      </div>

      {!collapsed && (
        <>
          <button className={styles.newBtn} onClick={() => onTabChange('agent')}>
            <span className={styles.plus}>+</span>
            <span>New conversation</span>
          </button>

          <div className={styles.groupLabel}>Today</div>
          {SESSIONS.slice(0, 1).map((s) => (
            <div key={s.id} className={`${styles.chatItem} ${s.active ? styles.activeChat : ''}`}>
              {s.active && <span className={styles.dot} />}
              <span className={styles.chatLabel}>{s.label}</span>
            </div>
          ))}

          <div className={styles.groupLabel}>Earlier</div>
          {SESSIONS.slice(1).map((s) => (
            <div key={s.id} className={styles.chatItem}>
              <span className={styles.chatLabel}>{s.label}</span>
            </div>
          ))}
        </>
      )}

      <div className={styles.navSection}>
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            className={`${styles.navItem} ${activeTab === item.id ? styles.activeNav : ''}`}
            onClick={() => onTabChange(item.id)}
            title={collapsed ? item.label : undefined}
          >
            <span className={styles.navIcon}>{item.icon}</span>
            {!collapsed && <span>{item.label}</span>}
          </button>
        ))}
      </div>
    </aside>
  )
}
