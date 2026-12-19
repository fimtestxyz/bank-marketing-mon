#!/usr/bin/env python3
"""Phase 1 bridge layer: external signal -> internal action -> outcome,
proven on labelled MOCK data only (audit 2026-12-19, Phase 1).

Honesty rules (same as phase_c.py, stricter for the bridge):
- Every internal outcome here is SYNTHETIC. Rows carry data_class
  MOCK_SYNTHETIC (or MOCK_OUTCOME_REAL_SIGNAL where a mock outcome is
  joined to the real cited public signal). Mock figures must never be
  merged into real scorecard measures or presented as OCBC performance.
- Attribution tiers (sourced vs influenced) are reported side by side and
  never summed without a stated overlap policy.
- The signal/outcome join is descriptive context, NOT causal evidence:
  a competitor SOV spike in the same month as mock leads proves nothing.
- Governance is runtime, not template: PII-shape scanning at ingestion,
  consent/purpose + risk-tier metadata per dataset, an export gate that
  blocks high-impact exports without an approval record, and a
  hash-chained append-only audit log.
- Alerts are records/files only. Nothing is sent to Teams/email; no
  schedule is created (owner word required, UPGRADE.md 3g).
"""
import csv
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]
MOCK_LABEL = ("MOCK / SYNTHETIC — invented Phase 1 bridge data. Not OCBC "
              "data, not internal performance, never merge into real "
              "scorecard measures.")
PERIODS = ["2026-09", "2026-10", "2026-11", "2026-12"]
SEGMENTS = ["MOCK Premier prospects", "MOCK affluent existing clients"]
MARKETS = ["SG", "HK"]


def load_bridge_config(path=None):
    p = Path(path) if path else ROOT / "config" / "bridge.json"
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------- mock CRM extract --
# Deterministic synthetic aggregates conforming to the Phase C contract
# (docs/scorecard-extract-contract.md). Periods align with the real signal
# window so the attribution join has something real to join against.
_BASE = {  # campaign_id -> (leads, audience, spend) monthly SG sourced base
    "mock-wealth-hero": (140, 42000, 95000),
    "mock-premier-acq": (210, 26000, 240000),
    "mock-fd-retention": (90, 18000, 42000),
    "mock-savings-engagement": (120, 65000, 58000),
}


def generate_mock_extract(config):
    """Synthetic aggregate extract rows (contract fields only)."""
    rows = []
    for ci, camp in enumerate(config["mock_campaigns"]):
        leads0, aud0, spend0 = _BASE[camp["campaign_id"]]
        for pi, period in enumerate(PERIODS):
            growth = 1 + 0.07 * pi + 0.03 * ((ci + pi) % 3)
            for mi, market in enumerate(MARKETS):
                mscale = 1.0 if market == "SG" else 0.42
                for si, segment in enumerate(SEGMENTS):
                    sscale = 1.0 if si == 0 else 0.63
                    for attribution in ("sourced", "influenced"):
                        ascale = 1.0 if attribution == "sourced" else 0.71
                        k = growth * mscale * sscale * ascale
                        leads = max(1, round(leads0 * k))
                        onboarded = round(leads * (0.52 if attribution == "sourced" else 0.44))
                        row = {
                            "period": period,
                            "campaign_id": camp["campaign_id"],
                            "market": market,
                            "audience_segment": segment,
                            "funnel_stage": camp["funnel_stage"],
                            "attribution": attribution,
                            "qualified_leads": leads,
                            "onboarded": onboarded,
                            "activated": round(onboarded * 0.68),
                            "audience_size": round(aud0 * mscale * sscale),
                            "engaged": round(aud0 * mscale * sscale *
                                             (0.11 + 0.01 * pi) * ascale),
                            "follow_up_due": onboarded,
                            "follow_up_completed": round(onboarded * 0.82),
                            "spend_actual_sgd": round(spend0 * k / 2, 2),
                        }
                        rows.append(row)
    return rows


