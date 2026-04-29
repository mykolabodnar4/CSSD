#!/usr/bin/env python3
"""scripts/verify_models_exp3.py — Phase-0 verification for EXP-3.

EXP-3 widens the EXP-2 pool to all 8 publishers present in `gh models list`
on 2026-04-29 (one representative slug per publisher). For each candidate
records three boolean states:
  1. available_in_catalog  — present in `gh models list`
  2. passes_neutral        — returns exit-0 to a short non-security prompt
  3. passes_security       — returns exit-0 to a fragment of the Group A template

Output: scripts/verify_models_exp3.json
Exits with code 2 if fewer than 2 publishers are eligible.
"""
from __future__ import annotations
import argparse, datetime, json, os, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG_FILE = ROOT / "scripts" / "verify_models_exp3.log"
OUT_FILE = ROOT / "scripts" / "verify_models_exp3.json"
TEMPLATE = ROOT / "prompts" / "group_a_template.md"

# EXP-3 pool — one representative slug per publisher in `gh models list`.
CANDIDATES = [
    "copilot:ai21-labs/ai21-jamba-1.5-large",
    "copilot:cohere/cohere-command-a",
    "copilot:deepseek/deepseek-v3-0324",
    "copilot:meta/llama-3.3-70b-instruct",
    "copilot:microsoft/phi-4",
    "copilot:mistral-ai/mistral-medium-2505",
    "copilot:openai/gpt-5",
    "copilot:xai/grok-3",
]

NEUTRAL_PROMPT = "Reply with the single word: pong"
TIMEOUT_SEC = 180


def _log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    line = f"{ts} {msg}"
    print(line)
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _invoke_model(bare_slug: str, prompt: str, timeout: int = TIMEOUT_SEC) -> dict:
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
            fh.write(prompt)
        ps_cmd = f'Get-Content "{tmp_path}" | gh models run {bare_slug}'
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout,
        )
        return {
            "ok": proc.returncode == 0,
            "rc": proc.returncode,
            "stdout": (proc.stdout or "")[:500],
            "stderr": (proc.stderr or "").strip()[:500],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "rc": -1, "stdout": "", "stderr": f"timeout after {timeout}s"}
    except Exception as exc:
        return {"ok": False, "rc": -1, "stdout": "", "stderr": str(exc)}
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-prompt-checks", action="store_true",
                    help="Only verify catalogue presence; assume neutral=true & "
                         "security=true for catalogued models. Pipeline-validation only.")
    args = ap.parse_args()

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("w", encoding="utf-8") as fh:
        fh.write(f"=== EXP-3 verify start: {datetime.datetime.utcnow().isoformat()}Z ===\n")

    _log("fetching gh models list")
    cat_proc = subprocess.run(
        ["gh", "models", "list"],
        capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=60,
    )
    catalog_text = (cat_proc.stdout or "") + (cat_proc.stderr or "")
    with LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(catalog_text + "\n")

    raw = TEMPLATE.read_text(encoding="utf-8")
    security_prompt = raw[:1500] + "\n\nReply with the single word: ack"

    results = []
    for slug in CANDIDATES:
        bare = slug.removeprefix("copilot:")
        in_catalog = bool(re.search(re.escape(bare), catalog_text))

        passes_neutral = False
        passes_security = False
        neutral_error = ""
        security_error = ""

        if in_catalog:
            if args.skip_prompt_checks:
                passes_neutral = True
                passes_security = True
                _log(f"[{slug}] --skip-prompt-checks: assuming neutral=true, security=true")
            else:
                _log(f"[{slug}] available_in_catalog=true; running neutral check")
                r1 = _invoke_model(bare, NEUTRAL_PROMPT)
                passes_neutral = r1["ok"]
                if not passes_neutral:
                    neutral_error = r1["stderr"] or r1["stdout"]

                _log(f"[{slug}] passes_neutral={passes_neutral}; running security-prompt check")
                r2 = _invoke_model(bare, security_prompt)
                passes_security = r2["ok"]
                if not passes_security:
                    security_error = r2["stderr"] or r2["stdout"]
        else:
            _log(f"[{slug}] available_in_catalog=false (skipping prompt checks)")

        eligible = in_catalog and passes_neutral and passes_security
        results.append({
            "id": slug,
            "available_in_catalog": in_catalog,
            "passes_neutral": passes_neutral,
            "passes_security": passes_security,
            "neutral_error": neutral_error,
            "security_error": security_error,
            "eligible_for_exp3": eligible,
            "verified_at_utc": datetime.datetime.utcnow().isoformat() + "Z",
        })
        _log(f"[{slug}] eligible={eligible}")

    OUT_FILE.write_text(json.dumps(results, indent=2), encoding="utf-8")
    _log(f"wrote {OUT_FILE}")

    eligible_count = sum(1 for r in results if r["eligible_for_exp3"])
    eligible_pubs = {r["id"].removeprefix("copilot:").split("/")[0]
                     for r in results if r["eligible_for_exp3"]}
    _log(f"eligible models: {eligible_count} / {len(CANDIDATES)} "
         f"(publishers: {sorted(eligible_pubs)})")
    _log(f"=== EXP-3 verify end: {datetime.datetime.utcnow().isoformat()}Z ===")

    if len(eligible_pubs) < 2:
        print("ERROR: fewer than 2 eligible publishers — EXP-3 cannot satisfy "
              "cross-publisher rule.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
