# bank-marketing-mon

Sentiment monitoring of OCBC, DBS and UOB (Singapore local banks) across news and
social media, with a wealth-products focus — built for an OCBC marketing manager who
needs full visibility: a chronological, filterable record of posts and news, sentiment
trends, share of voice, topic analysis, and evidence-grounded content-marketing
strategy recommendations.

Default window: **past N=3 months** (configurable). First run: 2026-09-17 → 2026-12-17,
749 items.

## Quick start

```bash
python3 scripts/collect_rss.py     # Google News RSS collection -> data/raw/rss-<date>.json
python3 scripts/ingest.py          # merge data/raw/*.json -> data/items.json (tag + sentiment)
python3 scripts/analyse.py         # -> analysis/summary.json
python3 scripts/fetch_icons.py     # -> web/icons/ publisher favicons (cached, one request/domain)
python3 scripts/build_web.py       # -> web/index.html (standalone, no CDN, icons embedded)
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
sentiment {score, label, dimension, rationale[]}`.

## Sentiment method

Reproducible lexicon scorer (`scripts/sentiment.py`): curated finance/banking terms
with weights, negation flip within 3 tokens, intensifier scaling,
`score = tanh(sum/4)` in [−1, 1]; labels at ±0.15. Each item also gets a dimension
(market / product-service / corporate) so share-price noise can be separated from
customer-facing sentiment. Every score carries its matched-term rationale.
Limits: under-scores neutral-toned good news (rate rises, launches), over-weights
stacked market headlines, English-only lexicon (Chinese headlines score mostly
neutral). Directional and comparative, not ground truth.

## Data sources & limits

- **Google News RSS** (en-SG): broad, rerunnable, no key. Headline-level only;
  syndicated duplicates deduped fuzzily; some noise filtered at ingest
  (syndicated FX research notes, stub pages, non-SG items).
- **Curated search** (Straits Times, Business Times, CNA, Zaobao, Edge, MoneySmart,
  Seedly, DollarsAndSense, SingSaver, Beansprout, bank newsrooms): dates verified
  per item. Paywalled sources are labelled previews only — no paywall bypass.
  Evergreen rate guides dated by their stated "rates as of" date.
- **Social**: Instagram/Facebook/Threads via connected accounts + public social
  search. No X route. Search-returned excerpts are summaries, not verbatim
  (official Instagram posts are verbatim). Engagement recorded only when genuinely
  shown; abbreviated counts stored as null. See `docs/coverage/` for per-source
  methods, blocks and gaps.
- September and December in the first run are partial months (window edges).

## Findings (first run)

See `analysis/insights.md` and the Web UI. Headline: DBS loudest (38.5% share of
voice), OCBC best sentiment (+0.078) and best product/service trend into December;
OCBC 360 rate rise (30 Nov) was the quarter's best-earned product moment; DBS
dominates wealth-products volume ~2.5:1 over OCBC Premier despite weaker sentiment.