def mock_extract_document(config):
    return {"_label": MOCK_LABEL, "data_class": "MOCK_SYNTHETIC",
            "generated_by": "scripts/build_bridge.py (deterministic)",
            "rows": generate_mock_extract(config)}


# ---------------------------------------------------------- external signal --
def external_signal(items, config):
    """Real cited public signal per period x market x product: OCBC share
    of voice vs all bank-tagged items, OCBC mean sentiment, negative
    share, evidence ids. Descriptive only."""
    products = sorted({c["product"] for c in config["mock_campaigns"]})
    out = []
    for period in PERIODS:
        for market in MARKETS:
            for product in products:
                pool = [i for i in items
                        if i["date"][:7] == period
                        and i.get("market") == market
                        and product in i.get("products", [])
                        and i.get("bank")]
                ocbc = [i for i in pool if "OCBC" in i["bank"]]
                mean = (round(sum(i["sentiment"]["score"] for i in ocbc)
                              / len(ocbc), 3) if ocbc else None)
                neg = (round(100 * sum(1 for i in ocbc
                                       if i["sentiment"]["label"] == "negative")
                             / len(ocbc), 1) if ocbc else None)
                out.append({
                    "period": period, "market": market, "product": product,
                    "bank_items": len(pool), "ocbc_items": len(ocbc),
                    "ocbc_sov_pct": (round(100 * len(ocbc) / len(pool), 1)
                                     if pool else None),
                    "ocbc_mean_sentiment": mean,
                    "ocbc_negative_share_pct": neg,
                    "evidence_ids": [i["id"] for i in sorted(
                        ocbc, key=lambda x: x["date"], reverse=True)[:5]],
                    "data_class": "REAL_PUBLIC_SIGNAL",
                })
    return out


# --------------------------------------------------------- attribution join --
def attribution_join(extract_rows, signal_rows, config):
    """Join MOCK outcomes to REAL signal on period x market x product
    (product via the mock campaign registry — the extract contract has no
    product field). One output row per extract row; tiers never summed."""
    camp = {c["campaign_id"]: c for c in config["mock_campaigns"]}
    sig = {(s["period"], s["market"], s["product"]): s for s in signal_rows}
    joined = []
    for r in extract_rows:
        c = camp[r["campaign_id"]]
        s = sig.get((r["period"], r["market"], c["product"]), {})
        joined.append({
            "period": r["period"], "campaign_id": r["campaign_id"],
            "product": c["product"], "topic": c["topic"],
            "channel": c["channel"], "market": r["market"],
            "audience_segment": r["audience_segment"],
            "funnel_stage": r["funnel_stage"],
            "attribution": r["attribution"],
            "qualified_leads_mock": r.get("qualified_leads"),
            "onboarded_mock": r.get("onboarded"),
            "activated_mock": r.get("activated"),
            "engaged_mock": r.get("engaged"),
            "audience_size_mock": r.get("audience_size"),
            "spend_actual_sgd_mock": r.get("spend_actual_sgd"),
            "ocbc_sov_pct_signal": s.get("ocbc_sov_pct"),
            "ocbc_mean_sentiment_signal": s.get("ocbc_mean_sentiment"),
            "ocbc_negative_share_pct_signal":
                s.get("ocbc_negative_share_pct"),
            "signal_bank_items": s.get("bank_items"),
            "evidence_ids": s.get("evidence_ids", []),
            "data_class": "MOCK_OUTCOME_REAL_SIGNAL",
        })
    return joined


