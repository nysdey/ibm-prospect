from __future__ import annotations
"""
Account scoring service.
Computes a 0–100 score for an account based on weighted signals,
then assigns it to a cadence bucket.

Signal weights are explicit and auditable — sellers can see exactly
why an account scored the way it did via score_breakdown.
"""
from typing import Any


# ---------------------------------------------------------------------------
# Signal weights (all weights sum to a possible max of 100)
# ---------------------------------------------------------------------------

WEIGHTS = {
    "ibm_existing_spend":        20,   # account has IBM spend on record
    "sap_ecc_signal":            15,   # SAP ECC environment + 2027 deadline pressure
    "vmware_broadcom_signal":    15,   # VMware install detected (Broadcom displacement)
    "recent_news_trigger":       10,   # funding, M&A, leadership change in last 60 days
    "revenue_sweet_spot":        10,   # $100M–$10B revenue band
    "ibm_tech_stack":            10,   # IBM-adjacent tech stack (Power, storage, OpenShift)
    "open_opportunity":           8,   # open opportunity already in Salesforce
    "white_space":                7,   # no IBM product but clear fit signals
    "cyber_risk_signal":          5,   # ransomware/cyber resilience language in filings or news
    "engagement_recency":         5,   # IBM touchpoint within last 180 days (Salesforce)
    # max possible = 105 (capped to 100)
}

# Cadence bucket thresholds
BUCKETS = [
    (80, "high",  "US|Select|Infrastructure|IT Leaders & CISOs|Outbound|C&D|FS|FY26"),
    (60, "warm",  "US|Select|Infrastructure|Outbound|Client-Intro"),
    (40, "long",  "US|Select|Infrastructure|Flash Availability"),
    (0,  "hold",  None),
]

# Keywords that indicate SAP / ECC environment
SAP_KEYWORDS = ["sap", "ecc", "s/4", "s4hana", "rise", "erp"]
VMWARE_KEYWORDS = ["vmware", "vsphere", "vcenter", "vsan", "nsx"]
CYBER_KEYWORDS = ["ransomware", "cyber", "resilience", "recovery", "immutable", "backup", "sec disclosure"]
AI_KEYWORDS = ["ai", "ml", "machine learning", "data lake", "analytics", "gpu", "inference", "watsonx", "genai"]


