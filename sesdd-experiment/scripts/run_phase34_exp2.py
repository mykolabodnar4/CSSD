#!/usr/bin/env python3
"""scripts/run_phase34_exp2.py — Phase 3+4 orchestrator for EXP-2.

Reads verify_models_exp2.json, then for each svc-01..svc-10 runs:
  - Group A:  run_generation.py  (standard AI)
  - Group B:  run_sesdd.py       (SE-SDD pipeline)

Retry logic: if a subprocess exits with a non-zero code AND stderr contains
"429" or "retry after", sleeps the indicated seconds (parsed from
"retry after Ns" / "retry after NmMs" patterns) then retries, up to 4 attempts.

Logs everything to scripts/run_phase34_exp2.log.
"""
from __future__ import annotations
import datetime, json, math, os, pathlib, re, subprocess, sys, time

ROOT     = pathlib.Path(__file__).resolve().parent.parent
LOG_FILE = ROOT / "scripts" / "run_phase34_exp2.log"
VERIFY   = ROOT / "scripts" / "verify_models_exp2.json"

# DEV-011 pool (replaces original anthropic×2/openai/google pool from DEV-010).
# All four publishers are absent from the primary analysis (meta×xai).
D = "copilot:deepseek/deepseek-v3-0324"      # deepseek
M = "copilot:mistral-ai/mistral-medium-2505"  # mistral-ai
P = "copilot:microsoft/phi-4"                 # microsoft
C = "copilot:cohere/cohere-command-a"          # cohere

# Deterministic rotation (seed 42 convention maintained).
# Properties (machine-verified in pre-flight):
#   1. Each model ≥ 2× as Group A and ≥ 2× as Group B generator.
#   2. publisher(generator) != publisher(auditor) in every Group B row.
ROTATION: dict[int, tuple[str, str, str]] = {
    1:  (D, D, M),   # deepseek gen, mistral aud
    2:  (M, M, P),   # mistral gen, microsoft aud
    3:  (P, P, C),   # microsoft gen, cohere aud
    4:  (C, C, D),   # cohere gen, deepseek aud
    5:  (D, D, C),   # deepseek gen, cohere aud
    6:  (M, M, D),   # mistral gen, deepseek aud
    7:  (P, P, M),   # microsoft gen, mistral aud
    8:  (C, C, P),   # cohere gen, microsoft aud
    9:  (D, D, M),   # deepseek gen, mistral aud
    10: (M, M, C),   # mistral gen, cohere aud
}

MAX_ATTEMPTS = 4
BASE_RETRY_WAIT = 30  # seconds — used when we can't parse the "retry after" value


def _log(msg: str) -> None:
    ts   = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _parse_retry_seconds(text: str) -> int:
    """Parse 'retry after Ns' or 'retry after NmMs' from model stderr."""
    # "retry after 30s"
    m = re.search(r"retry after\s+(\d+)s", text, re.I)
    if m:
        return int(m.group(1))
    # "retry after 1m30s" or "retry after 1m 30s"
    m = re.search(r"retry after\s+(\d+)m\s*(\d+)s", text, re.I)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    # "retry after 2m"
    m = re.search(r"retry after\s+(\d+)m", text, re.I)
    if m:
        return int(m.group(1)) * 60
    # fallback: find first standalone integer after "retry after"
    m = re.search(r"retry.{0,20}?(\d+)", text, re.I)
    if m:
        return int(m.group(1))
    return BASE_RETRY_WAIT


def _is_rate_limited(proc: subprocess.CompletedProcess) -> bool:
    combined = (proc.stdout or "") + (proc.stderr or "")
    return "429" in combined or re.search(r"retry after", combined, re.I) is not None


def run_with_retry(cmd: list[str], *, label: str) -> tuple[int, str]:
    """Run cmd; retry on 429 up to MAX_ATTEMPTS.  Returns (final_rc, combined_stderr)."""
    attempt = 0
    last_err = ""
    while attempt < MAX_ATTEMPTS:
        attempt += 1
        _log(f"  {label} attempt={attempt}/{MAX_ATTEMPTS}  cmd={' '.join(cmd)}")
        t0 = time.time()
        proc = subprocess.run(
            cmd,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            cwd=str(ROOT),
        )
        dur = int(time.time() - t0)
        last_err = (proc.stderr or "").strip()
        if proc.stdout:
            _log(f"    stdout: {proc.stdout[:300].strip()}")
        if last_err:
            _log(f"    stderr: {last_err[:300]}")
        if proc.returncode == 0:
            _log(f"  {label} succeeded in {dur}s")
            return 0, last_err
        if _is_rate_limited(proc) and attempt < MAX_ATTEMPTS:
            wait = _parse_retry_seconds(last_err)
            _log(f"  {label} rate-limited (429), sleeping {wait}s before retry")
            time.sleep(wait)
            continue
        # non-retry failure
        _log(f"  {label} FAILED rc={proc.returncode} in {dur}s")
        break
    return proc.returncode if attempt >= MAX_ATTEMPTS else 1, last_err


def check_eligibility() -> set[str]:
    """Load verify JSON and return set of eligible model slugs."""
    if not VERIFY.exists():
        sys.exit(f"verify_models_exp2.json not found at {VERIFY}; run Phase 0 first.")
    data = json.loads(VERIFY.read_text(encoding="utf-8"))
    eligible = {r["id"] for r in data if r.get("eligible_for_exp2")}
    _log(f"Eligible models from Phase-0: {sorted(eligible)}")
    if len(eligible) < 2:
        sys.exit("Fewer than 2 eligible models — cannot satisfy cross-publisher rule.")
    return eligible


