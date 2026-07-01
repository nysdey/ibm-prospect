"""
Account import service.
Handles CSV upload, normalization, and kicks off async enrichment + scoring.
"""
from __future__ import annotations
import io
import uuid
import logging
from typing import Any

import pandas as pd

from app.services.scoring_service import score_account

logger = logging.getLogger(__name__)

# Column name aliases — maps variations in CSV headers to canonical names
COLUMN_MAP = {
    "account name": "account_name",
    "name": "account_name",
    "company": "account_name",
    "coverage id": "id",
    "industry": "industry",
    "sub industry": "sub_industry",
    "sub-industry": "sub_industry",
    "sum of global annual revenue": "global_annual_revenue",
    "global annual revenue": "global_annual_revenue",
    "revenue": "global_annual_revenue",
    "sum of ibm spend 23-26": "ibm_spend_23_26",
    "ibm spend": "ibm_spend_23_26",
    "ibm spend 23-26": "ibm_spend_23_26",
}

REQUIRED_COLUMNS = {"account_name"}


def normalize_csv(file_bytes: bytes, filename: str = "upload.csv") -> list[dict[str, Any]]:
    """
    Parse and normalize an uploaded account CSV.
    Returns a list of dicts ready for DB insertion + scoring.
    """
    try:
        df = pd.read_csv(io.BytesIO(file_bytes), thousands=",")
    except Exception as e:
        raise ValueError(f"Could not parse CSV: {e}") from e

    # Normalize column names
    df.columns = [c.strip().lower() for c in df.columns]
    df = df.rename(columns=COLUMN_MAP)

    # Drop rows without an account name
    if "account_name" not in df.columns:
        raise ValueError("CSV must contain an account name column (e.g. 'Account Name', 'Name', or 'Company')")

    df = df[df["account_name"].notna() & (df["account_name"].str.strip() != "")]

    # Fill missing optional columns
    for col in ["id", "industry", "sub_industry", "global_annual_revenue", "ibm_spend_23_26"]:
        if col not in df.columns:
            df[col] = None

    # Clean currency strings from revenue/spend columns
    for col in ["global_annual_revenue", "ibm_spend_23_26"]:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(r"[$,\s]", "", regex=True).str.replace(r"[^\d.]", "", regex=True),
                errors="coerce",
            ).fillna(0.0)

    # Generate IDs for rows that don't have them
    if "id" in df.columns:
        df["id"] = df["id"].fillna(df["account_name"].apply(lambda _: str(uuid.uuid4())))
    else:
        df["id"] = [str(uuid.uuid4()) for _ in range(len(df))]

    # Deduplicate on account_name (keep row with higher IBM spend)
    df = df.sort_values("ibm_spend_23_26", ascending=False)
    df = df.drop_duplicates(subset=["account_name"], keep="first")

    records = df.to_dict(orient="records")

    # Run v1 scoring synchronously (no enrichment yet — just static signals)
    for rec in records:
        score_result = score_account(rec)
        rec.update({
            "score": score_result["score"],
            "score_breakdown": score_result["score_breakdown"],
            "cadence_bucket": score_result["cadence_bucket"],
            "cadence_name": score_result["cadence_name"],
            "enrichment_status": "pending",
        })

    logger.info("Normalized %d accounts from %s", len(records), filename)
    return records
