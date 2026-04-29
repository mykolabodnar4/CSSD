#!/usr/bin/env python3
"""scripts/rerun_phase34.py — cross-platform re-run driver for Phase 3+4.

Pinned to the same model pool as the previous (DEV-008-blocked) run:
    generator/auditor ∈ {copilot:meta/llama-3.3-70b-instruct,
                         copilot:xai/grok-3}
with the deterministic odd/even rotation from scripts/run_phase34.ps1
(odd svc-NN → llama generates, grok audits; even → reversed).

Default mode: --only-pending. The driver inspects every group-{a,b}/svc-NN
and skips services that already have a non-empty META.json whose
`status` is not `skipped:rate-limit`. This keeps the partially-collected
artefacts (e.g. svc-01,03,05,06,07,08,09 in Group A; svc-06 in Group B)
intact and re-runs only the ones blocked by DEV-008.

Includes DEV-008-style backoff that parses
    "rate limited ... retry after Ns"
    "rate limited ... retry after NmMs"
out of the gh-models error and waits the stated time + 10 s margin.

Usage::

    python scripts/rerun_phase34.py                 # only-pending, both groups
    python scripts/rerun_phase34.py --groups B      # only Group B
    python scripts/rerun_phase34.py --svcs 02 04 10 # specific services
    python scripts/rerun_phase34.py --force         # re-run regardless of META

After completion, run::

    python scripts/run_phase6_local.py
    python scripts/run_phase8.py
    python report/build_evaluation_report.py        # refresh evaluation_report.docx
"""
from __future__ import annotations
import argparse, json, os, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent

MODEL_LLAMA = "copilot:meta/llama-3.3-70b-instruct"
MODEL_GROK  = "copilot:xai/grok-3"

LOG_FILE = ROOT / "scripts" / "rerun_phase34.log"
MAX_ATTEMPTS = 4
BASE_BACKOFF_S = 30
BACKOFF_MARGIN_S = 10

RE_RETRY_S  = re.compile(r"retry after\s+(\d+)\s*s", re.I)
RE_RETRY_MS = re.compile(r"retry after\s+(\d+)m(\d+)s", re.I)


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def needs_rerun(svc_dir: pathlib.Path, force: bool) -> bool:
    if force:
        return True
    meta = svc_dir / "META.json"
    if not meta.exists():
        return True
    try:
        d = json.loads(meta.read_text())
    except Exception:
        return True
    if d.get("status") in ("skipped:rate-limit", "pending"):
        return True
    # Treat audit-failed Group B as pending re-run: with SEC-011/SEC-012 added
    # to the constitution, the runnability gate will catch the import-name
    # hallucinations that previously caused the auditor loop to exhaust.
    if d.get("group") == "B" and d.get("audit_failed"):
        return True
    return False


def parse_backoff(stderr: str) -> int:
    m = RE_RETRY_MS.search(stderr)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = RE_RETRY_S.search(stderr)
    if m:
        return int(m.group(1))
    return BASE_BACKOFF_S


def run_with_retry(cmd: list[str], label: str) -> int:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        log(f"{label} attempt={attempt}")
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        out = (r.stdout or "") + (r.stderr or "")
        with LOG_FILE.open("a", encoding="utf-8") as fh:
            fh.write(out + "\n")
        if r.returncode == 0:
            log(f"{label} OK")
            return 0
        wait = parse_backoff(out) + BACKOFF_MARGIN_S
        log(f"{label} rc={r.returncode}; sleep {wait}s; partial output: "
            f"{out.strip().splitlines()[-1] if out.strip() else '<empty>'}")
        if attempt < MAX_ATTEMPTS:
            time.sleep(wait)
    log(f"{label} FAILED after {MAX_ATTEMPTS} attempts")
    return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", nargs="*", choices=["A", "B"],
                    default=["A", "B"])
    ap.add_argument("--svcs", nargs="*",
                    help="two-digit svc indices (e.g. 02 04 10); "
                         "defaults to 01..10")
    ap.add_argument("--force", action="store_true",
                    help="re-run even services that already have a non-empty "
                         "META.json (default is to skip completed ones)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    indices = args.svcs or [f"{i:02d}" for i in range(1, 11)]
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.write_text(f"=== rerun_phase34 start {time.strftime('%FT%T')} ===\n",
                        encoding="utf-8")

    queue: list[dict] = []
    for idx in indices:
        i = int(idx)
        is_odd = (i % 2) == 1
        gen, aud = (MODEL_LLAMA, MODEL_GROK) if is_odd else (MODEL_GROK, MODEL_LLAMA)
        svc = f"svc-{idx}"
        spec = f"specs/M{idx}.md"
        for grp in args.groups:
            svc_dir = ROOT / f"group-{grp.lower()}" / svc
            if not needs_rerun(svc_dir, args.force):
                log(f"skip {grp}/{svc} — already completed")
                continue
            queue.append({"grp": grp, "svc": svc, "spec": spec,
                          "gen": gen, "aud": aud, "out": str(svc_dir)})

    log(f"queue size: {len(queue)} (groups={args.groups}, svcs={indices})")
    if args.dry_run:
        for q in queue:
            print(json.dumps(q))
        return 0

    rc_total = 0
    for q in queue:
        if q["grp"] == "A":
            cmd = [sys.executable, "scripts/run_generation.py",
                   "--group", "A", "--svc", q["svc"], "--spec", q["spec"],
                   "--model", q["gen"],
                   "--prompt-template", "prompts/group_a_template.md",
                   "--out", q["out"]]
        else:
            trace = f"{q['out']}/SE_SDD_TRACE.json"
            cmd = [sys.executable, "scripts/run_sesdd.py",
                   "--svc", q["svc"], "--spec", q["spec"],
                   "--constitution", "constitution.yaml",
                   "--allow-list", "allow-list/",
                   "--generator", q["gen"], "--auditor", q["aud"],
                   "--prompt-template", "prompts/group_b_template.md",
                   "--out", q["out"], "--trace", trace]
        rc = run_with_retry(cmd, f"{q['grp']}/{q['svc']}")
        rc_total |= rc

    log(f"=== rerun_phase34 end (rc={rc_total}) ===")
    print("\nNext steps:")
    print("  python scripts/run_phase6_local.py")
    print("  python scripts/run_phase8.py")
    print("  python report/build_evaluation_report.py")
    return rc_total


if __name__ == "__main__":
    sys.exit(main())
