"""Tests for the account scoring service."""
import pytest
from app.services.scoring_service import score_account


def _base_account(**overrides):
    return {
        "account_name": "Acme Corp",
        "industry": "Consumer Products",
        "sub_industry": "CP - Food Manufacturing",
        "global_annual_revenue": 500_000_000,
        "ibm_spend_23_26": 0,
        **overrides,
    }


def test_score_returns_required_keys():
    result = score_account(_base_account())
    assert "score" in result
    assert "score_breakdown" in result
    assert "cadence_bucket" in result
    assert "cadence_name" in result
    assert "rationale" in result


def test_score_capped_at_100():
    # All positive signals
    acc = _base_account(
        global_annual_revenue=2_000_000_000,
        ibm_spend_23_26=1_000_000,
    )
    sf = {"open_opportunities": [{"Name": "Deal"}], "recent_activities": [{"Subject": "Call"}], "install_base": [{"Name": "DB2"}]}
    news = {"articles": [{"title": "cloud transformation", "description": "funding announced"}]}
    result = score_account(acc, salesforce_data=sf, news_data=news)
    assert result["score"] <= 100


def test_high_ibm_spend_awards_full_spend_points():
    acc = _base_account(ibm_spend_23_26=1_000_000)
    result = score_account(acc)
    assert result["score_breakdown"]["ibm_existing_spend"] == 20


def test_low_ibm_spend_awards_partial_spend_points():
    acc = _base_account(ibm_spend_23_26=100_000)
    result = score_account(acc)
    assert result["score_breakdown"]["ibm_existing_spend"] == 12  # 60% of 20


def test_tiny_ibm_spend_awards_minimal_points():
    acc = _base_account(ibm_spend_23_26=10_000)
    result = score_account(acc)
    assert result["score_breakdown"]["ibm_existing_spend"] == 6  # 30% of 20


def test_no_ibm_spend_zero_points():
    acc = _base_account(ibm_spend_23_26=0)
    result = score_account(acc)
    assert result["score_breakdown"]["ibm_existing_spend"] == 0


def test_revenue_sweet_spot():
    acc = _base_account(global_annual_revenue=1_000_000_000)
    result = score_account(acc)
    assert result["score_breakdown"]["revenue_sweet_spot"] == 10


def test_revenue_above_sweet_spot_partial():
    acc = _base_account(global_annual_revenue=15_000_000_000)
    result = score_account(acc)
    assert result["score_breakdown"]["revenue_sweet_spot"] == 7  # 70% of 10


def test_revenue_below_threshold_zero():
    acc = _base_account(global_annual_revenue=50_000_000)
    result = score_account(acc)
    assert result["score_breakdown"]["revenue_sweet_spot"] == 0


def test_food_industry_triggers_sap_signal():
    acc = _base_account(industry="Consumer Products", sub_industry="CP - Food Manufacturing")
    result = score_account(acc)
    assert result["score_breakdown"]["sap_ecc_signal"] == 15


def test_bucket_assignment_high():
    # All available signals enabled to exceed the 80-point threshold.
    acc = _base_account(
        global_annual_revenue=2_000_000_000,
        ibm_spend_23_26=1_000_000,
        industry="Consumer Products",
        sub_industry="CP - Food Manufacturing",
    )
    sf = {
        "open_opportunities": [{"Name": "Deal"}],
        "recent_activities": [{"Subject": "Call"}],
        "install_base": [{"Name": "DB2"}],
    }
    news = {"articles": [{"title": "company cloud transformation funding acquisition", "description": "leadership appoint"}]}
    # ZoomInfo with VMware keyword to unlock the full vmware signal (15 pts vs 4 pts partial)
    zoominfo = {"tech_stack": ["vmware", "vsphere"]}
    result = score_account(acc, salesforce_data=sf, news_data=news, zoominfo_data=zoominfo)
    assert result["cadence_bucket"] == "high"
    assert result["cadence_name"] is not None


def test_bucket_assignment_hold_for_zero_revenue():
    acc = _base_account(global_annual_revenue=0, ibm_spend_23_26=0)
    result = score_account(acc)
    assert result["cadence_bucket"] in {"long", "hold"}


def test_open_opportunity_adds_points():
    acc = _base_account()
    sf = {"open_opportunities": [{"Name": "FlashSystem Deal"}]}
    result = score_account(acc, salesforce_data=sf)
    assert result["score_breakdown"]["open_opportunity"] == 8


def test_no_salesforce_no_opportunity_points():
    acc = _base_account()
    result = score_account(acc, salesforce_data=None)
    assert result["score_breakdown"]["open_opportunity"] == 0


def test_news_trigger_adds_points():
    acc = _base_account()
    news = {"articles": [{"title": "company announces cloud transformation funding", "description": "big news"}]}
    result = score_account(acc, news_data=news)
    assert result["score_breakdown"]["recent_news_trigger"] == 10


def test_news_without_trigger_words_half_points():
    acc = _base_account()
    news = {"articles": [{"title": "company quarterly earnings", "description": "results in line"}]}
    result = score_account(acc, news_data=news)
    assert result["score_breakdown"]["recent_news_trigger"] == 5


def test_no_news_zero_news_points():
    acc = _base_account()
    result = score_account(acc, news_data=None)
    assert result["score_breakdown"]["recent_news_trigger"] == 0


def test_white_space_awarded_for_large_no_ibm():
    acc = _base_account(global_annual_revenue=1_000_000_000, ibm_spend_23_26=0)
    result = score_account(acc)
    assert result["score_breakdown"]["white_space"] == 7


def test_white_space_not_awarded_when_ibm_present():
    acc = _base_account(global_annual_revenue=1_000_000_000, ibm_spend_23_26=100_000)
    result = score_account(acc)
    assert result["score_breakdown"]["white_space"] == 0
