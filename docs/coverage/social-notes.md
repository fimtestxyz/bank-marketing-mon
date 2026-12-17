# Social media collection notes — bank-marketing-mon

Window: 2026-09-17 to 2026-12-17 (Singapore time). Retrieved 2026-12-17.
Output: `social.json` — 61 posts. Dates in file run 2026-09-18 to 2026-12-15 (no qualifying post dated 2026-09-17 or 2026-12-16/17 was kept).

## Counts
- By platform: Instagram 41, Facebook 12, Threads 8. X: 0 (no X connector/route available in this task; not searched).
- By bank tag (posts can carry multiple banks, so sums exceed 61): OCBC 37, DBS 32, UOB 30.
- OCBC skew is real in the returned results, driven by the late-Nov/early-Dec OCBC 360 rate-rise news cycle (up to 5.25% from 1 Dec 2026).

## What was tried, per source

### social.search (Instagram + Facebook + Threads topic search)
- 6 calls, all with `since=2026-09-17`, `until=2026-12-17`, `top=25`:
  1. OCBC Premier / 360 / fixed deposit / app complaint
  2. DBS Treasures / Multiplier / fixed deposit / app down
  3. UOB Privilege / One / fixed deposit / app complaint
  4. Threads-only: OCBC savings promo, DBS digibank, UOB TMRW, SG fixed deposits
  5. Premier/Treasures/Privilege/new-to-bank priority banking
  6. App problems: DBS digibank not working, OCBC app login, UOB TMRW error, SG bank app outage (engagement ranking)
- Worked well; no login wall or rate limit. Raw pool after de-duplication by URL: 174 posts.
- Limitation: results are ranked/relevance-filtered, not exhaustive; many returned posts were non-Singapore (OCBC Indonesia/Malaysia, DBS India/Hong Kong/Taiwan, UOB Indonesia/Thailand) and were excluded as out of scope for "OCBC, DBS, UOB Singapore".
- Limitation: social.search returns an AI summary of each post (image/video content described), not always the verbatim caption. For those items, `excerpt` is the first ~280 chars of that returned summary — factual, but a paraphrase/description rather than quoted post text. Official-account Instagram items (below) have verbatim captions.
- Engagement: likes/comments are as shown by the search result. Abbreviated counts (e.g. "1.5K Likes") were NOT converted to a precise number — `engagement` is null for those items to avoid false precision. Shares were never shown by any route, so `engagement.shares` is null throughout.

### Instagram connector (`instagram-cli`, connected account)
- Read connector doc + read-commands reference first.
- `account-search` for "OCBC Singapore" returned empty; "OCBC" found official @ocbcbank. "DBS Bank" found @dbsbank; "UOB" found @uobgroup.
- `posts --username <official> --since 2026-09-17 --until 2026-12-17 --limit 20 --post-types POST,REEL` for each official account. Returned 34 (OCBC), 40 (DBS), 40 (UOB) rows — more than the requested limit, and including collaboration posts authored by other accounts (e.g. @bankofsg, pickleball/art accounts); only on-topic wealth/savings/app/campaign posts were kept (15 items).
- Timestamps from this CLI are UTC; converted +8h to Singapore date in the output.
- No rate limit hit. No further pages fetched (`has_next_page` was true, but the first page already covered the window's recent months; older Sep posts from official accounts may be under-represented).

### Threads connector (`threads-cli`, connected account)
- Read connector doc + read-commands reference first.
- `search --query "OCBC 360 Singapore" --recent 1 --first 20`: returned only 2 threads, both Indonesian/Malaysian OCBC loan-application chatter dated 2026-12-17 — not Singapore wealth/savings, excluded.
- `search --query "DBS Multiplier account Singapore" --first 10` (Top tab): zero edges returned.
- Threads coverage in the final file (8 posts) therefore comes from social.search's Threads platform results, which were far more on-topic. No Threads rate limit encountered; stopped direct CLI searching after the two probes above given poor yield and strict rate-limit warnings in the doc.

### Facebook connector (`facebook-cli`, connected account)
- Read connector doc first. `me` confirmed the account is connected.
- The Facebook CLI has no general free-text post search (per its doc, `social.search` is the route for free-text search across Facebook); it reads friends/timelines/groups/Pages the user manages. Official bank Pages (OCBC Singapore, DBS, UOB) are not Pages the user manages, so no direct Page-timeline read was attempted.
- Facebook coverage (12 posts) comes from social.search Facebook results, including one official OCBC Singapore Page post (2026-10-27 awards post) and a UOB Privilege Banking reel.

## Coverage gaps / caveats
- App complaints/praise: thin. Search surfaced mainly DBS digibank error screenshots (several from helper/community groups, likely migrant-worker users) and one Threads vent; OCBC/UOB app complaints did not surface in ranked results. Kept 3 representative DBS app items rather than many near-identical screenshots.
- Wealth-tier specifics (Premier/Treasures/Privilege thresholds, new-to-bank offers) come mostly from third-party comparison creators (Unique Prime Consultant, Bloombird, Wang Baoquan, SBC Asia-type posts), not official bank posts — official SG accounts posted little explicit Premier/Treasures/Privilege product marketing on Instagram in-window (more brand/campaign/FinTech Festival content).
- One selected Facebook URL (BuildWealth "Wealth management tiers" permalink) could not be matched back in the parsed pool and was dropped rather than reconstructed.
- Cross-posted duplicates (same content on IG + FB + Threads) were generally kept once, on the platform where it was first/best documented, except where platform-specific engagement differed materially.
- Nothing was fabricated: every item has a real returned URL, date, author and engagement (or null where abbreviated/unshown).

## Influencer Radar expansion — 2026-12-17 (second collection)
Output: `data/raw/social-influencer-2026-12-17.json` — 69 new posts
(Instagram 38, Facebook 23, Threads 5, YouTube 3), zero URL overlap with the
first collection. EN creator sweep: 10 social.search calls, 49 posts kept
from a 270-post pool (official accounts/news outlets/stock-only/non-SG
excluded; 25 previously-collected posts re-surfaced and excluded).
ZH sweep: 7 social.search calls with languages=["zh"], 17 posts kept —
dominated by the OCBC 360 5.25% cycle (30 Nov–2 Dec), DBS Physical Gold
Token launch (8–9 Dec) and monthly FD comparison infographics;
priority-banking ZH creator content essentially absent.
YouTube: 3 creator videos via browser.search + watch-page text. Watch pages
show title/description only — no publish date, channel field or engagement.
Channel identity from description text; dates estimated ±1 day from search
metadata and flagged `date_approx` in data and UI. Engagement null.
Dataset after ingest: 1,427 items, 130 social (the social exemption in
ingest also retains 1 post from the first raw file previously dropped by
fuzzy dedupe). Social excerpts from search remain summaries, not verbatim.
X/LinkedIn/TikTok/RedNote/WeChat still not covered — no login-wall scraping.
