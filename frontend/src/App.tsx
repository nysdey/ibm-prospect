import { useState } from 'react'
import TopNav from './components/shared/TopNav'
import Sidebar from './components/shared/Sidebar'
import AgentPanel from './components/agent/AgentPanel'
import TerritoryPanel from './components/territory/TerritoryPanel'
import CatalogPanel from './components/catalog/CatalogPanel'
import TabBar from './components/shared/TabBar'
import styles from './App.module.css'

export type ActiveTab = 'agent' | 'territory' | 'catalog'

export default function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('agent')
  const [prefillMessage, setPrefillMessage] = useState('')

  const handleWorkflowLaunch = (message: string) => {
    setPrefillMessage(message)
    setActiveTab('agent')
  }

  return (
    <div className={styles.root}>
      <TopNav />
      <div className={styles.shell}>
        <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />
        <div className={styles.main}>
          <TabBar activeTab={activeTab} onTabChange={setActiveTab} />
          {activeTab === 'agent' && (
            <AgentPanel prefillMessage={prefillMessage} onPrefillUsed={() => setPrefillMessage('')} />
          )}
          {activeTab === 'territory' && <TerritoryPanel onLaunch={handleWorkflowLaunch} />}
          {activeTab === 'catalog' && <CatalogPanel onLaunch={handleWorkflowLaunch} />}
        </div>
      </div>
    </div>
  )
}
