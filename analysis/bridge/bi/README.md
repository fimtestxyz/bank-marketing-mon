# BI export pack — Phase 1 bridge (MOCK outcomes)

MOCK / SYNTHETIC — invented Phase 1 bridge data. Not OCBC data, not internal performance, never merge into real scorecard measures.

Load the CSVs into Power BI/Tableau as flat tables; join facts to dims on period/market/campaign_id/segment. `fact_external_signal` is real cited public signal; every `*_mock` table is synthetic. Refresh = re-run `python3 scripts/build_bridge.py` (manual; no schedule, no connector, no row-level security mapping yet — Phase 2). See metric_dictionary.csv for definitions/caveats.
