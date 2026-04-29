# Changelog

All notable changes to this experiment infrastructure are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]
### Added (EXP-4 — quaternary experiment, expanded test base; see DEV-015 + `experiment_protocol_exp4.md`)
- **5 new microservice specs** (`specs/M11.md` … `specs/M15.md`) — password
  reset/recovery, OAuth2 token-exchange, file-share signed-URL issuer,
  webhook dispatcher with retry queue, two-factor TOTP enrolment. Each
  follows the M01-style template (user story + AC + STRIDE) and is
  frozen under `baseline-v1.2`. Stack split for the 15-service set:
  9 Python (FastAPI+SQLAlchemy+PostgreSQL) / 6 JavaScript (Express+
  Mongoose+MongoDB), preserving the M01–M10 6/4 ratio.
- `experiment_protocol_exp4.md` — pre-registration delta. Holds the
  EXP-3 model pool (8 publishers, 1 slug each) and `baseline-v1.2`
  constitution constant; varies only the test base. **Sample doubled
  to 30 services per group** by repeating the 15-spec pool twice
  (svc-01..15 = replica 1, svc-16..30 = replica 2; mapping
  `svc-{i:02d} → specs/M{((i-1) % 15) + 1:02d}.md`, same rotation row
  per replica). The 15-row deterministic rotation table extends EXP-3's
  10 rows verbatim and includes an explicit confounder section.
- `scripts/verify_models_exp4.py` — thin wrapper that delegates to
  `verify_models_exp3.py`. Reuses a same-day `verify_models_exp3.json`
  if present; otherwise re-runs the EXP-3 verifier. Emits
  `verify_models_exp4.json` keyed by `eligible_for_exp4`. Aborts with
  rc=2 if fewer than 2 publishers are eligible.
- `scripts/run_phase34_exp4.py` — Phase 3+4 orchestrator over 30
  services (`SPECS_TOTAL=15, REPLICAS=2, TOTAL_SVCS=30`). Inherits
  EXP-3's 4-attempt 429 backoff, the `substitute_fallback()`
  cross-publisher guard, and the cp1252-safe encoding.
  `_validate_rotation()` machine-checks both invariants (every
  publisher ≥ 1× as Group A model and Group B generator;
  generator publisher ≠ auditor publisher in every Group B row) at
  startup. Per-svc result records `replica` index alongside `spec`.
- `scripts/setup_blind_pool_exp4.py` — Phase-5 blinder for `svc-01`..
  `svc-30`, writing to `blind-pool-exp4/svc-A01..A30` and
  `svc-B01..B30` with a manifest.
- `scripts/rename_sarif_exp4.py` — Phase-7 SARIF rename pattern
  (`sarif-exp4/` → `sarif-exp4-agg/`) consumed by
  `aggregate_findings.py`.
- `run_exp4.cmd` — master runner mirroring `run_exp3.cmd` (Phases
  0 → 8) with EXP-4 paths and the 15-element `--group-a-services` /
  `--group-b-services` list.
- Output dirs (empty placeholders so git tracks them until Phase 3
  writes artefacts): `group-a-exp4/`, `group-b-exp4/`,
  `blind-pool-exp4/`, `sarif-exp4/`, `sarif-exp4-agg/`.
- `tools/versions.lock` — additive `llm.copilot.exp4` block; the
  baseline-v1.0 entries, the EXP-2 block, and the direct-API block
  are not modified. Scanner versions and `databases.cutoff_date`
  (2026-04-15) are reused exactly from primary/EXP-2/EXP-3 — required
  for cross-experiment comparability.

### Notes
- EXP-4 results, when produced, are reported separately in
  `report/statistical_report_exp4.md`. Numbers must **not** be merged
  with primary, EXP-2 or EXP-3 numbers (different sample composition).
  A paired comparison restricted to the M01–M10 subset of EXP-4 vs.
  EXP-3 is permitted (controls for spec-mix; isolates run-to-run noise).
- The CI workflow `.github/workflows/scan.yml` already auto-discovers
  any `^svc-A[0-9]+$` entries in `blind-pool/`, so it handles svc-A11..15
  without modification. EXP-4 itself runs through
  `scripts/run_phase6_local.py` exactly like EXP-2 and EXP-3.

## [Unreleased — earlier]
### Added (methodology revision-2: runnability gate + anti-hallucination, retro after DEV-008 partial run)
- **SEC-011 (Runnability gate)** added to `constitution.yaml`. Every generated
  source file must parse successfully (`ast.parse` for Python, `node --check`
  for JavaScript) and every imported module must resolve to a name listed in
  `allow-list/module_map.json` before the AI-vs-AI audit step runs. A parse
  or import-resolution failure is fed into the existing remediation loop as
  a constitutional violation — no separate driver path required.
