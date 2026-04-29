# sesdd-experiment

Reproducible PoC for the SE-SDD + CSDD methodology described in Chapter 4 of the
dissertation *"Модель життєвого циклу безпечної розробки ПЗ за підтримки ШІ"*.

The experiment compares **Group A** (Standard AI-assisted code generation) against
**Group B** (SE-SDD + CSDD with a frozen `constitution.yaml`) on 10 functionally
equivalent microservices, scanned by 7 SAST/DAST tools in parallel, then analysed
statistically (t-test, Cohen's d, Bonferroni correction).

## Prerequisites

- **Python** ≥ 3.11 (3.12 recommended)
- **Node.js** ≥ 20 (for the JavaScript half of the allow-list and `npm-audit`)
- **`bash`**, **`git`**, **`jq`** on `PATH`
- **GitHub CLI** (`gh`) ≥ 2.50 with the **`gh-models`** extension — used to
  dispatch generation/audit through the Copilot agent over different
  underlying models:
  ```bash
  gh extension install github/gh-models
  gh auth status                       # must be signed in (scope: models:read)
  # or: export GH_TOKEN=ghp_...        # PAT with the same scope
  ```
- **(Optional)** Direct-vendor API keys, only if you keep the legacy
  `gpt-5.2` / `claude-opus-4.6` direct-API path from baseline-v1.0:
  ```bash
  export OPENAI_API_KEY=sk-...
  export ANTHROPIC_API_KEY=sk-ant-...
  ```
- For a **local dry-run without API access**, set `SESDD_OFFLINE=1` — both
  drivers then return a deterministic stub and skip network calls. Useful for
  validating the toolchain (preflight, parsers, CI workflow) without spending
  tokens. Note: artefacts produced this way are **not** valid experiment data.

## Generation backends — Copilot agent vs. direct API

The drivers (`scripts/run_generation.py`, `scripts/run_sesdd.py`) accept two
families of model identifiers; `--model` / `--generator` / `--auditor` route
to the matching backend automatically:

| Identifier form                                  | Backend                                      | Auth |
|--------------------------------------------------|----------------------------------------------|------|
| `copilot:<publisher>/<model>` (preferred)        | GitHub Copilot agent via `gh models run`     | `GH_TOKEN` / `gh auth login` |
| `gpt-…`                                          | OpenAI Chat Completions API (legacy)         | `OPENAI_API_KEY` |
| `claude-…`                                       | Anthropic Messages API (legacy)              | `ANTHROPIC_API_KEY` |

Examples of `copilot:` identifiers used by the revised protocol:

- `copilot:openai/gpt-5`
- `copilot:anthropic/claude-sonnet-4.5`
- `copilot:google/gemini-2.5-pro`
- `copilot:meta/llama-3.3-70b-instruct`

The `cross_model: true` rule in `constitution.yaml` is enforced by full-string
comparison of these identifiers, so any two distinct publishers (OpenAI vs.
Anthropic vs. Google vs. Meta) automatically satisfy it. See
`experiment_protocol.md` §2 for the deterministic service → model mapping.

## Quick start

```bash
# 0. clone & enter the experiment subdirectory
git clone https://github.com/nckbodnar/Cybersecurity.git
cd Cybersecurity/sesdd-experiment

# (optional, once the tag is published) checkout the frozen baseline:
# git checkout baseline-v1.0

# 1. install local dev deps
python -m pip install -r tools/requirements.txt
npm  --prefix tools install

# 2. pre-flight check (validates schemas, secrets, allow-lists, workflow)
#    Requires gh+gh-models authenticated (and/or direct-API keys, depending
#    on which model identifiers your protocol references).
bash scripts/preflight.sh

# 3. pilot run M0  (use SESDD_OFFLINE=1 in front of the commands for a dry-run)
python scripts/run_generation.py --group A --svc M0 --spec pilot/M0/SPEC.md \
    --model copilot:meta/llama-3.3-70b-instruct \
    --prompt-template prompts/group_a_template.md \
    --out pilot/M0/group-a
python scripts/run_sesdd.py --svc M0 --spec pilot/M0/SPEC.md \
    --constitution constitution.yaml --allow-list allow-list/ \
    --generator copilot:meta/llama-3.3-70b-instruct \
    --auditor   copilot:xai/grok-3 \
    --prompt-template prompts/group_b_template.md \
    --out pilot/M0/group-b --trace pilot/M0/group-b/SE_SDD_TRACE.json
# NOTE: original protocol used copilot:openai/gpt-5 / copilot:anthropic/claude-sonnet-4.5
# — both unavailable (500 / not listed). See DEVIATIONS.md DEV-001.

# 4. main run — in CI only (see .github/workflows/scan.yml)
```

> **Reminder (`DEVIATIONS.md` rule #1):** never edit generated code under
> `pilot/M0/group-{a,b}/src/` or `group-{a,b}/svc-*/src/` after generation.
> If you have to fix something, re-run the driver and let it overwrite the
> artefacts; otherwise mark the service `disqualified: true`.

## Repository layout

```
sesdd-experiment/
├── README.md                      ← you are here
├── experiment_protocol.md         ← frozen experimental protocol
├── CHANGELOG.md
├── DEVIATIONS.md
├── constitution.yaml              ← frozen SEC-001 … SEC-010 + dependency_validation
├── allow-list/
│   ├── python.txt                 ← pinned PyPI allow-list
│   └── javascript.txt             ← pinned npm  allow-list
├── specs/
│   └── M01.md … M10.md            ← user-stories + acceptance criteria + STRIDE
│   └── M11.md … M15.md            ← EXP-4 extended test base (DEV-015): password
│                                    reset, OAuth2 token-exchange, file-share signed-URL,
│                                    webhook dispatcher (SSRF), TOTP enrolment
├── prompts/
│   ├── group_a_template.md
│   └── group_b_template.md
├── group-a/svc-01 … svc-10/       ← Standard AI artefacts
│   └── {PROMPT.md, RESPONSE.md, META.json, src/}
├── group-b/svc-01 … svc-10/       ← SE-SDD + CSDD artefacts
│   └── {PROMPT.md, RESPONSE.md, META.json, src/, SE_SDD_TRACE.json}
├── group-a-exp4/svc-01 … svc-30/  ← EXP-4 Group A (15 specs × 2 replicas, see DEV-015)
├── group-b-exp4/svc-01 … svc-30/  ← EXP-4 Group B (15 specs × 2 replicas, see DEV-015)
├── blind-pool-exp4/               ← EXP-4 blinded pool (svc-A01..A30, svc-B01..B30)
├── sarif-exp4/, sarif-exp4-agg/   ← EXP-4 SARIF outputs (raw + renamed for aggregator)
├── pilot/M0/                      ← pilot run (not part of primary analysis)
├── schemas/
│   ├── findings.schema.json
│   └── constitution.schema.json
├── scripts/
│   ├── preflight.sh
│   ├── run_generation.py          ← Group A driver
│   ├── run_sesdd.py               ← Group B driver (5-step SE-SDD pipeline)
│   ├── aggregate_findings.py      ← SARIF → findings.csv with deduplication
│   ├── stats.py                   ← t-test, Cohen's d, Bonferroni, plots
│   ├── blind_audit_seal.py        ← AES-256-GCM mapping seal/unseal
│   └── sample.py                  ← deterministic 20 % sample for blind audit
├── questionnaires/
│   └── automation_bias.md
├── tools/
│   ├── versions.lock              ← pinned scanner versions + DB snapshot dates
│   ├── requirements.txt
│   └── package.json
├── audit/                         ← manual blind-audit findings (filled at phase 7)
├── report/                        ← statistical_report.md + figures (phase 8)
│                                    + pilot_review.md (this PR's review)
└── .github/workflows/scan.yml     ← parallel matrix CI (Snyk/Sonar/Semgrep/CodeQL/pip-audit/npm-audit/Trivy)
```

## Current status

| Phase | State | Notes |
|------:|-------|-------|
| 0     | ✅ infrastructure ready | requires API keys to actually pass |
| 1     | ✅ repo initialised | constitution, allow-lists, specs, schemas, drivers all frozen |
| 2     | ✅ pilot M0 complete | Group A: 4 files via `copilot:meta/llama-3.3-70b-instruct`. Group B: 2 files, 2 audit iterations, approved, via `copilot:meta/llama-3.3-70b-instruct` + `copilot:xai/grok-3`. See `DEVIATIONS.md` DEV-001 for model substitution rationale. |
| 3–9   | ⏳ not started | gated on a clean Phase 2 re-run with both API keys |
| EXP-4 | 🟡 prepared (DEV-015) | scaffolding only — `experiment_protocol_exp4.md`, `scripts/{verify_models,run_phase34,setup_blind_pool,rename_sarif}_exp4.py`, `run_exp4.cmd`, specs M11–M15, empty output dirs. Phase 0+ requires `gh-models` + GH_TOKEN. |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `preflight FAILED` with `gh-models extension missing` | the `gh-models` extension was never installed | `gh extension install github/gh-models` |
| `preflight FAILED` with `gh CLI not authenticated` | `GH_TOKEN`/`GITHUB_TOKEN` empty and no `gh auth login` session | `gh auth login` (scope `models:read`) **or** `export GH_TOKEN=ghp_...` |
| `copilot dispatch failed for <model>: ...rate limit...` | per-account quota for that GitHub Models publisher exceeded | wait or switch to the legacy direct-API identifier (`gpt-…` / `claude-…`); record the swap in `DEVIATIONS.md` |
| `preflight FAILED` with `OPENAI_API_KEY not set` | protocol still references a direct-API model and no key is exported | export the key, or migrate the protocol entry to a `copilot:openai/...` identifier |
| `RESPONSE.md` contains `# offline-stub <hash>` | `SESDD_OFFLINE=1` was set during generation | unset the variable and re-run the driver; pilot artefacts will be overwritten |
| `constitution requires cross_model audit` | `--generator` and `--auditor` resolve to the same identifier | pick a different publisher for the auditor (e.g. `copilot:anthropic/...` vs `copilot:openai/...`); see `experiment_protocol.md` §2 |
| `prompt-gate: missing section ...` | edited a prompt template without keeping the marker comments | restore `<!--PROMPT_BEGIN-->` / `<!--PROMPT_END-->` and the seven required headings inside the prompt body |
| Windows-style paths in `META.json` (`src\\main.py`) | driver was last run on Windows | re-run on Linux/macOS, or normalise via `pathlib.PurePosixPath` before rerunning Phase 7 aggregation |

## Phases (see §4.6 of the dissertation)

| Phase | Name                                | Driver                              |
|------:|-------------------------------------|-------------------------------------|
| 0     | Pre-flight                          | `scripts/preflight.sh`              |
| 1     | Repo init                           | manual (`opsx init`)                |
| 2     | Pilot run M₀                        | `run_generation.py` + `run_sesdd.py`|
| 3     | Group A generation                  | `run_generation.py`                 |
| 4     | Group B generation (5-step SE-SDD)  | `run_sesdd.py`                      |
| 5     | Blind seal                          | `blind_audit_seal.py`               |
| 6     | Parallel SAST/DAST                  | `.github/workflows/scan.yml`        |
| 7     | Manual blind-audit + ZAP DAST       | researcher + `aggregate_findings.py`|
| 8     | Unseal + statistics                 | `blind_audit_seal.py` + `stats.py`  |
| 9     | Publish artefacts                   | `git tag results-v1.0` + Zenodo DOI |

## Licence
Code: Apache-2.0. Data & documentation: CC-BY-4.0.
