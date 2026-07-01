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

const NAV_ITEMS: { id: ActiveTab; icon: string; label: string }[] = [
  { id: 'agent', icon: '💬', label: 'Agent' },
  { id: 'territory', icon: '⊞', label: 'Territory' },
  { id: 'catalog', icon: '⊟', label: 'Catalog' },
]

export default function Sidebar({ activeTab, onTabChange }: Props) {
  const [collapsed] = useState(false)

  return (
    <aside className={`${styles.sidebar} ${collapsed ? styles.collapsed : ''}`}>
      <div className={styles.sectionLabel}>Chats</div>
      <button className={styles.newBtn} onClick={() => {}}>
        <span className={styles.plus}>+</span>
        {!collapsed && <span>New conversation</span>}
      </button>

      {!collapsed && (
        <>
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
          >
            <span className={styles.navIcon}>{item.icon}</span>
            {!collapsed && <span>{item.label}</span>}
          </button>
        ))}
      </div>
    </aside>
  )
}