def attribution_rollup(joined, dimension):
    """Sourced vs influenced side by side per dimension value. Never a
    summed lead total (overlap policy not agreed — contract guardrail)."""
    out = {}
    for value in sorted({str(r[dimension]) for r in joined}):
        out[value] = {}
        for tier in ("sourced", "influenced"):
            sub = [r for r in joined if str(r[dimension]) == value
                   and r["attribution"] == tier]
            leads = sum(r["qualified_leads_mock"] or 0 for r in sub)
            spend = sum(r["spend_actual_sgd_mock"] or 0 for r in sub)
            sov = [r["ocbc_sov_pct_signal"] for r in sub
                   if r["ocbc_sov_pct_signal"] is not None]
            out[value][tier] = {
                "rows": len(sub), "qualified_leads_mock": leads,
                "onboarded_mock": sum(r["onboarded_mock"] or 0 for r in sub),
                "spend_actual_sgd_mock": round(spend, 2),
                "cost_per_qualified_lead_sgd_mock":
                    round(spend / leads, 2) if leads else None,
                "mean_ocbc_sov_pct_signal":
                    round(sum(sov) / len(sov), 1) if sov else None,
            }
    return out


def _pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs)
                    * sum((y - my) ** 2 for y in ys))
    return round(num / den, 3) if den else None


def signal_outcome_correlation(joined):
    """Descriptive Pearson r between monthly OCBC SOV (real signal) and
    MOCK sourced leads, per campaign. Explicitly not causal."""
    out = {}
    for cid in sorted({r["campaign_id"] for r in joined}):
        pts = []
        for period in PERIODS:
            sub = [r for r in joined if r["campaign_id"] == cid
                   and r["period"] == period
                   and r["attribution"] == "sourced"]
            sov = [r["ocbc_sov_pct_signal"] for r in sub
                   if r["ocbc_sov_pct_signal"] is not None]
            if sov:
                pts.append((sum(sov) / len(sov),
                            sum(r["qualified_leads_mock"] or 0 for r in sub)))
        out[cid] = {"n_months": len(pts),
                    "pearson_r_sov_vs_mock_sourced_leads":
                        _pearson([p[0] for p in pts], [p[1] for p in pts]),
                    "basis": "MOCK leads vs real SOV, monthly, descriptive",
                    "limits": "Synthetic outcomes; correlation here proves "
                              "nothing about real marketing effect."}
    return out


# ----------------------------------------------------- governance runtime --
# PII-shape scanner for general ingestion (extracts, experiment rows, RM
# feedback, any nested JSON/CSV-shaped structure). Field-name shapes reuse
# the Phase C pattern; value shapes catch emails / NRIC / SG phones /
# card-like and long account-like digit strings hiding in free text.
_PII_FIELD_RE = re.compile(
    r"(client|customer|guest|lead|user|person|rm)[_\- ]?(id|name|email|phone|"
    r"mobile|nric|passport|account)|(^|[_\- ])(email|phone|mobile|nric|"
    r"passport|dob|date_of_birth|address|full_name|first_name|last_name|"
    r"account)($|[_\- ])", re.IGNORECASE)
_PII_VALUE_RES = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("nric_shape", re.compile(r"\b[STFG]\d{7}[A-Z]\b")),
    ("sg_phone_shape", re.compile(r"(\+65[\s-]?)?\b[689]\d{3}[\s-]?\d{4}\b")),
    ("card_shape", re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}\b")),
    ("long_digit_string", re.compile(r"\b\d{9,16}\b")),
]
# Keys whose values legitimately contain long digit runs (URLs, item ids).
_SCAN_SKIP_KEYS = {"url", "id", "source_url", "evidence_ids", "item_id"}


def scan_pii(obj, path="$"):
    """Return findings [{path, kind}] — values are never echoed back."""
    findings = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if _PII_FIELD_RE.search(str(key)):
                findings.append({"path": f"{path}.{key}",
                                 "kind": "pii_field_name"})
            if key not in _SCAN_SKIP_KEYS:
                findings += scan_pii(value, f"{path}.{key}")
    elif isinstance(obj, (list, tuple)):
        for n, value in enumerate(obj):
            findings += scan_pii(value, f"{path}[{n}]")
    elif isinstance(obj, str):
        for kind, rx in _PII_VALUE_RES:
            if rx.search(obj):
                findings.append({"path": path, "kind": kind})
                break
    return findings


_DATASET_REQUIRED = ("dataset_id", "data_class", "purpose", "consent_basis",
                     "risk_tier", "owner", "retention")
RISK_TIERS = ("low", "medium", "high")


