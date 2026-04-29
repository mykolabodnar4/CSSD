#!/usr/bin/env python3
"""scripts/run_phase34_exp4.py — Phase 3+4 orchestrator for EXP-4.

EXP-4 reuses the EXP-3 model pool (8 publishers, 1 slug each) and the
EXP-3 / baseline-v1.2 constitution; the only changed axis is the test
base (15 specs M01-M15 vs. EXP-3's 10 specs M01-M10), with the
15-spec pool repeated twice (svc-01..15 = replica 1, svc-16..30 =
replica 2) for a total of 30 services per group.

Reads verify_models_exp4.json, then for each svc-01..svc-30 runs:
  - Group A:  run_generation.py (standard AI)
  - Group B:  run_sesdd.py      (SE-SDD pipeline, baseline-v1.2 constitution)

Retry logic on HTTP 429 mirrors EXP-2/EXP-3 (up to 4 attempts, parsed
retry-after). Logs to scripts/run_phase34_exp4.log; summary to
scripts/run_phase34_exp4_results.json.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG_FILE = ROOT / "scripts" / "run_phase34_exp4.log"
VERIFY = ROOT / "scripts" / "verify_models_exp4.json"

# EXP-4 pool — identical to EXP-3 (one representative model per publisher).
A = "copilot:ai21-labs/ai21-jamba-1.5-large"      # ai21-labs
C = "copilot:cohere/cohere-command-a"              # cohere
D = "copilot:deepseek/deepseek-v3-0324"            # deepseek
L = "copilot:meta/llama-3.3-70b-instruct"          # meta
P = "copilot:microsoft/phi-4"                       # microsoft
M = "copilot:mistral-ai/mistral-medium-2505"        # mistral-ai
O = "copilot:openai/gpt-5"                          # openai
X = "copilot:xai/grok-3"                            # xai

# Deterministic rotation (seed 42 convention).
# Rows 1-10 inherited verbatim from EXP-3 ROTATION; rows 11-15 extend the
# table while preserving every invariant.
# Properties (machine-verified by _validate_rotation()):
#   1. Each of the 8 publishers >= 1x as Group A and >= 1x as Group B generator.
#   2. publisher(generator) != publisher(auditor) in every Group B row.
ROTATION: dict[int, tuple[str, str, str]] = {
    1:  (A, A, C),
    2:  (C, C, D),
    3:  (D, D, L),
    4:  (L, L, P),
    5:  (P, P, M),
    6:  (M, M, O),
    7:  (O, O, X),
    8:  (X, X, A),
    9:  (A, A, D),
    10: (C, C, L),
    11: (D, D, P),
    12: (L, L, M),
    13: (P, P, O),
    14: (M, M, X),
    15: (O, O, C),
}

MAX_ATTEMPTS = 4
BASE_RETRY_WAIT = 30
# EXP-4 doubles the sample by repeating the 15-spec pool twice (svc-16..30
# replicate svc-01..15 verbatim — same spec, same rotation row, same models).
# This raises the per-publisher Group A count to 4 and the Group B
# generator count to 4 (was 2 each), without introducing any new spec or
# vendor axis. Replica index = ((i - 1) // SPECS_TOTAL) + 1.
SPECS_TOTAL = 15
REPLICAS = 2
TOTAL_SVCS = SPECS_TOTAL * REPLICAS


def _log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _pub(slug: str) -> str:
    return slug.removeprefix("copilot:").split("/")[0]


def _validate_rotation() -> None:
    a_pubs = [_pub(g) for (g, _, _) in ROTATION.values()]
    b_gen_pubs = [_pub(g) for (_, g, _) in ROTATION.values()]
    all_pubs = {_pub(s) for s in (A, C, D, L, M, O, P, X)}
    missing_a = all_pubs - set(a_pubs)
    missing_b = all_pubs - set(b_gen_pubs)
    assert not missing_a, f"publishers missing from Group A column: {missing_a}"
    assert not missing_b, f"publishers missing from Group B generator column: {missing_b}"
    for i, (_, gen_b, aud_b) in ROTATION.items():
        assert _pub(gen_b) != _pub(aud_b), \
            f"row {i}: generator publisher == auditor publisher ({_pub(gen_b)})"


def _parse_retry_seconds(text: str) -> int:
    m = re.search(r"retry after\s+(\d+)s", text, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"retry after\s+(\d+)m\s*(\d+)s", text, re.I)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.search(r"retry after\s+(\d+)m", text, re.I)
    if m:
        return int(m.group(1)) * 60
    m = re.search(r"retry.{0,20}?(\d+)", text, re.I)
    if m:
        return int(m.group(1))
    return BASE_RETRY_WAIT


def _is_rate_limited(proc: subprocess.CompletedProcess) -> bool:
    combined = (proc.stdout or "") + (proc.stderr or "")
    return "429" in combined or re.search(r"retry after", combined, re.I) is not None


def run_with_retry(cmd: list[str], *, label: str) -> tuple[int, str]:
    attempt = 0
    last_err = ""
    proc = None
    while attempt < MAX_ATTEMPTS:
        attempt += 1
        _log(f"  {label} attempt={attempt}/{MAX_ATTEMPTS}  cmd={' '.join(cmd)}")
        t0 = time.time()
        proc = subprocess.run(
            cmd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", cwd=str(ROOT),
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
        _log(f"  {label} FAILED rc={proc.returncode} in {dur}s")
        break
    rc = proc.returncode if proc is not None else 1
    return rc, last_err


def check_eligibility() -> set[str]:
    if not VERIFY.exists():
        sys.exit(f"verify_models_exp4.json not found at {VERIFY}; run Phase 0 first.")
    data = json.loads(VERIFY.read_text(encoding="utf-8"))
    eligible = {r["id"] for r in data if r.get("eligible_for_exp4")}
    _log(f"Eligible models from Phase-0: {sorted(eligible)}")
    pubs = {m.removeprefix("copilot:").split("/")[0] for m in eligible}
    if len(pubs) < 2:
        sys.exit("Fewer than 2 eligible publishers — cannot satisfy cross-publisher rule.")
    return eligible


def substitute_fallback(model: str, eligible: set[str], role: str,
                        exclude_pub: str | None = None) -> str:
    if model in eligible and (exclude_pub is None or _pub(model) != exclude_pub):
        return model
    candidates = sorted(eligible)
    req_pub = _pub(model)
    for c in candidates:
        c_pub = _pub(c)
        if c_pub != req_pub and (exclude_pub is None or c_pub != exclude_pub):
            _log(f"  WARN: {model} not eligible/allowed for {role}; substituting {c}")
            return c
    if exclude_pub:
        for c in candidates:
            if _pub(c) != exclude_pub:
                _log(f"  WARN: {model} not eligible for {role}; substituting {c} (relaxed)")
                return c
    fb = candidates[0] if candidates else model
    _log(f"  CRITICAL: cannot satisfy cross-publisher rule for {role}; using {fb}")
    return fb


def main() -> int:
    ap = argparse.ArgumentParser(description="EXP-4 Phase 3+4 orchestrator")
    ap.add_argument("--svcs", metavar="N", nargs="+", type=int,
                    help=f"Run only these service numbers (1-{TOTAL_SVCS}). Default: all.")
    args = ap.parse_args()
    svc_filter = set(args.svcs) if args.svcs else set(range(1, TOTAL_SVCS + 1))

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"\n=== EXP-4 Phase 3+4 start: {datetime.datetime.utcnow().isoformat()}Z ===\n")

    _validate_rotation()
    eligible = check_eligibility()

    results: dict[int, dict] = {}

    for i in range(1, TOTAL_SVCS + 1):
        if i not in svc_filter:
            continue
        # svc-16..30 replicate svc-01..15 (same spec, same rotation row).
        spec_idx = ((i - 1) % SPECS_TOTAL) + 1
        replica = ((i - 1) // SPECS_TOTAL) + 1
        svc = f"svc-{i:02d}"
        spec = f"specs/M{spec_idx:02d}.md"
        gen_a_orig, gen_b_orig, aud_b_orig = ROTATION[spec_idx]

        gen_a = substitute_fallback(gen_a_orig, eligible, f"{svc}/GroupA")
        gen_b = substitute_fallback(gen_b_orig, eligible, f"{svc}/GroupB-generator")
        aud_b = substitute_fallback(aud_b_orig, eligible, f"{svc}/GroupB-auditor",
                                    exclude_pub=_pub(gen_b))

        out_a = f"group-a-exp4/{svc}"
        out_b = f"group-b-exp4/{svc}"
        trace_b = f"group-b-exp4/{svc}/SE_SDD_TRACE.json"

        _log(f"[{svc}] Phase 3 (Group A) model={gen_a}")
        cmd_a = [
            sys.executable, "scripts/run_generation.py",
            "--group", "A",
            "--svc", svc,
            "--spec", spec,
            "--model", gen_a,
            "--prompt-template", "prompts/group_a_template.md",
            "--out", out_a,
        ]
        rc_a, _ = run_with_retry(cmd_a, label=f"{svc}/GroupA")

        _log(f"[{svc}] Phase 4 (Group B) gen={gen_b}  aud={aud_b}")
        cmd_b = [
            sys.executable, "scripts/run_sesdd.py",
            "--svc", svc,
            "--spec", spec,
            "--constitution", "constitution.yaml",
            "--allow-list", "allow-list/",
            "--generator", gen_b,
            "--auditor", aud_b,
            "--prompt-template", "prompts/group_b_template.md",
            "--out", out_b,
            "--trace", trace_b,
        ]
        rc_b, _ = run_with_retry(cmd_b, label=f"{svc}/GroupB")

        results[i] = {
            "svc": svc, "spec": spec, "replica": replica,
            "rc_a": rc_a, "rc_b": rc_b,
            "gen_a": gen_a, "gen_b": gen_b, "aud_b": aud_b,
        }
        _log(f"[{svc}] (spec={spec} replica={replica}) done  rc_a={rc_a}  rc_b={rc_b}")

    _log("=== EXP-4 Phase 3+4 summary ===")
    ok_a = [r["svc"] for r in results.values() if r["rc_a"] == 0]
    ok_b = [r["svc"] for r in results.values() if r["rc_b"] == 0]
    fail = [r["svc"] for r in results.values() if r["rc_a"] != 0 or r["rc_b"] != 0]
    _log(f"  Group A succeeded: {ok_a}")
    _log(f"  Group B succeeded: {ok_b}")
    _log(f"  Failed svcs:       {fail}")

    summary_path = ROOT / "scripts" / "run_phase34_exp4_results.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    _log(f"Wrote summary to {summary_path}")
    _log(f"=== EXP-4 Phase 3+4 end: {datetime.datetime.utcnow().isoformat()}Z ===")

    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
