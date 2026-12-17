#!/usr/bin/env python3
"""Aggregate data/items.json -> analysis/summary.json (trends, SoV, topics, spikes)."""
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANKS = ["OCBC", "DBS", "UOB"]

def agg(items):
    n = len(items)
    if not n:
        return {"n": 0, "mean": None, "pos": 0, "neu": 0, "neg": 0}
    labels = Counter(i["sentiment"]["label"] for i in items)
    return {"n": n, "mean": round(sum(i["sentiment"]["score"] for i in items) / n, 3),
            "pos": labels["positive"], "neu": labels["neutral"], "neg": labels["negative"]}

def main():
    items = json.loads((ROOT / "data" / "items.json").read_text())
    months = sorted({i["date"][:7] for i in items})
    summary = {"total": len(items), "months": months,
               "by_type": dict(Counter(i["type"] for i in items)),
               "by_language": {lang: agg([i for i in items if i.get("language") == lang])
                               for lang in ("en", "zh", "mixed")},
               "by_market": {mk: agg([i for i in items if i.get("market") == mk])
                             for mk in sorted({i.get("market", "unknown") for i in items})},
               "by_source_top": Counter(i["source"] for i in items).most_common(15),
               "overall": agg(items), "banks": {}, "topics": {}, "dimensions": {}}
    bank_items = {b: [i for i in items if b in i["bank"]] for b in BANKS}
    total_mentions = sum(len(v) for v in bank_items.values()) or 1
    for b, bi in bank_items.items():
        summary["banks"][b] = {
            "overall": agg(bi),
            "share_of_voice_pct": round(100 * len(bi) / total_mentions, 1),
            "by_month": {m: agg([i for i in bi if i["date"][:7] == m]) for m in months},
            "by_dimension": {d: agg([i for i in bi if i["sentiment"]["dimension"] == d])
                             for d in ["market", "product-service", "corporate"]},
            "by_type": dict(Counter(i["type"] for i in bi)),
            "topics": Counter(t for i in bi for t in i["topics"]).most_common(),
            "products": Counter(p for i in bi for p in i["products"]).most_common(),
            "most_positive": [pick(i) for i in sorted(bi, key=lambda x: -x["sentiment"]["score"])[:5]],
            "most_negative": [pick(i) for i in sorted(bi, key=lambda x: x["sentiment"]["score"])[:5]],
        }
    for t in sorted({t for i in items for t in i["topics"]}):
        ti = [i for i in items if t in i["topics"]]
        summary["topics"][t] = {**agg(ti),
            "by_bank": {b: agg([i for i in ti if b in i["bank"]]) for b in BANKS}}
    # weekly volume + sentiment for spike detection
    weeks = defaultdict(list)
    for i in items:
        from datetime import date
        d = date.fromisoformat(i["date"])
        weeks[d.strftime("%G-W%V")].append(i)
    summary["weekly"] = {w: agg(v) for w, v in sorted(weeks.items())}
    # product-service only trend (excludes market noise)
    ps = [i for i in items if i["sentiment"]["dimension"] == "product-service"]
    summary["product_service_by_bank_month"] = {
        b: {m: agg([i for i in ps if b in i["bank"] and i["date"][:7] == m]) for m in months}
        for b in BANKS}
    out = ROOT / "analysis" / "summary.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(f"total={summary['total']} months={months}")
    for b in BANKS:
        s = summary["banks"][b]
        print(b, s["overall"], "SoV", s["share_of_voice_pct"], "%")

def pick(i):
    return {"date": i["date"], "title": i["title"], "source": i["source"],
            "score": i["sentiment"]["score"], "url": i["url"], "type": i["type"]}

if __name__ == "__main__":
    main()
