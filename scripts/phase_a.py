#!/usr/bin/env python3
"""Phase A derived data: funnel tagging, campaign detection, calendar rhythm,
governance checks and RM-kit evidence resolution.

Honesty rules (UPGRADE.md): funnel/campaign links are INFERRED from keywords,
tags and timing with the basis retained; governance ships as a template with
EXAMPLE rows only; budget/lead figures are never invented (null -> empty state).
"""
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]
FUNNEL = ["acquisition", "onboarding", "activation", "engagement", "deepening", "retention"]

# Keyword rules per funnel stage. A stage is applied only when a term genuinely
# matches title/excerpt/products; matched terms are kept as the basis.
FUNNEL_RULES = {
    "acquisition": ["new-to-bank", "new to bank", "sign-up", "sign up", "welcome bonus",
                    "member-get-member", "referral", "acquisition", "prospect",
                    "fresh funds", "transfer-in", "assets transfer"],
    "onboarding": ["onboarding", "open an account", "account opening", "salary credit",
                   "first deposit", "get started", "how to apply", "apply now"],
    "activation": ["activate", "first transaction", "first spend", "first investment",
                   "kickstart your investment", "start investing", "set up"],
    "engagement": ["cashback", "rewards", "travel treat", "promotion", "campaign",
                   "festive", "spend and get", "miles", "lifestyle", "event",
                   "forum", "conference", "talk", "insights"],
    "deepening": ["premier", "privilege", "treasures", "private client", "wealth",
                  "gold", "investment", "legacy", "family office", "advisory",
                  "portfolio", "vault"],
    "retention": ["scam", "protection", "secure call", "security", "outage",
                  "disruption", "complaint", "fee", "charges", "loyalty",
                  "retention", "seniors"],
}

CAMPAIGN_THEMES = {
    "travel": ["travel", "alipay", "weixin", "zero fx", "0 fx", "multi-currency", "miles", "overseas"],
    "cards-cashback": ["cashback", "credit card", "365", "one card", "visa infinite", "prvi"],
    "rates-deposits": ["360", "multiplier", "uob one", "fixed deposit", "time deposit", "savings", "rate"],
    "wealth-gold": ["gold", "premier", "privilege", "treasures", "private client", "wealth", "vault"],
    "protection": ["scam", "secure call", "protection", "fraud"],
    "digital-ai": ["ai ", "artificial intelligence", "tokenised", "tokenized", "digital", "app", "paylah"],
    "partnerships-events": ["partnership", "partner", "conference", "forum", "painting", "event", "sponsorship"],
    "festive-promo": ["festive", "promotion", "promo", "spend and get", "year-end", "cash rewards"],
}
# Governance content-type mapping per campaign theme (for matrix checks).
THEME_CONTENT_TYPE = {
    "travel": "product-promotion", "cards-cashback": "product-promotion",
    "rates-deposits": "rates-deposit", "wealth-gold": "wealth-advice-education",
    "protection": "wealth-advice-education", "digital-ai": "brand",
    "partnerships-events": "event-invitation", "festive-promo": "product-promotion",
}
TYPE_CHANNEL = {"social": "social", "press-release": "owned-web", "news": "paid-media",
                "review": "owned-web", "forum": "social"}


def _text(item):
    return (item.get("title", "") + " " + item.get("excerpt", "") + " "
            + " ".join(item.get("products", []))).lower()


def funnel_tags(item):
    """Return [{stage, basis:[terms]}] — inferred, basis shown in UI."""
    t = _text(item)
    out = []
    for stage in FUNNEL:
        hits = [kw for kw in FUNNEL_RULES[stage] if kw in t]
        if hits:
            out.append({"stage": stage, "basis": hits[:4], "inferred": True})
    return out


def detect_campaigns(items):
    """Cluster campaign-ish items by bank x theme. Inferred clusters."""
    clusters = defaultdict(list)
    for i in items:
        t = _text(i)
        is_campaign = "campaigns-brand" in i.get("topics", []) or any(
            kw in t for kw in ["launch", "promotion", "campaign", "cashback", "treat"])
        if not is_campaign:
            continue
        for theme, kws in CAMPAIGN_THEMES.items():
            hits = [kw for kw in kws if kw in t]
            if not hits:
                continue
            for bank in i.get("bank", []):
                clusters[(bank, theme)].append((i, hits))
    out = []
    for (bank, theme), rows in sorted(clusters.items()):
        if len(rows) < 2:
            continue
        its = sorted({r[0]["id"]: r[0] for r in rows}.values(), key=lambda x: x["date"])
        out.append({
            "bank": bank, "theme": theme, "inferred": True,
            "basis": "campaigns-brand topic or launch/promo keywords + theme keywords; "
                     "clustered by bank × theme (not a verified campaign registry)",
            "n": len(its), "from": its[0]["date"], "to": its[-1]["date"],
            "mean_sentiment": round(sum(x["sentiment"]["score"] for x in its) / len(its), 3),
            "channels": dict(Counter(TYPE_CHANNEL.get(x["type"], "owned-web") for x in its)),
            "types": dict(Counter(x["type"] for x in its)),
            "funnel_stages": dict(Counter(s["stage"] for x in its for s in funnel_tags(x))),
            "content_type": THEME_CONTENT_TYPE[theme],
            "evidence_ids": [x["id"] for x in its],
            "example_title": its[-1]["title"],
        })
    return sorted(out, key=lambda c: -c["n"])


