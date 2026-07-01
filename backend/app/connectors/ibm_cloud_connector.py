"""
IBM Cloud connector.

Exchanges an IBM Cloud API key for a short-lived IAM bearer token
(valid 60 min) and caches it in memory until it expires.

Usage
-----
    from app.connectors.ibm_cloud_connector import get_iam_token, get_project_id

    token = await get_iam_token()          # "Bearer eyJra..."
    project_id = get_project_id()          # UUID from settings
"""
from __future__ import annotations

import logging
import time
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

# ── In-memory token cache ─────────────────────────────────────────────────────
_cached_token: Optional[str] = None
_token_expires_at: float = 0.0          # epoch seconds
_EXPIRY_BUFFER: int = 120               # refresh 2 min before actual expiry


async def get_iam_token() -> str:
    """
    Return a valid IAM bearer token string (including the "Bearer " prefix).

    Fetches a new token when the cache is empty or within 2 minutes of expiry.
    Raises RuntimeError if IBM_CLOUD_API_KEY is not configured.
    """
    global _cached_token, _token_expires_at

    settings = get_settings()
    if not settings.ibm_cloud_api_key:
        raise RuntimeError(
            "IBM_CLOUD_API_KEY is not set — add it to backend/.env"
        )

    if _cached_token and time.monotonic() < _token_expires_at - _EXPIRY_BUFFER:
        return _cached_token

    _cached_token, _token_expires_at = await _fetch_token(
        settings.ibm_cloud_api_key,
        settings.ibm_cloud_iam_url,
    )
    return _cached_token


def get_project_id() -> str:
    """Return the IBM Cloud project ID from settings."""
    settings = get_settings()
    if not settings.ibm_cloud_project_id:
        raise RuntimeError(
            "IBM_CLOUD_PROJECT_ID is not set — add it to backend/.env"
        )
    return settings.ibm_cloud_project_id


# ── Internal ──────────────────────────────────────────────────────────────────

async def _fetch_token(api_key: str, iam_url: str) -> tuple[str, float]:
    """
    POST to IAM token endpoint and return (bearer_token_string, expires_at_monotonic).
    """
    payload = {
        "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
        "apikey": api_key,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(iam_url, data=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    access_token = data["access_token"]
    expires_in: int = data.get("expires_in", 3600)
    expires_at = time.monotonic() + expires_in

    logger.info(
        "IBM IAM token refreshed — expires in %ds", expires_in
    )
    return f"Bearer {access_token}", expires_at
