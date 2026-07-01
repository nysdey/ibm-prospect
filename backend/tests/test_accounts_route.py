"""Tests for the /api/accounts routes."""
import io
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _make_csv(rows: list[tuple]) -> bytes:
    header = "Account Name,Industry,Global Annual Revenue,IBM Spend 23-26\n"
    body = "\n".join(f"{n},{i},{r},{s}" for n, i, r, s in rows)
    return (header + body).encode()


def test_get_territory_returns_seed_data():
    resp = client.get("/api/accounts/")
    assert resp.status_code == 200
    data = resp.json()
    assert "stats" in data
    assert "accounts" in data
    assert data["stats"]["total"] >= 1


def test_stats_keys_present():
    resp = client.get("/api/accounts/")
    stats = resp.json()["stats"]
    for key in ("total", "high", "warm", "long", "hold"):
        assert key in stats


def test_import_csv():
    csv_bytes = _make_csv([
        ("Campbell Soup Co.", "Consumer Products", 9_636_000_000, 9_176_517),
        ("Wawa Inc.", "Retail", 918_067_051, 4_646_086),
    ])
    resp = client.post(
        "/api/accounts/import",
        files={"file": ("territory.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["imported"] == 2


def test_import_rejects_non_csv():
    resp = client.post(
        "/api/accounts/import",
        files={"file": ("data.txt", io.BytesIO(b"not,csv"), "text/plain")},
    )
    assert resp.status_code == 400


def test_import_then_filter_by_bucket():
    csv_bytes = _make_csv([
        ("Big Spend Co.", "Consumer Products", 2_000_000_000, 1_000_000),
        ("Small Spend Co.", "Retail", 10_000_000, 0),
    ])
    client.post(
        "/api/accounts/import",
        files={"file": ("data.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    resp = client.get("/api/accounts/?bucket=hold")
    assert resp.status_code == 200
    for acc in resp.json()["accounts"]:
        assert acc["cadence_bucket"] == "hold"


def test_import_then_search():
    csv_bytes = _make_csv([
        ("UniqueSearchName Corp", "Consumer Products", 500_000_000, 200_000),
        ("Other Company", "Retail", 100_000_000, 0),
    ])
    client.post(
        "/api/accounts/import",
        files={"file": ("data.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    resp = client.get("/api/accounts/?search=UniqueSearch")
    assert resp.status_code == 200
    accounts = resp.json()["accounts"]
    assert len(accounts) >= 1
    assert all("uniquesearch" in a["account_name"].lower() for a in accounts)


def test_override_bucket():
    # Import first so store is populated
    csv_bytes = _make_csv([("Override Target Inc.", "Retail", 500_000_000, 0)])
    client.post(
        "/api/accounts/import",
        files={"file": ("data.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    # Find the account ID
    accounts = client.get("/api/accounts/?search=Override+Target").json()["accounts"]
    assert accounts
    account_id = accounts[0]["id"]

    resp = client.patch(f"/api/accounts/{account_id}/bucket?bucket=high&reason=manual+test")
    assert resp.status_code == 200
    assert resp.json()["new_bucket"] == "high"

    # Verify it was applied
    updated = client.get(f"/api/accounts/?search=Override+Target").json()["accounts"]
    assert updated[0]["cadence_bucket"] == "high"


def test_override_invalid_bucket():
    resp = client.patch("/api/accounts/doesnotexist/bucket?bucket=invalid")
    assert resp.status_code == 400


def test_override_nonexistent_account():
    resp = client.patch("/api/accounts/nonexistent-id-xyz/bucket?bucket=warm")
    assert resp.status_code == 404
