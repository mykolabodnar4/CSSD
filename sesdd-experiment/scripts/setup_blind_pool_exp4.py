#!/usr/bin/env python3
"""scripts/setup_blind_pool_exp4.py — Phase 5: create blind-pool-exp4/.

Mirrors setup_blind_pool_exp3.py but iterates svc-01..svc-30 to cover
the EXP-4 test base (M01-M15) replicated twice (svc-16..30 = replica 2
of svc-01..15).
"""
from __future__ import annotations
import argparse, json, pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
POOL_OUT = ROOT / "blind-pool-exp4"
GROUP_A = ROOT / "group-a-exp4"
GROUP_B = ROOT / "group-b-exp4"
TOTAL_SVCS = 30  # 15 specs × 2 replicas (svc-16..30 repeat svc-01..15)


def _copy_src(src_dir: pathlib.Path, dst_dir: pathlib.Path) -> int:
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    if not src_dir.exists() or not any(src_dir.iterdir()):
        return 0
    shutil.copytree(src_dir, dst_dir)
    return sum(1 for _ in dst_dir.rglob("*") if _.is_file())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group-a-dir", type=pathlib.Path, default=GROUP_A)
    ap.add_argument("--group-b-dir", type=pathlib.Path, default=GROUP_B)
    ap.add_argument("--pool-out", type=pathlib.Path, default=POOL_OUT)
    args = ap.parse_args()

    args.pool_out.mkdir(parents=True, exist_ok=True)

    included_a, included_b = [], []
    for i in range(1, TOTAL_SVCS + 1):
        svc = f"svc-{i:02d}"
        # Group A
        src_a = args.group_a_dir / svc / "src"
        dst_a = args.pool_out / f"svc-A{i:02d}"
        n = _copy_src(src_a, dst_a)
        if n > 0:
            included_a.append(svc)
            print(f"  svc-A{i:02d} <- {src_a}  ({n} files)")
        else:
            whole = args.group_a_dir / svc
            n = _copy_src(whole, dst_a)
            if n > 0:
                included_a.append(svc)
                print(f"  svc-A{i:02d} <- {whole}  ({n} files, no src/ subdir)")
            else:
                print(f"  svc-A{i:02d} SKIP (no output)")

        # Group B
        src_b = args.group_b_dir / svc / "src"
        dst_b = args.pool_out / f"svc-B{i:02d}"
        n = _copy_src(src_b, dst_b)
        if n > 0:
            included_b.append(svc)
            print(f"  svc-B{i:02d} <- {src_b}  ({n} files)")
        else:
            whole = args.group_b_dir / svc
            n = _copy_src(whole, dst_b)
            if n > 0:
                included_b.append(svc)
                print(f"  svc-B{i:02d} <- {whole}  ({n} files, no src/ subdir)")
            else:
                print(f"  svc-B{i:02d} SKIP (no output)")

    manifest = {
        "group_a_svcs": included_a,
        "group_b_svcs": included_b,
        "pool_dir": str(args.pool_out),
    }
    manifest_path = args.pool_out / "_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nblind-pool-exp4: {len(included_a)} Group A, {len(included_b)} Group B services")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
