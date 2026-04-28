#!/usr/bin/env bash
# scripts/preflight.sh — Phase 0 readiness check (§4.6.1).
# Exits non-zero on any failure. Never prints secret values.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

green() { printf '\033[32m✔\033[0m %s\n' "$*"; }
red()   { printf '\033[31m✘\033[0m %s\n' "$*" >&2; }

fail=0
check() { if "$@" >/dev/null 2>&1; then green "$1 ok"; else red "$1 FAIL"; fail=1; fi; }

echo "[1/5] constitution.yaml schema validation"
python -c "
import json, sys, yaml, jsonschema
schema = json.load(open('schemas/constitution.schema.json'))
data   = yaml.safe_load(open('constitution.yaml'))
jsonschema.validate(data, schema)
print('   schema: OK; rules:', len(data['rules']))
" || fail=1

echo "[2/5] specifications M01..M10 present"
missing=0
for i in 01 02 03 04 05 06 07 08 09 10; do
  if [[ ! -s "specs/M${i}.md" ]]; then red "specs/M${i}.md missing"; missing=1; fi
done
[[ $missing -eq 0 ]] && green "all 10 specs present" || fail=1

echo "[3/5] generation backend secrets configured"
# A protocol may use either Copilot dispatch (gh models) or direct vendor APIs,
# or a mix. Be permissive: at least one usable path must be present, and any
# path the protocol references must be fully configured.
need_copilot=0; need_openai=0; need_anthropic=0
# Match a "copilot:" identifier whether it appears as a YAML scalar
# ("id: copilot:openai/gpt-5"), a markdown table cell ("| copilot:... |"),
# or an inline mention. Same approach for direct-API model families below.
if grep -qE '(^|[^a-z])copilot:[a-z]' experiment_protocol.md tools/versions.lock 2>/dev/null; then
  need_copilot=1
fi
if grep -qE '(^|[^a-z])gpt-[0-9]' experiment_protocol.md tools/versions.lock 2>/dev/null; then
  need_openai=1
fi
if grep -qE '(^|[^a-z])claude-' experiment_protocol.md tools/versions.lock 2>/dev/null; then
  need_anthropic=1
fi

if [[ $need_copilot -eq 1 ]]; then
  if ! command -v gh >/dev/null 2>&1; then
    red "gh CLI not on PATH (install https://cli.github.com/)"; fail=1
  elif ! gh extension list 2>/dev/null | grep -q 'gh[- ]models'; then
    red "gh-models extension missing — run: gh extension install github/gh-models"; fail=1
  elif [[ -z "${GH_TOKEN:-}${GITHUB_TOKEN:-}" ]] && ! gh auth status >/dev/null 2>&1; then
    red "gh CLI not authenticated (set GH_TOKEN/GITHUB_TOKEN or run 'gh auth login')"; fail=1
  else
    green "gh + gh-models ok"
  fi
fi
if [[ $need_openai -eq 1 ]]; then
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then red "OPENAI_API_KEY not set"; fail=1
  else green "OPENAI_API_KEY set"; fi
fi
if [[ $need_anthropic -eq 1 ]]; then
  if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then red "ANTHROPIC_API_KEY not set"; fail=1
  else green "ANTHROPIC_API_KEY set"; fi
fi
if [[ $need_copilot -eq 0 && $need_openai -eq 0 && $need_anthropic -eq 0 ]]; then
  red "no generation backend referenced by protocol — check experiment_protocol.md"; fail=1
fi

echo "[4/5] allow-lists pinned"
python - <<'PY' || fail=1
import re, sys
ok = True
for f, pat in [("allow-list/python.txt",     r'^[a-zA-Z0-9_.\-\[\]]+==[\d\w.\-+]+$'),
               ("allow-list/javascript.txt", r'^[@a-zA-Z0-9_./\-]+@[\d\w.\-+]+$')]:
    for ln in open(f):
        ln = ln.split('#',1)[0].strip()
        if not ln: continue
        if not re.match(pat, ln):
            print(f"  bad pin: {f}: {ln}", file=sys.stderr); ok = False
print("   allow-lists: OK" if ok else "   allow-lists: FAIL")
sys.exit(0 if ok else 1)
PY

echo "[5/5] CI workflow syntax"
python -c "
import yaml; yaml.safe_load(open('.github/workflows/scan.yml')); print('   workflow: OK')
" || fail=1

if [[ $fail -ne 0 ]]; then
  red "preflight FAILED — fix above before proceeding to phase 1"
  exit 1
fi
green "preflight PASSED — ready for phase 1 (repo init)"
