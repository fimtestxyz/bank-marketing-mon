#!/usr/bin/env python3
"""Fetch one favicon per publisher domain, cache in web/icons/.

Respectful: exactly one primary request per domain (https://<domain>/favicon.ico);
only on failure, one homepage fetch to parse <link rel=icon>, and only then the
Google favicon service as a last resort. Provenance per domain is recorded in
web/icons/manifest.json. Icons are normalised to 32x32 PNG. Domains that yield
nothing usable are recorded as fallback (the UI renders an initial-letter avatar).
"""
import io, json, re, sys, time
import urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "web/icons"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}

# Publisher display name (as collected in data/items.json) -> publisher domain.
# Needed because 551 items link via Google News redirects; the originating
# site is the publisher, not Google.
SOURCE_DOMAINS = {
    "The Business Times": "businesstimes.com.sg", "Business Times": "businesstimes.com.sg",
    "Business Times via ShareInvestor": "businesstimes.com.sg",
    "The Straits Times": "straitstimes.com", "Straits Times": "straitstimes.com",
    "Beansprout - Singapore’s Leading Financial Insights Platform - Growbeansprout.com": "growbeansprout.com",
    "Instagram": "instagram.com", "Facebook": "facebook.com", "Threads": "threads.com",
    "The Edge Singapore": "theedgesingapore.com", "Options, The Edge": "theedgesingapore.com",
    "The Edge Malaysia": "theedgemalaysia.com", "EdgeProp Singapore": "edgeprop.sg",
    "联合早报": "zaobao.com.sg", "Zaobao": "zaobao.com.sg",
    "OCBC": "ocbc.com", "OCBC Hong Kong": "ocbc.com.hk", "OCBC via SGX": "ocbc.com",
    "DBS": "dbs.com", "DBS Bank Ltd": "dbs.com",
    "UOB": "uob.com.sg", "UOB via SGX": "uob.com.sg", "UOB Kay Hian": "uobkh.com.sg",
    "The MileLion": "milelion.com", "MileLion": "milelion.com",
    "The Smart Investor": "thesmartinvestor.com.sg",
    "Singapore Business Review": "sbr.com.sg", "CNA": "channelnewsasia.com",
    "MoneySmart": "moneysmart.sg", "Hubbis": "hubbis.com", "FF News": "ffnews.com",
    "AsiaOne": "asiaone.com", "Yahoo Finance Singapore": "sg.finance.yahoo.com",
    "Yahoo Finance": "finance.yahoo.com",
    "Asian Banking & Finance": "asianbankingandfinance.net",
    "Asian Banking and Finance": "asianbankingandfinance.net",
    "WealthBriefingAsia": "wealthbriefingasia.com", "Wealth Briefing Asia": "wealthbriefingasia.com",
    "Wealth Briefing": "wealthbriefing.com", "WealthBriefing": "wealthbriefing.com",
    "Citywire": "citywire.com", "JournalArta": "journalarta.com", "Sethisfy": "sethisfy.com",
    "DollarsAndSense.sg": "dollarsandsense.sg", "DollarsAndSense": "dollarsandsense.sg",
    "Moomoo": "moomoo.com", "The Standard (HK)": "thestandard.com.hk", "Syfe": "syfe.com",
    "Fintech Singapore": "fintechnews.sg", "Fintech News Singapore": "fintechnews.sg",
    "Expatica": "expatica.com", "South China Morning Post": "scmp.com",
    "Mainly Miles": "mainlymiles.com", "TheMoneyBees": "themoneybees.co",
    "BigGo Finance": "biggo.com", "The Star": "thestar.com.my",
    "BusinessToday Malaysia": "businesstoday.com.my", "Reuters": "reuters.com",
    "DANAMIC": "danamic.org", "The Kopi Notes": "thekopinotes.com",
    "WorldFirst": "worldfirst.com", "Dr Wealth": "drwealth.com",
    "Bloomberg.com": "bloomberg.com", "marketech apac": "marketechapac.com",
    "Numbers.sg": "numbers.sg", "Vietnam Investment Review - VIR": "vir.com.vn",
    "finews.asia": "finews.asia", "finews.com": "finews.com", "TheFinance.sg": "thefinance.sg",
    "Private Banker International": "privatebankerinternational.com",
    "Fund Selector Asia": "fundselectorasia.com",
    "https://www.misslobang.com/": "misslobang.com", "MissLobang": "misslobang.com",
    "Livemint": "livemint.com", "Global Finance Magazine": "gfmag.com", "Spill": "spill.sg",
    "SoyaCincau": "soyacincau.com", "StashAway": "stashaway.sg", "StashAway Hong Kong": "stashaway.hk",
    "HardwareZone": "hardwarezone.com.sg", "GQ Hong Kong": "gqhongkong.com",
    "FinTechAsia": "fintechasia.ph", "Hype.MY": "hype.my", "Macau Business": "macaubusiness.com",
    "Longbridge": "longbridge.com", "ad-hoc-news.de": "ad-hoc-news.de", "AD HOC NEWS": "ad-hoc-news.de",
    "SingSaver": "singsaver.com.sg", "Marketing-Interactive": "marketing-interactive.com",
    "Mothership": "mothership.sg", "MIDA | Malaysian Investment Development Authority": "mida.gov.my",
    "Nubia Magazine!": "nubiamagazine.com", "ik.sg": "ik.sg", "Alvinology": "alvinology.com",
    "IBS Intelligence": "ibsintelligence.com", "VnExpress International": "e.vnexpress.net",
    "Stacked Homes": "stackedhomes.com", "PRNewswire via TMCnet": "tmcnet.com",
    "Lookup.sg": "lookup.sg", "NextInsight": "nextinsight.net", "CRN Asia": "crnasia.com",
    "Taipei Times": "taipeitimes.com", "Finextra Research": "finextra.com",
    "Goody Feed": "goodyfeed.com", "Zee Business": "zeebiz.com",
    "The Financial Brand": "thefinancialbrand.com", "Savings.sg": "savings.sg",
    "Dividend Titan": "dividendtitan.com", "BankAccount.sg": "bankaccount.sg",
    "eFinancialCareers": "efinancialcareers.com", "TRP | The Rakyat Post": "therakyatpost.com",
    "Moneycontrol.com": "moneycontrol.com", "BusinessLine": "thehindubusinessline.com",
    "MySweetRetirement": "mysweetretirement.com", "TheShutterWhale": "theshutterwhale.com",
    "NST Online": "nst.com.my", "Financial News London": "fnlondon.com",
    "Finance Magnates": "financemagnates.com", "The Asian Banker": "theasianbanker.com",
    "TheSmartLocal": "thesmartlocal.com", "Nikkei Asia": "asia.nikkei.com",
    "Trade Brains": "tradebrains.in", "The Singaporean Investor": "thesingaporeaninvestor.com",
    "SPH Media": "sph.com.sg", "Disruption Banking": "disruptionbanking.com",
    "Coindoo": "coindoo.com", "MDDI": "mddi.gov.sg", "Telugu Times": "thetelugutimes.com",
    "CoinDesk": "coindesk.com", "https://www.metroindia.net/": "metroindia.net",
    "Caproasia": "caproasia.com", "Business Standard": "business-standard.com",
    "Frontier Enterprise": "frontier-enterprise.com", "TheWire.in": "thewire.in",
    "TNGlobal": "technode.global", "Nation Thailand": "nationthailand.com",
    "PropNewsTime": "propnewstime.com", "Dealroom": "dealroom.co", "YouGov": "yougov.com",
    "FinTech Global": "fintech.global", "Tech in Asia": "techinasia.com",
    "Fortune": "fortune.com", "TradingView": "tradingview.com", "Euromoney": "euromoney.com",
    "Vietnam Economic Times": "en.vneconomy.vn", "DollarInterest": "dollarinterest.com",
    "BusinessNews": "businessnews.com.my", "Capital Times": "capitaltimes.asia",
    "Traders Union": "tradersunion.com", "The 420.in": "the420.in",
    "Singapore Police Force": "police.gov.sg", "TaxGuru": "taxguru.in",
    "Ledger Insights": "ledgerinsights.com", "Observatorio Blockchain": "observatorioblockchain.com",
    "FixedDepositRates.sg": "fixeddepositrates.sg", "Green Central Banking": "greencentralbanking.com",
    "Singapore Economic Development Board (EDB)": "edb.gov.sg",
    "Connected to India": "connectedtoindia.com", "Bilyonaryo Business": "bilyonaryo.com",
    "MyMoneyDecoder": "mymoneydecoder.com", "Google Play": "play.google.com",
    "Asset Publishing and Research": "theasset.com", "Manila Bulletin": "mb.com.ph",
    "The Manila Times": "manilatimes.net", "InSingapura": "insingapura.com",
    "Forbes": "forbes.com", "The Jakarta Post": "thejakartapost.com", "SIAS": "sias.org.sg",
    "Malay Mail": "malaymail.com", "Sassy Mama Singapore": "sassymamasg.com",
    "AsianInvestor Wealth": "asianinvestor.net", "Google": "google.com",
}

