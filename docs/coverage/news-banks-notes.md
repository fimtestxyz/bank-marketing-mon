# NEWS collection notes — bank-marketing-mon (OCBC / DBS / UOB)

Window: 2026-09-17 to 2026-12-17 inclusive. Retrieved 2026-12-17 (SGT).
Output: `news-banks.json` — 79 items (46 press-release, 33 news; 18 paywalled).

## Counts (from written file, validated by parsing)

By month (item date): Sep 2026 (17–30 only) 10 · Oct 19 · Nov 30 · Dec 20.

By bank tag (multi-bank items count for each bank tagged; 105 tags over 79 items):
DBS 33 · OCBC 39 · UOB 33.

| Bank | Sep | Oct | Nov | Dec |
|---|---|---|---|---|
| DBS | 5 | 5 | 13 | 10 |
| OCBC | 6 | 9 | 13 | 11 |
| UOB | 3 | 7 | 10 | 13 |

## Method

- `browser.search` (news vertical where apt) with varied queries per bank per month and per topic;
  `browser.open` on promising results and on the OCBC newsroom index
  (https://www.ocbc.com/group/media/release/index) to verify date/title/excerpt.
- Every URL copied verbatim from search-result "Full URLs" lists or opened-page headers.
  No item included without a date verified in snippet or page, except one flagged
  `date_confidence:"low"` (BT Tan Su Shan Abu Dhabi item: event Mon 7 Dec, dated 8 Dec).
- Syndicated duplicates deduplicated to best source (e.g. UOB Q3 kept as Business Times only;
  Dec selloff kept as ST 11 Dec + SIAS weekly + ST 15 Dec, BT/Zaobao same-day duplicates dropped;
  earnings kept as bank press release plus one news angle where it added facts).
- Paywall convention: Straits Times, Business Times, Zaobao (English), ShareInvestor items are
  snippet-based previews marked `paywalled:true`; no paywall bypass attempted. CNA, bank
  newsrooms, Edge/SBR/Fintech News SG/MileLion etc. marked `false`. Campaign T&Cs PDFs from
  bank sites are typed `press-release` (they are bank-published campaign terms, dated by
  campaign start).

## Queries run (representative, ~40 batches)

Earnings/selloff: "DBS Bank earnings November 2026 Singapore", "OCBC earnings November 2026 net
profit", "UOB earnings third quarter 2026 profit", "DBS OCBC UOB shares December 2026 Fed hike
selloff", "Singapore banks DBS OCBC UOB September 2026",
"DBS OCBC UOB September 2026 shares record high Fed rate hike",
`"Singapore banks" shares October 2026 record high retreat DBS OCBC UOB`,
"Singapore banks analysts 2027 tough November 2026 CNA DBS OCBC UOB".

Per bank/month: "DBS Bank October 2026 Singapore announcement", "OCBC Bank October 2026
announcement Singapore", "UOB October 2026 announcement Singapore bank", "DBS Bank September
2026 launch digital", "OCBC September 2026 launch wealth", "UOB September 2026 launch Singapore",
"DBS Bank December 2026 announcement Singapore", "OCBC December 2026 announcement",
"UOB December 2026 announcement bank", "UOB September 2026 Singapore SME ASEAN launch
partnership", "DBS September 2026 Singapore SME wealth launch announcement",
"UOB November 2026 wealth partnership launch Singapore", "UOB December 2026 press release
Singapore wealth AI", "DBS December 2026 wealth gold vault expansion".

Topics: "Singapore bank outage DBS OCBC UOB October November 2026", "DBS Tan Su Shan November
December 2026 interview strategy", "OCBC Tan Teck Long November 2026 strategy", "UOB Wee Ee
Cheong October November 2026", `"DBS" site:channelnewsasia.com November 2026 bank`, "Singapore
banks fixed deposit rates November December 2026 DBS OCBC UOB raise", "DBS card launch September
October November 2026 TravelLah Chromo", "OCBC card campaign November December 2026 Singapore",
"UOB card launch campaign October November 2026", "MAS DBS operational risk multiplier November
2026 digital disruptions", "Singapore banks scam fraud November December 2026 DBS OCBC UOB",
"Singapore bank fees charges 2027 DBS OCBC UOB December 2026".

Site-scoped: "site:dbs.com newsroom November 2026 DBS Singapore", "site:ocbc.com media release
November 2026 OCBC", "site:uobgroup.com newsroom November 2026 UOB", `"Singapore, 2026" DBS
newsroom October 2026 launch`, "OCBC media release September October 2026 site:ocbc.com",
"UOB news release October November December 2026 AI hiring".

Verification/targeted: "DBS December 2026 USDC JPMorgan tokenised launch", "OCBC wholesale
banking November 23 2026 Next Frontier", "DBS newsroom September 2026 Singapore 2026 press
release gold SME AI", "UOB news release December 2026 Kinexys reskill AI", `"UOB" October 27
2026 AI S$900 million Champions`, "DBS appointed Gautam Banerjee board October 1 2026", "OCBC
blocks AI agents Muse December 6 2026 Straits Times", `"OCBC blocks AI agents" Muse Straits
Times December 2026`, "DBS sued 1MDB November 2026 billion", "UOB Painting of the Year October
2026 Tharman", "DBS Asia Future Forward conference October 12 2026 Lawrence Wong", `"18
September 2026" DBS OR OCBC OR UOB Singapore bank`, "OCBC HSBC Indonesia wealth acquisition
completion 2026", `"Singapore banks face rising funding costs in deposit battle" Business Times
date`, "DBS Circle USDC mint redeem 18 November 2026 press release", `"S'pore borrowers could
face higher loan repayments" Straits Times December 2026 published`, `"Size isn't everything"
OCBC chief Tan Teck Long Straits Times November 2026`.

## Sources reached / blocked

Reached and used: OCBC, DBS, UOB newsrooms; CNA; Zaobao English; Singapore Business Review;
Fintech News Singapore; MileLion; MDDI; Singapore Police Force; SIAS; Caproasia; Longbridge;
FinTechAsia; Asian Banking and Finance; InSingapura; BusinessNews; PRNewswire via TMCnet.
Snippet-only (paywalled, marked): Straits Times (6), Business Times (6 + 1 via ShareInvestor),
Zaobao (5, marked conservatively). Edge Singapore items found but mostly duplicates of kept
sources. Reuters items found were pre-window (see exclusions).

Caution — recycled content: The Asian Banker pages surfaced with December "updated" dates for
old stories (DBS Nov 2023 outage; OCBC–HSBC Indonesia deal signed 4 May 2026). Both excluded.
DBS–Avaloq was initially mis-dated October by a secondary source; verified as 25 Sep 2026 from
DBS newsroom and filed in September.

## Exclusions (pre-window or unverified)

- Before 2026-09-17: DBS/OCBC/UOB Swift tokenised SGD (10 Sep); DBS Chromo (5 Sep) and
  TravelLah! launch (13 Sep); DBS 1MDB lawsuit filed 9 Sep 2026 (later Oct/Dec follow-ups not
  used either, to avoid implying an in-window filing); UOB Visa Infinite tiers (22 Jul);
  OCBC WoW AI avatar / 600 RM hiring (1 Jul); OCBC–HSBC Indonesia wealth deal (4 May);
  UOB Asset Management sale to AllianzGI (5 Aug).
- Unverified: OCBC evening outage 27 Nov (single low-authority source, uncorroborated);
  ST "Markets this week" UOB/Fed piece (publication date not confirmed); Bank of Singapore DPM
  private-markets release (only an anomalous URL surfaced); UOB Money Town launch 13 Nov
  (only bank social posts found).

## Coverage gaps per bank/month

- September is thinnest (10 items) because the window starts 17 Sep and several headline
  launches fell just before it; UOB-Sep has only 3 tags (AI Ready 2.0 + two shared market/gold
  items). No UOB September press release beyond AI Ready 2.0 was found.
- November is densest (30) due to Q3 earnings for all three banks plus tokenisation/AI launches.
- OCBC has the most tags (39) because its newsroom index is complete and crawlable; DBS/UOB
  rely more on news coverage and campaign T&Cs. UOB December press releases were scarce —
  December UOB coverage leans on AI/hiring news, campaigns and shared selloff items.
- Outages: only two verified in-window items (OCBC 23 Oct disruption; 13 Nov Microsoft email
  outage). DBS service-reliability angle is covered via the MAS operational-risk multiplier cut
  inside the DBS Q3 release (4 Nov). No verified DBS/UOB customer-facing outage found in window.
- Fees: covered via UOB card annual-fee removal (1 Oct), OCBC Securities commission removal
  (Oct SG, Dec US) and deposit-rate moves; no general 2027 fee-schedule announcements found.
- Dec selloff arc is well covered: 2 Dec (16–20% below highs), Fed hike 9 Dec, 11 Dec falls,
  week-to-11-Dec SIAS summary, 15 Dec UOB 52-week low; plus borrower/deposit-rate impact pieces.