- **SEC-012 (Forbidden anti-patterns)** added to `constitution.yaml`. Codifies
  the failure modes observed in the partial DEV-008 run:
  `require('<name>@<version>')`, `from pyjwt import JWT`,
  `from python_magic import magic`, `from secure import SecureHeaders`,
  imports of `HTTPOnly` / `Secure` / `SameSite` from `fastapi.security`,
  plaintext token formats (`access_token = user.email`, `token.split(":")`),
  stub authentication middleware, bare `except: pass`, hardcoded fallback
  secrets, and module-level `os.environ[...]` access that crashes on import.
- `allow-list/module_map.json` (new) — package → import-name resolver and
  forbidden-name list. Closes the slopsquatting gap at the **module** level
  (the previous `dependency_validation` only validated package names).
- `scripts/runnability_check.py` (new) — implements SEC-011 / SEC-012 checks.
  Standalone CLI; also imported by `scripts/run_sesdd.py`.
- `scripts/run_sesdd.py` — runnability gate runs between generation and audit;
  any violations are merged into the auditor verdict so the existing
  `max_remediation_iterations: 2` loop handles them transparently.
- `prompts/group_b_template.md` — adds `[MODULE IMPORT REFERENCE]` table
  (PyJWT → `import jwt`; python-magic → `import magic`; secure → `Secure`)
  plus an explicit list of SEC-012 anti-patterns inside `[CONSTITUTION]`.
- `scripts/rerun_phase34.py` (new) — cross-platform Python re-run driver
  pinned to the same model pool {meta/llama-3.3-70b-instruct, xai/grok-3}
  with DEV-008-style HTTP 429 backoff. Default mode `--only-pending` skips
  services that already produced a non-`skipped:rate-limit` META, preserving
  the partial dataset.
- `report/build_evaluation_report.py` (new) and `report/evaluation_report.docx`
  (regenerated artefact) — separate evaluation of the partial run, with
  per-model statistics and a checklist of changes for the next run.
- `schemas/constitution.schema.json` — admits the new `runnability_gate`
  block and `module_map` / `reject_unknown_modules` fields under
  `dependency_validation`.

### Notes
- Per `DEVIATIONS.md` rule #3, adding SEC-011/SEC-012 changes the
  constitution and therefore requires a new revision tag (`baseline-v1.2`)
  and a new entry — see DEV-013.
- The partial dataset captured under DEV-008 (Group A 7/10, Group B 3/10) is
  not modified. Pending services (`svc-{02,04,10}` in Group A, `svc-{02,03,
  04,07,08,09,10}` in Group B) had their `META.json` updated from
  `status: pending` to `status: skipped:rate-limit` so
  `scripts/aggregate_findings.py` cannot count an empty `RESPONSE.md` as
  "0 findings = clean".

### Changed (methodology revision-1: Copilot agent dispatch)
- `scripts/run_generation.py` / `scripts/run_sesdd.py` now accept
  `copilot:<publisher>/<model>` identifiers and dispatch generation/audit via
  the GitHub Copilot agent (`gh models run`). Direct-API identifiers
  (`gpt-…`, `claude-…`) keep working unchanged for backward compatibility.
- `experiment_protocol.md` §2: model→service mapping rewritten to rotate four
  Copilot-routed models (OpenAI GPT-5, Anthropic Claude Sonnet 4.5,
  Google Gemini 2.5 Pro, Meta Llama 3.3 70B) while preserving the
  `cross_model: true` constraint, sample-size balance, and adversarial
  payload placement on svc-03 / svc-08.
- `experiment_protocol.md` §3: clarified that `seed` is honoured only where
  the underlying model exposes it through `gh models run`.
- `tools/versions.lock`: `llm` block split into `copilot.models[]` (primary)
  and `direct_api` (legacy fallback) — both are pinned at phase 0.
- `scripts/preflight.sh`: `[3/5]` rewritten to detect which generation
  backend the protocol references and validate the matching credentials
  (`gh` + `gh-models` extension + `GH_TOKEN`, and/or direct-API keys).
- `README.md`: new *Generation backends* section, updated *Prerequisites*,
  *Quick start*, and *Troubleshooting* tables.

### Notes
- This revision changes only the model-dispatch mechanism; the constitution
  (SEC-001…SEC-010), allow-lists, scanner versions, and DB cut-off date are
  **not** modified, so per `DEVIATIONS.md` rule #3 a new `baseline-v1.1` tag
  (rather than `baseline-v2.0`) is appropriate when this revision is frozen.
- Pilot M0 results produced under baseline-v1.0 remain valid as-is.

## [baseline-v1.0] — 2026-04-28
### Added
- Initial frozen experimental infrastructure (constitution, allow-lists,
  prompt templates, 10 specs, drivers, schemas, CI, statistical analysis).
- Pilot M0 specification.
- Automation-bias questionnaire (adapted from Zhou et al., ICSE '26).

### Frozen
- `constitution.yaml` (SEC-001 … SEC-010 + dependency_validation: strict).
- `tools/versions.lock` (scanner versions and DB cut-off date).
- `experiment_protocol.md` (model→service mapping, acceptance criteria).
