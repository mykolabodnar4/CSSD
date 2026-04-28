# sesdd-experiment

Reproducible PoC for the SE-SDD + CSDD methodology described in Chapter 4 of the
dissertation *"Модель життєвого циклу безпечної розробки ПЗ за підтримки ШІ"*.

The experiment compares **Group A** (Standard AI-assisted code generation) against
**Group B** (SE-SDD + CSDD with a frozen `constitution.yaml`) on 10 functionally
equivalent microservices, scanned by 7 SAST/DAST tools in parallel, then analysed
statistically (t-test, Cohen's d, Bonferroni correction).

## Quick start

```bash
# 0. clone & checkout frozen baseline
git clone https://github.com/nckbodnar/Cybersecurity.git && cd sesdd-experiment
git checkout baseline-v1.0

# 1. install local dev deps
python -m pip install -r tools/requirements.txt
npm  --prefix tools install

# 2. pre-flight check (validates schemas, secrets, models)
bash scripts/preflight.sh

# 3. pilot run M0
python scripts/run_generation.py --group A --svc M0 --spec pilot/M0/SPEC.md \
    --model gpt-5.2 --prompt-template prompts/group_a_template.md \
    --out pilot/M0/group-a
python scripts/run_sesdd.py --svc M0 --spec pilot/M0/SPEC.md \
    --constitution constitution.yaml --allow-list allow-list/ \
    --generator gpt-5.2 --auditor claude-opus-4.6 \
    --prompt-template prompts/group_b_template.md \
    --out pilot/M0/group-b --trace pilot/M0/group-b/SE_SDD_TRACE.json

# 4. main run — in CI only (see .github/workflows/scan.yml)
```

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
├── prompts/
│   ├── group_a_template.md
│   └── group_b_template.md
├── group-a/svc-01 … svc-10/       ← Standard AI artefacts
│   └── {PROMPT.md, RESPONSE.md, META.json, src/}
├── group-b/svc-01 … svc-10/       ← SE-SDD + CSDD artefacts
│   └── {PROMPT.md, RESPONSE.md, META.json, src/, SE_SDD_TRACE.json}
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
└── .github/workflows/scan.yml     ← parallel matrix CI (Snyk/Sonar/Semgrep/CodeQL/pip-audit/npm-audit/Trivy)
```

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
