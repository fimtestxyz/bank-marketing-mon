#!/usr/bin/env python3
"""Influencer Radar tests: classification, leaderboard, voice map, winnable.
Run directly: python3 tests/test_influencers.py (no pytest in VM)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from influencers import author_key, build_influencers, classify_author  # noqa: E402


def item(id, date, author, banks, score=0.0, source="Instagram",
         topics=None, products=None, engagement=None, language="en"):
    return {"id": id, "date": date, "author": author, "bank": banks,
            "source": source, "type": "social", "title": id, "excerpt": "",
            "url": "https://example.com/" + id, "topics": topics or [],
            "products": products or [], "engagement": engagement,
            "language": language, "market": "SG",
            "sentiment": {"score": score, "label": "neutral",
                          "dimension": "product-service", "rationale": []}}


def test_author_key_merges_platforms():
    assert author_key("Beansprout (@growbeansprout)") == author_key("Beansprout")
    assert author_key("THE UNIQUE PRIME CONSULTANT (@uniqueprime.sg)") == \
        author_key("Unique Prime Consultant")
    assert author_key("❤ (@babyaceal)") == "babyaceal"


def test_classification():
    assert classify_author("OCBC (@ocbcbank)")[0] == "bank-official"
    assert classify_author("Bank of Singapore (@bankofsg)")[0] == "bank-official"
    assert classify_author("CNA (@channelnewsasia)")[0] == "media"
    assert classify_author("The Kopi Notes (@thekopinotes)")[0] == "media"
    assert classify_author("Tim Phillips (@timtalksmoneysg)")[0] == "creator-influencer"
    assert classify_author("Singapore Investment Bloggers (@sginvestbloggers)")[0] == "community"
    assert classify_author("Bobby Sim")[0] == "unknown"
    for a in ("OCBC (@ocbcbank)", "CNA (@channelnewsasia)", "Bobby Sim"):
        assert classify_author(a)[1]  # basis always stated


def test_leaderboard_active_and_engagement():
    items = [
        item("a", "2026-12-10", "Creator One (@cone)", ["OCBC"], 0.4,
             topics=["wealth-products"],
             engagement={"likes": 100, "comments": 5, "shares": None}),
        item("b", "2026-10-01", "Creator One (@cone)", ["DBS"], -0.2),
        item("c", "2026-09-20", "Old Voice (@old)", ["UOB"], 0.1),
        item("d", "2026-12-15", "OCBC (@ocbcbank)", ["OCBC"], 0.3),
        {"id": "news1", "type": "news", "author": None},  # ignored
    ]
    d = build_influencers(items, registry={"influencers": []})
    assert d["social_posts"] == 4 and d["authors_total"] == 3
    cone = next(a for a in d["authors"] if a["key"] == "creatorone")
    assert cone["posts"] == 2 and cone["active"] is True
    assert cone["bank_counts"] == {"OCBC": 1, "DBS": 1, "UOB": 0}
    assert cone["likes_total"] == 100 and cone["views_total"] is None
    assert cone["registry"]["followers"] is None
    assert cone["registry"]["relationship_status"] == "observed — not contacted"
    old = next(a for a in d["authors"] if a["key"] == "oldvoice")
    assert old["active"] is False
    # winnable: active + wealth + talks OCBC, non-bank
    assert d["winnable"] == ["creatorone"]
    assert d["active_ocbc_creators"] == ["creatorone"]
    # voice map excludes bank-official
    assert d["voice_map"]["multi-bank"]["authors"] == 1
    assert d["voice_map"]["OCBC-only"]["authors"] == 0
    assert d["voice_map"]["UOB-only"]["authors"] == 1


def test_asymmetry_single_bank_only():
    items = [
        item("a", "2026-12-01", "Voice (@v)", ["OCBC"], 0.6),
        item("b", "2026-12-02", "Voice (@v)", ["DBS"], -0.4),
        item("c", "2026-12-03", "Voice (@v)", ["OCBC", "DBS", "UOB"], 0.0),
    ]
    d = build_influencers(items, registry={"influencers": []})
    assert len(d["asymmetry"]) == 1
    assert d["asymmetry"][0]["spread"] == 1.0


def test_registry_override_and_followers_null():
    items = [item("a", "2026-12-10", "Creator One (@cone)", ["OCBC"], 0.2)]
    reg = {"influencers": [{"author": "Creator One (@cone)", "tier": "A",
                            "relationship_status": "in conversation",
                            "followers": None}],
           "compliance_note": "review first"}
    d = build_influencers(items, registry=reg)
    a = d["authors"][0]
    assert a["registry"]["tier"] == "A"
    assert a["registry"]["relationship_status"] == "in conversation"
    assert a["registry"]["followers"] is None
    assert d["compliance_note"] == "review first"
    assert "X" in d["coverage"]["not_covered"]


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all influencer tests pass")
