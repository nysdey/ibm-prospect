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
    }


def _get_seed_accounts() -> list[dict[str, Any]]:
    """Seed data using real accounts from the territory list for dev/demo."""
    from app.services.scoring_service import score_account
    raw = [
        {"id": "t1", "account_name": "Campbell Soup Co.", "industry": "Consumer Products", "sub_industry": "CP - Food Manufacturing", "global_annual_revenue": 9_636_000_000, "ibm_spend_23_26": 9_176_517},
        {"id": "t2", "account_name": "Church & Dwight Co.", "industry": "Consumer Products", "sub_industry": "CP - Household / Health & Beauty", "global_annual_revenue": 6_107_100_000, "ibm_spend_23_26": 2_011_043},
        {"id": "t3", "account_name": "Wawa Inc.", "industry": "Retail", "sub_industry": "Retail - Retail Food", "global_annual_revenue": 918_067_051, "ibm_spend_23_26": 4_646_086},
        {"id": "t4", "account_name": "Five Below Inc.", "industry": "Retail", "sub_industry": "Retail - Department Stores", "global_annual_revenue": 3_876_527_000, "ibm_spend_23_26": 337_489},
        {"id": "t5", "account_name": "Bimbo Bakeries USA", "industry": "Consumer Products", "sub_industry": "CP - Food Manufacturing", "global_annual_revenue": 19_767_903_410, "ibm_spend_23_26": 1_930_486},
        {"id": "t6", "account_name": "Chef's Warehouse", "industry": "Wholesale Distribution & Services", "sub_industry": "Wholesale - Food/Food Svc/Drug", "global_annual_revenue": 3_794_212_000, "ibm_spend_23_26": 1_334_482},
        {"id": "t7", "account_name": "XPO Logistics", "industry": "Travel & Transportation", "sub_industry": "Trucking", "global_annual_revenue": 8_073_325_000, "ibm_spend_23_26": 253_950},
        {"id": "t8", "account_name": "Shift4 Payments", "industry": "Wholesale Distribution & Services", "sub_industry": "Wholesale - Services", "global_annual_revenue": 3_335_266_000, "ibm_spend_23_26": 1_132_670},
        {"id": "t9", "account_name": "GXO Logistics Inc.", "industry": "Travel & Transportation", "sub_industry": "Freight Services", "global_annual_revenue": 11_709_000_000, "ibm_spend_23_26": 180_994},
        {"id": "t10", "account_name": "Booking Holdings", "industry": "Computer Services", "sub_industry": "Outsourcing", "global_annual_revenue": 26_039_000_000, "ibm_spend_23_26": 732_008},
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
