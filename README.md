# bank-marketing-mon

Sentiment monitoring of OCBC, DBS and UOB (Singapore local banks) across news and
social media, with a wealth-products focus — built for an OCBC marketing manager who
needs full visibility: a chronological, filterable record of posts and news, sentiment
trends, share of voice, topic analysis, and evidence-grounded content-marketing
strategy recommendations.

Default window: **past N=3 months** (configurable). First run: 2026-09-17 → 2026-12-17,
749 items; Phase B expansion (below) takes the same window to 1,357 items.

## Quick start

```bash
python3 scripts/collect_rss.py     # Google News RSS (en-SG + config editions) -> data/raw/rss-<date>.json
python3 scripts/collect_rss.py --editions-only --out data/raw/rss-phaseb-<date>.json  # Phase B markets/languages only
python3 scripts/ingest.py          # merge data/raw/*.json -> data/items.json (tag + sentiment)
python3 scripts/analyse.py         # -> analysis/summary.json
python3 scripts/fetch_icons.py     # -> web/icons/ publisher favicons (cached, one request/domain)
python3 scripts/build_web.py       # -> web/index.html (standalone, no CDN, icons embedded)
python3 scripts/digest.py          # manual director digest (on demand only, no schedule)
python3 scripts/digest.py --days 14 --out digest.md
open web/index.html
```

Change the window in `config.json` (`window_months`, `as_of`) or pass
`--months N --as-of YYYY-MM-DD` to `collect_rss.py`. Curated collections
(search-verified news, social posts) live in `data/raw/curated-*.json` /
`social-*.json` with provenance per item; drop new raw files in `data/raw/` and
re-run ingest → analyse → build_web.

## Architecture

| Stage | Script | Output |
|---|---|---|
| Collect (news) | `scripts/collect_rss.py` | `data/raw/rss-<date>.json` |
| Collect (curated) | manual/agent search, verified dates | `data/raw/curated-*.json`, `data/raw/social-*.json` |
| Ingest | `scripts/ingest.py` | `data/items.json` — validated, deduped, bank/product/topic tagged, sentiment-scored |
| Sentiment | `scripts/sentiment.py` | lexicon score + label + dimension + rationale per item |
| Analyse | `scripts/analyse.py` | `analysis/summary.json` — trends, share of voice, topics, weekly spikes |
| Insights | `analysis/insights.md` | dot-connecting analysis + OCBC strategy (human/agent-written, evidence-traced) |
| Web UI | `scripts/build_web.py` + `web/template.html` | `web/index.html` — bright/clean director UI with publisher favicons on every cited card: executive verdicts, connection threads, competitor-response gaps, banks compared, cited timeline with filters, topics/products, strategy; every aggregate drills to cited source items |

Item schema: `id, date, bank[], products[], topics[], source, title, excerpt, url,
type (news|press-release|review|social|forum), paywalled, retrieved_at, engagement,
sentiment {score, label, dimension, rationale[]}` plus Phase B fields
`language (en|zh|mixed)`, `market` + `market_basis` (inferred, basis stated),
and collector provenance (`edition`, `market_hint`, `source_url`) on RSS items.

## Sentiment method

Reproducible lexicon scorer (`scripts/sentiment.py`): curated finance/banking terms
with weights, negation flip within 3 tokens, intensifier scaling,
`score = tanh(sum/4)` in [−1, 1]; labels at ±0.15. Each item also gets a dimension
(market / product-service / corporate) so share-price noise can be separated from
customer-facing sentiment. Every score carries its matched-term rationale.
Phase B made the lexicon **bilingual**: Chinese finance/marketing terms
(simplified + traditional) matched longest-first with span exclusion, negation
within 3 chars, intensifier scaling; rationale entries carry `lang`. Limits:
under-scores neutral-toned good news (rate rises, launches), over-weights
stacked market headlines. Directional and comparative, not ground truth.

## Data sources & limits

- **Google News RSS**: en-SG plus Phase B per-market editions (zh-SG, zh-HK,
  zh-TW, en-HK, en-MY, en-ID in `config.json` `editions`; SG-only exclusion
  reversed). Broad, rerunnable, no key, paced with backoff (429/503).
  Headline-level only; syndicated duplicates deduped fuzzily (CJK bigrams);
  noise filtered at ingest (syndicated FX research notes incl. FXStreet,
  stub pages). Note: zh-SG mostly surfaces English coverage — SG Chinese
  headlines are thin via this route (6 中文 items infer to SG).
- **Curated search** (Straits Times, Business Times, CNA, Zaobao, Edge, MoneySmart,
  Seedly, DollarsAndSense, SingSaver, Beansprout, bank newsrooms): dates verified
  per item. Paywalled sources are labelled previews only — no paywall bypass.
  Evergreen rate guides dated by their stated "rates as of" date.
