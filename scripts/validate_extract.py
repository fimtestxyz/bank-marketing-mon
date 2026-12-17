#!/usr/bin/env python3
"""Validate an aggregate scorecard extract against the Phase C contract
(UPGRADE.md 3d / §4.4) and, if valid, print contribution metrics.

Usage: python3 scripts/validate_extract.py <extract.json|extract.csv>
Aggregates only — PII-shaped fields are rejected. No credentials, no upload:
this runs locally on a file the owner supplies.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase_c import contribution_metrics, load_extract, validate_extract  # noqa: E402


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    rows = load_extract(argv[1])
    errors, warnings = validate_extract(rows)
    for w in warnings:
        print("WARNING:", w)
    if errors:
        for e in errors:
            print("ERROR:", e)
        print(f"INVALID — {len(errors)} error(s), {len(warnings)} warning(s). "
              "Fix the extract; do not hand-edit metrics.")
        return 1
    print(f"VALID — {len(rows)} aggregate rows, {len(warnings)} warning(s).")
    print(json.dumps(contribution_metrics(rows), indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
