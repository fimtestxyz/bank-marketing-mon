#!/usr/bin/env python3
"""Influencer Radar derived data: who is actively talking about OCBC/DBS/UOB.

Built from the social items already in the cited feed (type=social, every
item carries an author). Honesty rules: no follower/reach numbers are
invented (registry field stays null until owner-supplied/verified);
engagement is summed only where genuinely collected; author-type
classification is rule-based with the basis stated per author; "winnable"
and voice-map groupings are inferred from observed posts in this feed —
absence here is not proof an influencer never posts about a bank.
Platforms not covered (X, LinkedIn, TikTok, RedNote, WeChat) are stated,
never circumvented.
"""
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]
AS_OF = date(2026, 12, 17)
ACTIVE_DAYS = 30

# ------------------------------------------------------------ author keys --
HANDLE_RE = re.compile(r"\(@([A-Za-z0-9_.]+)\)|\s@([A-Za-z0-9_.]+)\s*$")


def author_key(author):
    """Normalise an author string so the same voice merges across platforms:
    'Beansprout (@growbeansprout)' and 'Beansprout' -> 'beansprout'."""
    name = HANDLE_RE.sub("", author or "")
    name = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", name.lower()).strip()
    name = re.sub(r"^the ", "", name)
    key = name.replace(" ", "")
    if not key:  # symbol-only display name, e.g. "❤ (@babyaceal)"
        h = author_handle(author)
        key = h[1:] if h else "unknown-author"
    return key


def author_handle(author):
    m = HANDLE_RE.search(author or "")
    if not m:
        return None
    return "@" + (m.group(1) or m.group(2))


# --------------------------------------------------------- classification --
# Rule-based, basis stated. Known official/media/community names first,
# then keyword hints, then person-like handles -> creator, else unknown.
BANK_OFFICIAL = {
    "ocbc": "OCBC official account",
    "ocbcsingapore": "OCBC official account",
    "dbs": "DBS official account",
    "dbsbank": "DBS official account",
    "uob": "UOB official account",
    "uobgroup": "UOB official account",
    "ericsterling": "identified in collection as DBS Private Bank staff — bank-affiliated, not an independent influencer",
    "bankofsingapore": "Bank of Singapore — OCBC Group private-banking arm (bank, not influencer)",
}
OFFICIAL_HANDLES = {"@ocbcbank", "@dbsbank", "@uobgroup", "@bankofsg"}
MEDIA = {
    "asiaone": "news publisher (AsiaOne)",
    "cna": "news publisher (CNA / Mediacorp)",
    "channelnewsasia": "news publisher (CNA / Mediacorp)",
    "dollarsandsensesg": "personal-finance publisher (DollarsAndSense)",
    "beansprout": "finance content platform (Beansprout)",
    "singsaver": "comparison platform (SingSaver)",
    "fsmglobalsg": "fund platform content (FSMOne/FSMGlobal)",
    "fsmone": "fund platform content (FSMOne)",
    "latestmalaysia": "news aggregator (Latest Malaysia)",
    "shentonbrief": "finance newsletter (The Shenton Brief)",
    "talklifeasia": "media/community publisher (TalkLifeAsia)",
    "moneysmart": "personal-finance publisher (MoneySmart)",
    "seedly": "personal-finance platform (Seedly)",
    "zaobao": "news publisher (Zaobao)",
    "straitstimes": "news publisher (Straits Times)",
    "businesstimes": "news publisher (Business Times)",
    "kopinotes": "finance explainer publication (The Kopi Notes) — creator-run media",
    "bizkaypoh": "business-news creator account (Biz Kaypoh) — treated as media",
    "numberssg": "finance explainer account (Numbers.sg) — creator-run media",
    "sgmoneyguru": "finance explainer account — creator-run media",
    "singaporefinanceandmoneymattersexplained": "finance explainer account — creator-run media",
    "bloombirdfinance": "finance explainer account (Bloombird) — creator-run media",
    "新加坡头条新闻": "Chinese news page （新加坡头条新闻）",
    "新加坡椰子网": "Chinese news/lifestyle page （新加坡椰子网）",
    "區塊客blockcastit": "crypto/blockchain media (Blockcast.it 區塊客）",
    "thefinancesg": "personal-finance publisher (TheFinance.sg)",
    "buildwealth": "wealth-education commercial account (BuildWealth)",
    "uniqueprimeconsultant": "wealth-advisory content account (Unique Prime Consultant) — commercial creator",
}
COMMUNITY = {
    "singaporeinvestmentbloggers": "blogger community collective",
    "sgdealsfreebies": "deals community page",
    "dealduckling": "deals/promo community account",
    "新加坡华人网": "Chinese-community page （新加坡华人网）",
    "misslobang": "deals community account (MissLobang)",
    "小虾米游狮城": "Chinese community page （小虾米游狮城）",
    "ericpropman": "post in a Facebook group (community discussion)",
}
MEDIA_HANDLES = {
    "@sgmoneyguru": "finance explainer account — creator-run media",
    "@thekopinotes": "finance explainer publication (The Kopi Notes) — creator-run media",
    "@numbers.singapore": "finance explainer account (Numbers.sg) — creator-run media",
}
MEDIA_HINTS = ("news", "media", "times", "daily", "journal", "post", "press", "新闻", "頭條", "头条")
CREATOR_HINTS = ("investor", "finance", "money", "wealth", "talks", "guru",
                 "理财", "财经", "投資", "投资", "股")


