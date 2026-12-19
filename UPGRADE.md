# UPGRADE.md — From sentiment monitor to International Wealth marketing command view

Status: **Phases A, B and C built and deployed 2026-12-17** (owner-approved).
Phase C shipped: 3d scorecard framework (16 measures in the 4 JD groups, each
with definition/formula/source/owner/cadence; 6 PROXY-live from the cited feed,
10 explicit empty states), attribution model with guardrails (sourced vs
influenced vs proxy; Business owns acquisition targets), live proxies (SOV vs
sentiment efficiency, wealth voice-gap trend, campaign-cluster engagement,
protection ownership, market/language coverage, competitor-response lag, events
whitespace — all basis+limits+evidence), budget-discipline scaffold and
compliant-delivery tracker (empty/not-computed until owner/Compliance inputs —
never fabricated), aggregate-only extract contract + validator
(`docs/scorecard-extract-contract.md`, `scripts/validate_extract.py`) with a
labelled EXAMPLE extract demo; real extract slot empty. CRM/budget integration
itself remains blocked on owner data access + hosting/gating decision (§6/§7). Phase B shipped: §4.1 bilingual Chinese sentiment
(simplified + traditional lexicon, negation/intensifiers, rationale with
lang; re-scoring changed zero pre-existing items), per-market collection
editions reversing the SG-only exclusion (zh-SG/zh-HK/zh-TW/en-HK/en-MY/en-ID;
dataset 749 -> 1,357 items, 中文 338), 3f localisation views (inferred market
with basis per item; per-market SOV/sentiment/language/wealth-share;
observation-only governance cross-reference), 3c events/partnerships radar
(inferred tagging with basis, 58 tagged; bank x category matrix; whitespace
vs OCBC; upcoming only when a future date is stated in text — none in window;
our-events registry + post-event scorecard template in `config/events.json`).
Honest limits found: SG Chinese coverage thin via Google News zh-SG (6 中文
items infer to SG); gala/golf/sponsorship tag zero in news titles; social
gaps (X/LinkedIn/WeChat/RedNote) unchanged and labelled. Phase A shipped: 3e governance matrix template + approval flags + competitor-activity checks (`config/governance.json`, EXAMPLE rows only), 3a calendar/registry + spike rhythm + investment empty-state (`config/calendar.json`), 3b inferred funnel tagging (368/749) + 21 campaign clusters + RM kit v1 draft with cited claims (`config/rm-kit.json`), 3g manual digest (`scripts/digest.py`, no schedule). Deferred within Phase A: real approved markets, budget figures, RM approvals — all owner/Compliance inputs, shown as template/empty states. This document
defines how `bank-marketing-mon` upgrades from a sentiment monitor into a decision
tool for the **Head of International Wealth Marketing**, mapped responsibility-by-
responsibility to that role. Build order, effort and open decisions are at the end;
each phase needs the owner's explicit go-ahead before work starts.