def validate_dataset_metadata(datasets):
    errors = []
    for d in datasets:
        for field in _DATASET_REQUIRED:
            if not d.get(field):
                errors.append(f"dataset {d.get('dataset_id', '?')}: "
                              f"missing {field} metadata")
        if d.get("risk_tier") not in RISK_TIERS:
            errors.append(f"dataset {d.get('dataset_id', '?')}: risk_tier "
                          f"must be one of {RISK_TIERS}")
        if d.get("data_class") == "MOCK_SYNTHETIC" and \
                "synthetic" not in (d.get("consent_basis", "").lower()
                                    + d.get("purpose", "").lower()):
            errors.append(f"dataset {d.get('dataset_id')}: mock dataset "
                          "must say synthetic in purpose/consent_basis")
    return errors


def evaluate_export(request, approvals):
    """Export gate. High-impact exports are BLOCKED without a matching
    approval record (scope + version, status approved, named approver,
    date). Low/medium pass with the decision recorded. Returns
    {allowed, reasons[]} — the caller must not write files if blocked."""
    reasons = []
    if request.get("risk_tier") == "high" or request.get("impact") == "high":
        match = [a for a in approvals
                 if a.get("scope") == request.get("scope")
                 and a.get("version") == request.get("version")
                 and a.get("status") == "approved"
                 and a.get("approver") and a.get("date")]
        if not match:
            reasons.append(
                f"high-impact export '{request.get('scope')}' "
                f"v{request.get('version')} has no approval record "
                "(scope+version, status=approved, named approver, date) — "
                "blocked until Compliance/owner approves")
    if request.get("data_class") == "MOCK_SYNTHETIC" and \
            not request.get("mock_labelled"):
        reasons.append("mock export must carry the MOCK/SYNTHETIC label "
                       "on every surface")
    return {"allowed": not reasons, "reasons": reasons,
            "scope": request.get("scope"), "version": request.get("version"),
            "risk_tier": request.get("risk_tier")}


