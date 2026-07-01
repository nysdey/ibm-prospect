from __future__ import annotations
"""
FastAPI route — /api/agent
Handles chat messages and session management.
"""
import uuid
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.agent.graph import run_agent

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agent", tags=["agent"])


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    workflow: str
    company_name: str
    sources_used: list[str]


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """
    Main agent chat endpoint.
    Accepts a seller's natural language message, routes it through
    the LangGraph agent, and returns a synthesized response.
    """
    session_id = req.session_id or str(uuid.uuid4())

    try:
        result = await run_agent(req.message)
    except Exception as e:
        logger.exception("Agent error for message: %s", req.message)
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return ChatResponse(
        session_id=session_id,
        response=result["response"],
        workflow=result["workflow"],
        company_name=result["company_name"],
        sources_used=result["sources_used"],
    )


class SessionTitle(BaseModel):
    session_id: str
    title: str
    workflow: str


@router.get("/sessions", response_model=list[SessionTitle])
async def list_sessions() -> list[SessionTitle]:
    """Return recent chat sessions for the sidebar. Placeholder until DB is wired."""
    return [
        SessionTitle(session_id="s1", title="Meet prep — Campbell Soup", workflow="meeting_prep"),
        SessionTitle(session_id="s2", title="Account research — Wawa Inc.", workflow="account_research"),
        SessionTitle(session_id="s3", title="Draft email — Church & Dwight VP IT", workflow="email_draft"),
    ]
