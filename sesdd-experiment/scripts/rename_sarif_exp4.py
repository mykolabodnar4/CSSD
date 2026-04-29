#!/usr/bin/env python3
"""scripts/rename_sarif_exp4.py — Phase 7 SARIF rename for aggregate_findings.py."""
from __future__ import annotations
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "sarif-exp4"
DST = ROOT / "sarif-exp4-agg"


def main() -> int:
    if not SRC.exists():
        print(f"sarif-exp4/ not found at {SRC}; run Phase 6 first.", file=sys.stderr)
        return 1

    DST.mkdir(parents=True, exist_ok=True)
    for f in DST.glob("*.sarif"):
        f.unlink()

    count = 0
    pattern = re.compile(r"^svc-([AB])(\d+)-(.+)\.sarif$")
    for f in sorted(SRC.glob("svc-*.sarif")):
        m = pattern.match(f.name)
        if not m:
            continue
        ab_letter = m.group(1)
        num = int(m.group(2))
        instr = m.group(3)
        new_name = f"svc-{num:02d}__{ab_letter}__{instr}.sarif"
        shutil.copy2(f, DST / new_name)
        count += 1

    print(f"rename_sarif_exp4: copied {count} SARIF files to {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
