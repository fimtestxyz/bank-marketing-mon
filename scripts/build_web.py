#!/usr/bin/env python3
"""Generate web/index.html (standalone, no CDN) from data/items.json +
analysis/summary.json + analysis/insights.md. Publisher favicons from
web/icons/ (see scripts/fetch_icons.py) are embedded as data URIs so the
single-file deploy carries them; each item gains _icon = publisher domain."""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_icons import item_domain  # noqa: E402
from phase_a import build_phase_a  # noqa: E402
from phase_b import build_phase_b  # noqa: E402
from phase_c import build_phase_c  # noqa: E402
from influencers import build_influencers  # noqa: E402


def main():
    items = json.loads((ROOT / "data/items.json").read_text())
    summary = json.loads((ROOT / "analysis/summary.json").read_text())
    insights = ""
    p = ROOT / "analysis/insights.md"
    if p.exists():
        insights = p.read_text()

    icons = {}
    icons_dir = ROOT / "web/icons"
    if icons_dir.exists():
        for png in sorted(icons_dir.glob("*.png")):
            icons[png.stem] = "data:image/png;base64," + base64.b64encode(png.read_bytes()).decode()
    covered = 0
    for i in items:
        d = item_domain(i)
        i["_icon"] = d if d in icons else None
        covered += bool(i["_icon"])

    tpl = (ROOT / "web/template.html").read_text()
    html = (tpl.replace("__ITEMS__", json.dumps(items, ensure_ascii=False))
               .replace("__SUMMARY__", json.dumps(summary, ensure_ascii=False))
               .replace("__INSIGHTS_MD__", json.dumps(insights, ensure_ascii=False))
               .replace("__ICONS__", json.dumps(icons))
               .replace("__PHASEA__", json.dumps(build_phase_a(items), ensure_ascii=False))
               .replace("__PHASEB__", json.dumps(build_phase_b(items), ensure_ascii=False))
               .replace("__PHASEC__", json.dumps(build_phase_c(items), ensure_ascii=False))
               .replace("__INFLUENCERS__", json.dumps(build_influencers(items), ensure_ascii=False)))
    out = ROOT / "web/index.html"
    out.write_text(html)
    print(f"web/index.html {len(html)//1024}KB, {len(items)} items, "
          f"{len(icons)} publisher icons embedded, {covered}/{len(items)} items with real favicon")


if __name__ == "__main__":
    main()