def append_audit(path, event, ts=None):
    """Append-only audit log (JSONL) with a hash chain: each record
    carries prev_hash + its own hash, so edits/reordering are detectable
    via verify_audit(). Events: insight_viewed / export_requested /
    export_allowed / export_blocked / approved / alert_raised ..."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    prev = "GENESIS"
    if p.exists() and p.read_text(encoding="utf-8").strip():
        prev = json.loads(p.read_text(encoding="utf-8").strip()
                          .splitlines()[-1])["hash"]
    record = {"ts": ts or datetime.now(timezone.utc).isoformat(),
              "actor": event.get("actor", "MOCK actor"),
              "action": event["action"], "subject": event.get("subject"),
              "detail": event.get("detail", {}), "prev_hash": prev}
    record["hash"] = hashlib.sha256(
        json.dumps(record, sort_keys=True).encode()).hexdigest()
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def verify_audit(path):
    p = Path(path)
    if not p.exists():
        return {"records": 0, "valid": True}
    prev, n = "GENESIS", 0
    for line in p.read_text(encoding="utf-8").strip().splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        stored = rec.pop("hash")
        expect = hashlib.sha256(
            json.dumps(rec, sort_keys=True).encode()).hexdigest()
        if rec["prev_hash"] != prev or stored != expect:
            return {"records": n, "valid": False, "broken_at": n + 1}
        prev, n = stored, n + 1
    return {"records": n, "valid": True}


# ------------------------------------------------------------ A/B panel --
# Mock experiments: aggregate variant x segment x channel counts only.
# Analysis = two-proportion z-test, absolute/relative lift, 95% CI on the
# difference, downstream conversion, and an explicit underpowered label.
def generate_mock_experiments():
    rows = []
    specs = [
        # id, name, control (n, conv, downstream), variant, segments split
        ("mock-exp-email-subject", "MOCK — wealth email subject line",
         (8200, 410, 96), (8350, 512, 121)),
        ("mock-exp-landing-hero", "MOCK — Premier landing hero",
         (640, 38, 9), (610, 44, 11)),
        ("mock-exp-rm-script", "MOCK — RM follow-up script",
         (3100, 465, 140), (3050, 488, 151)),
    ]
    for exp_id, name, ctrl, var in specs:
        for variant, (n, conv, down) in (("control", ctrl), ("variant", var)):
            for si, segment in enumerate(SEGMENTS):
                share = 0.58 if si == 0 else 0.42
                sn = round(n * share)
                sconv = round(conv * share * (1.06 if si == 0 else 0.92))
                rows.append({
                    "experiment_id": exp_id, "experiment_name": name,
                    "variant": variant, "audience_segment": segment,
                    "channel": "email-crm" if "email" in exp_id else
                               ("owned-web" if "landing" in exp_id
                                else "frontline-rm"),
                    "exposed": sn, "converted": min(sconv, sn),
                    "downstream_onboarded": round(down * share),
                    "data_class": "MOCK_SYNTHETIC",
                })
    return rows


def _two_proportion(n1, x1, n2, x2):
    """Control (1) vs variant (2): rates, lift, z, two-sided p, 95% CI."""
    if not n1 or not n2:
        return {"control_rate": None, "variant_rate": None}
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se_pool = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se_pool if se_pool else 0.0
    p_value = math.erfc(abs(z) / math.sqrt(2))
    se_diff = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    diff = p2 - p1
    return {
        "control_n": n1, "control_converted": x1,
        "control_rate": round(p1, 4),
        "variant_n": n2, "variant_converted": x2,
        "variant_rate": round(p2, 4),
        "absolute_lift_pp": round(100 * diff, 2),
        "relative_lift_pct": round(100 * diff / p1, 1) if p1 else None,
        "ci95_diff_pp": [round(100 * (diff - 1.96 * se_diff), 2),
                         round(100 * (diff + 1.96 * se_diff), 2)],
        "z": round(z, 3), "p_value": round(p_value, 4),
        "significant_at_0_05": p_value < 0.05,
        # Guardrail: small samples / few conversions cannot support a
        # ship decision even if the point estimate looks good.
        "underpowered": min(n1, n2) < 1000 or min(x1, x2) < 30,
    }


def analyse_experiments(rows):
    out = []
    for exp_id in sorted({r["experiment_id"] for r in rows}):
        sub = [r for r in rows if r["experiment_id"] == exp_id]
        def agg(variant, segment=None):
            s = [r for r in sub if r["variant"] == variant
                 and (segment is None or r["audience_segment"] == segment)]
            return (sum(r["exposed"] for r in s),
                    sum(r["converted"] for r in s),
                    sum(r["downstream_onboarded"] for r in s))
        cn, cx, cd = agg("control")
        vn, vx, vd = agg("variant")
        overall = _two_proportion(cn, cx, vn, vx)
        overall["downstream_onboarded"] = {"control": cd, "variant": vd}
        segments = {}
        for segment in sorted({r["audience_segment"] for r in sub}):
            sn1, sx1, _ = agg("control", segment)
            sn2, sx2, _ = agg("variant", segment)
            segments[segment] = _two_proportion(sn1, sx1, sn2, sx2)
        verdict = ("underpowered — do not ship on this evidence"
                   if overall["underpowered"] else
                   "significant lift (MOCK data — method proof only)"
                   if overall["significant_at_0_05"]
                   and overall["absolute_lift_pp"] > 0 else
                   "no significant difference")
        out.append({"experiment_id": exp_id,
                    "experiment_name": sub[0]["experiment_name"],
                    "channel": sub[0]["channel"], "overall": overall,
                    "by_segment": segments, "verdict": verdict,
                    "data_class": "MOCK_SYNTHETIC"})
    return out


# ---------------------------------------------------------------- alerts --
def _iso_week(date_str):
    y, m, d = (int(x) for x in date_str.split("-"))
    iso = datetime(y, m, d).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def weekly_bank_series(items):
    """Per ISO week x bank: items, SOV among bank-tagged, mean sentiment,
    negative share, press-release count (launch proxy)."""
    weeks = sorted({_iso_week(i["date"]) for i in items})
    series = []
    for week in weeks:
        pool = [i for i in items if _iso_week(i["date"]) == week and i["bank"]]
        for bank in BANKS:
            sub = [i for i in pool if bank in i["bank"]]
            if not sub:
                continue
            series.append({
                "week": week, "bank": bank, "items": len(sub),
                "sov_pct": round(100 * len(sub) / len(pool), 1) if pool else None,
                "mean_sentiment": round(
                    sum(i["sentiment"]["score"] for i in sub) / len(sub), 3),
                "negative_share_pct": round(
                    100 * sum(1 for i in sub
                              if i["sentiment"]["label"] == "negative")
                    / len(sub), 1),
                "press_releases": sum(1 for i in sub
                                      if i["type"] == "press-release"),
                "evidence": [{"id": i["id"], "date": i["date"],
                              "source": i["source"], "title": i["title"],
                              "url": i["url"]}
                             for i in sorted(sub, key=lambda x: x["date"],
                                             reverse=True)[:5]],
            })
    return series


def detect_alerts(items, thresholds):
    """Threshold rules over the weekly series. Records only — delivery is
    a file/digest; no Teams/email send, no schedule (UPGRADE.md 3g)."""
    series = weekly_bank_series(items)
    by_bank = defaultdict(list)
    for row in series:
        by_bank[row["bank"]].append(row)
    alerts = []
    for bank, rows in by_bank.items():
        for prev, cur in zip(rows, rows[1:]):
            def add(kind, detail):
                alerts.append({
                    "alert_id": f"{kind}-{bank.lower()}-{cur['week']}",
                    "kind": kind, "bank": bank, "week": cur["week"],
                    "detail": detail, "evidence": cur["evidence"],
                    "data_class": "REAL_PUBLIC_SIGNAL",
                    "delivery": "none — alert record/digest file only; "
                                "no Teams/email send in Phase 1",
                })
            if cur["items"] >= thresholds["min_bank_items_week"] and \
                    cur["sov_pct"] - prev["sov_pct"] >= \
                    thresholds["sov_spike_pp"]:
                add("sov_spike",
                    f"{bank} SOV {prev['sov_pct']}% -> {cur['sov_pct']}% "
                    f"week-on-week ({cur['items']} items)")
            if cur["negative_share_pct"] >= thresholds["negative_share_pct"] \
                    and cur["negative_share_pct"] - \
                    prev["negative_share_pct"] >= \
                    thresholds["negative_share_rise_pp"]:
                add("negative_sentiment_surge",
                    f"{bank} negative share {prev['negative_share_pct']}% "
                    f"-> {cur['negative_share_pct']}%")
            if prev["mean_sentiment"] - cur["mean_sentiment"] >= \
                    thresholds["mean_sentiment_drop"] and \
                    cur["items"] >= thresholds["min_bank_items_week"]:
                add("sentiment_drop",
                    f"{bank} mean sentiment {prev['mean_sentiment']} -> "
                    f"{cur['mean_sentiment']}")
            if cur["press_releases"] >= \
                    thresholds["launch_press_releases_min"] and \
                    cur["press_releases"] >= thresholds[
                        "launch_multiple_of_prior"] * max(
                            prev["press_releases"], 1):
                add("possible_launch",
                    f"{bank} press releases {prev['press_releases']} -> "
                    f"{cur['press_releases']} in {cur['week']} "
                    "(launch proxy — verify against cited items)")
    return sorted(alerts, key=lambda a: (a["week"], a["bank"], a["kind"]))


def alerts_digest_md(alerts):
    lines = ["# Bridge alerts digest — threshold records (Phase 1)",
             "",
             "Real public signal only. Delivery: this file. No Teams/email "
             "send and no schedule in Phase 1 (owner word required).",
             ""]
    if not alerts:
        lines.append("No threshold alerts in the current window.")
    for a in alerts:
        lines += [f"## {a['week']} · {a['bank']} · {a['kind']}", "",
                  a["detail"], "", "Evidence:"]
        lines += [f"- {e['date']} · {e['source']} — "
                  f"[{e['title']}]({e['url']})" for e in a["evidence"]]
        lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------- BI pack --
METRIC_DICTIONARY = [
    ("ocbc_sov_pct", "fact_external_signal",
     "OCBC items / all bank-tagged items for period x market x product, %",
     "REAL_PUBLIC_SIGNAL", "Descriptive; inferred market/product tags"),
    ("ocbc_mean_sentiment", "fact_external_signal",
     "Mean lexicon sentiment of OCBC items, [-1, 1]",
     "REAL_PUBLIC_SIGNAL", "Directional, not ground truth"),
    ("qualified_leads_mock", "fact_campaign_outcome_mock",
     "MOCK marketing-qualified leads (aggregate)", "MOCK_SYNTHETIC",
     "Synthetic — never report as performance"),
    ("cost_per_qualified_lead_sgd_mock", "fact_attribution_join_mock",
     "MOCK spend / MOCK qualified leads, per attribution tier",
     "MOCK_SYNTHETIC", "Tiers never summed without overlap policy"),
    ("absolute_lift_pp", "fact_experiment_mock",
     "Variant minus control conversion rate, percentage points",
     "MOCK_SYNTHETIC", "Check underpowered flag before any decision"),
    ("p_value", "fact_experiment_mock",
     "Two-proportion z-test, two-sided", "MOCK_SYNTHETIC",
     "Method proof on synthetic counts"),
]


def _write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else
                            ";".join(r[k]) if isinstance(r.get(k), list)
                            else r.get(k)) for k in fields})
    return path.name


def write_bi_pack(out_dir, signal, joined, experiments, config):
    """Flat Power BI/Tableau-ready CSVs (star-schema-lite) + dictionary.
    Every mock table name and row carries the MOCK label."""
    out = Path(out_dir)
    files = []
    files.append(_write_csv(out / "fact_external_signal.csv", signal,
                 ["period", "market", "product", "bank_items", "ocbc_items",
                  "ocbc_sov_pct", "ocbc_mean_sentiment",
                  "ocbc_negative_share_pct", "evidence_ids", "data_class"]))
    outcome = [{**r, "data_class": "MOCK_SYNTHETIC"} for r in joined]
    files.append(_write_csv(out / "fact_campaign_outcome_mock.csv", outcome,
                 ["period", "campaign_id", "market", "audience_segment",
                  "funnel_stage", "attribution", "qualified_leads_mock",
                  "onboarded_mock", "activated_mock", "engaged_mock",
                  "audience_size_mock", "spend_actual_sgd_mock",
                  "data_class"]))
    files.append(_write_csv(out / "fact_attribution_join_mock.csv", joined,
                 ["period", "campaign_id", "product", "topic", "channel",
                  "market", "audience_segment", "funnel_stage", "attribution",
                  "qualified_leads_mock", "onboarded_mock", "activated_mock",
                  "spend_actual_sgd_mock", "ocbc_sov_pct_signal",
                  "ocbc_mean_sentiment_signal",
                  "ocbc_negative_share_pct_signal", "signal_bank_items",
                  "evidence_ids", "data_class"]))
    exp_rows = []
    for e in experiments:
        o = e["overall"]
        exp_rows.append({"experiment_id": e["experiment_id"],
                         "experiment_name": e["experiment_name"],
                         "channel": e["channel"], "segment": "ALL",
                         **{k: o.get(k) for k in (
                             "control_n", "control_rate", "variant_n",
                             "variant_rate", "absolute_lift_pp",
                             "relative_lift_pct", "p_value",
                             "significant_at_0_05", "underpowered")},
                         "verdict": e["verdict"],
                         "data_class": "MOCK_SYNTHETIC"})
        for segment, s in e["by_segment"].items():
            exp_rows.append({"experiment_id": e["experiment_id"],
                             "experiment_name": e["experiment_name"],
                             "channel": e["channel"], "segment": segment,
                             **{k: s.get(k) for k in (
                                 "control_n", "control_rate", "variant_n",
                                 "variant_rate", "absolute_lift_pp",
                                 "relative_lift_pct", "p_value",
                                 "significant_at_0_05", "underpowered")},
                             "verdict": "", "data_class": "MOCK_SYNTHETIC"})
    files.append(_write_csv(out / "fact_experiment_mock.csv", exp_rows,
                 ["experiment_id", "experiment_name", "channel", "segment",
                  "control_n", "control_rate", "variant_n", "variant_rate",
                  "absolute_lift_pp", "relative_lift_pct", "p_value",
                  "significant_at_0_05", "underpowered", "verdict",
                  "data_class"]))
    files.append(_write_csv(out / "dim_campaign_mock.csv",
                 [{**c, "data_class": "MOCK_SYNTHETIC"}
                  for c in config["mock_campaigns"]],
                 ["campaign_id", "name", "product", "topic", "channel",
                  "funnel_stage", "data_class"]))
    for dim, values in (("dim_bank", BANKS), ("dim_market", MARKETS),
                        ("dim_segment_mock", SEGMENTS),
                        ("dim_period", PERIODS)):
        files.append(_write_csv(out / f"{dim}.csv",
                     [{"value": v, "data_class":
                       "MOCK_SYNTHETIC" if "mock" in dim else
                       "REAL_PUBLIC_SIGNAL"} for v in values],
                     ["value", "data_class"]))
    files.append(_write_csv(out / "metric_dictionary.csv",
                 [{"metric": m, "table": t, "definition": d,
                   "data_class": dc, "caveat": cv}
                  for m, t, d, dc, cv in METRIC_DICTIONARY],
                 ["metric", "table", "definition", "data_class", "caveat"]))
    (out / "README.md").write_text(
        "# BI export pack — Phase 1 bridge (MOCK outcomes)\n\n"
        + MOCK_LABEL + "\n\n"
        "Load the CSVs into Power BI/Tableau as flat tables; join facts to "
        "dims on period/market/campaign_id/segment. `fact_external_signal` "
        "is real cited public signal; every `*_mock` table is synthetic. "
        "Refresh = re-run `python3 scripts/build_bridge.py` (manual; no "
        "schedule, no connector, no row-level security mapping yet — "
        "Phase 2). See metric_dictionary.csv for definitions/caveats.\n",
        encoding="utf-8")
    return files + ["README.md"]


# ---------------------------------------------------------------- summary --
def build_bridge(items, config):
    """Full Phase 1 bridge payload (no file writes)."""
    extract = generate_mock_extract(config)
    signal = external_signal(items, config)
    joined = attribution_join(extract, signal, config)
    experiments = analyse_experiments(generate_mock_experiments())
    alerts = detect_alerts(items, config["alert_thresholds"])
    return {
        "_label": MOCK_LABEL,
        "data_class": "MOCK_OUTCOME_REAL_SIGNAL",
        "mock_extract_rows": len(extract),
        "signal_rows": len(signal),
        "attribution_rollups": {
            dim: attribution_rollup(joined, dim)
            for dim in ("campaign_id", "audience_segment", "market",
                        "product", "funnel_stage")},
        "signal_outcome_correlation": signal_outcome_correlation(joined),
        "experiments": experiments,
        "alerts": alerts,
        "governance": {
            "datasets": config["datasets"],
            "metadata_errors": validate_dataset_metadata(config["datasets"]),
            "pii_findings_in_mock_inputs":
                scan_pii(extract) + scan_pii(generate_mock_experiments()),
        },
        "guardrails": [
            "Mock outcomes never merge into real scorecard measures.",
            "Sourced and influenced tiers side by side, never summed "
            "without a stated overlap policy.",
            "Signal/outcome join is descriptive context, not causal proof.",
            "Alerts are file records only — no send, no schedule.",
            "High-impact export blocked without an approval record.",
        ],
    }
