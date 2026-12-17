#!/usr/bin/env python3
"""Collect bank news via Google News RSS (rerunnable, no API key).

Default: legacy English-SG queries from config.json -> data/raw/rss-<as_of>.json.
Phase B: config.json "editions" add per-market/language Google News editions
(zh-SG, zh-HK, zh-TW, en-HK, en-MY, en-ID), reversing the SG-only exclusion.
Each edition item carries market_hint/language_hint/edition provenance; the
publisher homepage URL from the RSS <source url=...> attribute is kept as
source_url so market/icon inference does not rely on the redirector.

Usage:
  python3 scripts/collect_rss.py [--months N] [--as-of YYYY-MM-DD]
  python3 scripts/collect_rss.py --editions-only --out data/raw/rss-phaseb-2026-12-17.json

Respectful pacing: --sleep seconds between requests (default 8), exponential
backoff on HTTP 429/503. Google News rate-limits bursts; do not lower blindly.
"""
import argparse, hashlib, json, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEGACY_EDITION = {"name": "en-SG", "hl": "en-SG", "gl": "SG", "ceid": "SG:en",
                  "market_hint": "SG", "language_hint": "en"}

def slug(s):
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", s.lower()).strip("-")[:80]
    return s or "item"

def fetch(query, months, edition, sleep_s=8):
    q = urllib.parse.quote(f"{query} when:{months * 31}d")
    url = (f"https://news.google.com/rss/search?q={q}"
           f"&hl={edition['hl']}&gl={edition['gl']}&ceid={edition['ceid']}")
    delay = sleep_s
    for attempt in range(4):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (bank-marketing-mon)"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == 3:
                raise
            print(f"  HTTP {e.code} on {query!r}; backing off {delay}s", file=sys.stderr, flush=True)
            time.sleep(delay)
            delay *= 2

def collect(cfg, editions, months, as_of, sleep_s):
    start = as_of - timedelta(days=months * 31)
    items, seen = [], set()
    first = True
    for edition in editions:
        for bank, queries in edition["queries"].items():
            for query in queries:
                if not first:
                    time.sleep(sleep_s)
                first = False
                try:
                    root = fetch(query, months, edition, sleep_s)
                except Exception as e:
                    print(f"WARN {edition['name']} {query}: {e}", file=sys.stderr, flush=True)
                    continue
                added = 0
                for it in root.iter("item"):
                    title = (it.findtext("title") or "").strip()
                    link = (it.findtext("link") or "").strip()
                    pub = it.findtext("pubDate") or ""
                    source_el = it.find("source")
                    source = source_el.text.strip() if source_el is not None and source_el.text else "Google News"
                    source_url = source_el.get("url") if source_el is not None else None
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
                    added += 1
                    items.append({
                        "id": slug(clean) + "-" + key[:6],
                        "date": d.isoformat(),
                        "bank": [] if bank == "MARKET" else [bank],
                        "products": [],
                        "source": source,
                        "source_url": source_url,
                        "title": clean,
                        "excerpt": clean,
                        "url": link,
                        "type": "news",
                        "paywalled": None,
                        "retrieved_at": as_of.isoformat(),
                        "engagement": None,
                        "collector": f"collect_rss.py edition={edition['name']} query={query!r}",
                        "edition": edition["name"],
                        "market_hint": edition.get("market_hint"),
                        "language_hint": edition.get("language_hint"),
                    })
                print(f"{edition['name']} {bank} {query!r}: +{added} cumulative {len(items)}", flush=True)
    items.sort(key=lambda x: x["date"])
    return items

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", type=int)
    ap.add_argument("--as-of")
    ap.add_argument("--editions-only", action="store_true",
                    help="collect only config.json editions (Phase B markets/languages)")
    ap.add_argument("--out", help="output path (default data/raw/rss-<as_of>.json)")
    ap.add_argument("--sleep", type=float, default=8, help="seconds between requests")
    args = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    months = args.months or cfg["window_months"]
    as_of = date.fromisoformat(args.as_of or cfg["as_of"])
    if args.editions_only:
        editions = cfg.get("editions", [])
    else:
        editions = [{**LEGACY_EDITION, "queries": cfg["queries"]}] + cfg.get("editions", [])
    items = collect(cfg, editions, months, as_of, args.sleep)
    out = Path(args.out) if args.out else ROOT / "data" / "raw" / f"rss-{as_of.isoformat()}.json"
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f"Wrote {len(items)} items -> {out}")

if __name__ == "__main__":
    main()
