from __future__ import annotations
"""
Salesforce connector — read-only.
Wraps simple-salesforce with structured output types for the agent.
"""
import logging
from typing import Any
from functools import lru_cache

from simple_salesforce import Salesforce, SalesforceLogin, SFType
from simple_salesforce.exceptions import SalesforceAuthenticationFailed

from app.config import get_settings

logger = logging.getLogger(__name__)


def _get_sf_client() -> Salesforce | None:
    settings = get_settings()
    if not settings.salesforce_username:
        logger.warning("Salesforce credentials not configured — returning mock data")
        return None
    try:
        return Salesforce(
            username=settings.salesforce_username,
            password=settings.salesforce_password,
            security_token=settings.salesforce_security_token,
            domain=settings.salesforce_domain,
        )
    except SalesforceAuthenticationFailed as e:
        logger.error("Salesforce auth failed: %s", e)
        return None


def get_account_overview(company_name: str) -> dict[str, Any]:
    """
    Pull account record, open opportunities, recent activities,
    and existing IBM install base for a given company name.
    Returns a structured dict consumed by the agent synthesis layer.
    """
    sf = _get_sf_client()
    if sf is None:
        return _mock_account_overview(company_name)

    # Search for account by name
    result = sf.query(
        f"SELECT Id, Name, Industry, AnnualRevenue, NumberOfEmployees, "
        f"BillingCity, BillingState, Website, Description "
        f"FROM Account WHERE Name LIKE '%{company_name}%' LIMIT 5"
    )
    if not result["records"]:
        return {"found": False, "company": company_name, "source": "Salesforce"}

    account = result["records"][0]
    account_id = account["Id"]

    # Open opportunities
    opps = sf.query(
        f"SELECT Id, Name, StageName, Amount, CloseDate, Type "
        f"FROM Opportunity WHERE AccountId = '{account_id}' "
        f"AND IsClosed = false ORDER BY CloseDate ASC LIMIT 10"
    )

    # Recent activities (last 90 days)
    activities = sf.query(
        f"SELECT Id, Subject, ActivityDate, Description, Type "
        f"FROM Task WHERE AccountId = '{account_id}' "
        f"ORDER BY ActivityDate DESC LIMIT 10"
    )

    # Closed-won deals (install base proxy)
    closed_won = sf.query(
        f"SELECT Id, Name, Amount, CloseDate, Type "
        f"FROM Opportunity WHERE AccountId = '{account_id}' "
        f"AND StageName = 'Closed Won' ORDER BY CloseDate DESC LIMIT 10"
    )

    return {
        "found": True,
        "source": "Salesforce",
        "account": {
            "id": account_id,
            "name": account.get("Name"),
            "industry": account.get("Industry"),
            "annual_revenue": account.get("AnnualRevenue"),
            "employees": account.get("NumberOfEmployees"),
            "location": f"{account.get('BillingCity')}, {account.get('BillingState')}",
            "website": account.get("Website"),
        },
        "open_opportunities": opps["records"],
        "recent_activities": activities["records"],
        "install_base": closed_won["records"],
    }


def _mock_account_overview(company_name: str) -> dict[str, Any]:
    """
    Returns realistic mock data when Salesforce is not configured.
    Used during local development before credentials are provisioned.
    """
    return {
        "found": True,
        "source": "Salesforce (mock)",
        "account": {
            "name": company_name,
            "industry": "Consumer Products",
            "annual_revenue": 9_600_000_000,
            "employees": 14000,
            "location": "Camden, NJ",
        },
        "open_opportunities": [
            {"Name": "Storage Refresh — FlashSystem", "StageName": "Prospecting", "Amount": 450000, "CloseDate": "2025-09-30"},
        ],
        "recent_activities": [
            {"Subject": "Intro call with IT Director", "ActivityDate": "2025-05-12", "Type": "Call"},
        ],
        "install_base": [
            {"Name": "IBM Db2 License Renewal", "Amount": 120000, "CloseDate": "2023-06-01"},
        ],
    }
