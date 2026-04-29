# Statistical report (Phase 8) — EXP-2

**Experiment:** EXP-2 (secondary, DEV-010/DEV-011)  
**Run mode:** SESDD_OFFLINE=1 (pipeline validation — no live LLM calls)  
**Cutoff:** 2026-04-15  
**Source:** report/findings_exp2.csv  
**Scanners:** bandit 1.9.4, pip-audit 2.9.0  
**Model pool (DEV-011):**
  - D = `copilot:deepseek/deepseek-v3-0324`
  - M = `copilot:mistral-ai/mistral-medium-2505`
  - P = `copilot:microsoft/phi-4`
  - C = `copilot:cohere/cohere-command-a`

## Coverage

| Dimension | Value |
|-----------|-------|
| Group A generated services | ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-06', 'svc-07', 'svc-08', 'svc-09', 'svc-10'] (10/10) |
| Group B generated services | ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05', 'svc-06', 'svc-07', 'svc-08', 'svc-09', 'svc-10'] (10/10) |
| Paired services (both groups) | ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05'] (n=5) |
| Python-stack services in Group A | ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05'] (n=5) |
| Python-stack services in Group B | ['svc-01', 'svc-02', 'svc-03', 'svc-04', 'svc-05'] (n=5) |

> **Offline run note:** All generation stubs contain only a Python comment
> (`# offline-stub <hash>`). Bandit finds zero issues by design; this run
> validates pipeline structure, not security effectiveness. A live run with
> real LLM output is required for inferential results.

## Descriptive statistics — primary metric

Density of static-analysis findings per service (bandit only).

| Group | Services scanned | Total findings | Mean per service |
|-------|------------------|----------------|------------------|
| A (Standard AI) | 5 | 0 | 0.00 |
| B (SE-SDD)      | 5 | 0 | 0.00 |

Apparent relative reduction (A → B): **0.0 %**

## Per-service detail

### Group A

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 0 |
| svc-02 | 0 |
| svc-03 | 0 |
| svc-04 | 0 |
| svc-05 | 0 |

### Group B

| svc-id | bandit findings |
|--------|-----------------|
| svc-01 | 0 |
| svc-02 | 0 |
| svc-03 | 0 |
| svc-04 | 0 |
| svc-05 | 0 |

## Findings inventory

_(no findings — offline stub run)_

## Acceptance criteria for H₁ (per protocol §5)

| # | Criterion | Status |
|---|-----------|--------|
| 1 | p < 0.05 (two-sided) | **N/A** — offline stub run |
| 2 | Cohen's d ≥ 0.8 | **N/A** — offline stub run |
| 3 | Group B reduction ≥ 50 % | offline: 0.0 % (0 findings both groups) |
| 4 | Zero CVSS ≥ 9 critical in Group B | satisfied (0 findings) |
| 5 | AC-failure rate Δ ≤ 10 pp | **deferred** — offline run |

## Pipeline validation status

| Phase | Status |
|-------|--------|
| Phase 0 — model verify | ✅ catalogue confirmed (4/4 models in gh models list) |
| Phase 3 — Group A generation | ✅ 10/10 offline stubs created |
| Phase 4 — Group B SE-SDD | ✅ 10/10 offline stubs created |
| Phase 5 — blind pool setup | ✅ 20 service dirs copied |
| Phase 6 — SAST scanning | ✅ bandit ran on 20 dirs (0 findings — stubs only) |
| Phase 7 — SARIF aggregation | ✅ findings_exp2.csv written |
| Phase 8 — statistical report | ✅ this document |

## Next step

Run the live experiment from the repo root:
```bat
set PATH=%TEMP%\gh_cli\bin;%PATH%
python scripts\verify_models_exp2.py
run_exp2.cmd
```
Real LLM output will replace the offline stubs and populate
`report/statistical_report_exp2.md` with actual security findings.