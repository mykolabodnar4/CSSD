#!/usr/bin/env python3
"""scripts/sample.py — deterministic 20 % sample for blind manual audit (phase 7)."""
from __future__ import annotations
import argparse, pathlib, random, sys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True, type=pathlib.Path,
                    help="dir with svc-A1..svc-A20")
    ap.add_argument("--fraction", type=float, default=0.20)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    services = sorted(p.name for p in args.pool.glob("svc-A*") if p.is_dir())
    if not services:
        sys.exit(f"no svc-A* in {args.pool}")
    n = max(1, round(len(services) * args.fraction))
    rng = random.Random(args.seed)
    chosen = sorted(rng.sample(services, n))
    for s in chosen:
        print(s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
