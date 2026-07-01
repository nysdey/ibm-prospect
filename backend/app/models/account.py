from sqlalchemy import Column, String, Float, Integer, DateTime, Text, JSON, Boolean
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, timezone
UTC = timezone.utc


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id = Column(String, primary_key=True)  # Coverage ID from IBM data
    account_name = Column(String, nullable=False, index=True)
    parent_name = Column(String)
    industry = Column(String, index=True)
    sub_industry = Column(String)
    global_annual_revenue = Column(Float)
    ibm_spend_23_26 = Column(Float, default=0.0)
    domain = Column(String)  # normalized company domain for enrichment

    # Enrichment data (populated async)
    enriched_at = Column(DateTime)
    enrichment_status = Column(String, default="pending")  # pending | running | done | failed
    zoominfo_data = Column(JSON)
    news_data = Column(JSON)
    salesforce_data = Column(JSON)
    annual_report_signals = Column(JSON)

    # Scoring
    score = Column(Integer, default=0)
    score_breakdown = Column(JSON)  # {signal: value} for transparency
    cadence_bucket = Column(String, default="hold")  # high | warm | long | hold
    cadence_name = Column(String)
    seller_override_bucket = Column(String)
    seller_override_reason = Column(Text)
    overridden_at = Column(DateTime)

    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True)
    title = Column(String)
    workflow_type = Column(String)  # meeting_prep | account_research | email_draft | etc.
    account_id = Column(String)
    account_name = Column(String)
    messages = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))


class AgentAction(Base):
    """Audit log for any write actions the agent proposes or executes."""
    __tablename__ = "agent_actions"

    id = Column(String, primary_key=True)
    session_id = Column(String)
    action_type = Column(String)  # salesforce_update | email_send | cadence_enroll
    payload = Column(JSON)
    status = Column(String, default="pending_confirm")  # pending_confirm | confirmed | rejected | executed
    confirmed_by = Column(String)
    confirmed_at = Column(DateTime)
    executed_at = Column(DateTime)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
