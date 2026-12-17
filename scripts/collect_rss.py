#!/usr/bin/env python3
"""Collect bank news via Google News RSS (rerunnable, no API key).

Writes data/raw/rss-<as_of>.json with provenance per item.
Usage: python3 scripts/collect_rss.py [--months N] [--as-of YYYY-MM-DD]
"""
import argparse, hashlib, json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:80]

def fetch(query, months):
    q = urllib.parse.quote(f"{query} when:{months * 31}d")
    url = f"https://news.google.com/rss/search?q={q}&hl=en-SG&gl=SG&ceid=SG:en"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (bank-marketing-mon)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return ET.fromstring(r.read())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", type=int)
    ap.add_argument("--as-of")
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    months = args.months or cfg["window_months"]
    as_of = date.fromisoformat(args.as_of or cfg["as_of"])
    start = as_of - timedelta(days=months * 31)
    items, seen = [], set()
    for bank, queries in cfg["queries"].items():
        for query in queries:
            try:
                root = fetch(query, months)
            except Exception as e:
                print(f"WARN {query}: {e}", file=sys.stderr); continue
            for it in root.iter("item"):
                title = (it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                pub = it.findtext("pubDate") or ""
                source_el = it.find("source")
                source = source_el.text.strip() if source_el is not None and source_el.text else "Google News"
                try:
                    d = parsedate_to_datetime(pub).date()
                except Exception:
                    continue
                if not (start <= d <= as_of) or not title or not link:
                    continue
                # Google News titles are "Headline - Source"; strip suffix
                clean = re.sub(r"\s+-\s+[^-]+$", "", title) if title.endswith(source) else title
                key = hashlib.sha1((clean.lower()).encode()).hexdigest()
                if key in seen:
                    continue
                seen.add(key)
                items.append({
                    "id": slug(clean) + "-" + key[:6],
                    "date": d.isoformat(),
                    "bank": [] if bank == "MARKET" else [bank],
                    "products": [],
                    "source": source,
                    "title": clean,
                    "excerpt": clean,
                    "url": link,
                    "type": "news",
                    "paywalled": None,
                    "retrieved_at": as_of.isoformat(),
                    "engagement": None,
                    "collector": f"collect_rss.py query={query!r}",
                })
            print(f"{bank} {query!r}: cumulative {len(items)}")
    items.sort(key=lambda x: x["date"])
    out = ROOT / "data" / "raw" / f"rss-{as_of.isoformat()}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f"Wrote {len(items)} items -> {out}")

if __name__ == "__main__":
    main()