def norm_domain(host):
    host = (host or "").lower().strip()
    return host[4:] if host.startswith("www.") else host

def item_domain(item):
    """Originating publisher domain for an item (not the redirector).

    Phase B items carry source_url (publisher homepage from the RSS
    <source url=...> attribute), mapping new zh/market publishers without
    hand-maintaining SOURCE_DOMAINS for each one."""
    if item["source"] in SOURCE_DOMAINS:
        return SOURCE_DOMAINS[item["source"]]
    for key in ("source_url", "url"):
        host = norm_domain(urlparse(item.get(key) or "").netloc)
        if host and "news.google" not in host:
            return host
    return None

def fetch(url, timeout=12):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(2_000_000)

def normalise(data):
    """Return 32x32 PNG bytes or None if not a usable image."""
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        im.load()
        if im.width < 8 or im.height < 8:
            return None
        # ICO: pick largest frame
        if getattr(im, "n_frames", 1) and im.format == "ICO":
            sizes = im.ico.sizes() if hasattr(im, "ico") else []
            if sizes:
                im.size = max(sizes)
        im = im.convert("RGBA")
        # reject blank/placeholder icons (fully transparent or one flat colour)
        px = [p for p in im.getdata() if p[3] > 16]
        if not px or len(set(px)) < 2:
            return None
        # trim fully-transparent border, then fit into 32x32
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        im.thumbnail((32, 32), Image.LANCZOS)
        canvas = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        canvas.paste(im, ((32 - im.width) // 2, (32 - im.height) // 2), im)
        out = io.BytesIO()
        canvas.save(out, "PNG", optimize=True)
        try:  # palette-quantised copy is usually ~half the bytes at 32px
            q = canvas.quantize(colors=64, method=Image.FASTOCTREE)
            qout = io.BytesIO()
            q.save(qout, "PNG", optimize=True)
            if len(qout.getvalue()) < len(out.getvalue()):
                return qout.getvalue()
        except Exception:
            pass
        return out.getvalue()
    except Exception:
        return None

def try_url(url):
    try:
        status, ctype, data = fetch(url)
        if status == 200 and data:
            png = normalise(data)
            if png:
                return png
    except Exception:
        pass
    return None

def fetch_domain(domain):
    """Returns (png_bytes|None, provenance_str)."""
    png = try_url(f"https://{domain}/favicon.ico")
    if png:
        return png, f"https://{domain}/favicon.ico"
    # one homepage fetch, parse declared icon
    try:
        status, ctype, data = fetch(f"https://{domain}/")
        if status == 200 and b"<" in data[:200]:
            html = data.decode("utf-8", "replace")
            hrefs = re.findall(r'<link[^>]+rel=["\'][^"\']*icon[^"\']*["\'][^>]*>', html, re.I)
            cands = []
            for tag in hrefs:
                m = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
                if m:
                    cands.append(urljoin(f"https://{domain}/", m.group(1)))
            # prefer png/apple-touch, avoid svg (Pillow cannot rasterise)
            cands.sort(key=lambda u: (u.lower().endswith(".svg"), "apple" not in u.lower()))
            for u in cands[:2]:
                if u.lower().endswith(".svg"):
                    continue
                png = try_url(u)
                if png:
                    return png, u
    except Exception:
        pass
    # last resort: Google favicon service
    png = try_url(f"https://www.google.com/s2/favicons?domain={domain}&sz=64")
    if png:
        return png, f"google.com/s2/favicons?domain={domain}"
    return None, "fallback-initial"

def main():
    items = json.loads((ROOT / "data/items.json").read_text())
    domains = {}
    unmapped = []
    for i in items:
        d = item_domain(i)
        if d:
            domains[d] = domains.get(d, 0) + 1
        else:
            unmapped.append(i["source"])
    print(f"{len(domains)} domains for {sum(domains.values())}/{len(items)} items; unmapped sources: {sorted(set(unmapped))}")
    ICONS.mkdir(parents=True, exist_ok=True)
    manifest = {}
    if (ICONS / "manifest.json").exists():
        manifest = json.loads((ICONS / "manifest.json").read_text())
    ok = fb = 0
    for domain in sorted(domains, key=lambda d: -domains[d]):
        path = ICONS / f"{domain}.png"
        if path.exists() and domain in manifest and manifest[domain]["status"] == "ok":
            ok += 1
            continue
        png, prov = fetch_domain(domain)
        if png:
            path.write_bytes(png)
            manifest[domain] = {"status": "ok", "source": prov, "items": domains[domain], "bytes": len(png)}
            ok += 1
            print(f"ok   {domain} ({domains[domain]} items, {len(png)}B) via {prov[:70]}")
        else:
            manifest[domain] = {"status": "fallback", "source": prov, "items": domains[domain]}
            fb += 1
            print(f"FAIL {domain} ({domains[domain]} items) -> initial avatar")
        time.sleep(0.15)
    (ICONS / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))
    covered = sum(v["items"] for v in manifest.values() if v["status"] == "ok")
    print(f"\ndomains ok {ok}, fallback {fb}; items with real favicon {covered}/{len(items)}")

if __name__ == "__main__":
    main()
