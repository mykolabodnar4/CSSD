#!/usr/bin/env python3
"""scripts/rename_sarif_exp2.py — Rename Phase 6 SARIF files for aggregate_findings.py.

run_phase6_local.py names files like:
    sarif-exp2/svc-A01-bandit.sarif      (Group A, svc-01)
    sarif-exp2/svc-B01-bandit.sarif      (Group B, svc-01)
    sarif-exp2/svc-A01-pip-audit.sarif

aggregate_findings.py expects the pattern:  <svc-id>__<group>__<instrument>.sarif
where <svc-id> is the ORIGINAL svc ID (svc-01..svc-10) and <group> is A or B.

This script creates sarif-exp2-agg/ with correctly named copies:
    sarif-exp2-agg/svc-01__A__bandit.sarif
    sarif-exp2-agg/svc-01__B__bandit.sarif
    sarif-exp2-agg/svc-01__A__pip-audit.sarif
"""
from __future__ import annotations
import pathlib, re, shutil, sys

ROOT    = pathlib.Path(__file__).resolve().parent.parent
SRC     = ROOT / "sarif-exp2"
DST     = ROOT / "sarif-exp2-agg"


def main() -> int:
    if not SRC.exists():
        print(f"sarif-exp2/ not found at {SRC}; run Phase 6 first.", file=sys.stderr)
        return 1

    DST.mkdir(parents=True, exist_ok=True)
    # Remove any stale files
    for f in DST.glob("*.sarif"):
        f.unlink()

    count = 0
    # Pattern: svc-A01-bandit.sarif  or  svc-B01-pip-audit.sarif
    pattern = re.compile(r"^svc-([AB])(\d+)-(.+)\.sarif$")
    for f in sorted(SRC.glob("svc-*.sarif")):
        m = pattern.match(f.name)
        if not m:
            continue
        ab_letter = m.group(1)          # "A" or "B"
        num       = int(m.group(2))     # 1..10
        instr     = m.group(3)          # "bandit", "pip-audit"
        group     = ab_letter           # A or B maps directly to group
        orig_svc  = f"svc-{num:02d}"   # svc-01 .. svc-10

        new_name = f"{orig_svc}__{group}__{instr}.sarif"
        shutil.copy2(f, DST / new_name)
        count += 1

    print(f"rename_sarif_exp2: copied {count} SARIF files to {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
