# Wealth-product news collection — notes

Window: 2026-09-17 to 2026-12-17 inclusive. Retrieved 2026-12-17.
Output: `news-wealth.json` (74 items). Builder/validator: `build_news_wealth.py` (rerun to regenerate; asserts count 50–90, unique ids/URLs, all dates in window, exact field set).

## Counts
- Month: 2026-09: 5 · 2026-10: 14 · 2026-11: 24 · 2026-12: 31
- Bank mentions (multi-bank items count for each): OCBC 45 · UOB 44 · DBS 40 · Standard Chartered 5 (Bonus$aver comparator) · MAS 1 · no bank 7 (T-bill/SSB/SPF items)
- Product tags: rates 41 · wealth-investment 29 · premier-banking 24 · savings-account 22 · fixed-deposit 18 · app-digital 11 · scams 5
- Type: review 37 · news 21 · press-release 13 · forum 3
- Paywalled: 6 (Business Times ×2, Straits Times ×2, Lianhe Zaobao ×1, Nikkei Asia ×1) — previews only, no bypass attempted.
- Engagement: null throughout; no reliable engagement counts were shown for the chosen items.

## Dating convention (important)
- News/press releases: publication or announcement date.
- Evergreen guides/reviews (MoneySmart, SingSaver, DollarsAndSense, Numbers.sg, TheMoneyBees, StashAway, Spill, etc.): dated by the explicit "rates as of / correct as of / checked / updated" date stated on the page, verified via browser.open where the date was not already explicit in search results (e.g. MoneySmart savings "current as of 11 December 2026", DollarsAndSense FD "rates correct as of 11 November 2026", SingSaver FD "rates as of 21 September 2026", MySweetRetirement November FD promo window 1–30 Nov).
- Promotion T&Cs/product pages: dated by promotion start (or T&C date where that is the dated artefact, e.g. UOB Privilege Account Dec promo T&Cs dated 30 Nov).
- Items whose date could not be verified were excluded rather than guessed (see Blocks).

## Queries run (browser.search, extensive)
OCBC Premier Private Client wealth 2026; DBS Treasures wealth 2026; UOB Privilege Reserve wealth 2026; Singapore FD rates Dec 2026 OCBC/DBS/UOB; OCBC 360/Bonus$aver 2026; DBS Multiplier/UOB One Nov–Dec 2026; T-bill cut-off Dec 2026 MAS; SSB Dec 2026/Jan 2027; MAS scam bank customers Oct–Dec 2026; DBS/OCBC/UOB app outage Nov 2026; site-restricted CNA/Business Times/MoneySmart wealth & deposit searches; Seedly OCBC/DBS/UOB; DollarsAndSense FD/T-bill Nov 2026; DBS digiPortfolio/digiWealth Nov–Dec; OCBC app wealth Oct–Nov; UOB TMRW wealth 2026; MAS measures Sep–Oct 2026; SingSaver FD/savings Dec 2026; OCBC/DBS/UOB press releases Nov–Dec; Reddit r/singaporefi savings Dec; HardwareZone FD 2026; Singapore banks wealth Sep 2026; OCBC/DBS/UOB Oct scam/outage; Bonus$aver Nov–Dec; UOB Stash Nov 2026; MAS monetary policy Oct 2026 SORA; Singapore FD/savings Sep 2026; OCBC gold/Bank of Singapore Nov; UOB Kay Hian/Azalea cyber MAS Dec 3; MAS DBS operational-risk multiplier Nov 4; UOB Q3 wealth fees Nov; FD Oct/Nov 2026; OCBC Premier Dividend+ Oct; DBS Treasures welcome Oct; scam losses Oct–Nov; Business Times deposit-battle date; Seedly savings/FD Sep–Oct; Singapore bank 18–22 Sep 2026; Sep 2026 OCBC/DBS/UOB scam police; T-bill auction 24 Sep 2026 1.92%.

