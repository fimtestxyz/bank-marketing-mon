import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from phase_c import (build_phase_c, contribution_metrics, load_extract,  # noqa: E402
                     validate_extract)

ITEMS = json.loads((ROOT / "data/items.json").read_text())
PC = build_phase_c(ITEMS)
EXAMPLE = load_extract(ROOT / "config/scorecard-extract.example.json")
EXAMPLE_CSV = load_extract(ROOT / "config/scorecard-extract.example.csv")

BASE = {"period": "2027-05", "campaign_id": "x", "market": "SG",
        "audience_segment": "priority", "funnel_stage": "acquisition",
        "attribution": "sourced", "qualified_leads": 10}


# --- extract validator ---
def test_example_extract_valid_json_and_csv():
    for rows in (EXAMPLE, EXAMPLE_CSV):
        errors, warnings = validate_extract(rows)
        assert errors == [] and warnings == []


def test_validator_rejects_pii_fields():
    for field in ("client_id", "customer_email", "guest_name", "nric",
                  "lead_phone", "account_number"):
        errors, _ = validate_extract([dict(BASE, **{field: "x"})])
        assert any("PII" in e for e in errors), field


def test_validator_rejects_unknown_and_missing():
    errors, _ = validate_extract([{"period": "2027-05", "bogus": 1}])
    assert any("unknown field" in e for e in errors)
    assert any("required field" in e for e in errors)


def test_validator_rejects_bad_enums_and_counts():
    for bad in ({"period": "2027-13"}, {"market": "XX"},
                {"funnel_stage": "awareness"}, {"attribution": "owned"},
                {"qualified_leads": -1}, {"qualified_leads": 1.5},
                {"spend_actual_sgd": -5}):
        errors, _ = validate_extract([dict(BASE, **bad)])
        assert errors, bad


def test_validator_rejects_duplicate_aggregate_key():
    errors, _ = validate_extract([BASE, dict(BASE)])
    assert any("duplicate" in e for e in errors)


def test_validator_warns_on_inconsistent_funnel():
    _, warnings = validate_extract([dict(BASE, qualified_leads=5,
                                         onboarded=9)])
    assert warnings


# --- contribution maths (EXAMPLE data only) ---
def test_contribution_metrics_example():
    m = contribution_metrics(EXAMPLE)
    assert m["total"]["qualified_leads"] == 254
    assert m["by_attribution"]["sourced"]["qualified_leads"] == 180
    assert m["by_attribution"]["influenced"]["qualified_leads"] == 74
    assert m["by_attribution"]["sourced"]["lead_to_onboarded_rate"] == \
        round(96 / 180, 4)
    assert m["total"]["follow_up_completion_rate"] == round(121 / 148, 4)
    assert m["by_attribution"]["sourced"]["cost_per_qualified_lead_sgd"] == \
        round(240000 / 180, 2)
    assert "Business owns acquisition targets" in m["guardrail"]


def test_contribution_missing_fields_stay_null_not_zero():
    m = contribution_metrics([BASE])
    assert m["total"]["onboarded"] is None
    assert m["total"]["cost_per_qualified_lead_sgd"] is None


# --- scorecard framework honesty ---
def test_measures_cover_jd_groups_with_status():
    groups = {g["id"] for g in PC["groups"]}
    assert groups == {"contribution", "engagement", "experience",
                      "effectiveness"}
    for m in PC["measures"]:
        assert m["group"] in groups
        assert m["definition"] and m["formula"] and m["source"]
        assert m["owner"] and m["cadence"] and m["requirement"]
        assert m["status"] in ("proxy-live", "empty")
        if m["status"] == "proxy-live":
            assert m["proxy"] in PC["proxies"]


def test_real_extract_empty_and_example_labelled():
    assert PC["real_extract"]["status"] == "empty"
    assert PC["real_extract"]["metrics"] is None
    assert "EXAMPLE" in PC["example_extract"]["label"]
    assert PC["example_extract"]["metrics"]["total"]["qualified_leads"] == 254


def test_budget_and_compliance_empty_states_not_fabricated():
    assert PC["budget"]["planned_known"] == 0
    assert PC["budget"]["actual_known"] == 0
    assert all(r["planned_sgd"] is None and r["actual_sgd"] is None
               for r in PC["budget"]["rows"])
    assert PC["compliance"]["compliant_delivery_rate"] is None
    assert PC["compliance"]["approvals_recorded"] == 0


def test_proxies_labelled_with_basis_limits_and_evidence():
    item_ids = {i["id"] for i in ITEMS}
    for name, px in PC["proxies"].items():
        assert px["basis"] and px["limits"], name
    sov = PC["proxies"]["sov_sentiment_efficiency"]["rows"]
    assert abs(sum(r["sov_pct"] for r in sov) - 100) < 0.2
    for r in sov:
        assert r["evidence_ids"] and set(r["evidence_ids"]) <= item_ids
    trend = PC["proxies"]["wealth_voice_gap_trend"]["rows"]
    assert [r["month"] for r in trend] == sorted(r["month"] for r in trend)
    lag = PC["proxies"]["competitor_response_lag"]["rows"]
    assert lag and all(r["competitor"] in ("DBS", "UOB") for r in lag)
    assert all(set(r["evidence_ids"]) <= item_ids for r in lag)