def score_account(
    account_data: dict[str, Any],
    salesforce_data: dict[str, Any] | None = None,
    news_data: dict[str, Any] | None = None,
    zoominfo_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Score an account 0–100 and return score + breakdown + cadence assignment.

    Parameters
    ----------
    account_data : raw account row from the imported CSV / DB
    salesforce_data : enriched Salesforce data (optional)
    news_data : enriched news data (optional)
    zoominfo_data : enriched ZoomInfo data (optional)

    Returns
    -------
    {score, score_breakdown, cadence_bucket, cadence_name, rationale}
    """
    breakdown: dict[str, int] = {}

    # -- IBM existing spend --
    ibm_spend = float(account_data.get("ibm_spend_23_26") or 0)
    account_status = (account_data.get("status") or "").lower()
    sub_status = (account_data.get("sub_status") or "").lower()
    if ibm_spend > 500_000:
        breakdown["ibm_existing_spend"] = WEIGHTS["ibm_existing_spend"]
    elif ibm_spend > 50_000:
        breakdown["ibm_existing_spend"] = round(WEIGHTS["ibm_existing_spend"] * 0.6)
    elif ibm_spend > 0:
        breakdown["ibm_existing_spend"] = round(WEIGHTS["ibm_existing_spend"] * 0.3)
    elif account_status == "existing":
        # Existing IBM client with no recorded spend — still a meaningful signal
        breakdown["ibm_existing_spend"] = round(WEIGHTS["ibm_existing_spend"] * 0.4)
    else:
        breakdown["ibm_existing_spend"] = 0

    # -- Revenue sweet spot ($100M – $10B) --
    revenue = float(account_data.get("global_annual_revenue") or 0)
    if 100_000_000 <= revenue <= 10_000_000_000:
        breakdown["revenue_sweet_spot"] = WEIGHTS["revenue_sweet_spot"]
    elif revenue > 10_000_000_000:
        breakdown["revenue_sweet_spot"] = round(WEIGHTS["revenue_sweet_spot"] * 0.7)
    else:
        breakdown["revenue_sweet_spot"] = 0

    # -- Open opportunity in Salesforce --
    if salesforce_data and salesforce_data.get("open_opportunities"):
        breakdown["open_opportunity"] = WEIGHTS["open_opportunity"]
    else:
        breakdown["open_opportunity"] = 0

    # -- SAP ECC signal (from tech stack or industry context) --
    industry = (account_data.get("industry") or "").lower()
    sub_industry = (account_data.get("sub_industry") or "").lower()
    # Commercial / distribution companies very likely run SAP ECC
    if any(kw in industry + sub_industry for kw in ["food", "manufactur", "distribut", "logistics", "retail", "wholesale"]):
        breakdown["sap_ecc_signal"] = WEIGHTS["sap_ecc_signal"]
    elif _text_contains(zoominfo_data, SAP_KEYWORDS):
        breakdown["sap_ecc_signal"] = WEIGHTS["sap_ecc_signal"]
    else:
        breakdown["sap_ecc_signal"] = 0

    # -- VMware / Broadcom signal --
    if _text_contains(zoominfo_data, VMWARE_KEYWORDS):
        breakdown["vmware_broadcom_signal"] = WEIGHTS["vmware_broadcom_signal"]
    else:
        # Still a reasonable signal for mid-market without ZoomInfo
        breakdown["vmware_broadcom_signal"] = round(WEIGHTS["vmware_broadcom_signal"] * 0.3)

    # -- Recent news trigger --
    if news_data and news_data.get("articles"):
        articles_text = " ".join(
            (a.get("title", "") + " " + a.get("description", "")).lower()
            for a in news_data["articles"]
        )
        trigger_words = ["funding", "acquisition", "merger", "leadership", "cio", "cto", "appoint", "transform", "cloud"]
        if any(w in articles_text for w in trigger_words):
            breakdown["recent_news_trigger"] = WEIGHTS["recent_news_trigger"]
        else:
            breakdown["recent_news_trigger"] = round(WEIGHTS["recent_news_trigger"] * 0.5)
    else:
        breakdown["recent_news_trigger"] = 0

    # -- IBM tech stack signal --
    ibm_tech_words = ["ibm", "power systems", "flashsystem", "spectrum", "openshift", "db2", "informix"]
    if _text_contains(zoominfo_data, ibm_tech_words) or (salesforce_data and salesforce_data.get("install_base")):
        breakdown["ibm_tech_stack"] = WEIGHTS["ibm_tech_stack"]
    else:
        breakdown["ibm_tech_stack"] = 0

    # -- White space (no IBM but clear fit) --
    has_ibm = ibm_spend > 0 or (salesforce_data and salesforce_data.get("install_base")) or account_status == "existing"
    if not has_ibm and (revenue > 500_000_000 or sub_status == "whitespace"):
        breakdown["white_space"] = WEIGHTS["white_space"]
    else:
        breakdown["white_space"] = 0

    # -- Cyber risk signal --
    if _text_contains(news_data, CYBER_KEYWORDS) or _text_contains(zoominfo_data, CYBER_KEYWORDS):
        breakdown["cyber_risk_signal"] = WEIGHTS["cyber_risk_signal"]
    else:
        breakdown["cyber_risk_signal"] = 0

    # -- Engagement recency --
    if salesforce_data and salesforce_data.get("recent_activities"):
        breakdown["engagement_recency"] = WEIGHTS["engagement_recency"]
    elif account_status == "existing":
        # IBM coverage record confirms prior engagement
        breakdown["engagement_recency"] = round(WEIGHTS["engagement_recency"] * 0.6)
    else:
        breakdown["engagement_recency"] = 0

    # Compute final score (cap at 100)
    raw_score = sum(breakdown.values())
    score = min(raw_score, 100)

    # Assign cadence bucket
    bucket, cadence_name = "hold", None
    for threshold, bucket_name, cname in BUCKETS:
        if score >= threshold:
            bucket, cadence_name = bucket_name, cname
            break

    # Build human-readable rationale
    rationale_parts = []
    if breakdown.get("ibm_existing_spend"):
        rationale_parts.append(f"IBM spend on record (${ibm_spend:,.0f})")
    if breakdown.get("sap_ecc_signal"):
        rationale_parts.append("likely SAP ECC environment → 2027 deadline pressure")
    if breakdown.get("vmware_broadcom_signal"):
        rationale_parts.append("VMware install → Broadcom displacement opportunity")
    if breakdown.get("recent_news_trigger"):
        rationale_parts.append("recent news trigger event detected")
    if breakdown.get("open_opportunity"):
        rationale_parts.append("open opportunity in Salesforce")
    if breakdown.get("white_space"):
        rationale_parts.append("white space — no IBM footprint but strong fit profile")

    return {
        "score": score,
        "score_breakdown": breakdown,
        "cadence_bucket": bucket,
        "cadence_name": cadence_name,
        "rationale": "; ".join(rationale_parts) if rationale_parts else "Insufficient signals",
    }


def _text_contains(data: dict | None, keywords: list[str]) -> bool:
    """Check if any keyword appears anywhere in the serialized data dict."""
    if not data:
        return False
    import json
    text = json.dumps(data).lower()
    return any(kw in text for kw in keywords)
