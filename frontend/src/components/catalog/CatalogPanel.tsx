import styles from './CatalogPanel.module.css'

interface WorkflowCard {
  title: string
  badge?: string
  desc: string
  prompts: string[]
  defaultPrompt: string
}

const CATALOG: WorkflowCard[] = [
  {
    title: 'Meeting Prep',
    badge: 'Popular',
    desc: 'Full briefing before any customer meeting — account history, who you\'re meeting, discovery questions, objections, and Seismic assets.',
    prompts: ["Prep for my meeting with [company] tomorrow", "I'm meeting the CIO at [company] in an hour", 'Help me prepare for [name] at [company]'],
    defaultPrompt: "I'm meeting with the VP of IT at [company] tomorrow. Help me prepare.",
  },
  {
    title: 'Account Research',
    desc: 'Everything about a target — IBM install base, recent news, 10-K signals, competitors already in the account, and IBM plays.',
    prompts: ['Tell me everything about [company]', 'What IBM plays exist at [company]?', 'Who are the competitors at [company]?'],
    defaultPrompt: 'Tell me everything I should know about [company].',
  },
  {
    title: 'Draft Email / Cadence',
    badge: 'New',
    desc: 'Personalized outreach email (60 words, 3-word subject, human tone) or a full 8-step SalesLoft cadence mapped to Why Change.',
    prompts: ['Draft an intro email for VP IT at [company]', 'Build a Fusion cadence for [company]', 'Write a FlashSystem email for [name]'],
    defaultPrompt: 'Draft an introductory email for the VP of IT at [company].',
  },
  {
    title: 'Cold Call Prep',
    desc: 'Call script, discovery questions, voicemail, business challenges, industry trends, and IBM capabilities — before you dial.',
    prompts: ['Help me call the Director of IT at [company]', 'Cold call script for [name] at [company]', 'What should I say to [title] at [company]?'],
    defaultPrompt: 'Help me call the Director of Infrastructure at [company].',
  },
  {
    title: 'Executive Brief',
    desc: '2-minute verbal brief: what\'s happening at the account, who you\'re meeting, why they care, IBM angle, risks, and next best action.',
    prompts: ['2-minute brief before I walk into [company]', 'Quick exec brief on [company]', "What's the IBM story at [company] right now?"],
    defaultPrompt: 'Give me a 2-minute executive brief before I walk into [company].',
  },
  {
    title: 'Follow-up Automation',
    desc: 'Paste meeting notes — agent summarizes, drafts follow-up email, proposes Salesforce updates, and recommends next steps. Confirm before any write.',
    prompts: ['Summarize my notes from [company] call today', 'Update Salesforce and draft follow-up for [company]', 'Create follow-up tasks from my meeting notes'],
    defaultPrompt: 'Summarize my meeting notes and draft a follow-up email for [company].',
  },
]

interface Props {
  onLaunch: (message: string) => void
}

export default function CatalogPanel({ onLaunch }: Props) {
  return (
    <div className={styles.panel}>
      <h2 className={styles.heading}>Workflow Catalog</h2>
      <p className={styles.sub}>Pre-built seller workflows — click any prompt to launch in the agent</p>
      <div className={styles.grid}>
        {CATALOG.map((w) => (
          <div key={w.title} className={styles.card}>
            <div className={styles.cardTitle}>
              {w.title}
              {w.badge && <span className={styles.badge}>{w.badge}</span>}
            </div>
            <p className={styles.cardDesc}>{w.desc}</p>
            <div className={styles.pills}>
              {w.prompts.map((p) => (
                <button key={p} className={styles.pill} onClick={() => onLaunch(p)}>
                  {p}
                </button>
              ))}
            </div>
            <div className={styles.footer}>
              <button className={styles.openBtn} onClick={() => onLaunch(w.defaultPrompt)}>
                Open →
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