Pre-Phase-A state (main `d619ebc`, live https://bank-marketing-mon.vercel.app): 749 cited
items, 2026-09-17 → 2026-12-17, OCBC / DBS / UOB + wealth products; reproducible
lexicon sentiment with market vs product/service split; 100% citation coverage,
98.9% publisher favicons; director UX (Overview verdicts → Connections threads/gaps
→ Banks compared → Timeline → Topics & products → Strategy → Method); bright theme.
Pipeline: `collect_rss → ingest → analyse → build_web → deploy_vercel`.

---

## 1. Purpose

**Today** the tool answers: *what is being said about OCBC, DBS, UOB and their wealth
products, and how does it feel?*

**Upgraded**, it must answer the questions the Head actually decides on:

- Where do we place the annual International Wealth calendar and investment so we
  win attention in approved source markets without colliding with — or ceding
  ground to — competitor campaigns?
- Which campaigns, content journeys and client experiences are working, for which
  eligible audiences, at which funnel stage (acquisition → onboarding → activation
  → engagement → deepening → retention)?
- What are competitors doing in events, partnerships and premium experiences, and
  where is the unanswered gap?
- What is marketing's measurable contribution to qualified leads, client activity,
  engagement and relationship deepening — stated honestly, without claiming
  ownership of Business acquisition targets?
- Is every planned activity compliant for where, to whom, and through which
  channels it will run (privacy, consent, cross-border, legal, data governance)?

**Primary user:** Head of International Wealth Marketing. **Secondary:** campaign
managers, content strategists, RM enablement, agency partners (read-only views).
**Design principles carried over:** every number drills to cited evidence in ≤2
clicks; inferred links labelled inferred; no fabricated data — integration-dependent
figures are shown as placeholders with their data requirement stated, never filled
with invented numbers; bright/clean director UX; 390px first-class.

## 2. Gap analysis — role responsibility vs today

| JD responsibility | Today | Gap |
|---|---|---|
| Annual strategy, calendar, investment plan aligned to Business/Wealth priorities | Backward-looking 3-month monitor; strategy section is content recommendations from the feed | No forward calendar, no investment allocation view, no alignment to business priorities or source markets |
| Proposition across campaigns/content/social/digital/frontline/partnerships/experiences | News + social feed only; campaigns visible only as coverage | No owned/paid/frontline channel view; no proposition-consistency check across touchpoints |
| Audience/engagement/objectives per initiative, measures linked to outcomes | Sentiment + share of voice by bank/topic | No initiative registry, no audience segmentation, no outcome linkage |
| Premium expression + localisation across approved source markets | Singapore, English-first; Chinese headlines score ~neutral (lexicon English-only) | No source-market segmentation, no language coverage, no premium-expression audit |
| Integrated campaigns & client journeys (funnel stages) | Campaigns inferred from coverage threads; competitor gaps flagged | No funnel-stage tagging, no journey view, no campaign registry (ours or competitors') |
| Equip RMs with content/engagement materials | Insights doc only | No RM content library, no talk-track/objection material linked to live topics |
| Premium experiences calendar; concept/guest/amplification/follow-up | Events appear only if covered in news/social | No events/partnerships radar, no calendar, no attendance-quality/follow-up metrics |
| Partnerships (content/lifestyle/strategic) | Partnerships visible as news items (e.g. Alipay+) | No partnership tracker or whitespace analysis |
| Budget, agency, performance scorecard | None | No budget view, no agency deliverable tracking, no scorecard |
| Contribution to qualified leads/activity/engagement/deepening | Engagement on 44/749 items only; no lead data | No CRM/funnel integration; contribution model undefined |
| Governance: privacy/consent/cross-border/legal/data | Paywall labels, provenance, no-PII practice | No approved-market × channel × content matrix, no approval workflow flags |
| Success measures (leads, engagement, CX quality, budget discipline, compliant delivery) | Sentiment/SOV only | Scorecard measures largely uninstrumented |

## 3. Upgrade modules

Effort = agent-days, labelled estimates (±50%), build + verification included.
"Feed" = existing pipeline; "New data" = collection/integration work specified in §4.

### 3a. Strategy & calendar planner — *GTM responsibility*
- **Shows:** 12-month forward calendar (our planned initiatives vs competitor
  activity heatmap from feed seasonality: earnings weeks, rate-change weeks,
  festive/travel peaks); investment allocation by initiative/market/channel vs
  share-of-voice and sentiment return; white-space weeks where competitors are
  quiet; collision warnings (our hero content vs competitor launch windows).
- **Data:** feed (seasonality, competitor cadence) + new: initiative registry
  (manual entry form/CSV — name, market, audience, objective, budget, channels,
  funnel stage), budget figures (manual, owner-entered; never scraped/invented).
- **Views:** Calendar (year heatmap + quarter detail), Investment (allocation vs
  SOV/sentiment), Initiative registry.
- **Measures:** SOV and product/service sentiment per initiative window; spend vs
  attention share; % hero content landing in high-attention weeks.
- **Governance:** each initiative carries approved-market + approval-status fields
  (see 3e); unapproved market/channel combos flagged before scheduling.
- **Effort:** 4–6. **Depends on:** initiative registry schema (owner input).

### 3b. Campaign & journey tracker — *integrated campaigns responsibility*
- **Shows:** competitor campaign detection from the feed (launch clusters, creative
  themes, channel mix, response gaps — extends today's threads/gaps); our campaigns
  mapped to funnel stages acquisition → retention with content journey per stage;
  RM content kit: talk tracks, objection handlers and one-pagers generated from
  live topics (e.g. scam protection, gold, rate explainers), each claim cited to
  feed evidence, versioned and approval-flagged.
- **Data:** feed + campaign tagging upgrade in ingest (campaign entity extraction:
  brand, mechanic, channel, dates) + RM kit content store (markdown in repo,
  reviewed before use — not auto-published).
- **Views:** Campaigns (ours vs competitors, funnel-stage columns), Journey map,
  RM kit library (searchable, print/share-ready).
- **Measures:** campaign coverage volume/sentiment, response latency to competitor
  launches, RM kit usage (manual/feedback initially), content engagement by stage.
- **Governance:** RM material marked draft/approved; no client-facing use without
  compliance approval flag; cross-border distribution restricted per 3e matrix.
- **Effort:** 5–8. **Depends on:** 3e approval flags; campaign tagging quality.

### 3c. Events & partnerships radar — *client experiences responsibility*
- **Shows:** competitor premium events/partnerships detected from feed (galas,
  golf/art/lifestyle sponsorships, wealth summits, partnership launches) on a
  calendar with strategic-role/audience tags; our experiences calendar with
  concept, guest strategy, amplification plan, follow-up status; whitespace
  (audience × format cells nobody owns); post-event scorecard template
  (attendance quality, engagement, follow-up, relationship outcomes — manual entry,
  structured so quarters compare).
- **Data:** feed (event/partnership topic tagging upgrade) + manual events registry;
  attendance/outcome data is internal — template only, no integration assumed.
- **Views:** Radar (competitor calendar), Experiences planner, Partnership tracker,
  Post-event scorecards.
- **Measures:** competitor event cadence by audience; follow-up completion rate;
  relationship-outcome notes per event (qualitative, structured).
- **Governance:** guest-data handling note (no guest PII in repo — aggregate counts
  only); partnership announcements cited like all feed items.
- **Effort:** 3–5. **Depends on:** event tagging; owner-supplied our-events data.

### 3d. Effectiveness scorecard — *effectiveness responsibility*
- **Shows:** one scorecard page: contribution to qualified leads, client activity,
  engagement, deepening; campaign/content engagement among eligible priority
  audiences; CX quality/follow-up; budget discipline; compliant delivery. Each
  metric shows definition, source, freshness, and evidence drill-down. Contribution
  model stated explicitly (e.g. marketing-sourced vs marketing-influenced leads,
  attribution window) with the caveat that Business owns acquisition targets.
- **Data:** **integration-dependent.** Requires CRM/marketing-automation extracts
  (lead counts by campaign/market, engagement by audience segment) and finance
  budget actuals. Spec only in this plan: define CSV/API contract, field
  definitions, refresh cadence, access control. Until integrated, the scorecard
  shows feed-derived proxies (SOV, sentiment, coverage) clearly labelled proxy,
  and empty states for lead/budget metrics — no placeholder numbers.
- **Views:** Scorecard (quarter view, trend), Metric definitions, Data freshness.
- **Measures:** as JD success measures; each with owner and definition.
- **Governance:** aggregated data only, no client PII in repo or site; access
  gating decision required before any internal figures are hosted (site is public
  today — see §6).
- **Effort:** 3–5 for framework + proxies; integration itself depends on internal
  systems access (not estimable here). **Depends on:** owner/IT data access, gating.

### 3e. Governance & cross-border compliance matrix — *governance responsibility*
- **Shows:** approved source markets × channels × content types matrix
  (permitted / restricted / prohibited, with conditions); per-initiative compliance
  checklist (privacy, consent basis, cross-border solicitation rules, legal review,
  data governance); approval workflow status flags surfaced in calendar, campaigns
  and RM kit; audit trail of who approved what, when (manual entry).
- **Data:** owner/Legal/Compliance-supplied rules — the tool encodes and displays
  them, it does not invent regulatory positions. Matrix ships empty/template until
  Compliance provides the approved-market list.
- **Views:** Matrix, Initiative compliance checklist, Approvals queue.
- **Measures:** % initiatives with completed checklist before launch; overdue
  approvals; zero unapproved market/channel activations.
- **Governance:** this module *is* the governance layer; changes to the matrix are
  versioned in git with reviewer noted.
- **Effort:** 3–4. **Depends on:** Compliance input (blocking for real content).

### 3f. Source-market localisation views — *premium expression responsibility*
- **Shows:** feed segmented by source market and language (SG, HK, ID, MY, CN,
  IN, TW, TH as coverage allows — note today's collection deliberately excluded
  non-SG items; this module reverses that for International Wealth), per-market
  SOV/sentiment/topics, premium-expression consistency check (does competitor/our
  messaging hold premium tone per market), localisation gaps.
- **Data:** collection expansion (per-market queries, local-language sources) +
  Chinese-language sentiment (see §4) + market tagging in ingest.
- **Views:** Markets overview, per-market drill-down, language coverage report.
- **Measures:** per-market SOV/sentiment, coverage depth per market, sentiment
  method confidence per language.
- **Governance:** only approved source markets shown as actionable; others labelled
  observation-only per 3e.
- **Effort:** 4–7. **Depends on:** approved-market list (3e), Chinese sentiment (§4).

### 3g. Alerting & cadence — *operating rhythm*
- **Shows/designs:** weekly director digest (verdicts, spikes, competitor moves,
  gaps, calendar collisions), spike alerts (sentiment/volume anomaly vs trailing
  baseline, with cited cause items), monthly scorecard snapshot. **Design only in
  this plan** — no scheduled jobs are created without the owner's explicit word
  (standing stop-all on schedules). Manual "generate digest" button/script first.
- **Data:** feed + anomaly detection in analyse step.
- **Views:** Digest archive, Alert rules.
- **Measures:** alert precision (owner feedback), digest read/action rate (manual).
- **Effort:** 2–3 (manual digest + anomaly flags); scheduling excluded.
- **Depends on:** owner cadence decision.

## 4. Data upgrades needed

1. **Chinese-language sentiment.** Current lexicon is English-only; Zaobao/Chinese
   social score ~neutral. Options: bilingual lexicon extension (reproducible,
   rationale-preserving — recommended first), or model-based scoring with sampled
   human validation. Either way: per-language confidence shown in UI; backfill
   re-score of existing Chinese items.
2. **Social coverage expansion — honest limits.** Today: Instagram/Facebook/Threads
   via connected accounts + public search; **no X route**; LinkedIn, WeChat,
   RedNote (Xiaohongshu) not covered — each needs an access route that may not
   exist or may breach ToS if scraped; WeChat/RedNote are effectively closed
   without official accounts/APIs. Plan: official-account monitoring where the
   bank has presence + public search; state coverage per platform/market in UI;
   never scrape behind login walls or bypass platform controls.
3. **Engagement data.** Only 44/749 items carry genuine engagement. Improve via
   official-account analytics (owned channels, owner-provided exports) rather than
   scraping; competitor engagement stays partial and labelled.
4. **CRM / lead / budget integration points (spec only).** Define extract contract:
   campaign id, market, audience segment, qualified leads, activity, engagement,
   spend actuals — aggregated, no PII. No credentials in repo; integration via
   owner-approved channel only. Until then scorecard shows proxies + empty states.
5. **Events/partnerships data.** Feed tagging upgrade + manual registry; competitor
   events only from public cited sources.
6. **Collection cadence & window.** Move from one-off 3-month pull to rolling
   collection (manual trigger first; scheduling only on owner's word), longer
   history for seasonality (12 months) once storage/dedupe proven.

## 5. Phased roadmap

**Phase A — Decide with what we have (no internal data needed).** 3e matrix template
+ approval flags, 3a calendar/registry, 3b campaign tagging + RM kit v1, 3g manual
digest. Effort ~10–15 agent-days. Value: forward planning + competitor response
discipline immediately; governance scaffolding ready for Compliance input.

**Phase B — See the source markets. DONE 2026-12-17.** §4.1 Chinese sentiment, 3f localisation views
+ per-market collection, 3c events/partnerships radar. Effort ~9–14. Value:
International Wealth lens proper; premium-expression and whitespace per market.

**Phase C — Prove effectiveness. DONE 2026-12-17 (framework + proxies + contract).**
3d scorecard framework + proxies shipped; CRM/budget integration when access is
granted and hosting/gating decided; engagement from owned-channel analytics.
Value: JD success measures instrumented as far as public data honestly allows.

Order reasoning: governance flags must exist before calendar/campaigns scale (A);
market views need language sentiment first (B); scorecard honesty depends on data
access outside this repo (C). **Stays manual:** initiative/budget/event entry,
approval decisions, RM kit review, digest sending, all compliance determinations.
Each phase: build on branch, verify (harness/probe/390px), owner tap to merge +
deploy, as with previous work.

## 6. Risks & limits

- **Public hosting.** The site is public today. Internal figures (budget, leads,
  calendar, RM material) must not be hosted until access gating is decided
  (Vercel password protection is paid-plan; alternatives: keep internal modules
  local/private-repo only, or add an access gate). Default: public site keeps
  feed-derived content only.
- **No client PII** in repo or site, ever; aggregates only. Guest lists, lead
  records, RM notes stay in bank systems.
- **Data licensing/paywalls:** previews only, labelled; Google News RSS terms and
  publisher favicon use noted in Method; social platform ToS respected — no
  login-wall scraping, no bypass.
- **Compliance review** required before any external/client-facing use of RM kit,
  scorecard claims, or market-facing content derived from this tool. The tool
  supports decisions; it does not clear them.
- **Sentiment limits** remain: directional lexicon, English-first until §4.1,
  market vs product/service split mitigates but does not eliminate noise.
- **Attribution honesty:** marketing contribution ≠ ownership of acquisition
  targets; models and windows stated wherever lead numbers appear.

## 7. Decisions needed from owner

1. **Phase order** — approve A → B → C, or reprioritise? (Recommend A first:
   governance + calendar unlock the rest.)
2. **Approved source markets list** — which markets are approved for activity vs
   observation-only? (Blocks 3e/3f real content; template can ship first.)
3. **Internal data hosting** — gate the site, split public/internal, or keep
   internal modules out of the hosted build? (Recommend split: public feed views,
   internal modules local/private until gating chosen.)
4. **CRM/budget data access** — who owns the extract, what cadence, aggregated
   fields per §4.4? (Blocks Phase C real numbers; framework can ship first.)
5. **RM kit review path** — who approves RM material before use, and where does the
   approved version live? (Recommend: draft in repo, approval flag + named approver.)
6. **Digest cadence** — manual weekly digest now; any scheduling later needs
   explicit word (stop-all stands). (Recommend manual first, review after 4 issues.)
7. **Chinese sentiment route** — bilingual lexicon (reproducible, recommended) vs
   model-based scoring with validation sample?
8. **Social expansion appetite** — pursue official-account analytics exports for
   owned channels; accept X/LinkedIn/WeChat/RedNote gaps as labelled, or fund a
   compliant listening vendor? (Recommend exports first, vendor only if gaps bite.)

## Influencer Radar (shipped 2026-12-17, post-Phase-C)

User-requested module: which influencers actively talk about OCBC vs DBS/UOB. Social feed expanded 60 → 130 cited posts (EN+ZH creator sweeps, YouTube added with ±1-day date flags); 89 voices classified with basis; competitor voice map, sentiment asymmetry, inferred winnable shortlist (9), competitor-exclusive active creators (11); KOL registry `config/influencers.json` seeded observed-not-contacted, followers null until verified, MAS/Governance compliance flags. X/LinkedIn/TikTok/RedNote/WeChat remain uncovered (official access or listening vendor decision still open).

## Phase 1 bridge layer (built 2026-12-19, MOCK data only)

Per the 2026-12-19 audit vs the 9 upgrade priorities: bridge-layer proof
shipped on labelled synthetic data — mock CRM/campaign extract on the Phase C
contract + validator, external-signal↔mock-outcome attribution join (tiers
side by side, descriptive not causal), governance runtime v1 (PII-shape
scanner, consent/purpose + risk-tier metadata, export gate, hash-chained
audit log), BI CSV pack + metric dictionary, A/B panel on mock experiments,
threshold alerts as evidence-linked records (no send, no schedule). Detail:
`docs/bridge-phase1.md`; code `scripts/bridge.py` + `scripts/build_bridge.py`;
tests `tests/test_bridge.py`. Still blocked on owner/OCBC for Phase 2:
hosting/gating decision first, then real aggregate extracts, alert delivery
channel, RM feedback capture, Curiosity reconciliation; predictive/NBA
(Phase 3) waits for real governed data.
