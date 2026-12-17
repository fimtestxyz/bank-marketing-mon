import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from phase_b import build_phase_b, event_tags, infer_market, MARKETS  # noqa: E402
from sentiment import score_text, detect_language  # noqa: E402

ITEMS = json.loads((ROOT / "data/items.json").read_text())
PB = build_phase_b(ITEMS)


# --- Chinese sentiment (bilingual lexicon) ---
def test_zh_positive_simplified():
    r = score_text("华侨银行第三季净利润增长3%，超预期")
    assert r["label"] == "positive" and r["dimension"] == "market"
    assert any(x["lang"] == "zh" for x in r["rationale"])


def test_zh_negative_traditional():
    r = score_text("大華銀行盈利不及預期，分析師下調評級")
    assert r["label"] == "negative"


def test_zh_product_service():
    r = score_text("客户投诉星展银行手机银行系统故障，无法登录")
    assert r["label"] == "negative" and r["dimension"] == "product-service"


def test_zh_negation_flips():
    assert score_text("新加坡银行股未下跌")["score"] > score_text("新加坡银行股下跌")["score"]


def test_zh_no_double_count_longest_term():
    r = score_text("利润增长")
    terms = [x["term"] for x in r["rationale"]]
    assert terms == ["利润增长"]  # 增长 inside it must not double-count


def test_zh_neutral_no_match():
    assert score_text("大华银行宣布召开股东大会日期")["label"] == "neutral"


def test_language_detection():
    assert detect_language("华侨银行调高存款利率优惠") == "zh"
    assert detect_language("OCBC raises deposit rates") == "en"
    assert detect_language("OCBC 华侨银行 launches gold vault 黄金金库") == "mixed"


def test_en_scores_unchanged_shape():
    r = score_text("OCBC Q3 net profit rises 3%, beats forecasts")
    assert r["label"] == "positive"
    assert all("lang" in x for x in r["rationale"])


# --- Market inference ---
def test_market_subsidiary_phrasing():
    mk, basis = infer_market({"title": "DBS Hong Kong expands wealth footprint",
                              "excerpt": "", "source": "Reuters", "url": "https://reuters.com/x"})
    assert mk == "HK" and "subsidiary" in basis


def test_market_publisher_domain():
    mk, basis = infer_market({"title": "本地银行盈利增长", "excerpt": "",
                              "source": "联合早报", "url": "https://news.google.com/rss/x"})
    assert mk == "SG" and "zaobao" in basis


def test_market_edition_hint_fallback():
    mk, basis = infer_market({"title": "Bank wealth grows", "excerpt": "",
                              "source": "Some Wire", "url": "https://news.google.com/rss/x",
                              "edition": "en-MY", "market_hint": "MY"})
    assert mk == "MY" and "hint" in basis


def test_market_unknown_honest():
    mk, _ = infer_market({"title": "Bank wealth grows", "excerpt": "",
                          "source": "Some Wire", "url": "https://news.google.com/rss/x"})
    assert mk == "unknown"


def test_items_carry_language_and_market():
    for i in ITEMS:
        assert i["language"] in ("en", "zh", "mixed")
        assert i["market"] in MARKETS and i["market_basis"]


def test_markets_aggregate_consistent():
    total = sum(m["n"] for m in PB["markets"])
    assert total == len(ITEMS)
    for m in PB["markets"]:
        assert "observation-only" in m["governance"]
        assert len(m["evidence_ids"]) == m["n"]


# --- Events radar ---
def test_event_tags_basis_and_weak_terms():
    tags = event_tags({"title": "DBS sponsors golf tournament", "excerpt": ""})
    cats = {t["category"] for t in tags}
    assert "golf-sports" in cats and all(t["basis"] and t["inferred"] for t in tags)
    # generic 合作 alone must not qualify
    assert event_tags({"title": "银行公布业绩，与合作伙伴会面", "excerpt": ""}) == [] or \
        all(t["category"] != "partnership-launch"
            for t in event_tags({"title": "银行公布业绩", "excerpt": "与合作伙伴会面"}))


def test_events_matrix_and_gaps_honest():
    assert PB["events"]["tagged_n"] > 0
    for row in PB["events"]["matrix"]:
        for b in ("OCBC", "DBS", "UOB"):
            assert len(row["banks"][b]["evidence_ids"]) == row["banks"][b]["n"]
    for g in PB["events"]["gaps"]:
        assert "feed" in g["basis"]


def test_upcoming_only_stated_dates():
    for u in PB["events"]["upcoming"]:
        assert u["stated_future"] and "verify" in u["basis"]


def test_registry_template_empty_states():
    reg = PB["events"]["registry"]
    assert reg.get("status") == "template"
    for e in reg.get("our_events", []):
        assert all(v is None for v in e["scorecard"].values())
