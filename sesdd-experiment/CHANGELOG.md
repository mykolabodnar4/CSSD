# Changelog

All notable changes to this experiment infrastructure are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]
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