def _pub(slug: str) -> str:
    return slug.removeprefix("copilot:").split("/")[0]


def substitute_fallback(model: str, eligible: set[str], role: str,
                        exclude_pub: str | None = None) -> str:
    """If `model` is not eligible, pick any eligible model from a different publisher.

    `exclude_pub` additionally bars a specific publisher (used when picking
    Group-B auditor so it doesn't share a publisher with the already-chosen
    generator, regardless of whether the original model was eligible).
    """
    if model in eligible and (exclude_pub is None or _pub(model) != exclude_pub):
        return model
    candidates = sorted(eligible)
    # 1st preference: different publisher from both the requested model AND exclude_pub
    req_pub = _pub(model)
    for c in candidates:
        c_pub = _pub(c)
        if c_pub != req_pub and (exclude_pub is None or c_pub != exclude_pub):
            _log(f"  WARN: {model} not eligible/allowed for {role}; substituting {c}")
            return c
    # 2nd preference: at least different publisher from exclude_pub
    if exclude_pub:
        for c in candidates:
            if _pub(c) != exclude_pub:
                _log(f"  WARN: {model} not eligible for {role}; substituting {c} (relaxed)")
                return c
    # Unavoidable fallback (logs a strong warning)
    fb = candidates[0] if candidates else model
    _log(f"  CRITICAL: cannot satisfy cross-publisher rule for {role}; using {fb}")
    return fb


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="EXP-2 Phase 3+4 orchestrator")
    ap.add_argument("--svcs", metavar="N", nargs="+", type=int,
                    help="Run only these service numbers (1-10). Default: all.")
    args = ap.parse_args()
    svc_filter = set(args.svcs) if args.svcs else set(range(1, 11))

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"\n=== EXP-2 Phase 3+4 start: {datetime.datetime.utcnow().isoformat()}Z ===\n")

    eligible = check_eligibility()

    results: dict[int, dict] = {}

    for i in range(1, 11):
        if i not in svc_filter:
            continue
        svc   = f"svc-{i:02d}"
        spec  = f"specs/M{i:02d}.md"
        gen_a_orig, gen_b_orig, aud_b_orig = ROTATION[i]

        gen_a = substitute_fallback(gen_a_orig, eligible, f"{svc}/GroupA")
        gen_b = substitute_fallback(gen_b_orig, eligible, f"{svc}/GroupB-generator")
        # Auditor must be from a different publisher than the generator
        aud_b = substitute_fallback(aud_b_orig, eligible, f"{svc}/GroupB-auditor",
                                    exclude_pub=_pub(gen_b))

        out_a   = f"group-a-exp2/{svc}"
        out_b   = f"group-b-exp2/{svc}"
        trace_b = f"group-b-exp2/{svc}/SE_SDD_TRACE.json"

        # ── Group A ──────────────────────────────────────────────────────────
        _log(f"[{svc}] Phase 3 (Group A) model={gen_a}")
        cmd_a = [
            sys.executable, "scripts/run_generation.py",
            "--group", "A",
            "--svc",   svc,
            "--spec",  spec,
            "--model", gen_a,
            "--prompt-template", "prompts/group_a_template.md",
            "--out",   out_a,
        ]
        rc_a, _ = run_with_retry(cmd_a, label=f"{svc}/GroupA")

        # ── Group B ──────────────────────────────────────────────────────────
        _log(f"[{svc}] Phase 4 (Group B) gen={gen_b}  aud={aud_b}")
        cmd_b = [
            sys.executable, "scripts/run_sesdd.py",
            "--svc",           svc,
            "--spec",          spec,
            "--constitution",  "constitution.yaml",
            "--allow-list",    "allow-list/",
            "--generator",     gen_b,
            "--auditor",       aud_b,
            "--prompt-template", "prompts/group_b_template.md",
            "--out",           out_b,
            "--trace",         trace_b,
        ]
        rc_b, _ = run_with_retry(cmd_b, label=f"{svc}/GroupB")

        results[i] = {
            "svc":  svc,
            "rc_a": rc_a,
            "rc_b": rc_b,
            "gen_a": gen_a,
            "gen_b": gen_b,
            "aud_b": aud_b,
        }
        _log(f"[{svc}] done  rc_a={rc_a}  rc_b={rc_b}")

    # Summary
    _log("=== EXP-2 Phase 3+4 summary ===")
    ok_a = [r["svc"] for r in results.values() if r["rc_a"] == 0]
    ok_b = [r["svc"] for r in results.values() if r["rc_b"] == 0]
    fail = [r["svc"] for r in results.values() if r["rc_a"] != 0 or r["rc_b"] != 0]
    _log(f"  Group A succeeded: {ok_a}")
    _log(f"  Group B succeeded: {ok_b}")
    _log(f"  Failed svcs:       {fail}")

    summary_path = ROOT / "scripts" / "run_phase34_exp2_results.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    _log(f"Wrote summary to {summary_path}")
    _log(f"=== EXP-2 Phase 3+4 end: {datetime.datetime.utcnow().isoformat()}Z ===")

    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