def classify_author(author, platform=None):
    """Return (author_type, basis). Types: bank-official | media |
    creator-influencer | community | unknown."""
    key, handle = author_key(author), author_handle(author)
    if handle in OFFICIAL_HANDLES or key in BANK_OFFICIAL:
        return "bank-official", BANK_OFFICIAL.get(
            key, f"official bank handle {handle}")
    if key in MEDIA:
        return "media", MEDIA[key]
    if key in COMMUNITY:
        return "community", COMMUNITY[key]
    if handle in MEDIA_HANDLES:
        return "media", MEDIA_HANDLES[handle]
    for k, v in COMMUNITY.items():
        if k in key:
            return "community", v
    low = (author or "").lower()
    if any(h in key for h in MEDIA_HINTS):
        return "media", "inferred: name contains a publisher keyword"
    if handle and any(h in low for h in CREATOR_HINTS):
        return "creator-influencer", "inferred: finance-creator handle/name"
    if handle:
        return "creator-influencer", "inferred: personal handle, not a known publisher/official account"
    if platform == "YouTube":
        return "creator-influencer", "YouTube channel (creator-published video)"
    return "unknown", "no handle and not a known publisher/official/community name"


# -------------------------------------------------------------- registry --
def load_registry():
    p = ROOT / "config" / "influencers.json"
    if not p.exists():
        return {"influencers": [], "compliance_note": ""}
    return json.loads(p.read_text())


# ------------------------------------------------------------- leaderboard --
def _mean(vals):
    return round(sum(vals) / len(vals), 3) if vals else None


