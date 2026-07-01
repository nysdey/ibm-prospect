"""Tests for the CSV import / normalization service."""
import pytest
from app.services.import_service import normalize_csv


def _csv(*rows: str, header: str = "Account Name,Industry,Global Annual Revenue,IBM Spend 23-26") -> bytes:
    lines = [header] + list(rows)
    return "\n".join(lines).encode()


def test_normalize_basic_row():
    data = _csv("Acme Corp,Retail,500000000,200000")
    records = normalize_csv(data)
    assert len(records) == 1
    assert records[0]["account_name"] == "Acme Corp"
    assert records[0]["industry"] == "Retail"
    assert records[0]["global_annual_revenue"] == pytest.approx(500_000_000)
    assert records[0]["ibm_spend_23_26"] == pytest.approx(200_000)


def test_normalize_strips_dollar_commas():
    data = _csv('"Acme Corp","Retail","$500,000,000","$200,000"')
    records = normalize_csv(data)
    assert records[0]["global_annual_revenue"] == pytest.approx(500_000_000)
    assert records[0]["ibm_spend_23_26"] == pytest.approx(200_000)


def test_scoring_fields_present_after_normalize():
    data = _csv("Acme Corp,Consumer Products,500000000,200000")
    records = normalize_csv(data)
    rec = records[0]
    assert "score" in rec
    assert "cadence_bucket" in rec
    assert "enrichment_status" in rec
    assert rec["enrichment_status"] == "pending"


def test_deduplication_keeps_higher_spend():
    data = _csv(
        "Acme Corp,Retail,500000000,100000",
        "Acme Corp,Retail,500000000,200000",  # higher spend — should survive
    )
    records = normalize_csv(data)
    assert len(records) == 1
    assert records[0]["ibm_spend_23_26"] == pytest.approx(200_000)


def test_empty_account_name_rows_dropped():
    data = _csv("Acme Corp,Retail,500000000,0", ",Retail,100000000,0", "  ,Retail,100000000,0")
    records = normalize_csv(data)
    assert len(records) == 1
    assert records[0]["account_name"] == "Acme Corp"


def test_missing_optional_columns_filled():
    data = _csv("Acme Corp", header="Account Name")
    records = normalize_csv(data)
    assert records[0]["global_annual_revenue"] == 0.0
    assert records[0]["ibm_spend_23_26"] == 0.0
    assert records[0]["industry"] is None


def test_ids_generated_when_missing():
    data = _csv("Acme Corp,Retail,500000000,0")
    records = normalize_csv(data)
    assert records[0]["id"]  # must be truthy (a UUID string)


def test_raises_on_bad_csv():
    with pytest.raises(ValueError, match="account name column"):
        normalize_csv(b"NoNameColumn,Foo\n1,2")


def test_raises_on_unparseable_bytes():
    with pytest.raises(ValueError, match="Could not parse"):
        normalize_csv(b"\xff\xfe not valid csv at all \x00\x01")


def test_column_alias_company():
    data = _csv("Acme Corp,Retail,0,0", header="Company,Industry,Global Annual Revenue,IBM Spend 23-26")
    records = normalize_csv(data)
    assert records[0]["account_name"] == "Acme Corp"


def test_cadence_bucket_is_valid():
    data = _csv("Acme Corp,Consumer Products,5000000000,5000000")
    records = normalize_csv(data)
    assert records[0]["cadence_bucket"] in {"high", "warm", "long", "hold"}