- **Social**: Instagram/Facebook/Threads via connected accounts + public social
  search. No X route; LinkedIn/WeChat/RedNote not covered (closed without
  official access — no login-wall scraping, gaps labelled). Search-returned excerpts are summaries, not verbatim
  (official Instagram posts are verbatim). Engagement recorded only when genuinely
  shown; abbreviated counts stored as null. See `docs/coverage/` for per-source
  methods, blocks and gaps.
- September and December in the first run are partial months (window edges).

## Findings (first run)

See `analysis/insights.md` and the Web UI. Headline: DBS loudest (38.5% share of
voice), OCBC best sentiment (+0.078) and best product/service trend into December;
OCBC 360 rate rise (30 Nov) was the quarter's best-earned product moment; DBS
dominates wealth-products volume ~2.5:1 over OCBC Premier despite weaker sentiment.

## Phase A (UPGRADE.md) — governance, calendar, campaigns & RM kit, manual digest

Shipped 2026-12-17 per UPGRADE.md Phase A (modules 3a/3b/3e/3g). All owner-editable
state is config, rendered into the UI at build time by `scripts/phase_a.py`:

| Module | Edit this | Notes |
|---|---|---|
| Governance & cross-border matrix (3e) | `config/governance.json` | Template with EXAMPLE rows only until Compliance supplies approved markets; checklist + approvals log included. Competitor activity types are checked against the matrix and flag "would need approval" while template-only. |
| Strategy & calendar planner (3a) | `config/calendar.json` | 2027 quarters/months, EXAMPLE planning slots with audience/objective/funnel/channel fields, competitor spike-week rhythm from the feed, investment-vs-SOV scaffold (empty state until `budget_sgd` supplied — never invented). Only Sep-Dec have feed history; other months say so. |
| Campaign & journey tracker + RM kit (3b) | `config/rm-kit.json`, `content/rm-kit/*.md` | Funnel-stage tags inferred from keywords with basis shown (368/749 tagged; untagged stay untagged); 21 inferred bank x theme campaign clusters; 4 RM entries (360 explainer, gold, protection, wealth proof) with talk tracks, objections and per-claim cited evidence, all `draft-pending-compliance-review`. |
| Manual digest (3g) | `scripts/digest.py` | `python3 scripts/digest.py [--days N] [--as-of YYYY-MM-DD] [--out file]` — cited weekly-style summary. Manual only; no cron/schedule. |

Deferred at Phase A: real approved markets/budget/approvals (owner/Compliance input). Phase C scorecard shipped later (below).

## Phase B (UPGRADE.md) — Chinese sentiment, source markets, events radar

Shipped 2026-12-17 per UPGRADE.md Phase B (modules 3c/3f + §4.1). Dataset
749 -> 1,357 items (English 1,018 / 中文 338 / mixed 1); re-scoring changed
zero pre-existing items.

| Module | Where | Notes |
|---|---|---|
| Chinese sentiment (§4.1) | `scripts/sentiment.py` | Bilingual lexicon (simplified + traditional), negation/intensifiers, per-item rationale with `lang`; language detected by script counts. Chinese coverage collected via zh editions with full provenance/citations/favicons. |
| Source-market localisation (3f) | `scripts/phase_b.py`, Markets section | Per-item inferred market (subsidiary phrasing > publisher domain > edition hint > unknown; basis on card). Per-market SOV/sentiment/language/wealth-share/positive-rate; premium-expression proxies; governance cross-reference: all markets observation-only until Compliance approves. SG 433 / HK 283 / TW 162 / MY 89 / ID 36 / unknown 343. |
| Events & partnerships radar (3c) | `scripts/phase_b.py`, `config/events.json`, Events radar section | Inferred category tagging with basis (58 tagged); bank x category matrix; whitespace vs OCBC (UOB arts-culture 12 vs OCBC 0; DBS partnership-launch 20 vs OCBC 8); upcoming only when a future date is stated in text (none in window); our-events registry + post-event scorecard template, empty states until internal data. Gala/golf/sponsorship tag zero in news titles — stated, not filled. |
| Timeline | Language + Market filters | Every card badges language (中文/mixed) and inferred market. |

Deferred at Phase B: approved source markets (Compliance), internal event metrics,
social access (X/LinkedIn/WeChat/RedNote). Phase C scorecard shipped later (below).

## Phase C (UPGRADE.md) — effectiveness scorecard

Shipped 2026-12-17 per UPGRADE.md Phase C (module 3d framework + proxies;
CRM/budget integration remains spec/contract until owner data access and a
hosting/gating decision). Scorecard section sits after Events radar, before
Strategy: prove contribution, then decide what to do next.

