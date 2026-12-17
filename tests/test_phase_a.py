import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from phase_a import build_phase_a, funnel_tags, FUNNEL  # noqa: E402

ITEMS = json.loads((ROOT / "data/items.json").read_text())
PA = build_phase_a(ITEMS)


def test_funnel_inferred_with_basis():
    for tags in PA["funnel_by_id"].values():
        for t in tags:
            assert t["stage"] in FUNNEL and t["basis"] and t["inferred"] is True
    assert PA["funnel_tagged"] > 0
    # untagged stay untagged: a neutral market item with no keywords
    assert funnel_tags({"title": "Shares close flat", "excerpt": "", "products": []}) == []


def test_campaigns_cited_and_inferred():
    assert PA["campaigns"]
    ids = {i["id"] for i in ITEMS}
    for c in PA["campaigns"]:
        assert c["inferred"] is True and c["evidence_ids"]
        assert set(c["evidence_ids"]) <= ids and c["n"] == len(c["evidence_ids"])


def test_governance_template_only():
    gov = PA["governance"]
    assert gov["status"] == "template-awaiting-compliance"
    assert all(m.get("example") for m in gov["markets"])
    assert PA["governance_checks"]
    assert all(c["flag"] == "would-need-approval" for c in PA["governance_checks"])


def test_calendar_no_invented_budget_or_seasonality():
    cal = PA["calendar"]
    assert cal["budget_known_count"] == 0 and cal["budget_total_sgd"] is None
    jan = [m for m in cal["months"] if m["month"].endswith("-01")][0]
    assert jan["history_items"] == 0 and "do not extrapolate" in jan["history_note"]
    assert all(x.get("example") for x in cal["config"]["initiatives"])


def test_rm_kit_draft_and_claims_cited():
    for e in PA["rm_kit"]["entries"]:
        assert e["approval_status"] == "draft-pending-compliance-review"
        assert e["claims"] and all(c["cited"] for c in e["claims"])
