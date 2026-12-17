#!/usr/bin/env python3
"""Phase B derived data: source-market inference, localisation views,
events & partnerships radar (UPGRADE.md modules 3f + 3c).

Honesty rules: market is INFERRED with the basis retained per item
(subsidiary phrasing > publisher domain > edition hint > unknown);
event/partnership tags are inferred from keywords with basis terms shown;
upcoming events are listed only when a future date is genuinely stated in
the item text; follow-up metrics ship as an empty-state template until
internal data exists. Approved markets remain a governance template —
every market here is observation-only.
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]
MARKETS = ["SG", "HK", "TW", "MY", "ID", "CN", "other", "unknown"]
MARKET_NAMES = {"SG": "Singapore", "HK": "Hong Kong", "TW": "Taiwan",
                "MY": "Malaysia", "ID": "Indonesia", "CN": "China",
                "other": "Other / regional", "unknown": "Unknown"}

# Explicit subsidiary / market phrasing in title+excerpt (strongest signal).
SUBSIDIARY = [
    ("HK", r"dbs (bank )?hong kong|ocbc hong kong|uob hong kong|wing hang|"
           r"星展銀行\(香港\)|星展银行\(香港\)|華僑銀行\(香港\)|华侨银行\(香港\)|永亨銀行|永亨银行"),
    ("TW", r"dbs (bank )?taiwan|星展銀行\(台灣\)|星展银行\(台湾\)|星展\(台灣\)|星展\(台湾\)"),
    ("MY", r"uob malaysia|ocbc (bank )?malaysia|dbs malaysia|大華銀行\(馬來西亞\)|大华银行\(马来西亚\)"),
    ("ID", r"ocbc (nisp|indonesia)|uob indonesia|bank ocbc"),
    ("CN", r"dbs (bank )?china|ocbc (bank )?china|uob china|星展銀行\(中國\)|星展银行\(中国\)|"
           r"華僑銀行\(中國\)|华侨银行\(中国\)|大華銀行\(中國\)|大华银行\(中国\)"),
    ("SG", r"dbs (bank )?singapore|ocbc (bank )?singapore|uob singapore|"
           r"星展銀行\(新加坡\)|星展银行\(新加坡\)|華僑銀行\(新加坡\)|华侨银行\(新加坡\)"),
]
# Publisher domain -> market (TLD first, then known publishers without ccTLD).
TLD_MARKET = [(".com.sg", "SG"), (".sg", "SG"), (".com.hk", "HK"), (".hk", "HK"),
              (".com.tw", "TW"), (".tw", "TW"), (".com.my", "MY"), (".my", "MY"),
              (".co.id", "ID"), (".id", "ID"), (".com.cn", "CN"), (".cn", "CN"),
              (".com.ph", "other"), (".ph", "other"), (".co.th", "other"),
              (".vn", "other"), (".co.in", "other"), (".in", "other")]
KNOWN_PUBLISHER_MARKET = {
    "zaobao.com.sg": "SG", "straitstimes.com": "SG", "channelnewsasia.com": "SG",
    "theedgesingapore.com": "SG", "asiaone.com": "SG", "mothership.sg": "SG",
    "scmp.com": "HK", "thestandard.com.hk": "HK", "hket.com": "HK",
    "hk01.com": "HK", "mingpao.com": "HK", "singtao.com": "HK",
    "taipeitimes.com": "TW", "cna.com.tw": "TW", "udn.com": "TW",
    "ltn.com.tw": "TW", "chinatimes.com": "TW", "ettoday.net": "TW",
    "theedgemalaysia.com": "MY", "thestar.com.my": "MY", "nst.com.my": "MY",
    "malaymail.com": "MY", "thejakartapost.com": "ID", "kompas.com": "ID",
    "ocbc.com": "SG", "dbs.com": "SG", "uob.com.sg": "SG",
    "ocbc.com.hk": "HK", "dbs.com.hk": "HK", "uob.com.hk": "HK",
    "dbs.com.tw": "TW", "ocbc.com.my": "MY", "uob.com.my": "MY",
    "ocbc.id": "ID", "uob.co.id": "ID",
}


def _publisher_domain(item):
    """Originating publisher domain (not the Google News redirector)."""
    try:
        from fetch_icons import item_domain
        d = item_domain(item)
        if d:
            return d
    except Exception:
        pass
    for key in ("source_url", "url"):
        host = urlparse(item.get(key) or "").netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        if host and "news.google" not in host:
            return host
    return None


def infer_market(item):
    """Return (market, basis). Inference order stated in module docstring."""
    text = (item.get("title", "") + " " + item.get("excerpt", "")).lower()
    for market, pat in SUBSIDIARY:
        m = re.search(pat, text)
        if m:
            return market, f"subsidiary phrasing “{m.group(0)}” in title/excerpt (inferred)"
    domain = _publisher_domain(item)
    if domain:
        if domain in KNOWN_PUBLISHER_MARKET:
            return KNOWN_PUBLISHER_MARKET[domain], f"publisher domain {domain} (inferred)"
        for suffix, market in TLD_MARKET:
            if domain.endswith(suffix):
                return market, f"publisher domain {domain} ccTLD (inferred)"
    hint = item.get("market_hint")
    if hint:
        return hint, f"collection edition {item.get('edition', '?')} market hint (inferred)"
    return "unknown", "no subsidiary phrasing, publisher ccTLD or edition hint"


# --- Events & partnerships radar (3c) ---
EVENT_CATEGORIES = {
    "gala-charity": ["gala", "charity dinner", "fundraising dinner", "晚宴", "慈善晚宴", "慈善晚會", "慈善晚会"],
    "golf-sports": ["golf", "高尔夫", "高爾夫", "marathon", "马拉松", "馬拉松",
                    "tennis", "网球", "網球", "football", "sponsorship of the",
                    "title sponsor", "冠名赞助", "冠名贊助"],
    "arts-culture": ["art fair", "art exhibition", "museum", "concert", "theatre", "艺术", "藝術",
                     "theater", "painting", "gallery", "艺术展", "藝術展", "博物馆",
                     "博物館", "音乐会", "音樂會", "画展", "畫展", "文化节", "文化節"],
    "wealth-summit-forum": ["summit", "forum", "conference", "symposium",
                            "峰会", "峰會", "论坛", "論壇", "研讨会", "研討會", "年会", "年會"],
    "partnership-launch": ["partnership", "partners with", "partnered with",
                           "strategic partnership", "合作", "联手", "聯手", "携手", "攜手",
                           "战略合作", "戰略合作", "mou", "memorandum of understanding"],
    "sponsorship": ["sponsor", "sponsorship", "赞助", "贊助"],
    "lifestyle-experience": ["lifestyle", "dining privileges", "travel fair",
                             "生活方式", "美食节", "美食節", "旅游展", "旅遊展",
                             "活动", "活動", "快闪", "快閃", "pop-up"],
}
# Generic words that must not alone qualify an item as an event/partnership.
WEAK_TERMS = {"合作", "sponsor", "forum", "conference", "gallery", "painting", "mou"}


def event_tags(item):
    """[{category, basis:[terms]}] — inferred, basis shown. A category needs
    a strong term, or two weak terms, so generic 合作/sponsor mentions in
    earnings copy do not flood the radar."""
    text = (item.get("title", "") + " " + item.get("excerpt", "")).lower()
    out = []
    for cat, terms in EVENT_CATEGORIES.items():
        hits = [t for t in terms if t in text]
        strong = [t for t in hits if t not in WEAK_TERMS]
        if strong or len(hits) >= 2:
            out.append({"category": cat, "basis": hits[:4], "inferred": True})
    return out


FUTURE_DATE = re.compile(
    r"(20(?:27|28))[-/年](\d{1,2})[-/月](\d{1,2})|"
    r"(january|february|march|april|may|june|july|august|september|october|november|december)"
    r"\s+(\d{1,2}),?\s+(20(?:27|28))", re.I)


def upcoming_events(items, as_of="2026-12-17"):
    """Only items whose text genuinely states a post-window event date."""
    out = []
    for i in items:
        if not event_tags(i):
            continue
        m = FUTURE_DATE.search(i.get("title", "") + " " + i.get("excerpt", ""))
        if m:
            out.append({"id": i["id"], "date": i["date"], "bank": i["bank"],
                        "stated_future": m.group(0),
                        "basis": "future date stated in item text; verify with organiser"})
    return out


def _agg(items):
    n = len(items)
    return {"n": n,
            "mean": round(sum(i["sentiment"]["score"] for i in items) / n, 3) if n else None,
            "evidence_ids": [i["id"] for i in items]}


def build_phase_b(items):
    # Markets / localisation
    by_market = defaultdict(list)
    for i in items:
        by_market[i.get("market", "unknown")].append(i)
    markets = []
    for mk in MARKETS:
        its = by_market.get(mk, [])
        if not its and mk not in ("SG", "HK", "TW", "MY", "ID"):
            continue
        bank_its = {b: [i for i in its if b in i["bank"]] for b in BANKS}
        mentions = sum(len(v) for v in bank_its.values()) or 1
        wealth = [i for i in its if "wealth-products" in i.get("topics", [])]
        markets.append({
            "market": mk, "name": MARKET_NAMES[mk], **_agg(its),
            "languages": dict(Counter(i.get("language", "en") for i in its)),
            "banks": {b: {**_agg(v), "sov_pct": round(100 * len(v) / mentions, 1)}
                      for b, v in bank_its.items()},
            "topics": Counter(t for i in its for t in i.get("topics", [])).most_common(4),
            "wealth_share_pct": round(100 * len(wealth) / len(its), 1) if its else None,
            "wealth": _agg(wealth),
            "positive_pct": round(100 * sum(1 for i in its
                                            if i["sentiment"]["label"] == "positive") / len(its), 1) if its else None,
            "governance": "observation-only — approved markets still template (Governance section)",
        })
    # Language coverage
    languages = {}
    for lang in ("en", "zh", "mixed"):
        its = [i for i in items if i.get("language") == lang]
        languages[lang] = {**_agg(its),
                           "banks": {b: _agg([i for i in its if b in i["bank"]]) for b in BANKS}}
    # Events radar
    tagged = [(i, event_tags(i)) for i in items]
    tagged = [(i, t) for i, t in tagged if t]
    matrix = []
    for cat in EVENT_CATEGORIES:
        row = {"category": cat, "banks": {}}
        for b in BANKS:
            its = [i for i, t in tagged if b in i["bank"]
                   and any(x["category"] == cat for x in t)]
            row["banks"][b] = _agg(its)
        all_its = [i for i, t in tagged if any(x["category"] == cat for x in t)]
        row["all"] = _agg(all_its)
        matrix.append(row)
    gaps = []
    for row in matrix:
        ocbc = row["banks"]["OCBC"]["n"]
        comp = {b: row["banks"][b]["n"] for b in ("DBS", "UOB")}
        if ocbc == 0 and sum(comp.values()) > 0:
            gaps.append({"category": row["category"], "ocbc": 0, "competitors": comp,
                         "basis": "no OCBC item tagged in this category in the collected "
                                  "feed — absence in feed, not proof of absence in market"})
        elif ocbc and ocbc < max(comp.values()) / 2:
            gaps.append({"category": row["category"], "ocbc": ocbc, "competitors": comp,
                         "basis": "OCBC tagged items less than half the leading competitor "
                                  "in the collected feed (inferred tagging)"})
    events_cfg = {}
    p = ROOT / "config" / "events.json"
    if p.exists():
        events_cfg = json.loads(p.read_text())
    return {
        "markets": markets,
        "languages": languages,
        "market_known_pct": round(100 * sum(1 for i in items
                                            if i.get("market") not in (None, "unknown"))
                                  / len(items), 1) if items else None,
        "events": {
            "tagged_n": len(tagged),
            "matrix": matrix,
            "gaps": gaps,
            "upcoming": upcoming_events(items),
            "recent": [{"id": i["id"], "categories": t} for i, t in
                       sorted(tagged, key=lambda x: x[0]["date"], reverse=True)[:30]],
            "registry": events_cfg,
        },
    }
