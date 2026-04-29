# Changelog

All notable changes to this experiment infrastructure are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]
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
  and a new entry — see DEV-012.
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
