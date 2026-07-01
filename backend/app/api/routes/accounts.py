from __future__ import annotations
"""
FastAPI route — /api/accounts
Handles CSV import, territory dashboard data, and account scoring.
"""
import logging

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from pydantic import BaseModel
from typing import Any

from app.services.import_service import normalize_csv
from app.services.scoring_service import BUCKETS

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/accounts", tags=["accounts"])

# In-memory store for dev (replace with DB in production)
_account_store: list[dict[str, Any]] = []


class AccountRow(BaseModel):
    id: str
    account_name: str
    industry: str | None
    sub_industry: str | None
    global_annual_revenue: float
    ibm_spend_23_26: float
    score: int
    score_breakdown: dict[str, int]
    cadence_bucket: str
    cadence_name: str | None
    enrichment_status: str
    coverage_name: str | None = None
    status: str | None = None
    sub_status: str | None = None


class TerritoryStats(BaseModel):
    total: int
    high: int
    warm: int
    long: int
    hold: int


class TerritoryResponse(BaseModel):
    stats: TerritoryStats
    accounts: list[AccountRow]


@router.post("/import")
async def import_accounts(file: UploadFile = File(...)) -> dict[str, Any]:
    """
    Upload a CSV of accounts.
    Normalizes, deduplicates, scores, and stores them.
    Returns summary stats immediately; enrichment runs async in background.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:  # 10 MB limit
        raise HTTPException(status_code=400, detail="File too large (max 10 MB)")

    try:
        records = normalize_csv(contents, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    global _account_store
    _account_store = records

    stats = _compute_stats(records)
    return {
        "imported": len(records),
        "stats": stats,
        "message": f"Successfully imported {len(records)} accounts. Enrichment queued.",
    }


@router.get("/", response_model=TerritoryResponse)
async def get_territory(
    bucket: str | None = Query(None),
    industry: str | None = Query(None),
    search: str | None = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
) -> TerritoryResponse:
    """
    Return territory dashboard data with optional filters.
    """
    accounts = _account_store if _account_store else _get_seed_accounts()

    # Apply filters
    if bucket:
        accounts = [a for a in accounts if a.get("cadence_bucket") == bucket]
    if industry:
        accounts = [a for a in accounts if (a.get("industry") or "").lower() == industry.lower()]
    if search:
        q = search.lower()
        accounts = [a for a in accounts if q in (a.get("account_name") or "").lower()]

    # Sort by score descending
    accounts = sorted(accounts, key=lambda a: a.get("score", 0), reverse=True)

    stats = _compute_stats(_account_store if _account_store else _get_seed_accounts())
    paginated = accounts[offset : offset + limit]

    return TerritoryResponse(
        stats=TerritoryStats(**stats),
        accounts=[AccountRow(**_safe_row(a)) for a in paginated],
    )


@router.patch("/{account_id}/bucket")
async def override_bucket(account_id: str, bucket: str, reason: str = "") -> dict[str, Any]:
    """Allow seller to manually override the AI-assigned cadence bucket."""
    valid_buckets = {"high", "warm", "long", "hold"}
    if bucket not in valid_buckets:
        raise HTTPException(status_code=400, detail=f"bucket must be one of {valid_buckets}")

    for acc in _account_store:
        if acc.get("id") == account_id:
            acc["seller_override_bucket"] = bucket
            acc["cadence_bucket"] = bucket  # apply override
            acc["seller_override_reason"] = reason
            return {"updated": True, "account_id": account_id, "new_bucket": bucket}

    raise HTTPException(status_code=404, detail="Account not found")


def _compute_stats(accounts: list[dict]) -> dict[str, int]:
    buckets = {"high": 0, "warm": 0, "long": 0, "hold": 0}
    for a in accounts:
        b = a.get("cadence_bucket", "hold")
        if b in buckets:
            buckets[b] += 1
    return {"total": len(accounts), **buckets}


def _safe_row(a: dict) -> dict:
    return {
        "id": str(a.get("id", "")),
        "account_name": str(a.get("account_name", "")),
        "industry": a.get("industry"),
        "sub_industry": a.get("sub_industry"),
        "global_annual_revenue": float(a.get("global_annual_revenue") or 0),
        "ibm_spend_23_26": float(a.get("ibm_spend_23_26") or 0),
        "score": int(a.get("score") or 0),
        "score_breakdown": a.get("score_breakdown") or {},
        "cadence_bucket": a.get("cadence_bucket") or "hold",
        "cadence_name": a.get("cadence_name"),
        "enrichment_status": a.get("enrichment_status") or "pending",
        "coverage_name": a.get("coverage_name"),
        "status": a.get("status"),
        "sub_status": a.get("sub_status"),
    }


def _get_seed_accounts() -> list[dict[str, Any]]:
    """Seed data — IBM territory accounts (TX South, TX North, LA C&D · FY2026)."""
    from app.services.scoring_service import score_account
    raw = [
        {"id": "0000452", "account_name": "IA American Warranty", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-3 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0001592", "account_name": "Alamo Fireworks Inc", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-3 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0001882", "account_name": "Otto Candies Inc", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-3 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0001902", "account_name": "Otto Candies LLC", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-3 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0003282", "account_name": "Champions Industries Inc", "industry": "Energy & Utilities", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-2 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0004059", "account_name": "Activepure Technologies, LLC", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-2 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0004217", "account_name": "A & A Cable Contractors Inc", "industry": "Media & Entertainment", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0006395", "account_name": "Praeses, L.L.C.", "industry": "Telecommunications", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-3 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0008038", "account_name": "Associated Terminals of St Bernard LLC", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0010103", "account_name": "Farmers Electric", "industry": "Energy & Utilities", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0010588", "account_name": "SecureTech", "industry": "Telecommunications", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-2 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0010626", "account_name": "Alliance for Multicultural Community Services", "industry": "Media & Entertainment", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0011600", "account_name": "DIAB Inc", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0011863", "account_name": "Murray A Goldenberg Textiles Inc", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0012130", "account_name": "Farmers Electric", "industry": "Energy & Utilities", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0012588", "account_name": "Hidalgo Irrigation", "industry": "Consumer Products", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0012973", "account_name": "Allegiance Crane & Equipment LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0013785", "account_name": "Allied International Emergency", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0014147", "account_name": "Aspen Site Rentals, LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0016131", "account_name": "AENTROPY, LLC", "industry": "Media & Entertainment", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-2 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0016336", "account_name": "ACM Transportation LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0016554", "account_name": "American Gold Exchange", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0019651", "account_name": "Sunny Sky Products, LLC", "industry": "Consumer Products", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0022837", "account_name": "Arrington Lumber", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0027632", "account_name": "AB IS Computer", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0031777", "account_name": "Ambipar Response Florida LLC", "industry": "Energy & Utilities", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY-1 New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0031888", "account_name": "Abatix Corp.", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0032180", "account_name": "Aberrated Systems", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0033872", "account_name": "Ayala Electric Enterprise", "industry": "Energy & Utilities", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034287", "account_name": "Allegiant Life Safety Systems LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034296", "account_name": "AAA SNS", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034302", "account_name": "Autism Way Trucking LLC", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034332", "account_name": "ITI Manufacturing Inc", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034582", "account_name": "Appliance Repair Connection LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034650", "account_name": "Automation Nation", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0034708", "account_name": "Avalon Marble, LLC", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035024", "account_name": "Angels in the Field LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035236", "account_name": "Apna Time Inc.", "industry": "Media & Entertainment", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035589", "account_name": "Citation Logistics LLC", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035605", "account_name": "Apex Trader Funding Inc", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035611", "account_name": "Aligned by Design Marketing, LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035669", "account_name": "ATX Gaming Entertainment LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035674", "account_name": "Ash Nash LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0035797", "account_name": "Absolute Data Access", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036027", "account_name": "American Transport Line LLC", "industry": "Travel & Transportation", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036032", "account_name": "Austin Panthers LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036332", "account_name": "A and T Classic Enterprises", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036403", "account_name": "Ayalasemperstrong Ventures Inc.", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036546", "account_name": "AV Solutions, L.L.C.", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036576", "account_name": "Amanzi Party Rentals", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036679", "account_name": "Axiom Advisors LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036830", "account_name": "Astromegistus LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0036907", "account_name": "AMAJS, LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037003", "account_name": "AD Global Trading Group LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037026", "account_name": "A.J.S. Above Average LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037062", "account_name": "Ashwa 1, Inc.", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037072", "account_name": "ATD Painting", "industry": "Retail", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037083", "account_name": "Accelerated Auto Rentals LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037219", "account_name": "Anitech LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037340", "account_name": "Andromeda Imports LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037411", "account_name": "Altysys Inc", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX North C&D", "status": "New", "sub_status": "Whitespace", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037465", "account_name": "Andrew Dunn DBA Eschaton Ventures", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037601", "account_name": "Audio Video Production Group, LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE LA C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037618", "account_name": "A All Animal Control of North TX", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037780", "account_name": "Arneco", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
        {"id": "0037818", "account_name": "Alpha Surveillance Systems LLC", "industry": "Wholesale Distribution & Services", "sub_industry": None, "coverage_name": "US - ACT CORE TX South C&D", "status": "Existing", "sub_status": "PY New Client", "global_annual_revenue": 0, "ibm_spend_23_26": 0},
    ]
    for rec in raw:
        result = score_account(rec)
        rec.update({
            "score": result["score"],
            "score_breakdown": result["score_breakdown"],
            "cadence_bucket": result["cadence_bucket"],
            "cadence_name": result["cadence_name"],
            "enrichment_status": "pending",
        })
    return raw