def calendar_rhythm(items, year=2027):
    """Competitor activity rhythm from feed + forward months for `year`.

    Only Sep-Dec have feed history; other months are explicitly 'no feed
    history in this dataset' — seasonality is NOT extrapolated.
    """
    by_month = defaultdict(list)
    for i in items:
        by_month[i["date"][:7]].append(i)
    weekly = defaultdict(list)
    for i in items:
        d = date.fromisoformat(i["date"])
        monday = date.fromordinal(d.toordinal() - d.weekday())
        weekly[monday.isoformat()].append(i)
    spikes = []
    for wk, its in sorted(weekly.items()):
        topics = Counter(t for x in its for t in x["topics"])
        spikes.append({"week_of": wk, "n": len(its),
                       "mean_sentiment": round(sum(x["sentiment"]["score"] for x in its) / len(its), 3),
                       "top_topics": topics.most_common(3),
                       "banks": dict(Counter(b for x in its for b in x["bank"])),
                       "evidence_ids": [x["id"] for x in its]})
    spikes_sorted = sorted(spikes, key=lambda s: -s["n"])
    months = []
    for m in range(1, 13):
        key = f"{year}-{m:02d}"
        hist = by_month.get(f"2026-{m:02d}", [])
        months.append({
            "month": key, "quarter": f"Q{(m - 1) // 3 + 1}",
            "history_items": len(hist),
            "history_note": (f"{len(hist)} feed items in 2026-{m:02d} (partial window)"
                             if hist else "No feed history for this month in this dataset — do not extrapolate seasonality."),
            "history_banks": dict(Counter(b for x in hist for b in x["bank"])),
            "history_topics": Counter(t for x in hist for t in x["topics"]).most_common(3),
            "evidence_ids": [x["id"] for x in hist],
        })
    return {"weekly": spikes, "spike_weeks": spikes_sorted[:4], "months": months,
            "history_window": [min(by_month), max(by_month)] if by_month else []}


def governance_check(governance, campaigns):
    """Check competitor activity types against the (template) matrix.

    With only EXAMPLE rows, every check flags 'would need approval'.
    """
    checks = []
    for c in campaigns:
        for channel in c["channels"]:
            statuses = []
            for mk in governance.get("markets", []):
                rule = (mk.get("rules", {}).get(channel, {}) or {}).get(c["content_type"])
                statuses.append({"market": mk["market"], "example": bool(mk.get("example")),
                                 "status": rule or "unknown"})
            checks.append({
                "bank": c["bank"], "theme": c["theme"], "channel": channel,
                "content_type": c["content_type"], "n": c["n"],
                "flag": "would-need-approval",
                "reason": "Matrix is a template with EXAMPLE rows only; no Compliance-approved "
                          "market/channel/content determination exists yet.",
                "example_statuses": statuses,
            })
    return checks


def _resolve_evidence(items, q, limit=12):
    out = []
    for i in items:
        if q.get("bank") and q["bank"] not in i.get("bank", []):
            continue
        if q.get("topic") and q["topic"] not in i.get("topics", []):
            continue
        if q.get("from") and i["date"] < q["from"]:
            continue
        if q.get("to") and i["date"] > q["to"]:
            continue
        kws = q.get("keywords") or []
        if kws and not any(k.lower() in _text(i) for k in kws):
            continue
        out.append(i)
    out.sort(key=lambda x: x["date"], reverse=True)
    return [x["id"] for x in out[:limit]], len(out)


def resolve_rm_kit(items, kit):
    entries = []
    for e in kit.get("entries", []):
        claims = []
        for c in e.get("claims", []):
            ids, total = _resolve_evidence(items, c.get("evidence", {}))
            claims.append({"claim": c["claim"], "evidence_ids": ids,
                           "evidence_total": total, "evidence_query": c.get("evidence", {}),
                           "cited": bool(ids)})
        entries.append({**e, "claims": claims})
    return entries


def load_json(path, default):
    p = ROOT / path
    return json.loads(p.read_text()) if p.exists() else default


def build_phase_a(items):
    governance = load_json("config/governance.json", {"markets": [], "channels": [], "content_types": []})
    calendar_cfg = load_json("config/calendar.json", {"year": 2027, "initiatives": []})
    kit = load_json("config/rm-kit.json", {"entries": []})
    campaigns = detect_campaigns(items)
    funnel_by_id = {i["id"]: funnel_tags(i) for i in items}
    funnel_counts = {s: sum(1 for v in funnel_by_id.values() if any(x["stage"] == s for x in v))
                     for s in FUNNEL}
    funnel_bank = {b: {s: sum(1 for i in items if b in i["bank"]
                              and any(x["stage"] == s for x in funnel_by_id[i["id"]]))
                       for s in FUNNEL} for b in BANKS}
    sov = {b: round(100 * sum(1 for i in items if b in i["bank"]) /
                    max(1, sum(1 for i in items for _ in i["bank"])), 1) for b in BANKS}
    initiatives = calendar_cfg.get("initiatives", [])
    budget_known = [x for x in initiatives if x.get("budget_sgd") is not None]
    return {
        "funnel_stages": FUNNEL, "funnel_by_id": {k: v for k, v in funnel_by_id.items() if v},
        "funnel_counts": funnel_counts, "funnel_bank": funnel_bank,
        "funnel_tagged": sum(1 for v in funnel_by_id.values() if v),
        "campaigns": campaigns,
        "calendar": {**calendar_rhythm(items, calendar_cfg.get("year", 2027)),
                     "config": calendar_cfg, "share_of_voice_pct": sov,
                     "budget_known_count": len(budget_known),
                     "budget_total_sgd": sum(x["budget_sgd"] for x in budget_known) if budget_known else None},
        "governance": governance,
        "governance_checks": governance_check(governance, campaigns),
        "rm_kit": {"owner_note": kit.get("owner_note", ""),
                   "entries": resolve_rm_kit(items, kit)},
    }
