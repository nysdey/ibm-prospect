from __future__ import annotations
"""
LangGraph agent — orchestrates all seller workflows.

Graph structure:
  input → intent_router → [workflow_node] → synthesize → output

Each workflow node fans out to the relevant connectors in parallel,
collects results, and passes them to the synthesis node which calls
Claude to produce the final seller-facing response.
"""

import asyncio
import logging
from typing import Any, Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END

from app.config import get_settings
from app.connectors.salesforce_connector import get_account_overview
from app.connectors.news_connector import get_company_news
from app.agent.workflows.system_prompt import build_system_prompt

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# State schema
# ---------------------------------------------------------------------------

class AgentState(TypedDict):
    user_message: str
    workflow: str                    # detected workflow type
    company_name: str                # extracted from message
    contact_name: str                # extracted from message
    contact_title: str               # extracted from message
    salesforce_data: dict[str, Any]
    news_data: dict[str, Any]
    zoominfo_data: dict[str, Any]
    seismic_data: dict[str, Any]
    synthesis_prompt: str
    response: str
    sources_used: list[str]


# ---------------------------------------------------------------------------
# Node: intent router
# ---------------------------------------------------------------------------

WORKFLOW_DESCRIPTIONS = """
Available workflows:
- meeting_prep: User is preparing for a meeting with a company or person
- account_research: User wants comprehensive information about a company
- prospect_research: User wants information about a specific individual
- email_draft: User wants to draft an email or outreach message
- cadence_build: User wants to build a multi-step SalesLoft cadence
- cold_call_prep: User wants help preparing for a cold call
- exec_brief: User wants a short 2-minute executive briefing
- opportunity_strategy: User wants advice on growing or winning an account
- follow_up_automation: User wants to process meeting notes and create follow-ups
- territory_planning: User wants to prioritize accounts for the week
- general: None of the above — answer directly

Extract from the message:
- workflow: the best matching workflow from the list above
- company_name: the company mentioned (empty string if none)
- contact_name: the person's name mentioned (empty string if none)
- contact_title: the person's title mentioned (empty string if none)

Respond ONLY with valid JSON: {"workflow": "...", "company_name": "...", "contact_name": "...", "contact_title": "..."}
"""


async def intent_router(state: AgentState) -> AgentState:
    """Classify the user's message into a workflow and extract entities."""
    settings = get_settings()
    llm = ChatAnthropic(
        model="claude-3-5-haiku-20241022",  # fast model for routing
        api_key=settings.anthropic_api_key,
        max_tokens=256,
    )

    msg = await llm.ainvoke([
        SystemMessage(content=WORKFLOW_DESCRIPTIONS),
        HumanMessage(content=state["user_message"]),
    ])

    import json
    try:
        parsed = json.loads(msg.content)
    except (json.JSONDecodeError, AttributeError):
        parsed = {"workflow": "general", "company_name": "", "contact_name": "", "contact_title": ""}

    return {
        **state,
        "workflow": parsed.get("workflow", "general"),
        "company_name": parsed.get("company_name", ""),
        "contact_name": parsed.get("contact_name", ""),
        "contact_title": parsed.get("contact_title", ""),
    }


# ---------------------------------------------------------------------------
# Node: data fetcher (parallel connector calls)
# ---------------------------------------------------------------------------

