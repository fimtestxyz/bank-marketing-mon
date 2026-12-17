#!/usr/bin/env python3
"""Merge data/raw/*.json -> data/items.json: validate, dedupe, tag, score sentiment."""
import json, re, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sentiment import score_text

ROOT = Path(__file__).resolve().parent.parent
BANKS = {"OCBC": r"\bocbc\b|oversea-chinese", "DBS": r"\bdbs\b|development bank of singapore",
         "UOB": r"\buob\b|united overseas bank"}
PRODUCTS = {
 "premier-banking": r"premier|privilege|treasures|private bank",
 "savings-account": r"savings account|360 account|multiplier|one account|bonus\$aver|bonus saver",
 "fixed-deposit": r"fixed deposit|time deposit|\bfd\b rate",
 "wealth-investment": r"wealth|investment|unit trust|digiportfolio|robo|fund|etf|structured",
 "cards": r"credit card|debit card|cashback card",
 "app-digital": r"\bapp\b|digital bank|paynow|online banking|mobile banking",
 "scams-security": r"scam|fraud|phishing|security|breach",
 "rates": r"interest rate|deposit rate|rate cut|rate hike|fed\b|federal reserve",
 "earnings": r"earnings|net profit|quarterly|dividend|results",
 "service": r"outage|disruption|complaint|branch|queue|service",
 "campaign": r"campaign|promotion|launch|partnership|sponsor",
 "esg": r"sustainab|green|esg|climate|carbon",
 "leadership": r"ceo|chief executive|chairman|appoint|resign|succession",
}
TOPICS = {
 "rates-deposits": r"fixed deposit|deposit rate|savings account|interest rate|t-bill|ssb",
 "wealth-products": r"premier|treasures|privilege|wealth|investment|unit trust|digiportfolio",
 "earnings-market": r"earnings|net profit|dividend|shares|stock|selloff|sell-off|sti",
 "service-digital": r"outage|app\b|digital|paynow|branch|complaint",
 "scams-security": r"scam|fraud|phishing|breach|security",
 "campaigns-brand": r"campaign|promotion|launch|sponsor|award|partnership",
 "strategy-leadership": r"ceo|strategy|acqui|expansion|restructur|layoff|hiring",
 "fees-charges": r"fee|charge|minimum balance|fall-below",
}

def tag(text, table):
    return [k for k, pat in table.items() if re.search(pat, text, re.I)]

def main():
    cfg = json.loads((ROOT / "config.json").read_text())
    as_of = date.fromisoformat(cfg["as_of"])
    y, m = as_of.year, as_of.month - cfg["window_months"]
    while m <= 0: m += 12; y -= 1
    start = date(y, m, min(as_of.day, 28))
    raw, files = [], sorted((ROOT / "data" / "raw").glob("*.json"))
    for f in files:
        data = json.loads(f.read_text())
        for it in data:
            it["_raw_file"] = f.name
            raw.append(it)
        print(f"{f.name}: {len(data)}")
    seen_url, seen_title, items, seen_fuzzy = set(), set(), [], []
    for it in raw:
        title = (it.get("title") or "").strip()
        d = it.get("date") or ""
        if not title or not re.match(r"\d{4}-\d{2}-\d{2}$", d):
            continue
        if not (start.isoformat() <= d <= as_of.isoformat()):
            continue
        url = (it.get("url") or "").split("?")[0]
        tkey = re.sub(r"[^a-z0-9]+", "", title.lower())[:90]
        if (url and url in seen_url) or tkey in seen_title:
            continue
        if len(title.split()) < 4:  # quote/profile stub pages
            continue
        toks = set(re.findall(r"[a-z0-9]+", title.lower()))
        dup = False
        for prev_toks, prev_date in seen_fuzzy:
            if abs((date.fromisoformat(d) - prev_date).days) <= 2 and toks and prev_toks:
                if len(toks & prev_toks) / len(toks | prev_toks) > 0.72:
                    dup = True; break
        if dup:
            continue
        seen_fuzzy.append((toks, date.fromisoformat(d)))
        seen_url.add(url); seen_title.add(tkey)
        text = title + " " + (it.get("excerpt") or "")
        banks = sorted(set(it.get("bank") or []) | set(tag(text, BANKS)))
        it["bank"] = [b for b in banks if b in BANKS]
        it["products"] = sorted(set(it.get("products") or []) | set(tag(text, PRODUCTS)))
        it["topics"] = tag(text, TOPICS)
        if "tmgm.com" in (it.get("source") or ""):  # syndicated FX research notes, not bank marketing signal
            continue
        if not it["bank"] and not ({"rates-deposits", "wealth-products"} & set(it["topics"])):
            continue  # keep only SG rates/wealth market context when no bank named
        it["sentiment"] = score_text(text)
        it.setdefault("type", "news")
        items.append(it)
    items.sort(key=lambda x: (x["date"], x["title"]))
    out = ROOT / "data" / "items.json"
    out.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    print(f"items: {len(items)} (from {len(raw)} raw) -> {out}")

if __name__ == "__main__":
    main()
