#!/usr/bin/env python3
"""Merge data/raw/*.json -> data/items.json: validate, dedupe, tag, score.

Phase B: Chinese bank/product/topic patterns (simplified + traditional),
CJK-aware dedupe (Chinese titles have no spaces), per-item language
(en/zh/mixed by script counts) and inferred source market with basis
(scripts/phase_b.py). Collection no longer SG-only: per-market editions
in config.json feed the same pipeline.
"""
import json, re, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from sentiment import score_text, detect_language
from phase_b import infer_market

ROOT = Path(__file__).resolve().parent.parent
BANKS = {"OCBC": r"(?<![a-z])ocbc(?![a-z])|oversea-chinese|华侨银行|華僑銀行|华侨銀行|華僑银行",
         "DBS": r"(?<![a-z])dbs(?![a-z])|development bank of singapore|星展银行|星展銀行",
         "UOB": r"(?<![a-z])uob(?![a-z])|united overseas bank|大华银行|大華銀行|大华銀行|大華银行"}
PRODUCTS = {
 "premier-banking": r"premier|privilege|treasures|private bank|私人银行|私人銀行|优先理财|優先理財|贵宾理财|貴賓理財",
 "savings-account": r"savings account|360 account|multiplier|one account|bonus\$aver|bonus saver|储蓄账户|儲蓄賬戶|储蓄户头|儲蓄戶口|活期存款",
 "fixed-deposit": r"fixed deposit|time deposit|\bfd\b rate|定期存款|定存",
 "wealth-investment": r"wealth|investment|unit trust|digiportfolio|robo|fund|etf|structured|理财|理財|财富管理|財富管理|投资|投資|基金|家族办公室|家族辦公室",
 "cards": r"credit card|debit card|cashback card|信用卡|借记卡|借記卡",
 "app-digital": r"\bapp\b|digital bank|paynow|online banking|mobile banking|手机银行|手機銀行|网上银行|網上銀行|数码银行|數碼銀行|数字银行|數字銀行",
 "scams-security": r"scam|fraud|phishing|security|breach|诈骗|詐騙|欺诈|欺詐|钓鱼|釣魚|保安|安全",
 "rates": r"interest rate|deposit rate|rate cut|rate hike|fed\b|federal reserve|利率|息率|美联储|美聯儲",
 "earnings": r"earnings|net profit|quarterly|dividend|results|盈利|净利润|淨利潤|净利|淨利|业绩|業績|股息|派息|财报|財報",
 "service": r"outage|disruption|complaint|branch|queue|service|故障|中断|中斷|投诉|投訴|分行|服务|服務|排队|排隊",
 "campaign": r"campaign|promotion|launch|partnership|sponsor|推广|推廣|优惠|優惠|推出|合作|赞助|贊助|活动|活動",
 "esg": r"sustainab|green|esg|climate|carbon|可持续|可持續|绿色|綠色|气候|氣候|碳中和",
 "leadership": r"ceo|chief executive|chairman|appoint|resign|succession|总裁|總裁|主席|委任|任命|辞职|辭職|卸任|接班",
}
TOPICS = {
 "rates-deposits": r"fixed deposit|deposit rate|savings account|interest rate|t-bill|ssb|定期存款|定存|存款利率|储蓄|儲蓄|利率",
 "wealth-products": r"premier|treasures|privilege|wealth|investment|unit trust|digiportfolio|理财|理財|财富|財富|私人银行|私人銀行|家族办公室|家族辦公室",
 "earnings-market": r"earnings|net profit|dividend|shares|stock|selloff|sell-off|sti|盈利|净利|淨利|股息|派息|股价|股價|股票|抛售|拋售|业绩|業績",
 "service-digital": r"outage|app\b|digital|paynow|branch|complaint|故障|中断|中斷|手机银行|手機銀行|数码|數碼|分行|投诉|投訴",
 "scams-security": r"scam|fraud|phishing|breach|security|诈骗|詐騙|欺诈|欺詐|钓鱼|釣魚",
 "campaigns-brand": r"campaign|promotion|launch|sponsor|award|partnership|推广|推廣|优惠|優惠|推出|赞助|贊助|获奖|獲獎|合作|活动|活動",
 "strategy-leadership": r"ceo|strategy|acqui|expansion|restructur|layoff|hiring|战略|戰略|收购|收購|扩张|擴張|裁员|裁員|招聘|总裁|總裁",
 "fees-charges": r"fee|charge|minimum balance|fall-below|收费|收費|手续费|手續費|最低存款|最低結餘|最低结余",
}

def tag(text, table):
    return [k for k, pat in table.items() if re.search(pat, text, re.I)]

def title_tokens(title):
    """Latin words + CJK bigrams, for fuzzy dedupe across languages."""
    toks = set(re.findall(r"[a-z0-9]+", title.lower()))
    cjk = re.findall(r"[\u4e00-\u9fff]", title)
    toks |= {"".join(cjk[i:i + 2]) for i in range(len(cjk) - 1)}
    return toks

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
        if "youtube.com/watch" in url:  # v= param is the video identity
            m = re.search(r"[?&]v=([\w-]+)", it.get("url") or "")
            url = url + "?v=" + m.group(1) if m else url
        tkey = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", title.lower())[:90]
        if (url and url in seen_url) or tkey in seen_title:
            continue
        cjk = len(re.findall(r"[\u4e00-\u9fff]", title))
        if it.get("type") != "social" and len(title.split()) < 4 and cjk < 8:
            continue  # quote/profile stub pages (curated social exempt)
        toks = title_tokens(title)
        dup = False
        for prev_toks, prev_date in (seen_fuzzy if it.get("type") != "social" else []):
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
        if any(s in (it.get("source") or "").lower() for s in ("tmgm.com", "fxstreet")):
            continue  # syndicated FX research notes attributed to banks, not marketing signal
        if not it["bank"] and not ({"rates-deposits", "wealth-products"} & set(it["topics"])):
            continue  # keep only rates/wealth market context when no bank named
        it["sentiment"] = score_text(text)
        it["language"] = detect_language(text)
        it["market"], it["market_basis"] = infer_market(it)
        it.setdefault("type", "news")
        items.append(it)
    items.sort(key=lambda x: (x["date"], x["title"]))
    out = ROOT / "data" / "items.json"
    out.write_text(json.dumps(items, indent=1, ensure_ascii=False))
    from collections import Counter
    print(f"items: {len(items)} (from {len(raw)} raw) -> {out}")
    print("language:", dict(Counter(i["language"] for i in items)))
    print("market:", dict(Counter(i["market"] for i in items)))

if __name__ == "__main__":
    main()
