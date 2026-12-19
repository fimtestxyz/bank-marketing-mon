#!/usr/bin/env python3
"""Build the Phase 1 bridge layer on labelled MOCK data.

Usage: python3 scripts/build_bridge.py [--out analysis/bridge]

Writes (all mock surfaces labelled MOCK/SYNTHETIC):
  data/mock/crm-extract.mock.json/.csv   synthetic aggregate extract,
                                         validated vs the Phase C contract
  data/mock/experiments.mock.json        synthetic experiment aggregates
  analysis/bridge/bridge-summary.json    join rollups, A/B, alerts, gov
  analysis/bridge/alerts.json/.md        threshold alert records (file only)
  analysis/bridge/bi/*.csv               BI-ready flat pack + dictionary
  analysis/bridge/audit-log.jsonl        hash-chained append-only audit log

Governance runs for real even though data is mock: PII-shape scan blocks
the build, dataset metadata is validated, and the high-impact BI export
is gated on an approval record in config/bridge.json (the shipped record
is a MOCK approver for synthetic data only). Nothing is sent anywhere;
no schedule is created.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from bridge import (MOCK_LABEL, analyse_experiments, append_audit,  # noqa: E402
                    attribution_join, build_bridge, detect_alerts,
                    evaluate_export, external_signal,
                    generate_mock_experiments, generate_mock_extract,
                    load_bridge_config, scan_pii, validate_dataset_metadata,
                    verify_audit, write_bi_pack, alerts_digest_md)
from phase_c import EXTRACT_FIELDS, validate_extract  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "analysis" / "bridge"))
    ap.add_argument("--mock-dir", default=str(ROOT / "data" / "mock"))
    args = ap.parse_args(argv)
    out, mock_dir = Path(args.out), Path(args.mock_dir)
    config = load_bridge_config()
    items = json.loads((ROOT / "data" / "items.json").read_text())
    audit_path = out / "audit-log.jsonl"

    # --- governance first: metadata + PII scan block the build ---
    meta_errors = validate_dataset_metadata(config["datasets"])
    extract = generate_mock_extract(config)
    experiments = generate_mock_experiments()
    findings = scan_pii(extract) + scan_pii(experiments)
    errors, warnings = validate_extract(extract)
    if meta_errors or findings or errors:
        for e in meta_errors + errors:
            print("ERROR:", e)
        for f in findings:
            print("PII FINDING:", f)
        append_audit(audit_path, {"action": "build_blocked",
                                  "subject": "bridge-phase1",
                                  "detail": {"meta_errors": meta_errors,
                                             "pii_findings": findings,
                                             "extract_errors": errors}})
        return 1
    for w in warnings:
        print("WARNING:", w)

    # --- export gate before writing the BI pack ---
    gate = evaluate_export(
        {"scope": "bridge-bi-export", "version": "mock-v1",
         "risk_tier": "high", "impact": "high",
         "data_class": "MOCK_SYNTHETIC", "mock_labelled": True},
        config["approvals"])
    append_audit(audit_path,
                 {"action": "export_allowed" if gate["allowed"]
                  else "export_blocked",
                  "subject": "bridge-bi-export",
                  "detail": {"gate": gate, "data_class": "MOCK_SYNTHETIC"}})
    if not gate["allowed"]:
        for r in gate["reasons"]:
            print("EXPORT BLOCKED:", r)
        return 3

    # --- write mock inputs (labelled, separate namespace) ---
    mock_dir.mkdir(parents=True, exist_ok=True)
    (mock_dir / "crm-extract.mock.json").write_text(json.dumps(
        {"_label": MOCK_LABEL, "data_class": "MOCK_SYNTHETIC",
         "rows": extract}, indent=1), encoding="utf-8")
    with (mock_dir / "crm-extract.mock.csv").open(
            "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(EXTRACT_FIELDS))
        w.writeheader()
        w.writerows(extract)
    (mock_dir / "experiments.mock.json").write_text(json.dumps(
        {"_label": MOCK_LABEL, "data_class": "MOCK_SYNTHETIC",
         "rows": experiments}, indent=1), encoding="utf-8")

    # --- bridge outputs ---
    summary = build_bridge(items, config)
    out.mkdir(parents=True, exist_ok=True)
    (out / "bridge-summary.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    alerts = summary["alerts"]
    (out / "alerts.json").write_text(json.dumps(
        {"_label": "Real public signal; alert records only, no send.",
         "alerts": alerts}, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "alerts-digest.md").write_text(alerts_digest_md(alerts),
                                          encoding="utf-8")
    signal = external_signal(items, config)
    joined = attribution_join(extract, signal, config)
    files = write_bi_pack(out / "bi", signal, joined,
                          analyse_experiments(experiments), config)
    append_audit(audit_path, {"action": "bridge_built",
                              "subject": "bridge-phase1",
                              "detail": {"mock_extract_rows": len(extract),
                                         "alerts": len(alerts),
                                         "bi_files": files,
                                         "data_class": "MOCK_SYNTHETIC"}})
    audit = verify_audit(audit_path)
    print(f"VALID mock extract — {len(extract)} aggregate rows, "
          f"{len(warnings)} warning(s). {MOCK_LABEL}")
    print(f"Bridge built: {len(signal)} signal rows, {len(joined)} joined "
          f"rows, {len(alerts)} alert record(s), BI pack {len(files)} "
          f"files -> {out}")
    print(f"Audit log: {audit['records']} record(s), chain valid: "
          f"{audit['valid']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
