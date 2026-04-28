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

echo "[3/5] LLM API secrets configured"
if [[ -z "${OPENAI_API_KEY:-}"    ]]; then red "OPENAI_API_KEY not set";    fail=1; else green "OPENAI_API_KEY set"; fi
if [[ -z "${ANTHROPIC_API_KEY:-}" ]]; then red "ANTHROPIC_API_KEY not set"; fail=1; else green "ANTHROPIC_API_KEY set"; fi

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
