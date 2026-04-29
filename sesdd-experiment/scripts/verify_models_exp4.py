#!/usr/bin/env python3
"""scripts/verify_models_exp4.py — Phase-0 verification for EXP-4.

EXP-4 reuses the EXP-3 model pool (8 publishers, 1 slug each) verbatim,
because EXP-4 isolates the spec-mix axis (M01-M15) while holding the
model pool and constitution constant. This script is a thin wrapper
around `scripts/verify_models_exp3.py`:

  1. If `scripts/verify_models_exp3.json` exists and was written today
     (UTC date), reuse it without re-invoking gh models run.
  2. Otherwise call verify_models_exp3.py with the same arguments.
  3. Copy the per-slug eligibility booleans into
     `scripts/verify_models_exp4.json` with key `eligible_for_exp4`.

Output: scripts/verify_models_exp4.json
Exits with code 2 if fewer than 2 publishers are eligible.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXP3_SCRIPT = ROOT / "scripts" / "verify_models_exp3.py"
EXP3_JSON = ROOT / "scripts" / "verify_models_exp3.json"
OUT_FILE = ROOT / "scripts" / "verify_models_exp4.json"
LOG_FILE = ROOT / "scripts" / "verify_models_exp4.log"


def _log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"{ts} {msg}"
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _is_today(iso_ts: str) -> bool:
    try:
        ts = iso_ts.rstrip("Z")
        d = datetime.datetime.fromisoformat(ts).date()
        return d == datetime.datetime.utcnow().date()
    except Exception:
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-prompt-checks", action="store_true",
                    help="Pass through to verify_models_exp3.py (catalogue-only check).")
    ap.add_argument("--force-rerun", action="store_true",
                    help="Re-run verify_models_exp3.py even if a same-day result exists.")
    args = ap.parse_args()

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("w", encoding="utf-8") as fh:
        fh.write(f"=== EXP-4 verify start: {datetime.datetime.utcnow().isoformat()}Z ===\n")

    reused = False
    if EXP3_JSON.exists() and not args.force_rerun:
        try:
            data = json.loads(EXP3_JSON.read_text(encoding="utf-8"))
            if data and all(_is_today(r.get("verified_at_utc", "")) for r in data):
                _log(f"Reusing same-day EXP-3 verification results from {EXP3_JSON}")
                reused = True
        except Exception as exc:
            _log(f"Could not parse {EXP3_JSON}: {exc}; falling back to re-run")

    if not reused:
        cmd = [sys.executable, str(EXP3_SCRIPT)]
        if args.skip_prompt_checks:
            cmd.append("--skip-prompt-checks")
        _log(f"Invoking EXP-3 verifier: {' '.join(cmd)}")
        proc = subprocess.run(cmd, cwd=str(ROOT))
        if proc.returncode == 2:
            _log("EXP-3 verifier reported < 2 eligible publishers — EXP-4 cannot proceed.")
            # still emit the (likely-empty) summary for traceability before exiting
        elif proc.returncode != 0:
            _log(f"EXP-3 verifier exited rc={proc.returncode}; continuing to read partial JSON")

    if not EXP3_JSON.exists():
        print(f"ERROR: {EXP3_JSON} not produced by the EXP-3 verifier.", file=sys.stderr)
        return 2

    exp3_results = json.loads(EXP3_JSON.read_text(encoding="utf-8"))
    exp4_results = []
    for r in exp3_results:
        eligible = bool(r.get("eligible_for_exp3"))
        exp4_results.append({
            "id": r["id"],
            "available_in_catalog": r.get("available_in_catalog", False),
            "passes_neutral":       r.get("passes_neutral", False),
            "passes_security":      r.get("passes_security", False),
            "neutral_error":        r.get("neutral_error", ""),
            "security_error":       r.get("security_error", ""),
            "eligible_for_exp4":    eligible,
            "verified_at_utc":      r.get("verified_at_utc",
                                          datetime.datetime.utcnow().isoformat() + "Z"),
            "source":               "verify_models_exp3.json (reused)" if reused
                                    else "verify_models_exp3.py (fresh run)",
        })

    OUT_FILE.write_text(json.dumps(exp4_results, indent=2), encoding="utf-8")
    _log(f"wrote {OUT_FILE}")

    eligible_count = sum(1 for r in exp4_results if r["eligible_for_exp4"])
    eligible_pubs = {r["id"].removeprefix("copilot:").split("/")[0]
                     for r in exp4_results if r["eligible_for_exp4"]}
    _log(f"eligible models: {eligible_count} / {len(exp4_results)} "
         f"(publishers: {sorted(eligible_pubs)})")
    _log(f"=== EXP-4 verify end: {datetime.datetime.utcnow().isoformat()}Z ===")

    if len(eligible_pubs) < 2:
        print("ERROR: fewer than 2 eligible publishers — EXP-4 cannot satisfy "
              "cross-publisher rule.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