| Piece | Where | Notes |
|---|---|---|
| Measures framework | `scripts/phase_c.py`, Scorecard section | 16 measures in the 4 JD groups (contribution / eligible-audience engagement / client-experience quality & follow-up / effectiveness, budget discipline, compliant delivery), each with definition, formula, source, owner, cadence, and status: 6 PROXY-live from the cited feed, 10 explicit empty states stating the exact data requirement. |
| Attribution model | Scorecard section, `config/scorecard.json` | sourced (first-touch) vs influenced (assisted, 30-day window default) vs proxy tiers; guardrails: Business owns acquisition targets, tiers never summed without an overlap policy, proxies labelled and drill to cited items. |
| Live proxies | `scripts/phase_c.py` | SOV vs sentiment efficiency (OCBC SOV 32.3% but 35.6% of positive voice, mean +0.067), wealth voice-gap monthly trend, campaign-cluster engagement, protection-topic ownership, market/language coverage, competitor-response lag (inferred clusters), events whitespace. Each with basis + limits + evidence drawer. |
| Budget discipline | `config/scorecard.json` | Planned vs actual vs SOV outcome scaffold; ships empty (nulls) until owner/finance figures supplied. Competitor spend never estimated. |
| Compliant delivery | Scorecard section | Tracker counts tied to Phase A governance (matrix template status, initiative approval status, approvals recorded, RM kit status). Rate intentionally not computed while inputs are template/EXAMPLE. |
| Extract contract + validator | `docs/scorecard-extract-contract.md`, `scripts/validate_extract.py`, `config/scorecard-extract.example.{json,csv}` | Aggregate-only CRM extract (campaign x market x segment x stage x attribution x period); validator rejects PII-shaped/unknown fields, bad enums, duplicates; computes contribution metrics when valid. EXAMPLE extract is invented, labelled, never merged into real measures. Real extract slot empty (`extract_path: null`). |

Deferred / decisions: CRM + budget data ownership and cadence, contribution
targets, approved source markets (Compliance), and hosting/gating before any
real internal figures go on the public site.

## Influencer Radar — who is actively talking about OCBC?

Shipped 2026-12-17 (post-Phase-C module). Social collection expanded
60 → 130 cited posts (Instagram 79, Facebook 35, Threads 13, YouTube 3;
69 new in `data/raw/social-influencer-2026-12-17.json`, EN + ZH creator
sweeps; YouTube dates flagged ±1 day, engagement null). Dataset
1,357 → 1,427 items.

| Piece | Where | Notes |
|---|---|---|
| Voice leaderboard | `scripts/influencers.py`, Influencer radar section (after Events radar, before Scorecard) | 89 voices classified bank-official / media / creator-influencer / community / unknown with basis shown; posts, last-active + ACTIVE flag (30d), per-bank counts + mean sentiment, wealth posts, languages/markets, genuine engagement totals; filters bank/platform/type/language/active; every voice drills to cited posts. |
| Competitor voice map | Influencer radar section | OCBC-only 17 voices (15 active) · DBS-only 16 (13) · UOB-only 9 (3) · multi-bank 42 (26) — inferred from observed posts, absence ≠ exclusivity. Sentiment asymmetry from single-bank posts only (Kopi Notes spread 0.421). |
| Winnable shortlist | Influencer radar section | Inferred logic documented in UI: active non-bank voice + wealth-topic post + already talks OCBC → 9 voices (incl. Beansprout, Unique Prime Consultant, SingSaver, First World Citizens, Chill Yield Corner). Competitor-exclusive active creators: 11. Human review + compliance first. |
| KOL registry | `config/influencers.json` | 84 observed non-bank voices seeded "observed — not contacted"; tier/market/language/relationship owner-editable; followers null until verified, never estimated; MAS advertising/disclosure + Governance-matrix flags on every entry. |

Limits: social search is ranked, not exhaustive; excerpts are summaries
except official Instagram captions; engagement genuine-only (89/130 posts);
no follower/reach data; X/LinkedIn/TikTok/RedNote/WeChat not covered
(no login-wall scraping). Author-type is rule-based inference, owner can
override in the registry.

## Phase 1 bridge layer — signal → outcome proof on MOCK data (2026-12-19)

External-signal → internal-outcome bridge built per the 2026-12-19 audit/plan,
**on labelled synthetic data only** (see `docs/bridge-phase1.md`). Run
`python3 scripts/build_bridge.py`: generates a deterministic MOCK CRM/campaign
aggregate extract (`data/mock/`, conforms to the Phase C contract, validator
passes), joins MOCK outcomes to the REAL cited signal (OCBC SOV/sentiment by
period × market × product; sourced vs influenced side by side, never summed;
descriptive, not causal), runs governance as runtime (PII-shape scanner blocks
the build, consent/purpose + risk-tier metadata, export gate blocking
high-impact export without an approval record — shipped approver is MOCK,
hash-chained audit log), writes a BI-ready CSV pack + metric dictionary
(`analysis/bridge/bi/`), an A/B panel on MOCK experiments (lift, significance,
segment splits, underpowered verdicts), and threshold alert records with cited
evidence (`analysis/bridge/alerts-digest.md`; file only — no Teams/email send,
no schedule). Mock figures never merge into real scorecard measures; the
public site and `extract_path: null` are unchanged. Real data, gating,
delivery and predictive/NBA remain Phase 2/3 (needs OCBC systems/decisions).
