#!/usr/bin/env python3
"""Phase C derived data: effectiveness scorecard (UPGRADE.md module 3d).

Honesty rules: marketing CONTRIBUTION is not ownership of Business
acquisition targets. Public-feed numbers are labelled PROXY with basis and
limits, and every proxy drills to cited items. Internal metrics (qualified
leads, budget actuals, CX outcomes) ship as explicit empty states stating
the exact data requirement until an owner-supplied aggregate extract is
provided and validated. No client PII ever: the extract contract accepts
aggregates only and the validator rejects PII-shaped fields. Competitor
spend is never estimated.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]

# ---------------------------------------------------------------- extract --
# Aggregate-only CRM/marketing extract contract (UPGRADE.md §4.4). One row =
# one campaign x market x period aggregate. No row may identify a client.
EXTRACT_FIELDS = {
    "period":        {"type": "period", "required": True,
                      "definition": "Reporting month, YYYY-MM"},
    "campaign_id":   {"type": "string", "required": True,
                      "definition": "Initiative/campaign id (matches config/calendar.json initiatives[].id where possible)"},
    "market":        {"type": "market", "required": True,
                      "definition": "Source market code (SG/HK/TW/MY/ID/CN/other) — must be Compliance-approved for activity"},
    "audience_segment": {"type": "string", "required": True,
                      "definition": "Eligible priority audience segment label (aggregate segment, never a person)"},
    "funnel_stage":  {"type": "stage", "required": True,
                      "definition": "acquisition|onboarding|activation|engagement|deepening|retention"},
    "attribution":   {"type": "attribution", "required": True,
                      "definition": "sourced (first-touch marketing) | influenced (assisted within window)"},
    "qualified_leads": {"type": "count", "required": False,
                      "definition": "Marketing-qualified leads in period (aggregate count)"},
    "onboarded":     {"type": "count", "required": False,
                      "definition": "Leads/clients onboarded in period (aggregate count)"},
    "activated":     {"type": "count", "required": False,
                      "definition": "Clients activated (first qualifying activity) in period"},
    "engaged":       {"type": "count", "required": False,
                      "definition": "Eligible audience members engaged (campaign/content) in period"},
    "audience_size": {"type": "count", "required": False,
                      "definition": "Eligible priority audience size (denominator for engagement rate)"},
    "event_invited": {"type": "count", "required": False,
                      "definition": "Event guests invited (aggregate count only, no guest list)"},
    "event_attended": {"type": "count", "required": False,
                      "definition": "Event guests attended (aggregate count only)"},
    "follow_up_completed": {"type": "count", "required": False,
                      "definition": "RM follow-ups completed within agreed window"},
    "follow_up_due": {"type": "count", "required": False,
                      "definition": "RM follow-ups due in period"},
    "spend_actual_sgd": {"type": "money", "required": False,
                      "definition": "Actual marketing spend for the row, SGD (owner/finance supplied)"},
}
MARKETS = {"SG", "HK", "TW", "MY", "ID", "CN", "other"}
STAGES = {"acquisition", "onboarding", "activation", "engagement",
          "deepening", "retention"}
ATTRIBUTIONS = {"sourced", "influenced"}
# Field names that would identify a person — rejected outright, aggregates only.
PII_FIELD_RE = re.compile(
    r"(client|customer|guest|lead|user|person|rm)[_\- ]?(id|name|email|phone|"
    r"mobile|nric|passport|account)|(^|[_\- ])(email|phone|mobile|nric|"
    r"passport|dob|date_of_birth|address|full_name|first_name|last_name|"
    r"account)($|[_\- ])",
    re.IGNORECASE)


def _coerce_count(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if v >= 0 else None
    if isinstance(v, float) and v.is_integer() and v >= 0:
        return int(v)
    if isinstance(v, str) and re.fullmatch(r"\d+", v.strip()):
        return int(v)
    return None


def _coerce_money(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if v >= 0 else None
    if isinstance(v, str) and re.fullmatch(r"\d+(\.\d+)?", v.strip()):
        return float(v)
    return None


def validate_extract(rows):
    """Return (errors, warnings). Errors block use; warnings flag thin data."""
    errors, warnings = [], []
    if not isinstance(rows, list) or not rows:
        return ["extract must be a non-empty list of aggregate rows"], warnings
    seen = set()
    for n, row in enumerate(rows, 1):
        where = f"row {n}"
        if not isinstance(row, dict):
            errors.append(f"{where}: not an object")
            continue
        for key in row:
            if PII_FIELD_RE.search(str(key)):
                errors.append(f"{where}: field '{key}' looks like client PII — "
                              "aggregates only, no person-level fields")
            elif key not in EXTRACT_FIELDS:
                errors.append(f"{where}: unknown field '{key}' "
                              f"(contract fields: {', '.join(EXTRACT_FIELDS)})")
        for field, spec in EXTRACT_FIELDS.items():
            v = row.get(field)
            if v is None or v == "":
                if spec["required"]:
                    errors.append(f"{where}: required field '{field}' missing")
                continue
            t = spec["type"]
            if t == "period" and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(v)):
                errors.append(f"{where}: period '{v}' is not YYYY-MM")
            elif t == "market" and str(v) not in MARKETS:
                errors.append(f"{where}: market '{v}' not in {sorted(MARKETS)}")
            elif t == "stage" and str(v) not in STAGES:
                errors.append(f"{where}: funnel_stage '{v}' not in {sorted(STAGES)}")
            elif t == "attribution" and str(v) not in ATTRIBUTIONS:
                errors.append(f"{where}: attribution '{v}' must be sourced|influenced")
            elif t == "count" and _coerce_count(v) is None:
                errors.append(f"{where}: '{field}' must be a non-negative integer count, got {v!r}")
            elif t == "money" and _coerce_money(v) is None:
                errors.append(f"{where}: '{field}' must be a non-negative number, got {v!r}")
        key = tuple(str(row.get(k)) for k in
                    ("period", "campaign_id", "market", "audience_segment",
                     "funnel_stage", "attribution"))
        if key in seen:
            errors.append(f"{where}: duplicate aggregate key {key} — "
                          "pre-aggregate before supplying")
        seen.add(key)
        # Internal consistency (warnings, not blocks: definitions may differ)
        ql, ob = _coerce_count(row.get("qualified_leads")), _coerce_count(row.get("onboarded"))
        if ql is not None and ob is not None and ob > ql:
            warnings.append(f"{where}: onboarded ({ob}) > qualified_leads ({ql}) — "
                            "check definitions/cohort timing")
        inv, att = _coerce_count(row.get("event_invited")), _coerce_count(row.get("event_attended"))
        if inv is not None and att is not None and att > inv:
            warnings.append(f"{where}: event_attended ({att}) > event_invited ({inv})")
    return errors, warnings


def load_extract(path):
    """Load a .json (list, or {rows:[...]}) or .csv extract. Returns rows."""
    p = Path(path)
    if p.suffix.lower() == ".csv":
        with p.open(newline="", encoding="utf-8-sig") as f:
            return [dict(r) for r in csv.DictReader(f)]
    data = json.loads(p.read_text(encoding="utf-8"))
    return data["rows"] if isinstance(data, dict) else data


def _sum(rows, field):
    vals = [_coerce_count(r.get(field)) for r in rows]
    vals = [v for v in vals if v is not None]
    return sum(vals) if vals else None


def contribution_metrics(rows):
    """Contribution (not ownership) metrics from a validated extract."""
    def block(sub):
        ql, ob, ac = (_sum(sub, "qualified_leads"), _sum(sub, "onboarded"),
                      _sum(sub, "activated"))
        eng, aud = _sum(sub, "engaged"), _sum(sub, "audience_size")
        inv, att = _sum(sub, "event_invited"), _sum(sub, "event_attended")
        fuc, fud = _sum(sub, "follow_up_completed"), _sum(sub, "follow_up_due")
        spend_vals = [x for x in (_coerce_money(r.get("spend_actual_sgd"))
                                  for r in sub) if x is not None]
        spend = sum(spend_vals) if spend_vals else None
        rate = lambda a, b: round(a / b, 4) if a is not None and b else None
        return {
            "rows": len(sub), "qualified_leads": ql, "onboarded": ob,
            "activated": ac,
            "lead_to_onboarded_rate": rate(ob, ql),
            "onboarded_to_activated_rate": rate(ac, ob),
            "engaged": eng, "audience_size": aud,
            "engagement_rate_eligible": rate(eng, aud),
            "event_invited": inv, "event_attended": att,
            "event_attendance_rate": rate(att, inv),
            "follow_up_completion_rate": rate(fuc, fud),
            "spend_actual_sgd": spend,
            "cost_per_qualified_lead_sgd": (round(spend / ql, 2)
                                            if spend is not None and ql else None),
        }
    by = lambda key: {k: block([r for r in rows if str(r.get(key)) == k])
                      for k in sorted({str(r.get(key)) for r in rows})}
    return {
        "total": block(rows),
        "by_attribution": by("attribution"),
        "by_market": by("market"),
        "by_funnel_stage": by("funnel_stage"),
        "by_campaign": by("campaign_id"),
        "periods": sorted({str(r.get("period")) for r in rows}),
        "guardrail": ("Marketing contribution only: 'sourced' = first-touch "
                      "marketing, 'influenced' = assisted within the agreed "
                      "window. Business owns acquisition targets; these "
                      "figures must not be reported as target ownership. "
                      "Sourced + influenced must never be summed into one "
                      "lead number without stating the overlap policy."),
    }


# ----------------------------------------------------------------- proxies --
def _mean(items):
    return round(sum(i["sentiment"]["score"] for i in items) / len(items), 3) \
        if items else None


def _ids(items, limit=100):
    return [i["id"] for i in sorted(items, key=lambda x: x["date"],
                                    reverse=True)[:limit]]


def proxies(items, phase_a, phase_b):
    bank_items = {b: [i for i in items if b in i.get("bank", [])] for b in BANKS}
    tagged = sum(len(v) for v in bank_items.values())
    positives = {b: [i for i in v if i["sentiment"]["label"] == "positive"]
                 for b, v in bank_items.items()}
    pos_total = sum(len(v) for v in positives.values())

    sov_efficiency = [{
        "bank": b, "n": len(bank_items[b]),
        "sov_pct": round(len(bank_items[b]) / tagged * 100, 1) if tagged else None,
        "mean_sentiment": _mean(bank_items[b]),
        "product_service_mean": _mean([i for i in bank_items[b]
                                       if i["sentiment"]["dimension"] == "product-service"]),
        "positive_rate_pct": round(len(positives[b]) / len(bank_items[b]) * 100, 1)
                             if bank_items[b] else None,
        "positive_voice_share_pct": round(len(positives[b]) / pos_total * 100, 1)
                                    if pos_total else None,
        "evidence_ids": _ids(bank_items[b]),
    } for b in BANKS]

    months = sorted({i["date"][:7] for i in items})
    wealth_trend = []
    for m in months:
        row = {"month": m}
        total = 0
        for b in BANKS:
            n = sum(1 for i in bank_items[b]
                    if i["date"].startswith(m) and "wealth-products" in i.get("topics", []))
            row[b] = n
            total += n
        row["total"] = total
        row["ocbc_share_pct"] = round(row["OCBC"] / total * 100, 1) if total else None
        row["evidence_ids"] = _ids([i for i in items if i["date"].startswith(m)
                                    and "wealth-products" in i.get("topics", [])
                                    and i.get("bank")])
        wealth_trend.append(row)

    campaigns = []
    for c in phase_a["campaigns"]:
        ev = [i for i in items if i["id"] in set(c["evidence_ids"])]
        campaigns.append({
            "bank": c["bank"], "theme": c["theme"], "n": c["n"],
            "mean_sentiment": c["mean_sentiment"],
            "social_n": c["types"].get("social", 0),
            "engagement_bearing_n": sum(1 for i in ev if i.get("engagement")),
            "from": c["from"], "to": c["to"], "evidence_ids": c["evidence_ids"],
        })
    campaigns.sort(key=lambda c: -c["n"])

    scams = [i for i in items if "scams-security" in i.get("topics", [])]
    protection = [{
        "bank": b,
        "n": sum(1 for i in scams if b in i.get("bank", [])),
        "mean_sentiment": _mean([i for i in scams if b in i.get("bank", [])]),
        "evidence_ids": _ids([i for i in scams if b in i.get("bank", [])]),
    } for b in BANKS]

    known = [i for i in items if i.get("market") not in (None, "unknown")]
    zh = [i for i in items if i.get("language") == "zh"]
    coverage = {
        "items": len(items),
        "market_known_pct": round(len(known) / len(items) * 100, 1) if items else None,
        "zh_n": len(zh),
        "zh_share_pct": round(len(zh) / len(items) * 100, 1) if items else None,
        "markets_present": sorted({i["market"] for i in known}),
        "ocbc_by_market": {m: sum(1 for i in known if i["market"] == m
                                  and "OCBC" in i.get("bank", []))
                           for m in sorted({i["market"] for i in known})},
        "evidence_ids": _ids(zh),
    }

    # Competitor-response lag: competitor campaign-cluster start vs first
    # OCBC cluster of the same theme (Phase A inferred clusters). Absence in
    # feed is stated as such, never as proof OCBC did not respond.
    ocbc_clusters = {c["theme"]: c for c in phase_a["campaigns"]
                     if c["bank"] == "OCBC"}
    response_lag = []
    for c in phase_a["campaigns"]:
        if c["bank"] == "OCBC":
            continue
        oc = ocbc_clusters.get(c["theme"])
        if oc is None:
            status, lag = "no matching OCBC cluster in feed", None
        else:
            lag = (date.fromisoformat(oc["from"])
                   - date.fromisoformat(c["from"])).days
            status = ("OCBC cluster started earlier/concurrently" if lag <= 0
                      else "OCBC cluster started later in feed")
        response_lag.append({
            "competitor": c["bank"], "theme": c["theme"],
            "competitor_from": c["from"], "competitor_n": c["n"],
            "ocbc_from": oc["from"] if oc else None,
            "ocbc_n": oc["n"] if oc else 0,
            "lag_days": lag, "status": status,
            "evidence_ids": c["evidence_ids"][:20] +
                            (oc["evidence_ids"][:20] if oc else []),
        })
    response_lag.sort(key=lambda r: (r["lag_days"] is not None,
                                     -(r["lag_days"] or 0)))

    events = phase_b["events"]
    whitespace = [{
        "category": g["category"], "ocbc": g["ocbc"],
        "competitors": g["competitors"], "basis": g["basis"],
        "evidence_ids": next((r["banks"]["DBS"]["evidence_ids"] +
                              r["banks"]["UOB"]["evidence_ids"]
                              for r in events["matrix"]
                              if r["category"] == g["category"]), []),
    } for g in events["gaps"]]

    return {
        "sov_sentiment_efficiency": {
            "rows": sov_efficiency,
            "basis": "Share of bank-tagged coverage vs mean lexicon sentiment "
                     "and share of all positive bank-tagged items.",
            "limits": "Coverage is not spend, reach or leads; lexicon "
                      "sentiment is directional. Efficiency here means "
                      "favourable coverage per unit of voice, nothing more."},
        "wealth_voice_gap_trend": {
            "rows": wealth_trend,
            "basis": "Monthly wealth-products topic items per bank; first "
                     "and last months are partial windows.",
            "limits": "Topic tagging is keyword-based; volume ≠ proposition "
                      "quality or client demand."},
        "campaign_cluster_engagement": {
            "rows": campaigns[:10],
            "basis": "Phase A inferred bank × theme clusters: volume, mean "
                     "sentiment, social share, items carrying genuine "
                     "engagement data.",
            "limits": "Clusters are inferred from coverage, not a campaign "
                      "registry; engagement exists on few items and is "
                      "never estimated."},
        "protection_ownership": {
            "rows": protection, "topic_n": len(scams),
            "topic_mean": _mean(scams),
            "basis": "Scams-security topic volume/sentiment per bank.",
            "limits": "Small n; low volume + negative mean = nobody owns "
                      "'we protect your money' in this feed (inferred)."},
        "market_language_coverage": {
            **coverage,
            "basis": "Inferred market (Phase B) and detected language "
                     "coverage of the collected feed.",
            "limits": "Coverage of collection, not of the market; SG "
                      "Chinese remains thin via current sources."},
        "competitor_response_lag": {
            "rows": response_lag,
            "basis": "Competitor inferred cluster start vs first OCBC "
                     "cluster of same theme in feed.",
            "limits": "Cluster starts are coverage artefacts; 'no matching "
                      "OCBC cluster in feed' is not proof of no response."},
        "events_whitespace": {
            "rows": whitespace,
            "basis": "Phase B events/partnerships inferred tagging gaps.",
            "limits": "Premium events barely surface in news titles; "
                      "absence in feed ≠ absence in market."},
    }


# ------------------------------------------------------- framework / config --
def load_json(path, default):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


MEASURE_GROUPS = [
    {"id": "contribution", "title": "A · Contribution to qualified leads, "
     "activity, engagement & deepening",
     "jd": "Marketing contribution to qualified leads, client activity, "
           "engagement and relationship deepening — without assuming "
           "ownership of Business acquisition targets."},
    {"id": "engagement", "title": "B · Campaign & content engagement among "
     "eligible priority audiences",
     "jd": "Campaign and content engagement among eligible priority audiences."},
    {"id": "experience", "title": "C · Client-experience quality, "
     "participation, follow-up & relationship outcomes",
     "jd": "Client-experience, quality of participation, follow-up and "
           "relationship outcomes."},
    {"id": "effectiveness", "title": "D · Marketing effectiveness, budget "
     "discipline & compliant delivery",
     "jd": "Marketing effectiveness, budget discipline and compliant delivery."},
]

# status: proxy-live (feed proxy now) | empty (needs internal data)
MEASURES = [
    {"group": "contribution", "name": "Marketing-sourced qualified leads",
     "definition": "Qualified leads whose first touch is a marketing campaign/content journey, per attribution window.",
     "formula": "Σ qualified_leads where attribution=sourced",
     "source": "CRM extract (aggregate)", "owner": "Marketing ops + CRM owner",
     "cadence": "Monthly", "status": "empty",
     "requirement": "Aggregate extract per contract (period, campaign_id, market, audience_segment, funnel_stage, attribution, qualified_leads).",
     "proxy": "wealth_voice_gap_trend"},
    {"group": "contribution", "name": "Marketing-influenced qualified leads",
     "definition": "Qualified leads assisted by marketing within the window (not first touch). Reported beside sourced, never silently summed.",
     "formula": "Σ qualified_leads where attribution=influenced",
     "source": "CRM extract (aggregate)", "owner": "Marketing ops + CRM owner",
     "cadence": "Monthly", "status": "empty",
     "requirement": "Same extract, attribution=influenced rows; overlap policy agreed with Business.",
     "proxy": None},
    {"group": "contribution", "name": "Lead → onboarded → activated conversion",
     "definition": "Share of marketing-contributed qualified leads reaching onboarding and first qualifying activity.",
     "formula": "onboarded ÷ qualified_leads; activated ÷ onboarded",
     "source": "CRM extract (aggregate)", "owner": "Marketing ops + Business",
     "cadence": "Monthly", "status": "empty",
     "requirement": "Extract fields qualified_leads, onboarded, activated by campaign/market.",
     "proxy": None},
    {"group": "contribution", "name": "Relationship deepening signals",
     "definition": "Existing-client engagement/deepening activity touched by marketing journeys (aggregate).",
     "formula": "Σ engaged where funnel_stage in (deepening, retention)",
     "source": "CRM extract (aggregate)", "owner": "Marketing ops",
     "cadence": "Monthly", "status": "empty",
     "requirement": "Extract rows with funnel_stage=deepening/retention and engaged counts.",
     "proxy": "campaign_cluster_engagement"},
    {"group": "engagement", "name": "Engagement rate among eligible priority audience",
     "definition": "Engaged eligible audience ÷ eligible audience size, per campaign/market/segment.",
     "formula": "engaged ÷ audience_size",
     "source": "Marketing automation / owned-channel analytics (aggregate)",
     "owner": "Campaign managers", "cadence": "Per campaign + monthly",
     "status": "empty",
     "requirement": "Extract fields engaged + audience_size by audience_segment; owned-channel exports.",
     "proxy": "campaign_cluster_engagement"},
    {"group": "engagement", "name": "Share of voice vs sentiment efficiency (PROXY)",
     "definition": "Favourable coverage earned per unit of voice vs DBS/UOB.",
     "formula": "Positive-voice share vs SOV; product/service mean sentiment",
     "source": "Public feed (this monitor)", "owner": "Head of IW Marketing",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "sov_sentiment_efficiency"},
    {"group": "engagement", "name": "Wealth voice gap trend (PROXY)",
     "definition": "OCBC share of wealth-products coverage by month vs competitors.",
     "formula": "OCBC wealth items ÷ all-bank wealth items, monthly",
     "source": "Public feed (this monitor)", "owner": "Head of IW Marketing",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "wealth_voice_gap_trend"},
    {"group": "engagement", "name": "Protection-topic ownership (PROXY)",
     "definition": "Who owns 'we protect your money' in scams/security coverage.",
     "formula": "Topic volume + mean sentiment per bank",
     "source": "Public feed (this monitor)", "owner": "Content strategy",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "protection_ownership"},
    {"group": "engagement", "name": "Market & language coverage (PROXY)",
     "definition": "Feed coverage depth by inferred source market and language — can we even see each market?",
     "formula": "% items market-known; 中文 share; OCBC items per market",
     "source": "Public feed (this monitor)", "owner": "Head of IW Marketing",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "market_language_coverage"},
    {"group": "experience", "name": "Event attendance quality & participation",
     "definition": "Attendance rate and share of attendees in target priority segments, per experience.",
     "formula": "event_attended ÷ event_invited; priority-segment share (registry)",
     "source": "Events registry + extract (aggregate counts only)",
     "owner": "Client experiences lead", "cadence": "Per event + quarterly",
     "status": "empty",
     "requirement": "config/events.json scorecards filled by owner and/or extract event_invited/event_attended. No guest PII.",
     "proxy": "events_whitespace"},
    {"group": "experience", "name": "Post-event follow-up completion",
     "definition": "RM follow-ups completed within agreed window ÷ due.",
     "formula": "follow_up_completed ÷ follow_up_due",
     "source": "CRM extract (aggregate)", "owner": "Frontline + Marketing",
     "cadence": "Per event + monthly", "status": "empty",
     "requirement": "Extract fields follow_up_completed, follow_up_due by campaign_id.",
     "proxy": None},
    {"group": "experience", "name": "Events & partnerships whitespace (PROXY)",
     "definition": "Categories where competitors are visibly active and OCBC is absent/thin in feed.",
     "formula": "Bank × category tagged items (inferred)",
     "source": "Public feed (this monitor)", "owner": "Client experiences lead",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "events_whitespace"},
    {"group": "effectiveness", "name": "Budget discipline: planned vs actual",
     "definition": "Spend vs plan per initiative/market/channel; variance explained, not hidden.",
     "formula": "actual ÷ planned; variance SGD + %",
     "source": "Finance actuals + config/scorecard.json plan",
     "owner": "Head of IW Marketing + Finance", "cadence": "Monthly",
     "status": "empty",
     "requirement": "Owner-entered planned budget per initiative and finance actuals (or extract spend_actual_sgd). Competitor spend never estimated.",
     "proxy": None},
    {"group": "effectiveness", "name": "Cost per qualified lead (contribution)",
     "definition": "Marketing spend per marketing-contributed qualified lead, by attribution tier.",
     "formula": "spend_actual_sgd ÷ qualified_leads (per tier)",
     "source": "Extract (aggregate)", "owner": "Marketing ops + Finance",
     "cadence": "Monthly", "status": "empty",
     "requirement": "Extract rows carrying both spend_actual_sgd and qualified_leads.",
     "proxy": None},
    {"group": "effectiveness", "name": "Competitor-response lag (PROXY)",
     "definition": "Days from competitor campaign-cluster start to OCBC same-theme cluster start in feed.",
     "formula": "OCBC cluster from-date − competitor cluster from-date",
     "source": "Public feed (this monitor)", "owner": "Campaign managers",
     "cadence": "Each collection", "status": "proxy-live",
     "requirement": "None — computed from cited feed; labelled proxy.",
     "proxy": "competitor_response_lag"},
    {"group": "effectiveness", "name": "Compliant delivery rate",
     "definition": "Initiatives with completed governance checklist + recorded approval before launch ÷ initiatives launched.",
     "formula": "approved-with-checklist ÷ total initiatives",
     "source": "config/governance.json + calendar registry",
     "owner": "Head of IW Marketing + Compliance", "cadence": "Per initiative + quarterly",
     "status": "empty",
     "requirement": "Real approved-market matrix from Compliance + approvals_log entries; today template/EXAMPLE only, so rate is not computable — shown as tracker counts, not a fake %.",
     "proxy": None},
]


def compliance_tracker(governance, calendar, rm_kit):
    initiatives = calendar.get("initiatives", [])
    approvals = governance.get("approvals_log", [])
    real_approvals = [a for a in approvals if not str(a.get("status", ""))
                      .startswith("example")]
    return {
        "matrix_status": ("template — EXAMPLE markets only; awaiting "
                          "Compliance-approved source-market list"
                          if all(m.get("example") for m in governance.get("markets", []))
                          else "owner-supplied markets present"),
        "markets_in_matrix": len(governance.get("markets", [])),
        "initiatives_total": len(initiatives),
        "initiatives_example": sum(1 for i in initiatives if i.get("example")),
        "initiative_approval_status": dict(Counter(
            i.get("approval_status", "unknown") for i in initiatives)),
        "approvals_recorded": len(real_approvals),
        "approvals_example_only": len(approvals) - len(real_approvals),
        "rm_kit_status": dict(Counter(
            e.get("approval_status", "unknown")
            for e in rm_kit.get("entries", []))),
        "checklist_items": len(governance.get("checklist", [])),
        "compliant_delivery_rate": None,
        "note": ("Rate intentionally not computed while matrix/initiatives "
                 "are template/EXAMPLE — a % would be fabricated. Counts "
                 "above are the honest tracker until Compliance input lands."),
    }


def budget_scaffold(calendar, scorecard_cfg, sov_rows):
    plan = {r.get("initiative_id"): r
            for r in scorecard_cfg.get("budget", [])}
    rows = []
    for init in calendar.get("initiatives", []):
        p = plan.get(init.get("id"), {})
        planned = p.get("planned_sgd", init.get("budget_sgd"))
        actual = p.get("actual_sgd")
        rows.append({
            "initiative_id": init.get("id"), "name": init.get("name"),
            "example": bool(init.get("example")),
            "planned_sgd": planned, "actual_sgd": actual,
            "variance_pct": (round((actual - planned) / planned * 100, 1)
                             if planned and actual is not None else None),
        })
    return {
        "rows": rows,
        "planned_known": sum(1 for r in rows if r["planned_sgd"] is not None),
        "actual_known": sum(1 for r in rows if r["actual_sgd"] is not None),
        "sov_outcome": sov_rows,
        "note": ("Empty until owner supplies planned budget (config/"
                 "scorecard.json) and finance actuals. Share-of-voice "
                 "outcome shown from feed; competitor spend is never "
                 "estimated, so spend-vs-attention efficiency vs "
                 "competitors is not claimed."),
    }


def build_phase_c(items, phase_a=None, phase_b=None):
    if phase_a is None:
        from phase_a import build_phase_a
        phase_a = build_phase_a(items)
    if phase_b is None:
        from phase_b import build_phase_b
        phase_b = build_phase_b(items)
    cfg = load_json(ROOT / "config/scorecard.json", {})
    governance = load_json(ROOT / "config/governance.json", {})
    calendar = load_json(ROOT / "config/calendar.json", {})
    rm_kit = load_json(ROOT / "config/rm-kit.json", {})
    px = proxies(items, phase_a, phase_b)

    # Real extract: only if owner configured a path. Example extract is
    # computed separately and labelled — never merged into real values.
    real = {"status": "empty", "metrics": None,
            "requirement": "Set extract_path in config/scorecard.json to an "
                           "owner-supplied aggregate extract (JSON/CSV per "
                           "contract) and validate with "
                           "scripts/validate_extract.py. Until then all "
                           "lead/budget/CX measures are empty states."}
    extract_path = cfg.get("extract_path")
    if extract_path:
        rows = load_extract(ROOT / extract_path)
        errors, warnings = validate_extract(rows)
        real = {"status": "invalid" if errors else "loaded",
                "path": extract_path, "errors": errors, "warnings": warnings,
                "metrics": None if errors else contribution_metrics(rows)}
    example = None
    ex_path = ROOT / "config/scorecard-extract.example.json"
    if ex_path.exists():
        rows = load_extract(ex_path)
        errors, warnings = validate_extract(rows)
        example = {"label": "EXAMPLE extract — invented illustration of the "
                            "contract and maths; not OCBC data, never "
                            "merged into real measures",
                   "errors": errors, "warnings": warnings,
                   "metrics": None if errors else contribution_metrics(rows)}

    return {
        "attribution": {
            "window_days": cfg.get("attribution_window_days", 30),
            "tiers": [
                {"tier": "sourced", "meaning": "First touch is marketing "
                 "(campaign/content journey). Strongest contribution claim."},
                {"tier": "influenced", "meaning": "Marketing assisted within "
                 "the attribution window. Reported beside sourced; overlap "
                 "policy must be agreed before any summing."},
                {"tier": "proxy", "meaning": "Public-feed indicators (voice, "
                 "sentiment, coverage). Directional only — never leads, "
                 "revenue or target attainment."},
            ],
            "guardrails": [
                "Business owns acquisition targets; marketing reports contribution, not ownership.",
                "Sourced + influenced are never summed without a stated overlap policy.",
                "Proxy numbers are labelled PROXY wherever they appear and drill to cited items.",
                "Aggregates only — no client PII in repo, extract or site, ever.",
                "Internal figures stay off this public site until hosting/gating is decided.",
            ],
        },
        "groups": MEASURE_GROUPS,
        "measures": MEASURES,
        "targets": cfg.get("targets", {}),
        "proxies": px,
        "compliance": compliance_tracker(governance, calendar, rm_kit),
        "budget": budget_scaffold(calendar, cfg,
                                  px["sov_sentiment_efficiency"]["rows"]),
        "extract_contract": {
            "fields": EXTRACT_FIELDS,
            "rules": [
                "One row = campaign × market × audience segment × funnel stage × attribution × period aggregate.",
                "Aggregates only; validator rejects PII-shaped fields and unknown fields.",
                "Markets must be Compliance-approved for activity (Governance matrix).",
                "Validate before use: python3 scripts/validate_extract.py <file.json|file.csv>",
            ],
        },
        "real_extract": real,
        "example_extract": example,
    }
