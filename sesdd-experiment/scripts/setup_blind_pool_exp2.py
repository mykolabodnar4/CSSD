#!/usr/bin/env python3
"""scripts/setup_blind_pool_exp2.py — Phase 5: create blind-pool-exp2/ directory.

For each svc-01..svc-10 that has generated output:
  - blind-pool-exp2/svc-A{NN}  → copy of group-a-exp2/svc-{NN}/src  (Group A)
  - blind-pool-exp2/svc-B{NN}  → copy of group-b-exp2/svc-{NN}/src  (Group B)

Copies are used instead of symlinks for Windows compatibility.
Only svcs with at least one generated .py (or other source) file are included.
"""
from __future__ import annotations
import argparse, pathlib, shutil, sys, json

ROOT = pathlib.Path(__file__).resolve().parent.parent
POOL_OUT = ROOT / "blind-pool-exp2"
GROUP_A  = ROOT / "group-a-exp2"
GROUP_B  = ROOT / "group-b-exp2"


def _copy_src(src_dir: pathlib.Path, dst_dir: pathlib.Path) -> int:
    """Copy src_dir tree to dst_dir; return number of files copied."""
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
    ap.add_argument("--pool-out",    type=pathlib.Path, default=POOL_OUT)
    args = ap.parse_args()

    args.pool_out.mkdir(parents=True, exist_ok=True)

    included_a, included_b = [], []
    for i in range(1, 11):
        svc = f"svc-{i:02d}"
        # Group A
        src_a = args.group_a_dir / svc / "src"
        dst_a = args.pool_out / f"svc-A{i:02d}"
        n = _copy_src(src_a, dst_a)
        if n > 0:
            included_a.append(svc)
            print(f"  svc-A{i:02d} <- {src_a}  ({n} files)")
        else:
            # If no src/ subdir, try copying the whole service dir
            whole = args.group_a_dir / svc
            n = _copy_src(whole, dst_a)
            if n > 0:
                included_a.append(svc)
                print(f"  svc-A{i:02d} <- {whole}  ({n} files, no src/ subdir)")
            else:
                print(f"  svc-A{i:02d} SKIP (no output in {src_a})")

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
                print(f"  svc-B{i:02d} SKIP (no output in {src_b})")

    manifest = {
        "group_a_svcs": included_a,
        "group_b_svcs": included_b,
        "pool_dir":     str(args.pool_out),
    }
    manifest_path = args.pool_out / "_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nblind-pool-exp2: {len(included_a)} Group A, {len(included_b)} Group B services")
    print(f"Manifest: {manifest_path}")
    print(f"Group A: {included_a}")
    print(f"Group B: {included_b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
