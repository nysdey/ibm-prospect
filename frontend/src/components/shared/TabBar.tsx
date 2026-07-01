import type { ActiveTab } from '../../App'
import styles from './TabBar.module.css'

interface Props {
  activeTab: ActiveTab
  onTabChange: (tab: ActiveTab) => void
}

const TABS: { id: ActiveTab; label: string }[] = [
  { id: 'agent', label: 'Agent' },
  { id: 'territory', label: 'Territory Dashboard' },
  { id: 'catalog', label: 'Workflow Catalog' },
]

export default function TabBar({ activeTab, onTabChange }: Props) {
  return (
    <div className={styles.bar}>
      {TABS.map((t) => (
        <button
          key={t.id}
          className={`${styles.tab} ${activeTab === t.id ? styles.active : ''}`}
          onClick={() => onTabChange(t.id)}
        >
          {t.label}
        </button>
      ))}
    </div>
  )
}
