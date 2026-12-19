# Phase 1 bridge layer — external signal → internal outcome, on MOCK data

Built 2026-12-19 per the audit/plan of the same date (Phase 1: bridge-layer
proof on mock data + runtime governance + BI pack, then A/B panel + alerts).

**Everything internal here is synthetic.** Campaigns, CRM outcomes,
experiments, approver and identities are invented, labelled
`MOCK_SYNTHETIC` / `MOCK_OUTCOME_REAL_SIGNAL` on every row, file and
surface, and must never be merged into real scorecard measures or
presented as OCBC performance. The only real data is the cited public
signal (`data/items.json`) and aggregates derived from it. The public
site is unchanged: no bridge view is rendered into `web/index.html`, and
`config/scorecard.json` still has `extract_path: null`.

## Run

```bash
python3 scripts/build_bridge.py
python3 scripts/validate_extract.py data/mock/crm-extract.mock.json
python3 tests/test_bridge.py
```

## What it delivers

| Piece | Where | Mock vs real |
|---|---|---|
| Synthetic CRM/campaign extract | `data/mock/crm-extract.mock.{json,csv}` (128 aggregate rows, deterministic generator in `scripts/bridge.py`) | MOCK outcomes; conforms to `docs/scorecard-extract-contract.md`, validator passes with 0 errors/warnings |
| Attribution join | `analysis/bridge/bridge-summary.json`, `bi/fact_attribution_join_mock.csv` | MOCK outcomes joined to REAL signal (OCBC SOV/sentiment by period × market × product); sourced vs influenced side by side per campaign/segment/market/product/journey stage, never summed; descriptive, not causal |
| Governance runtime v1 | `scripts/bridge.py`, `config/bridge.json`, `analysis/bridge/audit-log.jsonl` | Real enforcement on mock data: PII-shape scanner (field names + email/NRIC/SG-phone/card/long-digit values, findings never echo values) blocks the build; consent/purpose + risk-tier metadata per dataset validated; export gate blocks high-impact export without a matching approval record (shipped approver is explicitly MOCK); hash-chained append-only audit log, tamper-evident |
| BI pack | `analysis/bridge/bi/*.csv` + `metric_dictionary.csv` + README | Flat Power BI/Tableau-ready tables; `fact_external_signal` real, every `*_mock` table synthetic; manual refresh only, no connector/RLS yet |
| A/B panel | `data/mock/experiments.mock.json`, summary `experiments`, `bi/fact_experiment_mock.csv` | MOCK experiments; two-proportion z-test, absolute/relative lift, 95% CI, segment splits, downstream onboarded, explicit underpowered verdict |
| Alerts engine | `analysis/bridge/alerts.json`, `alerts-digest.md` | REAL signal; threshold rules (SOV spike, negative-sentiment surge, sentiment drop, press-release launch proxy) with cited evidence links; records/file only — no Teams/email send, no schedule |

## Guardrails carried over

- Contribution, not ownership; Business owns acquisition targets.
- Attribution tiers never summed without a stated overlap policy.
- Signal/outcome correlation is descriptive context on synthetic
  outcomes — it proves nothing about real marketing effect.
- Aggregates only; the scanner is a safety net, not a substitute for
  PDPA purpose/consent review of any real dataset.

## What Phase 1 does NOT do (Phase 2/3, needs OCBC)

Real CRM/campaign/spend connectors, hosting/gating for internal figures,
scheduled collection or alert delivery, RM feedback capture, StarHub
Curiosity reconciliation, and any predictive/next-best-action modelling
(aggregate-only design caps that at segment level in a governed internal
environment). See the audit/plan for sequencing and blockers.
