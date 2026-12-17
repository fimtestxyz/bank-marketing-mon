#!/usr/bin/env python3
"""Manual director digest generator (Phase A, module 3g).

Run ON DEMAND only — no cron/schedule is created (standing stop-all).
Examples:
  python3 scripts/digest.py                 # last 7 days in dataset, stdout
  python3 scripts/digest.py --days 14 --out digest.md
  python3 scripts/digest.py --as-of 2026-12-17 --days 7
Every item in the digest carries source, date and original URL.
"""
import argparse
import json
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from phase_a import build_phase_a, BANKS  # noqa: E402


def fmt(v):
    return "—" if v is None else f"{v:+.3f}"


def mean(items):
    return sum(i["sentiment"]["score"] for i in items) / len(items) if items else None


def cite(i):
    pay = " [paywalled preview]" if i.get("paywalled") is True else ""
    return (f"- {i['date']} · {i['source']}{pay} · {i['sentiment']['label']} "
            f"{fmt(i['sentiment']['score'])} — [{i['title']}]({i['url']})")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--as-of", default=None, help="YYYY-MM-DD; default = latest item date")
    ap.add_argument("--out", default=None, help="write markdown here instead of stdout")
    args = ap.parse_args()

    items = json.loads((ROOT / "data/items.json").read_text())
    as_of = date.fromisoformat(args.as_of) if args.as_of else max(
        date.fromisoformat(i["date"]) for i in items)
    start = as_of - timedelta(days=args.days - 1)
    window = [i for i in items if start.isoformat() <= i["date"] <= as_of.isoformat()]
    prior = [i for i in items
             if (start - timedelta(days=args.days)).isoformat() <= i["date"] < start.isoformat()]
    pa = build_phase_a(items)

    lines = [f"# Director digest — {start} → {as_of} ({args.days} days, manual run)",
             "",
             f"{len(window)} cited items in window (prior {args.days} days: {len(prior)}). "
             f"Mean sentiment {fmt(mean(window))} vs prior {fmt(mean(prior))}. "
             "Sentiment is lexicon-directional; threads/campaigns inferred; "
             "governance matrix is template-only.",
             "", "## Banks in window", "",
             "| Bank | Items | Mean | Product/service mean | Top topics |",
             "|---|---:|---:|---:|---|"]
    for b in BANKS:
        bi = [i for i in window if b in i["bank"]]
        ps = [i for i in bi if i["sentiment"]["dimension"] == "product-service"]
        topics = ", ".join(f"{t} ({n})" for t, n in
                           Counter(t for x in bi for t in x["topics"]).most_common(3))
        lines.append(f"| {b} | {len(bi)} | {fmt(mean(bi))} | {fmt(mean(ps))} | {topics} |")

    lines += ["", "## Most positive / most negative (cited)", ""]
    ranked = sorted(window, key=lambda x: x["sentiment"]["score"], reverse=True)
    lines += [cite(i) for i in ranked[:5]]
    lines += [cite(i) for i in ranked[-5:]][::-1]

    lines += ["", "## Competitor campaign clusters touching window (inferred)", ""]
    touched = [c for c in pa["campaigns"]
               if c["to"] >= start.isoformat() and c["from"] <= as_of.isoformat()]
    if touched:
        for c in touched[:10]:
            lines.append(f"- {c['bank']} · {c['theme']} · {c['n']} items {c['from']}→{c['to']} "
                         f"· mean {fmt(c['mean_sentiment'])} · channels "
                         f"{', '.join(c['channels'])} — inferred cluster; see web UI evidence.")
    else:
        lines.append("- None detected in window.")

    lines += ["", "## Calendar / governance flags", ""]
    inits = pa["calendar"]["config"].get("initiatives", [])
    lines.append(f"- {len(inits)} planning slots in config/calendar.json "
                 f"({sum(1 for x in inits if x.get('example'))} EXAMPLE); "
                 f"budget known for {pa['calendar']['budget_known_count']} — "
                 "allocation view stays empty-state until owner supplies budget.")
    lines.append(f"- Governance: {pa['governance'].get('status_label', 'template')}; "
                 f"{len(pa['governance_checks'])} competitor activity-type checks flag "
                 "'would need approval' until Compliance supplies approved markets.")
    spikes = pa["calendar"]["spike_weeks"][:2]
    for s in spikes:
        lines.append(f"- Historical spike week of {s['week_of']}: {s['n']} items, "
                     f"mean {fmt(s['mean_sentiment'])}, top topics "
                     f"{', '.join(t for t, _ in s['top_topics'])}.")

    lines += ["", "## RM kit (draft — pending compliance review)", ""]
    for e in pa["rm_kit"]["entries"]:
        cited = sum(1 for c in e["claims"] if c["cited"])
        lines.append(f"- {e['title']} [{e['approval_status']}] — "
                     f"{cited}/{len(e['claims'])} claims with cited feed evidence.")
    lines += ["", "Generated manually by `scripts/digest.py`. No schedule created. "
              "Verify rates/claims against current product terms before external use.", ""]

    text = "\n".join(lines)
    if args.out:
        Path(args.out).write_text(text)
        print(f"wrote {args.out} ({len(text)} chars, {len(window)} items in window)")
    else:
        print(text)


if __name__ == "__main__":
    main()