async def fetch_data(state: AgentState) -> AgentState:
    """
    Fan-out to all relevant connectors in parallel based on the workflow.
    Each connector runs concurrently — total latency is max(individual latencies).
    """
    company = state.get("company_name", "")
    workflow = state.get("workflow", "general")

    # Determine which connectors to call for this workflow
    needs_salesforce = workflow in {
        "meeting_prep", "account_research", "opportunity_strategy",
        "exec_brief", "email_draft", "cadence_build", "cold_call_prep",
        "follow_up_automation",
    }
    needs_news = workflow in {
        "meeting_prep", "account_research", "exec_brief",
        "email_draft", "cold_call_prep", "prospect_research",
    }

    # Build concurrent tasks
    tasks: dict[str, Any] = {}

    if company:
        if needs_salesforce:
            tasks["salesforce"] = asyncio.to_thread(get_account_overview, company)
        if needs_news:
            tasks["news"] = get_company_news(company)

    if not tasks:
        return {**state, "salesforce_data": {}, "news_data": {}, "sources_used": []}

    results = await asyncio.gather(*tasks.values(), return_exceptions=True)
    result_map = dict(zip(tasks.keys(), results))

    salesforce_data = result_map.get("salesforce", {})
    news_data = result_map.get("news", {})

    if isinstance(salesforce_data, Exception):
        logger.error("Salesforce fetch failed: %s", salesforce_data)
        salesforce_data = {}
    if isinstance(news_data, Exception):
        logger.error("News fetch failed: %s", news_data)
        news_data = {}

    sources_used = []
    if salesforce_data.get("found"):
        sources_used.append("Salesforce")
    if news_data.get("found"):
        sources_used.append("NewsAPI")

    return {**state, "salesforce_data": salesforce_data, "news_data": news_data, "sources_used": sources_used}


# ---------------------------------------------------------------------------
# Node: synthesize
# ---------------------------------------------------------------------------

async def synthesize(state: AgentState) -> AgentState:
    """
    Pass all fetched data to Claude Sonnet for synthesis.
    Uses a workflow-specific prompt template that enforces IBM seller framing,
    source attribution, and output structure.
    """
    settings = get_settings()
    llm = ChatAnthropic(
        model="claude-3-5-sonnet-20241022",
        api_key=settings.anthropic_api_key,
        max_tokens=2048,
    )

    system = build_system_prompt(state)
    context_block = _build_context_block(state)

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=f"{state['user_message']}\n\n---\nCONTEXT DATA:\n{context_block}"),
    ]

    response = await llm.ainvoke(messages)
    return {**state, "response": response.content}


def _build_context_block(state: AgentState) -> str:
    """Serialize connector data into a readable context block for the LLM."""
    import json
    parts = []
    if state.get("salesforce_data"):
        parts.append(f"[SALESFORCE DATA]\n{json.dumps(state['salesforce_data'], indent=2)}")
    if state.get("news_data"):
        parts.append(f"[NEWS DATA]\n{json.dumps(state['news_data'], indent=2)}")
    if state.get("zoominfo_data"):
        parts.append(f"[ZOOMINFO DATA]\n{json.dumps(state['zoominfo_data'], indent=2)}")
    if state.get("seismic_data"):
        parts.append(f"[SEISMIC DATA]\n{json.dumps(state['seismic_data'], indent=2)}")
    return "\n\n".join(parts) if parts else "No external data available."


# ---------------------------------------------------------------------------
# Conditional routing
# ---------------------------------------------------------------------------

def route_after_intent(state: AgentState) -> Literal["fetch_data", "synthesize"]:
    """Skip data fetching if no company was identified (general Q&A)."""
    if state.get("company_name") and state.get("workflow") != "general":
        return "fetch_data"
    return "synthesize"


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_agent_graph() -> Any:
    graph = StateGraph(AgentState)
    graph.add_node("intent_router", intent_router)
    graph.add_node("fetch_data", fetch_data)
    graph.add_node("synthesize", synthesize)

    graph.set_entry_point("intent_router")
    graph.add_conditional_edges("intent_router", route_after_intent)
    graph.add_edge("fetch_data", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


# Singleton compiled graph
_agent_graph = None


def get_agent_graph():
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = build_agent_graph()
    return _agent_graph


async def run_agent(user_message: str, session_history: list[dict] | None = None) -> dict[str, Any]:
    """
    Main entry point for the agent.
    Returns response text and metadata (sources used, workflow detected).
    """
    graph = get_agent_graph()

    initial_state: AgentState = {
        "user_message": user_message,
        "workflow": "",
        "company_name": "",
        "contact_name": "",
        "contact_title": "",
        "salesforce_data": {},
        "news_data": {},
        "zoominfo_data": {},
        "seismic_data": {},
        "synthesis_prompt": "",
        "response": "",
        "sources_used": [],
    }

    final_state = await graph.ainvoke(initial_state)

    return {
        "response": final_state["response"],
        "workflow": final_state["workflow"],
        "company_name": final_state["company_name"],
        "sources_used": final_state["sources_used"],
    }
