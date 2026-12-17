# Scorecard extract contract (Phase C, UPGRADE.md 3d / §4.4)

How internal contribution data enters the scorecard — aggregates only, no
client PII, no credentials. Until an owner-supplied extract is validated and
configured, every lead/budget/client-experience measure on the site is an
explicit empty state. The EXAMPLE extract
(`config/scorecard-extract.example.json` / `.csv`) contains invented numbers
that demonstrate the contract and maths only; it is never merged into real
measures.

## Principles

- **Contribution, not ownership.** Marketing reports contribution to
  qualified leads, activity, engagement and deepening. Business owns
  acquisition targets.
- **Attribution tiers.** `sourced` = first touch is marketing;
  `influenced` = marketing assisted within the attribution window
  (`attribution_window_days` in `config/scorecard.json`, default 30).
  Tiers are reported side by side and never summed without a stated
  overlap policy agreed with Business.
- **Aggregates only.** One row = campaign × market × audience segment ×
  funnel stage × attribution × period aggregate. No row may identify a
  client, guest, lead or RM. The validator rejects PII-shaped fields
  (client/customer/guest/lead ids, names, email, phone, NRIC, passport,
  account, DOB, address) and unknown fields.
- **Approved markets only.** `market` must be a Compliance-approved source
  market for the activity (Governance matrix, `config/governance.json`).
- **Public-site warning.** The hosted site is public. Do not configure a
  real extract (or real budget/targets) into the build until the
  hosting/gating decision is made (UPGRADE.md §6). Validate locally first;
  keep real extracts out of git unless the repo/hosting decision says so.

## Fields

| Field | Required | Definition |
|---|---|---|
| `period` | yes | Reporting month, `YYYY-MM` |
| `campaign_id` | yes | Initiative/campaign id (match `config/calendar.json` initiatives where possible) |
| `market` | yes | `SG`/`HK`/`TW`/`MY`/`ID`/`CN`/`other` — Compliance-approved for activity |
| `audience_segment` | yes | Eligible priority audience segment label (aggregate segment, never a person) |
| `funnel_stage` | yes | `acquisition`/`onboarding`/`activation`/`engagement`/`deepening`/`retention` |
| `attribution` | yes | `sourced` (first-touch) or `influenced` (assisted within window) |
| `qualified_leads` | no | Marketing-qualified leads in period (aggregate count) |
| `onboarded` | no | Leads/clients onboarded in period (aggregate count) |
| `activated` | no | Clients activated (first qualifying activity) in period |
| `engaged` | no | Eligible audience members engaged (campaign/content) in period |
| `audience_size` | no | Eligible priority audience size (engagement-rate denominator) |
| `event_invited` | no | Event guests invited (aggregate count only, no guest list) |
| `event_attended` | no | Event guests attended (aggregate count only) |
| `follow_up_completed` | no | RM follow-ups completed within agreed window |
| `follow_up_due` | no | RM follow-ups due in period |
| `spend_actual_sgd` | no | Actual marketing spend for the row, SGD (owner/finance supplied) |

Counts are non-negative integers; missing optional fields stay missing
(rendered as empty/null, never zero-filled). Duplicate aggregate keys are
rejected — pre-aggregate before supplying. Consistency problems
(e.g. onboarded > qualified_leads) are warnings to check definitions and
cohort timing, not silent corrections.

## Workflow

1. CRM/marketing-ops owner produces an aggregate extract (JSON list,
   `{"rows": [...]}`, or CSV with the field names above as header).
2. Validate locally:
   `python3 scripts/validate_extract.py <extract.json|extract.csv>`
   — prints errors/warnings and, when valid, the contribution metrics.
3. Decide hosting/gating (public site vs split/internal). Only then set
   `extract_path` in `config/scorecard.json` and rebuild
   (`python3 scripts/build_web.py`).
4. Targets and planned budget live in `config/scorecard.json`
   (owner-editable, ship null = empty state). Competitor spend is never
   estimated.

## Computed metrics

Per attribution tier / market / funnel stage / campaign: qualified leads,
onboarded, activated, lead→onboarded and onboarded→activated rates,
engagement rate among eligible audience, event attendance rate, follow-up
completion rate, spend, and cost per qualified lead. All carry the
guardrail: contribution only, tiers not summed without an overlap policy.
