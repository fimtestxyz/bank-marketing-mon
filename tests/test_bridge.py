"""Phase 1 bridge tests — MOCK data only.
Run directly: python3 tests/test_bridge.py (no pytest in VM)."""
import csv
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from bridge import (analyse_experiments, append_audit, attribution_join,  # noqa: E402
                    attribution_rollup, build_bridge, detect_alerts,
                    evaluate_export, external_signal,
                    generate_mock_experiments, generate_mock_extract,
                    load_bridge_config, scan_pii,
                    validate_dataset_metadata, verify_audit, write_bi_pack)
from phase_c import validate_extract  # noqa: E402

CONFIG = load_bridge_config()
ITEMS = json.loads((ROOT / "data" / "items.json").read_text())
EXTRACT = generate_mock_extract(CONFIG)
SIGNAL = external_signal(ITEMS, CONFIG)
JOINED = attribution_join(EXTRACT, SIGNAL, CONFIG)


# --- 1. mock extract conforms to the existing contract ---
def test_mock_extract_validates_and_is_labelled():
    errors, warnings = validate_extract(EXTRACT)
    assert errors == [] and warnings == []
    assert all(r["campaign_id"].startswith("mock-") for r in EXTRACT)
    assert all(r["audience_segment"].startswith("MOCK") for r in EXTRACT)
    assert {r["attribution"] for r in EXTRACT} == {"sourced", "influenced"}


def test_mock_extract_deterministic():
    assert generate_mock_extract(CONFIG) == EXTRACT


# --- 2. attribution join ---
def test_join_labels_and_dimensions():
    assert len(JOINED) == len(EXTRACT)
    assert all(r["data_class"] == "MOCK_OUTCOME_REAL_SIGNAL" for r in JOINED)
    assert all(r["product"] and r["channel"] and r["funnel_stage"]
               for r in JOINED)
    item_ids = {i["id"] for i in ITEMS}
    for r in JOINED:
        assert set(r["evidence_ids"]) <= item_ids


def test_rollup_never_sums_tiers():
    for dim in ("campaign_id", "audience_segment", "market", "product",
                "funnel_stage"):
        roll = attribution_rollup(JOINED, dim)
        for value, tiers in roll.items():
            assert set(tiers) == {"sourced", "influenced"}, (dim, value)
            assert "total" not in tiers


def test_signal_is_real_and_bounded():
    assert SIGNAL and all(s["data_class"] == "REAL_PUBLIC_SIGNAL"
                          for s in SIGNAL)
    for s in SIGNAL:
        if s["ocbc_sov_pct"] is not None:
            assert 0 <= s["ocbc_sov_pct"] <= 100


# --- 3. governance runtime ---
def test_pii_scanner_catches_shapes_not_echoes():
    dirty = {"rows": [{"note": "reach jane.tan@example.com"},
                      {"ref": "S1234567A"}, {"client_id": "x"},
                      {"note": "call +65 9123 4567"}]}
    kinds = {f["kind"] for f in scan_pii(dirty)}
    assert {"email", "nric_shape", "pii_field_name",
            "sg_phone_shape"} <= kinds
    assert all("jane" not in json.dumps(f) for f in scan_pii(dirty))
    assert scan_pii(EXTRACT) == []
    assert scan_pii(generate_mock_experiments()) == []


def test_dataset_metadata_complete():
    assert validate_dataset_metadata(CONFIG["datasets"]) == []
    broken = [dict(CONFIG["datasets"][0], consent_basis="")]
    assert validate_dataset_metadata(broken)


def test_export_gate_blocks_unapproved_high_impact():
    req = {"scope": "bridge-bi-export", "version": "mock-v1",
           "risk_tier": "high", "impact": "high",
           "data_class": "MOCK_SYNTHETIC", "mock_labelled": True}
    assert evaluate_export(req, CONFIG["approvals"])["allowed"]
    assert not evaluate_export(req, [])["allowed"]
    assert not evaluate_export(dict(req, version="v2"),
                               CONFIG["approvals"])["allowed"]
    assert not evaluate_export(dict(req, mock_labelled=False),
                               CONFIG["approvals"])["allowed"]
    low = dict(req, risk_tier="low", impact="low")
    assert evaluate_export(low, [])["allowed"]


def test_audit_log_hash_chain_and_tamper_detection():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "audit.jsonl"
        append_audit(path, {"action": "export_allowed", "subject": "x"},
                     ts="2026-12-19T00:00:00+00:00")
        append_audit(path, {"action": "bridge_built", "subject": "x"},
                     ts="2026-12-19T00:01:00+00:00")
        assert verify_audit(path) == {"records": 2, "valid": True}
        lines = path.read_text().splitlines()
        rec = json.loads(lines[0])
        rec["action"] = "tampered"
        path.write_text(json.dumps(rec) + "\n" + lines[1] + "\n")
        assert verify_audit(path)["valid"] is False


# --- 4. BI pack ---
def test_bi_pack_files_and_mock_labels():
    with tempfile.TemporaryDirectory() as td:
        files = write_bi_pack(td, SIGNAL, JOINED,
                              analyse_experiments(
                                  generate_mock_experiments()), CONFIG)
        for name in ("fact_external_signal.csv",
                     "fact_campaign_outcome_mock.csv",
                     "fact_attribution_join_mock.csv",
                     "fact_experiment_mock.csv", "dim_campaign_mock.csv",
                     "metric_dictionary.csv", "README.md"):
            assert name in files and (Path(td) / name).exists()
        rows = list(csv.DictReader(
            (Path(td) / "fact_campaign_outcome_mock.csv").open()))
        assert rows and all(r["data_class"] == "MOCK_SYNTHETIC"
                            for r in rows)
        assert "MOCK" in (Path(td) / "README.md").read_text()


# --- 5. A/B panel ---
def test_ab_panel_significance_and_underpowered():
    exps = {e["experiment_id"]: e
            for e in analyse_experiments(generate_mock_experiments())}
    email = exps["mock-exp-email-subject"]["overall"]
    assert email["significant_at_0_05"] and not email["underpowered"]
    assert email["absolute_lift_pp"] > 0
    assert email["ci95_diff_pp"][0] > 0
    hero = exps["mock-exp-landing-hero"]
    assert hero["overall"]["underpowered"]
    assert "underpowered" in hero["verdict"]
    for e in exps.values():
        assert e["data_class"] == "MOCK_SYNTHETIC"
        assert e["by_segment"]  # segment splits present
        assert "downstream_onboarded" in e["overall"]


# --- 6. alerts ---
def test_alerts_evidence_linked_and_no_send():
    alerts = detect_alerts(ITEMS, CONFIG["alert_thresholds"])
    assert alerts
    kinds = {a["kind"] for a in alerts}
    assert kinds <= {"sov_spike", "negative_sentiment_surge",
                     "sentiment_drop", "possible_launch"}
    for a in alerts:
        assert a["evidence"] and all(e["url"] for e in a["evidence"])
        assert "no Teams/email send" in a["delivery"]


def test_build_bridge_summary_guardrails():
    s = build_bridge(ITEMS, CONFIG)
    assert "MOCK" in s["_label"]
    assert s["governance"]["metadata_errors"] == []
    assert s["governance"]["pii_findings_in_mock_inputs"] == []
    assert any("never summed" in g for g in s["guardrails"])
    assert any("not causal" in g for g in s["guardrails"])


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all bridge tests pass")