def build_influencers(items, registry=None):
    registry = registry if registry is not None else load_registry()
    reg = {author_key(r.get("author", "")): r
           for r in registry.get("influencers", [])}
    social = [i for i in items if i.get("type") == "social" and i.get("author")]
    by_author = defaultdict(list)
    for i in social:
        by_author[author_key(i["author"])].append(i)

    authors = []
    for key, posts in by_author.items():
        posts = sorted(posts, key=lambda x: x["date"])
        # display name: the longest author string seen (keeps the handle)
        display = max((p["author"] for p in posts), key=len)
        atype, basis = classify_author(display, posts[-1]["source"])
        last = posts[-1]["date"]
        bank_counts = Counter(b for p in posts for b in p["bank"])
        bank_sent = {b: _mean([p["sentiment"]["score"] for p in posts
                                if b in p["bank"]]) for b in BANKS}
        eng_posts = [p for p in posts if p.get("engagement")]
        likes = [p["engagement"]["likes"] for p in eng_posts
                 if p["engagement"].get("likes") is not None]
        comments = [p["engagement"]["comments"] for p in eng_posts
                    if p["engagement"].get("comments") is not None]
        views = [p["engagement"]["views"] for p in eng_posts
                 if p["engagement"].get("views") is not None]
        topics = Counter(t for p in posts for t in p["topics"])
        products = Counter(t for p in posts for t in p["products"])
        wealth_posts = [p for p in posts
                        if "wealth-products" in p["topics"]
                        or {"premier-banking", "wealth-investment"}
                        & set(p["products"])]
        banks_talked = [b for b in BANKS if bank_counts[b]]
        r = reg.get(key, {})
        authors.append({
            "key": key,
            "author": display,
            "handle": author_handle(display),
            "author_type": r.get("author_type_override") or atype,
            "type_basis": basis,
            "platforms": sorted({p["source"] for p in posts}),
            "posts": len(posts),
            "first_date": posts[0]["date"],
            "last_date": last,
            "active": date.fromisoformat(last) >= AS_OF - timedelta(days=ACTIVE_DAYS),
            "bank_counts": {b: bank_counts[b] for b in BANKS},
            "bank_sentiment": bank_sent,
            "mean_sentiment": _mean([p["sentiment"]["score"] for p in posts]),
            "topics": [t for t, _ in topics.most_common(4)],
            "products": [t for t, _ in products.most_common(4)],
            "wealth_posts": len(wealth_posts),
            "languages": sorted({p.get("language", "en") for p in posts}),
            "markets": sorted({p.get("market", "unknown") for p in posts}),
            "engagement_posts": len(eng_posts),
            "likes_total": sum(likes) if likes else None,
            "comments_total": sum(comments) if comments else None,
            "views_total": sum(views) if views else None,
            "voice": ("multi-bank" if len(banks_talked) > 1
                      else f"{banks_talked[0]}-only" if banks_talked else "no-bank"),
            "evidence_ids": [p["id"] for p in posts],
            "registry": {
                "tier": r.get("tier"),
                "market": r.get("market"),
                "language": r.get("language"),
                "relationship_status": r.get(
                    "relationship_status", "observed — not contacted"),
                "followers": r.get("followers"),  # null until verified
                "compliance_flags": r.get("compliance_flags", [
                    "MAS advertising/disclosure review required before any paid engagement"]),
                "notes": r.get("notes", ""),
            },
        })
    authors.sort(key=lambda a: (-a["posts"], a["author"].lower()))

    non_bank = [a for a in authors if a["author_type"] != "bank-official"]
    creators = [a for a in authors
                if a["author_type"] in ("creator-influencer", "community")]

    # competitor voice map (non-bank voices only)
    voice_map = {}
    for label in ("OCBC-only", "DBS-only", "UOB-only", "multi-bank"):
        group = [a for a in non_bank if a["voice"] == label]
        voice_map[label] = {
            "authors": len(group),
            "active_authors": sum(1 for a in group if a["active"]),
            "posts": sum(a["posts"] for a in group),
            "names": [a["author"] for a in group],
            "evidence_ids": [i for a in group for i in a["evidence_ids"]],
        }

    # sentiment asymmetry: same voice, materially different tone per bank
    asymmetry = []
    for a in non_bank:
        single = [p for p in by_author[a["key"]] if len(p["bank"]) == 1]
        vals = {b: _mean([p["sentiment"]["score"] for p in single
                           if p["bank"] == [b]]) for b in BANKS}
        vals = {b: v for b, v in vals.items() if v is not None}
        if len(vals) >= 2:
            spread = round(max(vals.values()) - min(vals.values()), 3)
            if spread >= 0.25:
                asymmetry.append({"author": a["author"], "spread": spread,
                                  "bank_sentiment": vals,
                                  "bank_counts": a["bank_counts"],
                                  "evidence_ids": a["evidence_ids"]})
    asymmetry.sort(key=lambda x: -x["spread"])

    # winnable (inferred): active creator/community, wealth-topic posts,
    # not competitor-exclusive (talks OCBC, or multi-bank incl. OCBC)
    winnable = [a for a in non_bank if a["active"] and a["wealth_posts"] > 0
                and a["bank_counts"]["OCBC"] > 0
                and a["author_type"] != "unknown"]
    active_ocbc_creators = [a for a in creators if a["active"]
                            and a["bank_counts"]["OCBC"] > 0]
    competitor_exclusive = [a for a in creators if a["active"]
                            and a["voice"] in ("DBS-only", "UOB-only")]

    by_platform = Counter(p["source"] for p in social)
    return {
        "as_of": AS_OF.isoformat(),
        "active_days": ACTIVE_DAYS,
        "social_posts": len(social),
        "authors_total": len(authors),
        "by_platform": dict(by_platform),
        "by_type": dict(Counter(a["author_type"] for a in authors)),
        "engagement_bearing_posts": sum(1 for p in social if p.get("engagement")),
        "authors": authors,
        "voice_map": voice_map,
        "asymmetry": asymmetry,
        "winnable": [a["key"] for a in winnable],
        "active_ocbc_creators": [a["key"] for a in active_ocbc_creators],
        "competitor_exclusive_active": [a["key"] for a in competitor_exclusive],
        "winnable_logic": (
            "Inferred: non-bank voice (creator/community/media), posted within "
            f"{ACTIVE_DAYS} days of {AS_OF.isoformat()}, at least one wealth-topic "
            "post (wealth-products topic or premier-banking/wealth-investment "
            "product tag), and already talks about OCBC (not competitor-"
            "exclusive in this feed). A shortlist for human review, not a "
            "recommendation to engage — compliance review first."),
        "coverage": {
            "covered": sorted(by_platform),
            "not_covered": ["X", "LinkedIn", "TikTok", "RedNote （小红书）", "WeChat"],
            "note": ("Social search is ranked/relevance-filtered, not exhaustive; "
                     "excerpts from search are summaries unless verbatim captions "
                     "were returned. Engagement shown only where genuinely "
                     "collected; abbreviated counts stored as null. No follower/"
                     "reach figures are collected — registry followers stay null "
                     "until owner-supplied and verified. Author-type is "
                     "rule-based inference with basis shown; owner can override "
                     "in config/influencers.json."),
        },
        "compliance_note": registry.get("compliance_note", ""),
    }
