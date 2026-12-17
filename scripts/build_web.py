#!/usr/bin/env python3
"""Generate web/index.html (standalone, no CDN) from data/items.json + analysis/summary.json + analysis/insights.md"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def main():
    items = json.loads((ROOT / "data/items.json").read_text())
    summary = json.loads((ROOT / "analysis/summary.json").read_text())
    insights = ""
    p = ROOT / "analysis/insights.md"
    if p.exists():
        insights = p.read_text()
    tpl = (ROOT / "web/template.html").read_text()
    html = (tpl.replace("__ITEMS__", json.dumps(items, ensure_ascii=False))
               .replace("__SUMMARY__", json.dumps(summary, ensure_ascii=False))
               .replace("__INSIGHTS_MD__", json.dumps(insights, ensure_ascii=False)))
    out = ROOT / "web/index.html"
    out.write_text(html)
    print(f"web/index.html {len(html)//1024}KB, {len(items)} items")

if __name__ == "__main__":
    main()
