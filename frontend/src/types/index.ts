export interface ChatMessage {
  id: string
  role: 'user' | 'agent'
  content: string
  sources?: string[]
  workflow?: string
  timestamp: Date
}

export interface ChatSession {
  session_id: string
  title: string
  workflow: string
}

export interface Account {
  id: string
  account_name: string
  industry: string | null
  sub_industry: string | null
  global_annual_revenue: number
  ibm_spend_23_26: number
  score: number
  score_breakdown: Record<string, number>
  cadence_bucket: 'high' | 'warm' | 'long' | 'hold'
  cadence_name: string | null
  enrichment_status: string
  coverage_name?: string | null
  status?: string | null
  sub_status?: string | null
}

export interface TerritoryStats {
  total: number
  high: number
  warm: number
  long: number
  hold: number
}

export interface TerritoryResponse {
  stats: TerritoryStats
  accounts: Account[]
}

export type WorkflowType =
  | 'meeting_prep'
  | 'account_research'
  | 'prospect_research'
  | 'email_draft'
  | 'cadence_build'
  | 'cold_call_prep'
  | 'exec_brief'
  | 'opportunity_strategy'
  | 'follow_up_automation'
  | 'territory_planning'
  | 'general'
