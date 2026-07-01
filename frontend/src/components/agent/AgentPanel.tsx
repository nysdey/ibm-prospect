import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ChatMessage } from '../../types'
import { sendChat } from '../../api/client'
import styles from './AgentPanel.module.css'

const WORKFLOWS = [
  { title: 'Meeting Prep', desc: 'Full briefing before any customer call — history, open opps, discovery questions, Seismic assets.', prompt: "I'm meeting with the {title} at {company} tomorrow. Help me prepare." },
  { title: 'Account Research', desc: 'Everything about a target — IBM install base, news, 10-K signals, competitors, IBM plays.', prompt: 'Tell me everything I should know about {company}.' },
  { title: 'Draft Email / Cadence', desc: 'Personalized outreach email or full 8-step SalesLoft cadence mapped to Why Change narrative.', prompt: 'Draft an introductory email for the {title} at {company}.' },
  { title: 'Prospect Research', desc: 'Role summary, likely priorities, IBM interaction history, and recommended messaging by persona.', prompt: 'Tell me about {name}, {title} at {company}.' },
  { title: 'Cold Call Prep', desc: 'Call script, voicemail, discovery questions, industry trends — ready before you dial.', prompt: 'Help me call the {title} at {company}.' },
  { title: 'Executive Brief', desc: '2-minute brief: situation, who you\'re meeting, why they care, IBM angle, risk, next action.', prompt: 'Give me a 2-minute executive brief before I walk into {company}.' },
]

const CARD_GRADIENTS = [
  'linear-gradient(135deg, #0f62fe, #8a3ffc)',
  'linear-gradient(135deg, #8a3ffc, #ee5396)',
  'linear-gradient(135deg, #08bdba, #0f62fe)',
  'linear-gradient(135deg, #ee5396, #f1a300)',
  'linear-gradient(135deg, #0f62fe, #08bdba)',
  'linear-gradient(135deg, #f1a300, #8a3ffc)',
]

interface Props {
  prefillMessage: string
  onPrefillUsed: () => void
}

const PAGE_SIZE = 3

export default function AgentPanel({ prefillMessage, onPrefillUsed }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState<string | undefined>()
  const [workflowPage, setWorkflowPage] = useState(0)
  const bottomRef = useRef<HTMLDivElement>(null)
  const totalPages = Math.ceil(WORKFLOWS.length / PAGE_SIZE)
  const pagedWorkflows = WORKFLOWS.slice(workflowPage * PAGE_SIZE, (workflowPage + 1) * PAGE_SIZE)

  // Apply prefill from catalog
  useEffect(() => {
    if (prefillMessage) {
      setInput(prefillMessage)
      onPrefillUsed()
    }
  }, [prefillMessage, onPrefillUsed])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const submit = async (text?: string) => {
    const message = (text ?? input).trim()
    if (!message || loading) return
    setInput('')

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: 'user',
      content: message,
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, userMsg])
    setLoading(true)

    try {
      const result = await sendChat(message, sessionId)
      setSessionId(result.session_id)
      const agentMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'agent',
        content: result.response,
        sources: result.sources_used,
        workflow: result.workflow,
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, agentMsg])
    } catch (err) {
      const errMsg: ChatMessage = {
        id: crypto.randomUUID(),
        role: 'agent',
        content: 'Something went wrong. Please check that the backend is running and your API keys are configured.',
        timestamp: new Date(),
      }
      setMessages((prev) => [...prev, errMsg])
    } finally {
      setLoading(false)
    }
  }

  const showWelcome = messages.length === 0

  return (
    <div className={styles.panel}>
      {showWelcome ? (
        <div className={styles.welcome}>
          <div className={styles.welcomeHeader}>
            <div className={styles.avatar}>PI</div>
            <span className={styles.welcomeMeta}>Prospect Intelligence · {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            <span className={styles.badge}>Beta</span>
          </div>
          <h1 className={styles.welcomeTitle}>
            Hello, I'm your<br /><strong>Prospect Intelligence</strong> Agent
          </h1>
          <p className={styles.welcomeSub}>
            Ask me anything about an account, contact, or your territory. I'll pull from Salesforce, ZoomInfo, Seismic, and news — and give you one sharp answer.
          </p>
          <div className={styles.cards}>
            {pagedWorkflows.map((w, i) => (
              <button key={w.title} className={styles.card} onClick={() => setInput(w.prompt)}>
                <div className={styles.cardIcon} style={{ background: CARD_GRADIENTS[(workflowPage * PAGE_SIZE + i) % CARD_GRADIENTS.length] }} />
                <div className={styles.cardTitle}>{w.title}</div>
                <div className={styles.cardDesc}>{w.desc}</div>
                <span className={styles.cardArrow}>→</span>
              </button>
            ))}
          </div>
          <div className={styles.pagination}>
            <button
              className={styles.pageBtn}
              disabled={workflowPage === 0}
              onClick={() => setWorkflowPage((p) => p - 1)}
            >‹</button>
            <span>{workflowPage + 1} / {totalPages}</span>
            <button
              className={styles.pageBtn}
              disabled={workflowPage === totalPages - 1}
              onClick={() => setWorkflowPage((p) => p + 1)}
            >›</button>
          </div>
        </div>
      ) : (
        <div className={styles.messages}>
          {messages.map((msg) => (
            <div key={msg.id} className={`${styles.msgRow} ${msg.role === 'user' ? styles.userRow : ''}`}>
              <div className={`${styles.msgAvatar} ${msg.role === 'agent' ? styles.agentAv : styles.userAv}`}>
                {msg.role === 'agent' ? 'PI' : 'SC'}
              </div>
              <div className={`${styles.bubble} ${msg.role === 'user' ? styles.userBubble : ''}`}>
                {msg.role === 'agent' && msg.sources && msg.sources.length > 0 && (
                  <div className={styles.sources}>
                    {msg.sources.map((s) => <span key={s} className={styles.sourceTag}>{s}</span>)}
                  </div>
                )}
                {msg.role === 'agent' ? (
                  <div className="markdown-body">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                  </div>
                ) : (
                  <span>{msg.content}</span>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className={styles.msgRow}>
              <div className={`${styles.msgAvatar} ${styles.agentAv}`}>PI</div>
              <div className={`${styles.bubble} ${styles.loading}`}>
                <span className={styles.dot1} />
                <span className={styles.dot2} />
                <span className={styles.dot3} />
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      )}

      <div className={styles.inputSection}>
        <div className={styles.inputInner}>
          <form className={styles.inputBar} onSubmit={(e) => { e.preventDefault(); submit() }}>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything about an account, contact, or your territory..."
              className={styles.inputField}
              disabled={loading}
            />
            <button type="submit" className={styles.sendBtn} disabled={loading || !input.trim()}>→</button>
          </form>
        </div>
      </div>
    </div>
  )
}