browser.open verification included: MoneySmart FD Dec 2026 (rates as of 15 Dec), MoneySmart savings Dec 2026 (as of 11 Dec), MoneySmart UOB vs OCBC Premier (published 1 Oct, updated 2 Oct), CNA gold push (published 24 Nov), DollarsAndSense FD guide (11 Nov), SingSaver FD guide (21 Sep), MySweetRetirement FD Nov 2026, Business Times deposit-battle story (see Blocks).

## Blocks / exclusions
- Business Times "Singapore banks face rising funding costs as they raise rates in battle for deposits": full text fetched but no Published line in extraction; secondary listings disagreed (7 Dec vs 8 Dec 2026). Excluded for uncertain date. Its facts (OCBC 360 5.25%, UOB Stash 1.92%, DBS Multiplier 4.1%) are covered by dated CNA/OCBC items.
- Paywalled sources (Business Times, Straits Times, Zaobao, Nikkei): labelled `paywalled:true`, excerpts limited to preview-visible facts. No bypass.
- Excluded as pre-window: Scams Act passage 9 Sep (assent 24 Sep / publication 29 Sep item used instead), OCBC Premier Dividend+ increase effective 1 Sep, AsiaOne/MoneySmart September FD rates as of 2 Sep, DBS wealth centres Jun 2026, OCBC WoW avatar banking 1 Jul 2026, UOB digital-wealth Business Times piece ~Aug 2026, 10 Sep bank-sector article, SPF five-bank anti-scam operation 8 Sep.
- Excluded as unverifiable/low-authority: InfoHandle 27 Nov OCBC outage report (no corroboration found), Mothership late-Nov MAS-impersonation piece (article date not confirmed), MAS 3 Dec Azalea/UOB Kay Hian cyber alert (only secondary/archived copies with unclear dating found; no clean MAS/CNA original retrieved), Business Times DBS digiWealth AI-advice feature (publication date not confirmed), AssetVaultSG October savings guide (exact date not confirmed), MoneyDigest DBS 11.11 salary-crediting (only tag/archive page found).
- Near-duplicates trimmed to keep one item per URL and limit same-event repetition (e.g. extra DBS gold-token and UOB Stash guide duplicates removed).

## Gaps
- September is thin (5 items): the window starts 17 Sep and most September rate guides are evergreen pages updated later; not backfilled with pre-window material.
- Seedly: no usable in-window item surfaced despite targeted searches.
- Reddit r/singaporefi: no usable public in-window item surfaced; HardwareZone used for forum coverage instead (3 items).
- UOB Privilege Reserve: no current public threshold or product news found; the brand is largely absent from public marketing and pages redirect to Privilege Banking. No Reserve threshold was invented. Priority thresholds consistently found: DBS Treasures / OCBC Premier / UOB Privilege S$350,000; OCBC Premier Private Client and DBS Treasures Private Client S$1.5m.
- Bonus$aver is a Standard Chartered product (despite appearing in the OCBC topic list); included only as comparator/context with bank ["Standard Chartered"]. Standing max 5.85% since 1 May 2026; 7.35% headline includes temporary sign-up bonuses.
- DBS digiPortfolio: mostly promotion T&Cs in-window, little independent review/news.
- OCBC app: app-store listing updates and outage reports found, few dated feature-launch articles in-window.
- December skew (31/74) reflects many rate guides explicitly checked/updated in December; September–October rely more on dated news and promotion starts.

## Key rate context captured
- OCBC 360 max 5.25% from 1 Dec 2026 (realistic Salary+Save+Spend 2.75% on S$100k); DBS Multiplier max 4.10%; UOB One max EIR 1.90% on S$150k; UOB Stash max EIR 1.92% on S$100k from 1 Nov.
- 12-month FDs by mid-Dec: OCBC 1.95% online, UOB 1.70%, DBS 1.00% (small balances) / 0.05% from S$20k.
- T-bill 6m cut-offs: 24 Sep 1.92%, 4 Nov 1.86%, 3 Dec 2.09%; 1y 15 Oct 1.92%. SSB Jan 2027: 1.87% yr1, 2.22% 10y avg.
